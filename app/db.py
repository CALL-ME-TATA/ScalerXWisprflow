"""SQLite storage with a full-text index for spoken search. One file, no server to run."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 2

# Each migration moves the database up one version. SCHEMA above is version 1;
# a new database runs SCHEMA and then every migration, an old one only the missing ones.
MIGRATIONS: dict[int, list[str]] = {
    2: [
        "ALTER TABLE orders ADD COLUMN asr TEXT",  # engines used, e.g. "wispr+sarvam"
        "ALTER TABLE orders ADD COLUMN items TEXT",  # line items: [{item, quantity, unit_price, total, ...}]
        "ALTER TABLE orders ADD COLUMN payments TEXT",  # [{amount, method, source, at, confirmed}]
        "ALTER TABLE orders ADD COLUMN pay_token TEXT",  # unguessable id for the public pay page
        "ALTER TABLE orders ADD COLUMN parent_id INTEGER REFERENCES orders(id) ON DELETE SET NULL",
        "ALTER TABLE orders ADD COLUMN followup TEXT",  # suggested open order for a follow-up note
        "ALTER TABLE orders ADD COLUMN recurrence TEXT",  # {"days": [0..6], "label": "..."}
        "ALTER TABLE orders ADD COLUMN process_ms INTEGER",  # share-to-card time, shown to the owner
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_orders_pay_token ON orders(pay_token)",
        "CREATE INDEX IF NOT EXISTS idx_orders_parent ON orders(parent_id)",
    ],
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    phone TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_customers_name ON customers(name COLLATE NOCASE);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER REFERENCES customers(id) ON DELETE SET NULL,
    state TEXT NOT NULL,              -- processing | draft | unclear | failed | confirmed | delivered | cancelled
    source TEXT NOT NULL,             -- audio | text
    transcript TEXT,
    transcript_alt TEXT,
    language TEXT,
    fields TEXT NOT NULL DEFAULT '{}',
    words TEXT,
    timing TEXT,                      -- exact | estimated
    audio_path TEXT,
    audio_seconds REAL,
    voiced_seconds REAL,
    error TEXT,
    advance_paid INTEGER NOT NULL DEFAULT 0,
    keep_audio INTEGER NOT NULL DEFAULT 0,
    delivery_date TEXT,
    delivery_time TEXT,
    message TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_orders_date ON orders(delivery_date);
CREATE INDEX IF NOT EXISTS idx_orders_state ON orders(state);

CREATE VIRTUAL TABLE IF NOT EXISTS orders_fts USING fts5(
    body, customer, tokenize = 'unicode61 remove_diacritics 2'
);
"""

JSON_COLUMNS = {"fields", "words", "items", "payments", "followup", "recurrence"}
JSON_DEFAULTS: dict[str, Any] = {"fields": {}, "words": [], "items": [], "payments": [], "followup": None, "recurrence": None}


class Database:
    def __init__(self, path: Path):
        self.path = path

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 5000")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as conn:
            conn.execute("PRAGMA journal_mode = WAL")
            conn.executescript(SCHEMA)
            row = conn.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()
            version = int(row["value"]) if row else 1
            for v in range(version + 1, SCHEMA_VERSION + 1):
                for stmt in MIGRATIONS.get(v, []):
                    conn.execute(stmt)
            conn.execute(
                "INSERT INTO meta(key, value) VALUES ('schema_version', ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (str(SCHEMA_VERSION),),
            )

    # ---------- rows ----------
    @staticmethod
    def _order_row(row: sqlite3.Row | None) -> dict[str, Any] | None:
        if row is None:
            return None
        d = dict(row)
        for col in JSON_COLUMNS:
            d[col] = json.loads(d[col]) if d.get(col) else JSON_DEFAULTS[col]
        d["advance_paid"] = bool(d["advance_paid"])
        d["keep_audio"] = bool(d["keep_audio"])
        return d

    # ---------- settings ----------
    def get_settings(self) -> dict[str, str]:
        with self.connect() as conn:
            return {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM settings")}

    def set_settings(self, values: dict[str, str]) -> dict[str, str]:
        with self.connect() as conn:
            for k, v in values.items():
                conn.execute(
                    "INSERT INTO settings(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                    (k, v),
                )
        return self.get_settings()

    # ---------- customers ----------
    def list_customers(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT c.*, (SELECT MAX(created_at) FROM orders o WHERE o.customer_id = c.id) AS last_order_at "
                "FROM customers c ORDER BY last_order_at IS NULL, last_order_at DESC, c.name COLLATE NOCASE"
            ).fetchall()
            return [dict(r) for r in rows]

    def get_customer(self, customer_id: int) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM customers WHERE id = ?", (customer_id,)).fetchone()
            return dict(row) if row else None

    def create_customer(self, name: str, phone: str | None, now: str) -> dict[str, Any]:
        with self.connect() as conn:
            cur = conn.execute("INSERT INTO customers(name, phone, created_at) VALUES (?, ?, ?)", (name, phone, now))
            cid = cur.lastrowid
        return self.get_customer(int(cid or 0)) or {}

    def update_customer(self, customer_id: int, name: str | None, phone: str | None) -> dict[str, Any] | None:
        with self.connect() as conn:
            if name is not None:
                conn.execute("UPDATE customers SET name = ? WHERE id = ?", (name, customer_id))
            if phone is not None:
                conn.execute("UPDATE customers SET phone = ? WHERE id = ?", (phone, customer_id))
        return self.get_customer(customer_id)

    def find_customers(self, name: str) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM customers WHERE name LIKE ? COLLATE NOCASE ORDER BY id DESC", (f"%{name}%",)
            ).fetchall()
            return [dict(r) for r in rows]

    # ---------- orders ----------
    def create_order(self, *, source: str, state: str, now: str, **values: Any) -> int:
        cols = {"source": source, "state": state, "created_at": now, "updated_at": now, **values}
        for col in JSON_COLUMNS:
            if col in cols and not isinstance(cols[col], str):
                cols[col] = json.dumps(cols[col], ensure_ascii=False)
        keys = ", ".join(cols)
        marks = ", ".join("?" for _ in cols)
        with self.connect() as conn:
            cur = conn.execute(f"INSERT INTO orders({keys}) VALUES ({marks})", tuple(cols.values()))
            return int(cur.lastrowid or 0)

    def update_order(self, order_id: int, now: str, **values: Any) -> dict[str, Any] | None:
        if values:
            for col in JSON_COLUMNS:
                if col in values and not isinstance(values[col], str) and values[col] is not None:
                    values[col] = json.dumps(values[col], ensure_ascii=False)
            values["updated_at"] = now
            assignments = ", ".join(f"{k} = ?" for k in values)
            with self.connect() as conn:
                conn.execute(f"UPDATE orders SET {assignments} WHERE id = ?", (*values.values(), order_id))
        order = self.get_order(order_id)
        if order:
            self.index_order(order)
        return order

    def get_order(self, order_id: int) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT o.*, c.name AS customer_name, c.phone AS customer_phone FROM orders o "
                "LEFT JOIN customers c ON c.id = o.customer_id WHERE o.id = ?",
                (order_id,),
            ).fetchone()
            return self._order_row(row)

    def delete_order(self, order_id: int) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM orders WHERE id = ?", (order_id,))
            conn.execute("DELETE FROM orders_fts WHERE rowid = ?", (order_id,))

    def get_order_by_pay_token(self, token: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute("SELECT id FROM orders WHERE pay_token = ?", (token,)).fetchone()
        return self.get_order(row["id"]) if row else None

    def list_orders(
        self,
        *,
        states: list[str] | None = None,
        on_date: str | None = None,
        from_date: str | None = None,
        to_date: str | None = None,
        customer_ids: list[int] | None = None,
        ids: list[int] | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        where, args = [], []
        if states:
            where.append(f"o.state IN ({','.join('?' for _ in states)})")
            args += states
        if on_date:
            where.append("o.delivery_date = ?")
            args.append(on_date)
        if from_date and to_date:
            where.append("o.delivery_date BETWEEN ? AND ?")
            args += [from_date, to_date]
        elif from_date:
            where.append("(o.delivery_date >= ? OR o.delivery_date IS NULL)")
            args.append(from_date)
        if customer_ids is not None:
            if not customer_ids:
                return []
            where.append(f"o.customer_id IN ({','.join('?' for _ in customer_ids)})")
            args += customer_ids
        if ids is not None:
            if not ids:
                return []
            where.append(f"o.id IN ({','.join('?' for _ in ids)})")
            args += ids
        sql = (
            "SELECT o.*, c.name AS customer_name, c.phone AS customer_phone FROM orders o "
            "LEFT JOIN customers c ON c.id = o.customer_id"
        )
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY o.delivery_date IS NULL, o.delivery_date, o.delivery_time IS NULL, o.delivery_time, o.id DESC"
        sql += " LIMIT ?"
        args.append(limit)
        with self.connect() as conn:
            return [self._order_row(r) for r in conn.execute(sql, args).fetchall()]  # type: ignore[misc]

    # ---------- search ----------
    def index_order(self, order: dict[str, Any]) -> None:
        fields = order.get("fields") or {}
        parts = [order.get("transcript") or ""]
        for f in fields.values():
            if isinstance(f, dict) and f.get("display"):
                parts.append(str(f["display"]))
        with self.connect() as conn:
            conn.execute("DELETE FROM orders_fts WHERE rowid = ?", (order["id"],))
            conn.execute(
                "INSERT INTO orders_fts(rowid, body, customer) VALUES (?, ?, ?)",
                (order["id"], " ".join(parts), order.get("customer_name") or ""),
            )

    def search(self, terms: list[str], limit: int = 20) -> list[int]:
        safe = [t.replace('"', "") for t in terms if t.strip()]
        if not safe:
            return []
        query = " OR ".join(f'"{t}"*' for t in safe)
        with self.connect() as conn:
            try:
                rows = conn.execute(
                    "SELECT rowid FROM orders_fts WHERE orders_fts MATCH ? ORDER BY rank LIMIT ?", (query, limit)
                ).fetchall()
            except sqlite3.OperationalError:
                return []
            return [int(r["rowid"]) for r in rows]

    def count_orders(self) -> int:
        with self.connect() as conn:
            return int(conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0])
