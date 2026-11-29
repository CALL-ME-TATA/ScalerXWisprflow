"""Optional LLM extraction (any OpenAI-compatible API).

The LLM only proposes values. Each value must quote the exact words it came
from; anything it cannot quote is dropped. Numbers, dates and times stay with
the deterministic rules, and the LLM is used to flag disagreements, not to
overrule them.
"""

from __future__ import annotations

import json
import logging
import re
from datetime import date
from typing import Any

import httpx

from .config import Settings
from .nlp.extract import CHECK, MISSING, OK, Extraction, Field

log = logging.getLogger("pakka.llm")

SYSTEM_PROMPT = """You extract order details from a transcript of a WhatsApp voice note sent to a small
Indian home business. The speech mixes Hindi or Kannada with English.

Return JSON only, with these keys. Each key maps to {"value": ..., "evidence": "..."} or null.
- item: what is ordered (string, e.g. "chocolate cake")
- quantity: {"amount": number, "unit": "kg|g|L|pcs|dozen|plate|packet|box|tiffin|m|set|lb"}
- price: total price in rupees (number)
- advance: advance amount in rupees (number)
- delivery_date: ISO date YYYY-MM-DD; today is {today}
- delivery_time: 24-hour HH:MM
- address: delivery address or area (string)
- notes: list of short instructions (e.g. ["Eggless", "Write: Happy Birthday Riya"])
- customer_name: the speaker's name if they say it (string)

Rules:
- "evidence" must be copied exactly from the transcript.
- If something is not said, use null. Never guess or invent.
- If the speaker corrects themselves ("do kilo, nahi nahi, dedh kilo"), use the final value.
"""

NUMERIC = ("quantity", "price", "advance", "delivery_date", "delivery_time")
TEXTUAL = ("item", "address", "notes", "customer_name")


def _locate(transcript: str, evidence: str) -> tuple[int, int] | None:
    if not evidence:
        return None
    k = transcript.lower().find(evidence.strip().lower())
    if k < 0:
        return None
    return k, k + len(evidence.strip())


def _valid(key: str, value: Any) -> bool:
    try:
        if key == "quantity":
            return isinstance(value, dict) and float(value["amount"]) > 0 and bool(value.get("unit"))
        if key in ("price", "advance"):
            return float(value) > 0
        if key == "delivery_date":
            date.fromisoformat(str(value))
            return True
        if key == "delivery_time":
            return bool(re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", str(value)))
        if key == "notes":
            return isinstance(value, list) and all(isinstance(x, str) for x in value) and bool(value)
        return isinstance(value, str) and bool(value.strip())
    except (KeyError, TypeError, ValueError):
        return False


def _display(key: str, value: Any) -> str:
    if key == "quantity":
        amt = float(value["amount"])
        return f"{amt:g} {value['unit']}"
    if key in ("price", "advance"):
        return f"₹{float(value):g}"
    if key == "notes":
        return "; ".join(value)
    return str(value)


def llm_extract(settings: Settings, transcript: str, today: date, client: httpx.Client | None = None) -> dict[str, Field]:
    if not settings.llm_enabled or not transcript.strip():
        return {}
    key = settings.llm_api_key.get_secret_value() if settings.llm_api_key else ""
    body = {
        "model": settings.llm_model,
        "temperature": 0,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT.replace("{today}", today.isoformat())},
            {"role": "user", "content": transcript},
        ],
    }
    http = client or httpx.Client(timeout=settings.llm_timeout_seconds)
    try:
        resp = http.post(
            settings.llm_base_url.rstrip("/") + "/chat/completions",
            headers={"Authorization": f"Bearer {key}"},
            json=body,
        )
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
        data = json.loads(content)
    except (httpx.HTTPError, KeyError, IndexError, ValueError, TypeError) as exc:
        log.warning("LLM extraction skipped: %s", exc)
        return {}
    out: dict[str, Field] = {}
    for k in NUMERIC + TEXTUAL:
        entry = data.get(k)
        if not isinstance(entry, dict):
            continue
        value, evidence = entry.get("value"), str(entry.get("evidence") or "")
        span = _locate(transcript, evidence)
        if span is None or not _valid(k, value):
            continue  # cannot be traced back to what was said: drop it
        if k == "quantity":
            value = {"amount": float(value["amount"]), "unit": str(value["unit"])}
        elif k in ("price", "advance"):
            value = float(value)
        out[k] = Field(value, _display(k, value), OK, span[0], span[1], source="llm")
    return out


def merge(rules: Extraction, llm: dict[str, Field]) -> Extraction:
    for k, lf in llm.items():
        rf = rules.fields.get(k)
        missing = rf is None or rf.status == MISSING or rf.value is None
        if k in TEXTUAL:
            if missing or (k in ("item", "address") and len(lf.display) > len(rf.display or "")):
                rules.fields[k] = lf
            continue
        if missing:
            lf.status, lf.reason = CHECK, "Found by AI only: please confirm"
            rules.fields[k] = lf
        elif rf is not None and str(rf.value) != str(lf.value) and not _same_number(rf.value, lf.value):
            rf.status, rf.reason = CHECK, f"AI read {lf.display}"
    return rules


def _same_number(a: Any, b: Any) -> bool:
    try:
        if isinstance(a, dict) and isinstance(b, dict):
            return float(a["amount"]) == float(b["amount"]) and a["unit"] == b["unit"]
        return float(a) == float(b)
    except (TypeError, ValueError, KeyError):
        return False
