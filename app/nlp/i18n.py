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
    "pay_title": {"en": "Pay for your order", "hi": "Order ka payment", "kn": "ಆರ್ಡರ್ ಪಾವತಿ"},
    "pay_advance": {"en": "Advance to pay", "hi": "Advance dena hai", "kn": "ಮುಂಗಡ ಕೊಡಬೇಕು"},
    "pay_full_amount": {"en": "Amount to pay", "hi": "Payment karna hai", "kn": "ಪಾವತಿಸಬೇಕಾದ ಮೊತ್ತ"},
    "pay_balance": {"en": "Balance to pay", "hi": "Baaki payment", "kn": "ಬಾಕಿ ಪಾವತಿ"},
    "pay_done": {"en": "Paid in full. Thank you!", "hi": "Pura payment ho gaya. Dhanyavaad!", "kn": "ಪೂರ್ತಿ ಪಾವತಿ ಆಗಿದೆ. ಧನ್ಯವಾದ!"},
    "pay_button": {"en": "Pay {amount} with UPI", "hi": "UPI se {amount} bhejiye", "kn": "UPI ಮೂಲಕ {amount} ಕಳುಹಿಸಿ"},
    "pay_scan": {
        "en": "Or scan with any UPI app",
        "hi": "Ya kisi bhi UPI app se scan kijiye",
        "kn": "ಅಥವಾ ಯಾವುದೇ UPI ಆ್ಯಪ್‌ನಿಂದ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ",
    },
    "pay_upi_id": {"en": "UPI ID", "hi": "UPI ID", "kn": "UPI ID"},
    "pay_total": {"en": "Order total", "hi": "Order ka total", "kn": "ಒಟ್ಟು"},
    "pay_paid": {"en": "Paid so far", "hi": "Ab tak diya", "kn": "ಇಲ್ಲಿಯವರೆಗೆ ಕೊಟ್ಟದ್ದು"},
    "pay_left": {"en": "Balance", "hi": "Baaki", "kn": "ಬಾಕಿ"},
    "pay_after": {
        "en": "After paying, send the screenshot on WhatsApp so {name} can confirm it.",
        "hi": "Payment ke baad WhatsApp par screenshot bhej dijiye, taaki {name} confirm kar sakein.",
        "kn": "ಪಾವತಿಯ ನಂತರ WhatsApp ನಲ್ಲಿ ಸ್ಕ್ರೀನ್‌ಶಾಟ್ ಕಳುಹಿಸಿ, {name} ಖಚಿತಪಡಿಸುತ್ತಾರೆ.",
    },
    "pay_no_upi": {
        "en": "{name} has not added a UPI ID yet. Please pay them directly.",
        "hi": "{name} ne abhi UPI ID nahi daali hai. Seedha payment kar dijiye.",
        "kn": "{name} ಇನ್ನೂ UPI ID ಸೇರಿಸಿಲ್ಲ. ನೇರವಾಗಿ ಪಾವತಿಸಿ.",
    },
    "fu_payment": {
        "en": "{name} says {what} was paid. Record it on the order, to check in your UPI app?",
        "hi": "{name} keh rahe hain {what} bhej diya. Order par likh dun, UPI app mein check karne ke liye?",
        "kn": "{name} {what} ಕಳುಹಿಸಿದ್ದೇವೆ ಅಂತಾರೆ. ಆರ್ಡರ್‌ನಲ್ಲಿ ಬರೆಯಲಾ, UPI ಆ್ಯಪ್‌ನಲ್ಲಿ ನೋಡಲು?",
    },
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
