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
from datetime import date, timedelta

from .dates import find_dates
from .tokens import tokenize

COUNT_WORDS = {"kitne", "kitna", "kitni", "how", "count", "eshtu", "ಎಷ್ಟು", "कितने", "number"}
PENDING_WORDS = {"pending", "baaki", "baki", "udhaar", "udhar", "unpaid", "due", "baakiyide", "ಬಾಕಿ", "बाकी"}
PAYMENT_WORDS = {"payment", "paisa", "paise", "advance", "money", "amount"}
# "Ramesh ka address", "Ramesh ne kya order kiya", "Ramesh avara order"
POSSESSIVE = {"ka", "ki", "ke", "ne", "da", "di", "avara", "avaru", "ಅವರ", "का", "की", "के", "ने", "'s"}
REVENUE_WORDS = {
    "kamaya",
    "kamai",
    "kamaai",
    "kamayi",
    "earning",
    "earnings",
    "earned",
    "revenue",
    "sales",
    "income",
    "bikri",
    "galla",
    "dhandha",
    "business",
    "sampadane",
    "ಸಂಪಾದನೆ",
    "कमाई",
}
WEEK_WORDS = {"hafte", "hafta", "week", "vaara", "vara", "ವಾರ", "हफ्ते", "हफ़्ते"}
MONTH_WORDS = {"mahine", "mahina", "month", "tingalu", "ತಿಂಗಳು", "महीने"}
THIS_WORDS = {"is", "iss", "this", "ee", "ಈ", "इस"}
NEXT_WORDS = {"agle", "agla", "next", "mundina", "ಮುಂದಿನ", "अगले"}
LAST_WORDS = {"pichhle", "pichle", "last", "previous", "kaleda", "hinde", "पिछले"}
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
    # count_by_date | list_by_date | count_by_range | list_by_range | revenue | customer_field |
    # pending_payments | search | upcoming
    intent: str
    date: date | None = None
    customer: str | None = None
    field: str | None = None
    terms: list[str] = dc_field(default_factory=list)
    date_from: date | None = None
    date_to: date | None = None
    period: str | None = None  # this_week | next_week | last_week | this_month | last_month


def find_range(norms: list[str], today: date) -> tuple[date, date, str] | None:
    """ "is hafte", "agle hafte", "pichhle hafte", "is mahine": a date range (weeks run Monday to Sunday)."""
    for k, w in enumerate(norms):
        prev = norms[k - 1] if k > 0 else ""
        if w in WEEK_WORDS:
            monday = today - timedelta(days=today.weekday())
            if prev in NEXT_WORDS:
                start = monday + timedelta(days=7)
                return start, start + timedelta(days=6), "next_week"
            if prev in LAST_WORDS:
                start = monday - timedelta(days=7)
                return start, start + timedelta(days=6), "last_week"
            return monday, monday + timedelta(days=6), "this_week"
        if w in MONTH_WORDS:
            first = today.replace(day=1)
            if prev in LAST_WORDS:
                last_end = first - timedelta(days=1)
                return last_end.replace(day=1), last_end, "last_month"
            nxt = (first + timedelta(days=32)).replace(day=1)
            return first, nxt - timedelta(days=1), "this_month"
    return None


def parse_query(text: str, today: date) -> Query:
    tokens = tokenize(text or "")
    norms = [t.norm for t in tokens]
    dates = find_dates(tokens, today)
    when = dates[-1].value if dates else None

    rng = find_range(norms, today)
    if set(norms) & PENDING_WORDS or (set(norms) & PAYMENT_WORDS and set(norms) & {"kiska", "kiske", "who", "kaun"}):
        return Query("pending_payments")

    # "Total kitna kamaya?", "is hafte ki kamai", "kitni bikri hui"
    if set(norms) & REVENUE_WORDS or (
        {"kitna", "kitni"} & set(norms)
        and {"paisa", "paise", "aaya", "total"} & set(norms)
        and "order" not in norms
        and "orders" not in norms
    ):
        if rng:
            return Query("revenue", date_from=rng[0], date_to=rng[1], period=rng[2])
        if when:
            return Query("revenue", date_from=when, date_to=when)
        return Query("revenue")

    # "<Name> ka address": the word(s) before a possessive marker
    range_words = WEEK_WORDS | MONTH_WORDS | THIS_WORDS | NEXT_WORDS | LAST_WORDS
    for k, norm in enumerate(norms):
        if (
            norm in POSSESSIVE
            and k > 0
            and tokens[k - 1].norm not in STOP
            and tokens[k - 1].norm not in range_words
            and not tokens[k - 1].norm.isdigit()
        ):
            if dates and any(d.i <= k - 1 < d.j for d in dates):
                continue  # "Saturday ke orders" is a date, not a customer
            fld = "item"
            for name, words in FIELD_WORDS.items():
                if set(norms[k + 1 :]) & words:
                    fld = name
                    break
            return Query("customer_field", customer=tokens[k - 1].text, field=fld)

    counting = bool(set(norms) & COUNT_WORDS) and bool({"order", "orders", "delivery", "deliveries"} & set(norms))
    if rng:
        return Query("count_by_range" if counting else "list_by_range", date_from=rng[0], date_to=rng[1], period=rng[2])
    if counting:
        return Query("count_by_date", date=when)
    if when:
        return Query("list_by_date", date=when)
    terms = [t.text for t in tokens if t.norm not in STOP and len(t.norm) > 1]
    if not terms:
        return Query("upcoming")
    return Query("search", terms=terms)
