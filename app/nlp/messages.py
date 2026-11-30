"""Confirmation message, UPI payment link and WhatsApp share link."""

from __future__ import annotations

import re
from datetime import date, time
from typing import Any
from urllib.parse import quote, urlencode

from .dates import format_date, format_time

VPA_RE = re.compile(r"^[A-Za-z0-9.\-_]{2,256}@[A-Za-z][A-Za-z0-9]{1,63}$")


def valid_vpa(vpa: str | None) -> bool:
    return bool(vpa and VPA_RE.match(vpa.strip()))


def upi_link(vpa: str, payee: str, amount: float | None, note: str) -> str:
    """NPCI UPI deep link. Opens any UPI app with the payee and amount filled in."""
    params: dict[str, str] = {"pa": vpa.strip(), "pn": payee.strip()[:50] or "Pakka", "cu": "INR", "tn": note[:50]}
    if amount and amount > 0:
        params["am"] = f"{amount:.2f}"
    return "upi://pay?" + urlencode(params, quote_via=lambda v, *_: quote(v, safe="@"))


def whatsapp_link(message: str, phone: str | None = None) -> str:
    digits = re.sub(r"\D", "", phone or "")
    if len(digits) == 10:
        digits = "91" + digits
    base = f"https://wa.me/{digits}" if digits else "https://wa.me/"
    return f"{base}?text={quote(message)}"


def clean_reply(text: str) -> str:
    """Tidy dictated text: collapse spaces, capitalise, end with punctuation."""
    text = re.sub(r"\s+", " ", (text or "").strip())
    if not text:
        return ""
    text = text[0].upper() + text[1:]
    if text[-1] not in ".!?":
        text += "."
    return text


def _value(fields: dict[str, Any], key: str) -> Any:
    f = fields.get(key) or {}
    return f.get("value")


def _money(v: float) -> str:
    return f"₹{v:,.0f}" if float(v) == int(float(v)) else f"₹{v:,.2f}"


def order_summary(fields: dict[str, Any], today: date | None = None, items: list[dict[str, Any]] | None = None) -> list[str]:
    lines: list[str] = []
    item = fields.get("item") or {}
    qty = fields.get("quantity") or {}
    priced = [i for i in items or [] if i.get("item") or i.get("quantity")]
    if len(priced) > 1:
        lines.append("Order:")
        for i in priced:
            extra = f" ({_money(i['total'])})" if i.get("total") else ""
            lines.append(f"- {i.get('display') or i.get('item')}{extra}")
    elif priced and priced[0].get("unit_price") and priced[0].get("quantity"):
        i = priced[0]
        amt = i["quantity"]["amount"]
        lines.append(f"Order: {i.get('display')} ({amt:g} × {_money(i['unit_price'])})")
    elif item.get("value") or qty.get("value"):
        q = qty.get("display") if qty.get("value") else ""
        it = item.get("display") if item.get("value") else ""
        what = q if it and q.lower().endswith(str(it).lower()) else " ".join(x for x in [q, it] if x)
        lines.append(f"Order: {what}")
    d, tm = _value(fields, "delivery_date"), _value(fields, "delivery_time")
    if d or tm:
        when = []
        if d:
            when.append(format_date(date.fromisoformat(d), today))
        if tm:
            hh, mm = tm.split(":")
            when.append(format_time(time(int(hh), int(mm))))
        lines.append("Delivery: " + ", ".join(when))
    rec = fields.get("recurrence") or {}
    if rec.get("display"):
        lines.append(f"Repeats: {rec['display']}")
    if _value(fields, "address"):
        lines.append(f"Address: {_value(fields, 'address')}")
    notes = _value(fields, "notes")
    if notes:
        lines.append("Notes: " + ("; ".join(notes) if isinstance(notes, list) else str(notes)))
    if _value(fields, "price"):
        lines.append(f"Total: {_money(_value(fields, 'price'))}")
    if _value(fields, "advance"):
        lines.append(f"Advance: {_money(_value(fields, 'advance'))}")
    return lines


def build_confirmation(
    *,
    order_id: int,
    fields: dict[str, Any],
    reply: str,
    business_name: str,
    vpa: str | None,
    customer_phone: str | None = None,
    today: date | None = None,
    items: list[dict[str, Any]] | None = None,
    due: float | None = None,
    due_kind: str | None = None,
    pay_url: str | None = None,
) -> dict[str, Any]:
    """The WhatsApp confirmation: the owner's reply, the order summary and how to pay.

    WhatsApp does not make upi:// links tappable, so when the app has a public address the
    message carries an https pay page (UPI button and QR code) instead.
    """
    lines = [clean_reply(reply)] if reply and reply.strip() else []
    lines += [""] + order_summary(fields, today, items)
    if due is None:  # older callers: ask for the advance
        amount = _value(fields, "advance")
        due = float(amount) if amount else None
        due_kind = "advance" if amount else None
    link = None
    if valid_vpa(vpa):
        link = upi_link(vpa or "", business_name, due or None, f"Order {order_id}")
        what = {"advance": "advance ", "balance": "balance "}.get(due_kind or "", "")
        amount_text = f"{_money(due)} {what}" if due else ""
        lines += ["", f"Pay {amount_text}by UPI: {pay_url or link}"]
    lines += ["", f"- {business_name} (confirmed with Pakka)"]
    message = "\n".join(lines).strip()
    return {
        "message": message,
        "upi_link": link,
        "pay_url": pay_url,
        "whatsapp_link": whatsapp_link(message, customer_phone),
    }
