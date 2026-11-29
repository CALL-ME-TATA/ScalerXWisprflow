"""Understand spoken questions about orders.

"Saturday ke kitne orders hain?"      -> count orders on a date
"Kal ki delivery batao"               -> list orders on a date
"Ramesh ka address kya tha?"          -> a field from a customer's latest order
"Kiska payment baaki hai?"            -> orders with advance pending
anything else                         -> full-text search
"""

from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field as dc_field
from datetime import date

from .dates import find_dates
from .tokens import tokenize

COUNT_WORDS = {"kitne", "kitna", "kitni", "how", "count", "eshtu", "ಎಷ್ಟು", "कितने", "number"}
PENDING_WORDS = {"pending", "baaki", "baki", "udhaar", "udhar", "unpaid", "due", "baakiyide", "ಬಾಕಿ", "बाकी"}
PAYMENT_WORDS = {"payment", "paisa", "paise", "advance", "money", "amount"}
POSSESSIVE = {"ka", "ki", "ke", "da", "di", "avara", "avaru", "ಅವರ", "का", "की", "के", "'s"}
FIELD_WORDS = {
    "address": {"address", "pata", "patta", "vilasa", "ವಿಳಾಸ", "पता", "location"},
    "item": {"order", "item", "kya", "what", "cake"},
    "delivery_time": {"time", "samay", "baje", "ಸಮಯ"},
    "delivery_date": {"date", "din", "kab", "when", "tarikh"},
    "advance": {"advance", "payment"},
    "phone": {"number", "phone", "mobile"},
}
STOP = {
    "orders",
    "order",
    "hain",
    "hai",
    "batao",
    "bolo",
    "tell",
    "show",
    "me",
    "the",
    "kya",
    "tha",
    "thi",
    "list",
    "dikhao",
    "ke",
    "ka",
    "ki",
    "liye",
    "for",
    "on",
    "what",
    "is",
    "was",
    "please",
    "kitne",
    "how",
    "many",
    "kal",
    "aaj",
    "delivery",
    "deliveries",
    "saare",
    "sab",
    "all",
}


@dataclass
class Query:
    intent: str  # count_by_date | list_by_date | customer_field | pending_payments | search | upcoming
    date: date | None = None
    customer: str | None = None
    field: str | None = None
    terms: list[str] = dc_field(default_factory=list)


def parse_query(text: str, today: date) -> Query:
    tokens = tokenize(text or "")
    norms = [t.norm for t in tokens]
    dates = find_dates(tokens, today)
    when = dates[-1].value if dates else None

    if set(norms) & PENDING_WORDS or (set(norms) & PAYMENT_WORDS and set(norms) & {"kiska", "kiske", "who", "kaun"}):
        return Query("pending_payments")

    # "<Name> ka address": the word(s) before a possessive marker
    for k, norm in enumerate(norms):
        if norm in POSSESSIVE and k > 0 and tokens[k - 1].norm not in STOP and not tokens[k - 1].norm.isdigit():
            if dates and any(d.i <= k - 1 < d.j for d in dates):
                continue  # "Saturday ke orders" is a date, not a customer
            fld = "item"
            for name, words in FIELD_WORDS.items():
                if set(norms[k + 1 :]) & words:
                    fld = name
                    break
            return Query("customer_field", customer=tokens[k - 1].text, field=fld)

    if set(norms) & COUNT_WORDS and ("order" in norms or "orders" in norms or "delivery" in norms):
        return Query("count_by_date", date=when)
    if when:
        return Query("list_by_date", date=when)
    terms = [t.text for t in tokens if t.norm not in STOP and len(t.norm) > 1]
    if not terms:
        return Query("upcoming")
    return Query("search", terms=terms)
