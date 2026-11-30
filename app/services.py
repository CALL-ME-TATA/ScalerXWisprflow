"""Order workflow: process a note, apply spoken fixes, confirm, answer questions."""

from __future__ import annotations

import logging
import re
import time
import uuid
from dataclasses import asdict
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from . import audio
from .asr import ASRError, Transcript, Word, second_pass, transcribe_with
from .config import Settings
from .db import Database
from .llm import llm_extract, merge
from .nlp.commands import Proposal, parse_command, readback
from .nlp.dates import format_date
from .nlp.extract import MISSING, Extraction, Field, extract, merge_cross_check
from .nlp.followup import FollowUpCue
from .nlp.followup import detect as detect_followup
from .nlp.i18n import t
from .nlp.messages import build_confirmation, order_summary, upi_link, valid_vpa
from .nlp.query import parse_query
from .nlp.yesno import NO as NO_WORDS
from .nlp.yesno import YES as YES_WORDS
from .nlp.yesno import classify as classify_yes_no
from .wispr import DictationContext, WisprClient, WisprError

log = logging.getLogger("pakka.service")

DEFAULT_SETTINGS = {"business_name": "My Home Kitchen", "upi_vpa": "", "language": "hi", "owner_phone": ""}
OPEN_STATES = ["draft", "confirmed"]
# Fields a follow-up note may set on the order it belongs to.
MERGE_FIELDS = ("item", "quantity", "price", "advance", "delivery_date", "delivery_time", "address", "notes")


class NotFound(Exception):
    pass


class Invalid(Exception):
    pass


# ---------------------------------------------------------------- alignment
def _word_offsets(transcript: str, words: list[Word]) -> list[tuple[int, int, Word]]:
    """Locate each timed word in the transcript text, in order."""
    out = []
    cursor = 0
    low = transcript.lower()
    for w in words:
        needle = re.sub(r"[^\wऀ-ॿಀ-೿]", "", w.text.lower())
        if not needle:
            continue
        k = low.find(needle, cursor)
        if k < 0 or k - cursor > 40:
            continue
        out.append((k, k + len(needle), w))
        cursor = k + len(needle)
    return out


def align(fields: dict[str, Field], transcript: str, words: list[Word], duration: float) -> None:
    """Give every field the audio seconds where it was said."""
    located = _word_offsets(transcript, words)
    for f in fields.values():
        if f.start is None or f.end is None:
            continue
        hits = [w for s, e, w in located if s < f.end and e > f.start]
        if hits:
            f.t_start, f.t_end = round(min(h.start for h in hits), 2), round(max(h.end for h in hits), 2)
        elif transcript and duration:
            f.t_start = round(duration * f.start / len(transcript), 2)
            f.t_end = round(duration * f.end / len(transcript), 2)


def place_in_audio(
    fields: dict[str, Field],
    primary: Transcript,
    alt: Transcript | None,
    alt_ex: Any,
    duration: float,
) -> str:
    """Give each field its audio seconds. Returns "exact" or "estimated".

    Wispr Flow gives text without timings. When the second transcript has real word
    timestamps (Sarvam), a field takes its seconds from the same field found in that
    transcript; anything else is placed by its estimated position.
    """
    align(fields, primary.text, primary.words, duration)
    if primary.timing == "exact":
        return "exact"
    if alt is None or alt_ex is None or alt.timing != "exact":
        return "estimated"
    align(alt_ex.fields, alt.text, alt.words, duration)
    placed = 0
    for key, f in fields.items():
        other = alt_ex.fields.get(key)
        if f.start is None or other is None or other.t_start is None:
            continue
        f.t_start, f.t_end = other.t_start, other.t_end
        placed += 1
    located = [f for f in fields.values() if f.start is not None]
    return "exact" if located and placed == len(located) else "estimated"


# ---------------------------------------------------------------- money
def _num(v: Any) -> float | None:
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def _fmt(n: float) -> str:
    return str(int(n)) if float(n).is_integer() else f"{n:.2f}".rstrip("0").rstrip(".")


def order_total(order: dict[str, Any]) -> float | None:
    """The order's total: the spoken total, else the sum of line-item totals."""
    price = _num((order.get("fields", {}).get("price") or {}).get("value"))
    if price is not None:
        return price
    totals = [_num(i.get("total")) for i in order.get("items") or []]
    if totals and all(x is not None for x in totals):
        return float(sum(totals))  # type: ignore[arg-type]
    return None


def money_summary(order: dict[str, Any]) -> dict[str, Any]:
    """Total, paid, balance and what to ask for now: the advance first, then the balance."""
    total = order_total(order)
    paid = order_paid(order)
    claimed = sum(_num(p.get("amount")) or 0 for p in order.get("payments") or [] if not p.get("confirmed"))
    advance = _num((order.get("fields", {}).get("advance") or {}).get("value"))
    balance = max(total - paid, 0.0) if total is not None else None
    if advance and paid < advance and not order.get("advance_paid"):
        due, kind = advance - paid, "advance"
    elif balance:
        due, kind = balance, "balance" if paid else "total"
    else:
        due, kind = 0.0, None
    return {"total": total, "paid": paid, "claimed": claimed, "balance": balance, "due": due, "due_kind": kind}


def order_paid(order: dict[str, Any]) -> float:
    """Money the owner has confirmed as received."""
    paid = sum(_num(p.get("amount")) or 0 for p in order.get("payments") or [] if p.get("confirmed"))
    if not paid and order.get("advance_paid"):
        paid = _num((order.get("fields", {}).get("advance") or {}).get("value")) or 0
    return float(paid)


# ---------------------------------------------------------------- service
class OrderService:
    def __init__(self, settings: Settings, db: Database):
        self.settings = settings
        self.db = db

    # settings
    def app_settings(self) -> dict[str, str]:
        return {**DEFAULT_SETTINGS, **self.db.get_settings()}

    def update_settings(self, values: dict[str, str]) -> dict[str, str]:
        clean = {k: str(v).strip() for k, v in values.items() if k in DEFAULT_SETTINGS and v is not None}
        if clean.get("language") and clean["language"] not in ("en", "hi", "kn"):
            raise Invalid("language must be en, hi or kn")
        self.db.set_settings(clean)
        return self.app_settings()

    # helpers
    def _get(self, order_id: int) -> dict[str, Any]:
        order = self.db.get_order(order_id)
        if not order:
            raise NotFound(f"Order {order_id} not found")
        return {**order, "money": money_summary(order)}

    # ---- payments
    def add_payment(self, order_id: int, amount: float, method: str | None) -> dict[str, Any]:
        """The owner records money received."""
        order = self._get(order_id)
        if not amount or amount <= 0 or amount > 10_000_000:
            raise Invalid("Enter the amount received")
        pay = {
            "amount": float(amount),
            "method": (method or "")[:30] or None,
            "at": self.settings.now_iso(),
            "source": "owner",
            "confirmed": True,
        }
        self.db.update_order(order_id, self.settings.now_iso(), payments=[*(order.get("payments") or []), pay])
        return self._get(order_id)

    def confirm_payment(self, order_id: int, index: int, amount: float | None = None) -> dict[str, Any]:
        """The owner checked the bank: a payment the customer claimed is real."""
        order = self._get(order_id)
        payments = [dict(p) for p in order.get("payments") or []]
        if not 0 <= index < len(payments):
            raise NotFound("Payment not found")
        if amount:
            payments[index]["amount"] = float(amount)
        if not _num(payments[index].get("amount")):
            raise Invalid("Enter the amount received")
        payments[index]["confirmed"] = True
        self.db.update_order(order_id, self.settings.now_iso(), payments=payments)
        return self._get(order_id)

    def remove_payment(self, order_id: int, index: int) -> dict[str, Any]:
        order = self._get(order_id)
        payments = list(order.get("payments") or [])
        if not 0 <= index < len(payments):
            raise NotFound("Payment not found")
        payments.pop(index)
        self.db.update_order(order_id, self.settings.now_iso(), payments=payments)
        return self._get(order_id)

    def pay_token(self, order_id: int) -> str:
        order = self._get(order_id)
        if order.get("pay_token"):
            return order["pay_token"]
        token = uuid.uuid4().hex[:20]
        self.db.update_order(order_id, self.settings.now_iso(), pay_token=token)
        return token

    def pay_url(self, order_id: int, base_url: str | None) -> str | None:
        base = (self.settings.public_url or base_url or "").rstrip("/")
        if not base:
            return None
        return f"{base}/pay/{self.pay_token(order_id)}"

    def pay_page(self, token: str) -> dict[str, Any]:
        """What the customer's pay page shows. Only the order's own items, day and amounts."""
        if not re.fullmatch(r"[0-9a-f]{20}", token or ""):
            raise NotFound("Payment link not found")
        order = self.db.get_order_by_pay_token(token)
        if not order or order["state"] in ("cancelled", "merged"):
            raise NotFound("Payment link not found")
        s = self.app_settings()
        money = money_summary(order)
        vpa = s.get("upi_vpa")
        business = s.get("business_name") or "Pakka"
        link = (
            upi_link(vpa or "", business, money["due"] or None, f"Order {order['id']}")
            if valid_vpa(vpa) and money["due"]
            else None
        )
        return {
            "order_id": order["id"],
            "business": business,
            # a forwarded link should not give away where the customer lives
            "summary": [
                ln
                for ln in order_summary(order["fields"], self.settings.today(), order.get("items"))
                if not ln.startswith("Address")
            ],
            "money": money,
            "upi_link": link,
            "vpa": vpa if valid_vpa(vpa) else None,
        }

    def _denormalise(self, fields: dict[str, Any]) -> dict[str, Any]:
        d = (fields.get("delivery_date") or {}).get("value")
        tm = (fields.get("delivery_time") or {}).get("value")
        return {"delivery_date": d, "delivery_time": tm}

    def _order_extras(self, data: dict[str, Any], ex: Any) -> dict[str, Any]:
        """Columns derived from an extraction besides the fields: line items and recurrence."""
        rec = (data.get("recurrence") or {}).get("value")
        extras: dict[str, Any] = {"items": ex.items_dict(), "recurrence": rec}
        claim = self._claim_from(data)
        if claim:
            extras["payments"] = [claim]
        return extras

    def _claim_from(self, fields: dict[str, Any], note_id: int | None = None) -> dict[str, Any] | None:
        """A payment the customer says they made ("advance bhej diya"): recorded, but unconfirmed."""
        paid = fields.get("paid") or {}
        if not paid or paid.get("status") == MISSING:
            return None
        v = paid.get("value") or {}
        amount = _num(v.get("amount")) or _num((fields.get("advance") or {}).get("value"))
        return {
            "amount": amount,
            "method": v.get("method"),
            "at": self.settings.now_iso(),
            "source": "note",
            "note_order": note_id,
            "confirmed": False,
        }

    def _extract(self, text: str, today: date) -> Extraction:
        ex = extract(text, today)
        if self.settings.llm_enabled:
            ex = merge(ex, llm_extract(self.settings, text, today))
        return ex

    # create
    def create_from_text(self, text: str, customer_id: int | None) -> dict[str, Any]:
        text = (text or "").strip()
        if not text:
            raise Invalid("The note is empty")
        if len(text) > 4000:
            raise Invalid("The note is too long")
        if customer_id is not None and not self.db.get_customer(customer_id):
            raise Invalid("Unknown customer")
        today = self.settings.today()
        ex = self._extract(text, today)
        data = {k: asdict(f) for k, f in ex.fields.items()}
        oid = self.db.create_order(
            source="text",
            state="draft",
            now=self.settings.now_iso(),
            transcript=text,
            fields=data,
            customer_id=customer_id,
            timing="none",
            **self._order_extras(data, ex),
            **self._denormalise(data),
        )
        self._mark_followup(oid, text, data, customer_id)
        return self._get(oid)

    def store_upload(self, filename: str, content: bytes) -> Path:
        ext = Path(filename or "").suffix.lower() or ".ogg"
        if ext not in audio.ALLOWED_EXTENSIONS:
            raise Invalid(f"Unsupported audio type {ext}")
        if len(content) > self.settings.max_upload_mb * 1024 * 1024:
            raise Invalid(f"Audio is larger than {self.settings.max_upload_mb} MB")
        if len(content) < 100:
            raise Invalid("The audio file is empty")
        path = self.settings.audio_dir / f"{uuid.uuid4().hex}{ext}"
        path.write_bytes(content)
        return path

    # ---- share inbox: files shared before the app was signed in
    def park_share(self, filename: str, content: bytes, keep: int = 20) -> str:
        ext = Path(filename or "").suffix.lower() or ".ogg"
        if ext != ".txt" and ext not in audio.ALLOWED_EXTENSIONS:
            raise Invalid(f"Unsupported audio type {ext}")
        if len(content) > self.settings.max_upload_mb * 1024 * 1024 or len(content) < 1:
            raise Invalid("The shared file is empty or too large")
        inbox = self.settings.data_dir / "inbox"
        inbox.mkdir(parents=True, exist_ok=True)
        parked = sorted(inbox.iterdir(), key=lambda p: p.stat().st_mtime)
        for old in parked[: max(0, len(parked) - keep + 1)]:
            old.unlink(missing_ok=True)  # keep the inbox small; old unclaimed shares go first
        token = uuid.uuid4().hex
        (inbox / f"{token}{ext}").write_bytes(content)
        return token

    def claim_share(self, token: str) -> dict[str, Any]:
        if not re.fullmatch(r"[0-9a-f]{32}", token or ""):
            raise NotFound("Shared note not found")
        inbox = self.settings.data_dir / "inbox"
        match = next(iter(inbox.glob(f"{token}.*")), None) if inbox.exists() else None
        if match is None:
            raise NotFound("Shared note not found or already added")
        content = match.read_bytes()
        match.unlink(missing_ok=True)
        if match.suffix == ".txt":
            return {"id": self.create_from_text(content.decode("utf-8", "ignore"), None)["id"], "process": False}
        if not self.settings.speech_enabled:
            raise Invalid("Audio notes are off: add a Wispr Flow key (WISPR_API_KEY)")
        path = self.store_upload(match.name, content)
        return {"id": self.create_from_audio(path, None), "process": True}

    def create_from_audio(self, upload_path: Path, customer_id: int | None) -> int:
        if customer_id is not None and not self.db.get_customer(customer_id):
            raise Invalid("Unknown customer")
        return self.db.create_order(
            source="audio",
            state="processing",
            now=self.settings.now_iso(),
            audio_path=str(upload_path),
            customer_id=customer_id,
        )

    def process_audio(self, order_id: int) -> None:
        """Runs in the background after an upload.

        Wispr Flow transcribes the note first, with the business's names and areas as
        context. When a Sarvam key is set, Sarvam transcribes it too: numbers the two
        disagree on are flagged, and Sarvam's word timestamps place each field in the audio.
        """
        started = time.monotonic()
        order = self._get(order_id)
        src = Path(order["audio_path"])
        wav = src.with_suffix(".wav") if src.suffix != ".wav" else src.with_name(src.stem + "_16k.wav")
        now = self.settings.now_iso
        try:
            audio.convert_to_wav(src, wav, self.settings.max_audio_seconds)
            if src != wav:
                src.unlink(missing_ok=True)
            info = audio.analyse(wav)
            self.db.update_order(
                order_id,
                now(),
                audio_path=str(wav),
                audio_seconds=round(info.seconds, 2),
                voiced_seconds=round(info.voiced_seconds, 2),
            )
            if info.voiced_seconds < self.settings.min_voiced_seconds:
                self.db.update_order(order_id, now(), state="unclear", error="Audio not clear: almost no speech found")
                return
            lang = self.app_settings().get("language") or "hi"
            dictionary = self.dictionary()
            primary_mode = self.settings.primary_asr_mode
            primary: Transcript = transcribe_with(primary_mode, self.settings, wav, info, lang, dictionary)
            if not primary.text.strip():
                self.db.update_order(order_id, now(), state="unclear", error="No words were recognised")
                return
            today = self.settings.today()
            ex = extract(primary.text, today)
            alt = second_pass(self.settings, wav, info, lang, dictionary)
            alt_ex = extract(alt.text, today) if alt and alt.text.strip() else None
            if alt_ex:
                ex = merge_cross_check(ex, alt_ex)
            if self.settings.llm_enabled:
                ex = merge(ex, llm_extract(self.settings, primary.text, today))
            timing = place_in_audio(ex.fields, primary, alt, alt_ex, info.seconds)
            align({str(i): ln for i, ln in enumerate(ex.items)}, primary.text, primary.words, info.seconds)
            data = {k: asdict(f) for k, f in ex.fields.items()}
            engines = primary_mode + (f"+{self.settings.second_asr_mode}" if alt else "")
            self.db.update_order(
                order_id,
                now(),
                state="draft",
                transcript=primary.text,
                transcript_alt=alt.text if alt else None,
                language=primary.language,
                fields=data,
                words=[asdict(w) for w in primary.words],
                timing=timing,
                asr=engines,
                error=None,
                process_ms=int((time.monotonic() - started) * 1000),
                **self._order_extras(data, ex),
                **self._denormalise(data),
            )
            self._mark_followup(order_id, primary.text, data, order.get("customer_id"))
        except (audio.AudioError, ASRError) as exc:
            self.db.update_order(order_id, now(), state="failed", error=str(exc))
        except Exception:  # noqa: BLE001 - record any failure on the order instead of losing it
            log.exception("processing failed for order %s", order_id)
            self.db.update_order(order_id, now(), state="failed", error="Something went wrong while reading this note")

    # update
    def update(self, order_id: int, **changes: Any) -> dict[str, Any]:
        self._get(order_id)
        allowed: dict[str, Any] = {}
        if "customer_id" in changes and changes["customer_id"] is not None:
            if not self.db.get_customer(int(changes["customer_id"])):
                raise Invalid("Unknown customer")
            allowed["customer_id"] = int(changes["customer_id"])
        if changes.get("state") is not None:
            if changes["state"] not in ("draft", "confirmed", "delivered", "cancelled"):
                raise Invalid("Invalid state")
            allowed["state"] = changes["state"]
        for flag in ("advance_paid", "keep_audio"):
            if changes.get(flag) is not None:
                allowed[flag] = int(bool(changes[flag]))
        order = self.db.update_order(order_id, self.settings.now_iso(), **allowed)
        if changes.get("state") in ("confirmed", "delivered", "cancelled"):
            self._release_audio(order_id)
            order = self._get(order_id)
        return order or {}

    def propose(self, order_id: int, text: str, lang: str) -> dict[str, Any]:
        self._get(order_id)
        proposal = parse_command(text, self.settings.today())
        return {
            "understood": proposal.understood,
            "readback": readback(proposal, lang),
            "changes": {k: asdict(f) for k, f in proposal.changes.items()},
            "mark_paid": proposal.mark_paid,
        }

    def apply(self, order_id: int, changes: dict[str, Any], mark_paid: bool) -> dict[str, Any]:
        order = self._get(order_id)
        fields = dict(order["fields"])
        for key, f in (changes or {}).items():
            if key not in ("item", "quantity", "price", "advance", "delivery_date", "delivery_time", "address", "notes"):
                continue
            if not isinstance(f, dict) or "value" not in f:
                raise Invalid(f"Bad change for {key}")
            keep_audio = fields.get(key) or {}
            # Keep the original audio pointer so the owner can still hear what the customer said.
            fields[key] = {
                **f,
                "status": "ok",
                "t_start": keep_audio.get("t_start"),
                "t_end": keep_audio.get("t_end"),
                "start": keep_audio.get("start"),
                "end": keep_audio.get("end"),
            }
        values: dict[str, Any] = {"fields": fields, **self._denormalise(fields)}
        if mark_paid:
            values["advance_paid"] = 1
        return self.db.update_order(order_id, self.settings.now_iso(), **values) or {}

    def confirm(self, order_id: int, reply: str, lang: str, base_url: str | None = None) -> dict[str, Any]:
        order = self._get(order_id)
        if order["state"] not in ("draft", "confirmed"):
            raise Invalid("Only a draft order can be confirmed")
        s = self.app_settings()
        result = build_confirmation(
            order_id=order_id,
            fields=order["fields"],
            reply=reply,
            business_name=s["business_name"] or "Pakka",
            vpa=s.get("upi_vpa"),
            customer_phone=order.get("customer_phone"),
            today=self.settings.today(),
            items=order.get("items"),
            due=order["money"]["due"],
            due_kind=order["money"]["due_kind"],
            pay_url=self.pay_url(order_id, base_url) if valid_vpa(s.get("upi_vpa")) else None,
        )
        self.db.update_order(order_id, self.settings.now_iso(), state="confirmed", message=result["message"])
        self._release_audio(order_id)
        return {**result, "order": self._get(order_id), "speech": t("order_confirmed", lang)}

    def _release_audio(self, order_id: int) -> None:
        """Delete the voice note once the order is settled, unless the owner chose to keep it.

        Follow-up notes merged into the order go with it.
        """
        order = self._get(order_id)
        if order.get("keep_audio"):
            return
        notes = [order] + [o for o in self.db.list_orders(states=["merged"], limit=500) if o.get("parent_id") == order_id]
        for o in notes:
            if o.get("audio_path"):
                Path(o["audio_path"]).unlink(missing_ok=True)
                self.db.update_order(o["id"], self.settings.now_iso(), audio_path=None)

    # ---- follow-up notes: "aur ek chhota cake bhi add kar do"
    def _followup_candidates(self, order_id: int, text: str, customer_id: int | None, cue: FollowUpCue) -> list[int]:
        """Open orders this note most likely belongs to, best first."""
        today = self.settings.today().isoformat()
        open_orders = [
            o
            for o in self.db.list_orders(states=OPEN_STATES, limit=300)
            if o["id"] != order_id and (not o.get("delivery_date") or o["delivery_date"] >= today)
        ]
        if customer_id is not None:
            mine = [o for o in open_orders if o.get("customer_id") == customer_id]
            if mine:
                return [o["id"] for o in mine[:3]]
        words = set(re.findall(r"\w+", (text or "").lower()))
        named = [
            o
            for o in open_orders
            if o.get("customer_name") and any(w in words for w in re.findall(r"\w{3,}", o["customer_name"].lower()))
        ]
        if named:
            return [o["id"] for o in named[:3]]
        # No customer to go on: only recent orders, and only when the note clearly says it is an update.
        hours = 72 if cue.strength == "strong" else 12
        since = (self.settings.now() - timedelta(hours=hours)).isoformat(timespec="seconds")
        recent = [o for o in open_orders if (o.get("created_at") or "") >= since]
        recent.sort(key=lambda o: o.get("created_at") or "", reverse=True)
        return [o["id"] for o in recent[:3]]

    def _mark_followup(self, order_id: int, text: str, data: dict[str, Any], customer_id: int | None) -> None:
        present = {k for k, f in data.items() if f.get("status") != MISSING}
        if "paid" in present and "item" not in present:
            # "advance bhej diya": a payment for an order already open
            cue: FollowUpCue | None = FollowUpCue("payment", "strong", ["payment"])
        else:
            cue = detect_followup(text, has_item="item" in present, has_date=bool(present & {"delivery_date", "delivery_time"}))
        if cue is None:
            return
        candidates = self._followup_candidates(order_id, text, customer_id, cue)
        if not candidates:
            return
        self.db.update_order(
            order_id,
            self.settings.now_iso(),
            state="followup",
            followup={"kind": cue.kind, "strength": cue.strength, "cues": cue.cues, "candidates": candidates},
        )

    def _merge_plan(self, note: dict[str, Any], target: dict[str, Any]) -> dict[str, Any]:
        """What merging this follow-up note into the target order would change."""
        kind = (note.get("followup") or {}).get("kind") or "add"
        nf = note.get("fields") or {}
        said = {k: f for k, f in nf.items() if k in MERGE_FIELDS and f.get("status") != MISSING}
        plan: dict[str, Any] = {"kind": kind, "fields": {}, "add_items": []}
        if kind == "cancel":
            return plan
        if kind == "payment":
            plan["payment"] = self._claim_from(nf, note["id"])
            return plan
        if kind == "add":
            lines = [dict(i) for i in (note.get("items") or []) if i.get("item")]
            if not lines and said.get("item"):
                lines = [
                    {
                        "item": said["item"]["value"],
                        "quantity": (said.get("quantity") or {}).get("value"),
                        "display": said["item"]["display"],
                    }
                ]
            plan["add_items"] = lines
            for k in ("item", "quantity"):
                said.pop(k, None)
            if lines:
                said.pop("price", None)  # the price said with an added item is that item's price
                plan["added_price"] = (
                    (nf.get("price") or {}).get("value") if (nf.get("price") or {}).get("status") == "ok" else None
                )
        plan["fields"] = said
        return plan

    def _describe_plan(self, plan: dict[str, Any], lang: str) -> str:
        labels = {
            "delivery_date": "date",
            "delivery_time": "time",
            "price": "price",
            "advance": "advance",
            "address": "address",
            "notes": "note",
            "item": "item",
            "quantity": "quantity",
        }

        def line(ln: dict[str, Any]) -> str:
            q = ln.get("quantity") or {}
            if q.get("unit") == "pcs" and ln.get("item"):
                return f"{_fmt(q['amount'])} {ln['item']}"  # "1 chhota cake", not "1 pcs chhota cake"
            return ln.get("display") or ln.get("item") or ""

        parts = [line(ln) for ln in plan["add_items"]]
        if plan.get("payment"):
            amount = plan["payment"].get("amount")
            parts.append(f"paid {'₹' + _fmt(amount) if amount else ''} (customer says)".replace("  ", " "))
        parts += [f"{labels.get(k, k)} {f.get('display')}" for k, f in plan["fields"].items()]
        return ", ".join(p for p in parts if p)

    def followup_preview(self, note_id: int, target_id: int, lang: str) -> dict[str, Any]:
        note, target = self._get(note_id), self._get(target_id)
        if note["state"] != "followup":
            raise Invalid("This note is not waiting to be added to an order")
        if target["state"] not in OPEN_STATES or target_id == note_id:
            raise Invalid("That order is no longer open")
        plan = self._merge_plan(note, target)
        name = target.get("customer_name") or t("fu_order_n", lang, n=target_id)
        what = self._describe_plan(plan, lang)
        if plan["kind"] == "cancel":
            text = t("fu_cancel", lang, name=name)
        elif plan["kind"] == "payment":
            amount = (plan.get("payment") or {}).get("amount")
            paid = f"₹{_fmt(amount)}" if amount else {"hi": "payment", "kn": "ಪಾವತಿ"}.get(lang, "a payment")
            return {
                "understood": True,
                "readback": t("fu_payment", lang, name=name, what=paid),
                "target_id": target_id,
                "kind": "payment",
            }
        elif not what:
            return {"understood": False, "readback": t("fu_nothing", lang, name=name), "target_id": target_id}
        else:
            text = t("fu_add" if plan["kind"] == "add" and plan["add_items"] else "fu_change", lang, name=name, what=what)
        return {
            "understood": True,
            "readback": f"{text} {t('is_this_right', lang)}",
            "target_id": target_id,
            "kind": plan["kind"],
        }

    def merge_followup(self, note_id: int, target_id: int) -> dict[str, Any]:
        """Apply a follow-up note to the order it belongs to, after the owner's yes.

        Every value taken from the note remembers which note it came from (from_order), so
        tap-to-hear still plays the customer's own words from the follow-up recording.
        """
        note, target = self._get(note_id), self._get(target_id)
        preview = self.followup_preview(note_id, target_id, "en")
        if not preview["understood"]:
            raise Invalid("Nothing to add from this note")
        plan = self._merge_plan(note, target)
        now = self.settings.now_iso()
        entry = {
            "order_id": note_id,
            "at": now,
            "kind": plan["kind"],
            "transcript": note.get("transcript") or "",
            "audio": bool(note.get("audio_path")),
            "summary": self._describe_plan(plan, "en"),
        }
        log_ = dict(target.get("followup") or {})
        log_["merged"] = [*(log_.get("merged") or []), entry]
        if plan["kind"] == "cancel":
            self.db.update_order(target_id, now, followup=log_)
            self.db.update_order(note_id, now, state="merged", parent_id=target_id)
            return self.update(target_id, state="cancelled")
        if plan["kind"] == "payment":
            payments = [*(target.get("payments") or []), plan["payment"]]
            self.db.update_order(target_id, now, payments=payments, followup=log_)
            self.db.update_order(note_id, now, state="merged", parent_id=target_id)
            return self._get(target_id)

        fields = {k: dict(v) for k, v in (target.get("fields") or {}).items()}
        for k, f in plan["fields"].items():
            fields[k] = {**f, "status": "ok" if f.get("status") == "ok" else f.get("status"), "from_order": note_id}
        items = [dict(i) for i in (target.get("items") or [])]
        if plan["add_items"]:
            if not items and (fields.get("item") or {}).get("status") != MISSING and fields.get("item"):
                q = fields.get("quantity") or {}
                items = [{"item": fields["item"]["value"], "quantity": q.get("value") if q.get("status") != MISSING else None,
                          "display": " ".join(x for x in (q.get("display") if q.get("status") != MISSING else "", fields["item"]["display"]) if x)}]  # fmt: skip
            items += [{**ln, "from_order": note_id} for ln in plan["add_items"]]
            named = [i for i in items if i.get("item")]
            fields["item"] = {
                **(fields.get("item") or {}),
                "value": [i["item"] for i in named],
                "display": ", ".join(i["item"] for i in named),
                "status": "ok",
                "reason": None,
            }
            if all(i.get("quantity") for i in items):
                fields["quantity"] = {
                    **(fields.get("quantity") or {}),
                    "value": [i["quantity"] for i in items],
                    "display": " + ".join(f"{_fmt(i['quantity']['amount'])} {i['quantity']['unit']}" for i in items),
                    "status": "ok",
                    "reason": None,
                }
            price = fields.get("price") or {}
            added = plan.get("added_price") or sum(_num(ln.get("total")) or 0 for ln in plan["add_items"]) or None
            if added and _num(price.get("value")) is not None and price.get("status") != MISSING:
                total = _num(price["value"]) + added
                fields["price"] = {**price, "value": total, "display": f"₹{_fmt(total)}", "status": "ok", "from_order": note_id}
            elif price and price.get("status") != MISSING:
                fields["price"] = {**price, "status": "check", "reason": t("fu_price_check", "en")}
        self.db.update_order(target_id, now, fields=fields, items=items, followup=log_, **self._denormalise(fields))
        self.db.update_order(note_id, now, state="merged", parent_id=target_id)
        return self._get(target_id)

    def keep_separate(self, note_id: int) -> dict[str, Any]:
        """The owner says the note is a new order after all."""
        note = self._get(note_id)
        if note["state"] != "followup":
            raise Invalid("This note is not waiting to be added to an order")
        return self.db.update_order(note_id, self.settings.now_iso(), state="draft", followup={}) or {}

    def delete(self, order_id: int) -> None:
        order = self._get(order_id)
        if order.get("audio_path"):
            Path(order["audio_path"]).unlink(missing_ok=True)
        self.db.delete_order(order_id)

    # dictation (Wispr Flow)
    def dictionary(self) -> list[str]:
        """Words Wispr Flow should spell right: customer names, areas and items this business uses."""
        words = {"Pakka", "advance", "UPI", "tiffin", "eggless", "dozen", "kilo"}
        for c in self.db.list_customers():
            words.add(c["name"])
        for o in self.db.list_orders(limit=200):
            for key in ("address", "item"):
                v = (o["fields"].get(key) or {}).get("value")
                if isinstance(v, str) and v.strip():
                    words.add(v.strip())
        return sorted(words)

    def dictate(
        self, content: bytes, filename: str, purpose: str, lang: str, order_id: int | None = None, before_text: str = ""
    ) -> dict[str, Any]:
        client = WisprClient(self.settings)  # raises WisprKeyNotSet without a key
        if len(content) < 100:
            raise Invalid("The recording is empty")
        tmp = self.store_upload(filename or "dictation.webm", content)
        wav = tmp.with_name(tmp.stem + "_dict.wav")
        try:
            audio.convert_to_wav(tmp, wav, self.settings.max_dictation_seconds)
            info = audio.analyse(wav)
            if info.voiced_seconds < 0.3:
                raise Invalid("No speech heard. Hold the mic and speak.")
            if purpose == "confirm":
                # A one-word answer to what Pakka just read out: give Wispr the question, not a textbox.
                ctx = DictationContext(purpose=purpose, dictionary=sorted(YES_WORDS | NO_WORDS))
                if before_text:
                    ctx.conversation_id = f"readback-{order_id or 0}"
                    ctx.participants = ["Pakka"]
                    ctx.messages = [{"role": "human", "content": before_text[:1000]}]
            else:
                ctx = DictationContext(purpose=purpose, dictionary=self.dictionary(), before_text=before_text or "")
            s = self.app_settings()
            if s.get("business_name"):
                ctx.user_first_name = s["business_name"].split()[0]
            if order_id is not None:
                order = self._get(order_id)
                if purpose == "reply" and order.get("transcript") and not ctx.messages:
                    who = order.get("customer_name") or "Customer"
                    ctx.conversation_id = f"order-{order_id}"
                    ctx.participants = [who]
                    ctx.messages = [{"role": "human", "content": order["transcript"]}]
            result = client.transcribe(wav.read_bytes(), lang, ctx)
            if not result.text:
                raise Invalid("Wispr Flow did not hear any words")
            return {
                "text": result.text,
                "detected_language": result.detected_language,
                "engine": "wispr-flow",
                "total_time_ms": result.total_time_ms,
            }
        except (audio.AudioError, WisprError) as exc:
            raise Invalid(str(exc)) from exc
        finally:
            tmp.unlink(missing_ok=True)
            wav.unlink(missing_ok=True)

    def answer_yes_no(self, text: str) -> dict[str, Any]:
        """Classify a spoken answer to a read-back. None means ask again."""
        return {"answer": classify_yes_no(text), "heard": (text or "").strip()[:200]}

    # questions
    def ask(self, text: str, lang: str) -> dict[str, Any]:
        today = self.settings.today()
        q = parse_query(text, today)
        orders: list[dict[str, Any]] = []
        if q.intent in ("count_by_date", "list_by_date"):
            when = q.date
            orders = (
                self.db.list_orders(states=OPEN_STATES, on_date=when.isoformat())
                if when
                else self.db.list_orders(states=OPEN_STATES, from_date=today.isoformat())
            )
            label = self._when_label(when, today, lang)
            answer = t("count_orders", lang, n=len(orders), when=label) if orders else t("no_orders", lang)
        elif q.intent in ("count_by_range", "list_by_range"):
            orders = self.db.list_orders(
                states=OPEN_STATES + ["delivered"],
                from_date=q.date_from.isoformat() if q.date_from else None,
                to_date=q.date_to.isoformat() if q.date_to else None,
                limit=300,
            )
            label = t(q.period or "upcoming", lang)
            answer = t("count_orders", lang, n=len(orders), when=label) if orders else t("no_orders", lang)
        elif q.intent == "revenue":
            orders = self.db.list_orders(
                states=["confirmed", "delivered"],
                from_date=q.date_from.isoformat() if q.date_from else None,
                to_date=q.date_to.isoformat() if q.date_to else None,
                limit=1000,
            )
            total = sum(order_total(o) or 0 for o in orders)
            received = sum(order_paid(o) for o in orders)
            when = (
                t(q.period, lang)
                if q.period
                else self._when_label(q.date_from, today, lang)
                if q.date_from
                else t("so_far", lang)
            )
            answer = t(
                "revenue", lang, when=when[:1].upper() + when[1:], n=len(orders), total=f"{total:g}", received=f"{received:g}"
            )
        elif q.intent == "customer_field":
            customers = self.db.find_customers(q.customer or "")
            orders = self.db.list_orders(customer_ids=[c["id"] for c in customers], limit=5)
            if not orders:
                answer = t("customer_not_found", lang, name=q.customer)
            else:
                latest = max(orders, key=lambda o: o["created_at"])
                orders = [latest]
                if q.field == "phone":
                    value = latest.get("customer_phone") or "-"
                else:
                    value = ((latest["fields"].get(q.field or "item") or {}).get("display")) or "-"
                answer = t(
                    "customer_field",
                    lang,
                    name=latest.get("customer_name") or q.customer,
                    field=t("field_" + (q.field or "item"), lang).lower() if q.field != "phone" else "phone",
                    value=value,
                )
        elif q.intent == "pending_payments":
            orders = self._pending()
            total = sum(o["money"]["due"] for o in orders)
            answer = t("pending_payments", lang, n=len(orders), total=f"{total:g}") if orders else t("no_pending", lang)
        elif q.intent == "search":
            orders = self.db.list_orders(ids=self.db.search(q.terms))
            answer = t("search_results", lang, n=len(orders)) if orders else t("no_orders", lang)
        else:
            orders = self.db.list_orders(states=OPEN_STATES, from_date=today.isoformat())
            answer = t("count_orders", lang, n=len(orders), when=t("upcoming", lang)) if orders else t("no_orders", lang)
        return {"intent": q.intent, "answer": answer, "orders": orders}

    def _when_label(self, when: date | None, today: date, lang: str) -> str:
        if when is None:
            return t("upcoming", lang)
        if when == today:
            return t("today", lang)
        if when == today + timedelta(days=1):
            return t("tomorrow", lang)
        return format_date(when)

    def _pending(self) -> list[dict[str, Any]]:
        """Orders with money still to come: an unpaid advance, or a balance after the total."""
        orders = self.db.list_orders(states=["confirmed", "delivered"], limit=500)
        out = []
        for o in orders:
            m = money_summary(o)
            if m["due"] > 0:
                out.append({**o, "money": m})
        return out

    def digest(self, lang: str) -> dict[str, Any]:
        tomorrow = self.settings.today() + timedelta(days=1)
        deliveries = self.db.list_orders(states=OPEN_STATES, on_date=tomorrow.isoformat())
        pending = self._pending()
        return {
            "text": t("digest", lang, n=len(deliveries), p=len(pending)),
            "date": tomorrow.isoformat(),
            "deliveries": deliveries,
            "pending": pending,
        }

    # demo data
    def seed(self) -> None:
        if self.db.count_orders() or not self.settings.seed_demo_data:
            return
        now = self.settings.now_iso()
        self.db.set_settings({**DEFAULT_SETTINGS, "business_name": "Riya's Home Bakery (demo)"})
        samples = [
            (
                "Ramesh",
                "9845000001",
                "Bhaiya, Saturday ko do kilo chocolate cake chahiye, nahi nahi, dedh kilo, "
                "address wahi Kuvempunagar wala, advance 500 kar dunga. Upar Happy Birthday Riya likhna, eggless.",
            ),
            (
                "Kavya",
                "9845000002",
                "Namaskara, naanu Kavya, ondu kilo red velvet cake beku, naale sanje 6 gante, "
                "Vijayanagar 2nd stage, advance 300.",
            ),
            (
                "Sunita",
                "9845000003",
                "Didi kal se 2 tiffin chahiye, shaam 7 baje, address hai 12th cross Saraswathipuram, rate 120 rupaye per tiffin.",
            ),
        ]
        for name, phone, text in samples:
            c = self.db.create_customer(name, phone, now)
            self.create_from_text(text, c["id"])
        log.info("seeded demo data")


def field_missing(f: dict[str, Any]) -> bool:
    return f.get("status") == MISSING


__all__ = ["OrderService", "NotFound", "Invalid", "Proposal"]
