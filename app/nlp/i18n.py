"""Short spoken/shown phrases in English, Hinglish and Kannada."""

from __future__ import annotations

LANGS = ("en", "hi", "kn")

_STRINGS: dict[str, dict[str, str]] = {
    "is_this_right": {"en": "Is this right?", "hi": "Sahi hai?", "kn": "ಸರಿನಾ?"},
    "not_understood": {
        "en": "Sorry, I did not catch a change. Please say it again.",
        "hi": "Samajh nahi aaya. Ek baar phir boliye.",
        "kn": "ಅರ್ಥ ಆಗಲಿಲ್ಲ. ಇನ್ನೊಮ್ಮೆ ಹೇಳಿ.",
    },
    "advance_received": {"en": "Advance received", "hi": "Advance mil gaya", "kn": "ಮುಂಗಡ ಬಂತು"},
    "order_confirmed": {
        "en": "Order confirmed. Message ready.",
        "hi": "Order pakka. Message ready hai.",
        "kn": "ಆರ್ಡರ್ ಪಕ್ಕಾ. ಮೆಸೇಜ್ ರೆಡಿ.",
    },
    "count_orders": {
        "en": "{n} {ow} for {when}.",
        "hi": "{when} ke liye {n} {ow} hain.",
        "kn": "{when} {n} ಆರ್ಡರ್‌ಗಳಿವೆ.",
    },
    "no_orders": {"en": "No orders found.", "hi": "Koi order nahi mila.", "kn": "ಯಾವುದೇ ಆರ್ಡರ್ ಸಿಗಲಿಲ್ಲ."},
    "customer_field": {
        "en": "{name}'s {field}: {value}.",
        "hi": "{name} ka {field}: {value}.",
        "kn": "{name} ಅವರ {field}: {value}.",
    },
    "customer_not_found": {
        "en": "I could not find an order from {name}.",
        "hi": "{name} ka koi order nahi mila.",
        "kn": "{name} ಅವರ ಆರ್ಡರ್ ಸಿಗಲಿಲ್ಲ.",
    },
    "pending_payments": {
        "en": "{n} {ow} with advance pending, ₹{total} in total.",
        "hi": "{n} {ow} ka advance baaki hai, total ₹{total}.",
        "kn": "{n} ಆರ್ಡರ್‌ಗಳ ಮುಂಗಡ ಬಾಕಿ ಇದೆ, ಒಟ್ಟು ₹{total}.",
    },
    "no_pending": {"en": "No payments pending.", "hi": "Koi payment baaki nahi.", "kn": "ಯಾವುದೇ ಪೇಮೆಂಟ್ ಬಾಕಿ ಇಲ್ಲ."},
    "search_results": {"en": "Found {n} matching {ow}.", "hi": "{n} {ow} mile.", "kn": "{n} ಆರ್ಡರ್‌ಗಳು ಸಿಕ್ಕವು."},
    "digest": {
        "en": "Tomorrow: {n} deliveries. {p} payments pending.",
        "hi": "Kal {n} delivery hain. {p} payment baaki hain.",
        "kn": "ನಾಳೆ {n} ಡೆಲಿವರಿ. {p} ಪೇಮೆಂಟ್ ಬಾಕಿ.",
    },
    "field_item": {"en": "Item", "hi": "Item", "kn": "ಐಟಂ"},
    "field_quantity": {"en": "Quantity", "hi": "Quantity", "kn": "ಪ್ರಮಾಣ"},
    "field_price": {"en": "Price", "hi": "Price", "kn": "ಬೆಲೆ"},
    "field_advance": {"en": "Advance", "hi": "Advance", "kn": "ಮುಂಗಡ"},
    "field_delivery_date": {"en": "Date", "hi": "Date", "kn": "ದಿನಾಂಕ"},
    "field_delivery_time": {"en": "Time", "hi": "Time", "kn": "ಸಮಯ"},
    "field_address": {"en": "Address", "hi": "Address", "kn": "ವಿಳಾಸ"},
    "field_notes": {"en": "Notes", "hi": "Notes", "kn": "ಟಿಪ್ಪಣಿ"},
    "field_customer_name": {"en": "Name", "hi": "Naam", "kn": "ಹೆಸರು"},
    "revenue": {
        "en": "{when}: ₹{total} from {n} {ow}, ₹{received} received.",
        "hi": "{when}: {n} {ow} se ₹{total}, ₹{received} mil chuka hai.",
        "kn": "{when}: {n} ಆರ್ಡರ್‌ಗಳಿಂದ ₹{total}, ₹{received} ಬಂದಿದೆ.",
    },
    "so_far": {"en": "So far", "hi": "Ab tak", "kn": "ಇಲ್ಲಿಯವರೆಗೆ"},
    "this_week": {"en": "this week", "hi": "is hafte", "kn": "ಈ ವಾರ"},
    "next_week": {"en": "next week", "hi": "agle hafte", "kn": "ಮುಂದಿನ ವಾರ"},
    "last_week": {"en": "last week", "hi": "pichhle hafte", "kn": "ಹಿಂದಿನ ವಾರ"},
    "this_month": {"en": "this month", "hi": "is mahine", "kn": "ಈ ತಿಂಗಳು"},
    "last_month": {"en": "last month", "hi": "pichhle mahine", "kn": "ಹಿಂದಿನ ತಿಂಗಳು"},
    "today": {"en": "today", "hi": "aaj", "kn": "ಇವತ್ತು"},
    "tomorrow": {"en": "tomorrow", "hi": "kal", "kn": "ನಾಳೆ"},
    "upcoming": {"en": "the coming days", "hi": "aane wale dino", "kn": "ಮುಂದಿನ ದಿನಗಳು"},
    "fu_add": {
        "en": "Add to {name}'s order: {what}.",
        "hi": "{name} ke order mein jodun: {what}.",
        "kn": "{name} ಆರ್ಡರ್‌ಗೆ ಸೇರಿಸಲಾ: {what}.",
    },
    "fu_change": {
        "en": "Change {name}'s order: {what}.",
        "hi": "{name} ke order mein badlun: {what}.",
        "kn": "{name} ಆರ್ಡರ್ ಬದಲಿಸಲಾ: {what}.",
    },
    "fu_cancel": {"en": "Cancel {name}'s order.", "hi": "{name} ka order cancel karun.", "kn": "{name} ಆರ್ಡರ್ ರದ್ದು ಮಾಡಲಾ."},
    "fu_nothing": {
        "en": "I could not find what to change in {name}'s order.",
        "hi": "{name} ke order mein kya badalna hai, samajh nahi aaya.",
        "kn": "{name} ಆರ್ಡರ್‌ನಲ್ಲಿ ಏನು ಬದಲಿಸಬೇಕು ಅರ್ಥ ಆಗಲಿಲ್ಲ.",
    },
    "fu_order_n": {"en": "order #{n}", "hi": "order #{n}", "kn": "ಆರ್ಡರ್ #{n}"},
    "fu_price_check": {
        "en": "An item was added; check the price",
        "hi": "Item joda gaya; price check kijiye",
        "kn": "ಐಟಂ ಸೇರಿಸಲಾಗಿದೆ; ಬೆಲೆ ನೋಡಿ",
    },
}


def t(key: str, lang: str = "en", **kwargs: object) -> str:
    lang = lang if lang in LANGS else "en"
    if "n" in kwargs and "ow" not in kwargs:
        kwargs["ow"] = "order" if kwargs["n"] == 1 else "orders"
    template = _STRINGS.get(key, {}).get(lang) or _STRINGS.get(key, {}).get("en") or key
    return template.format(**kwargs) if kwargs else template
