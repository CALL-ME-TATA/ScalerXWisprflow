from datetime import date

import pytest

from app.nlp.commands import parse_command, readback
from app.nlp.dates import find_dates, find_times
from app.nlp.extract import CHECK, MISSING, OK, extract, merge_cross_check
from app.nlp.messages import build_confirmation, upi_link, valid_vpa, whatsapp_link
from app.nlp.numbers import parse_number
from app.nlp.query import parse_query
from app.nlp.tokens import tokenize

TODAY = date(2026, 11, 29)  # a Sunday


def num(text: str):
    r = parse_number(tokenize(text), 0)
    return r[0] if r else None


@pytest.mark.parametrize(
    "text,value",
    [
        ("do", 2),
        ("dedh", 1.5),
        ("dhai", 2.5),
        ("saadhe teen", 3.5),
        ("sawa paanch", 5.25),
        ("paune chaar", 3.75),
        ("teen sau chalis", 340),
        ("dedh sau", 150),
        ("do hazaar paanch sau", 2500),
        ("2 hazaar 500", 2500),
        ("1.5", 1.5),
        ("2,000", 2000),
        ("ondu", 1),
        ("eradu", 2),
        ("डेढ़", 1.5),
        ("ढाई", 2.5),
        ("पांच सौ", 500),
        ("ಎರಡು", 2),
        ("five hundred", 500),
        ("aadha", 0.5),
    ],
)
def test_numbers(text, value):
    assert num(text) == value


def test_separate_numbers_do_not_merge():
    assert num("do teen") == 2
    assert num("do 500") == 2


def test_relative_and_weekday_dates():
    d = lambda s: [h.value for h in find_dates(tokenize(s), TODAY)]  # noqa: E731
    assert d("kal") == [date(2026, 11, 30)]
    assert d("parso") == [date(2026, 12, 1)]
    assert d("naale") == [date(2026, 11, 30)]
    assert d("Saturday ko") == [date(2026, 12, 5)]
    assert d("shanivar") == [date(2026, 12, 5)]
    assert d("Sunday") == [date(2026, 12, 6)]  # next Sunday, not today
    assert d("15 December") == [date(2026, 12, 15)]
    assert d("5 tarikh") == [date(2026, 12, 5)]
    assert d("12th cross") == []  # an address, not a date
    assert d("2nd stage") == []


def test_times():
    tm = lambda s: [h.value.strftime("%H:%M") for h in find_times(tokenize(s))]  # noqa: E731
    assert tm("shaam 5 baje") == ["17:00"]
    assert tm("subah 9 baje") == ["09:00"]
    assert tm("5 baje") == ["17:00"]  # business-hours default
    assert tm("saadhe paanch baje") == ["17:30"]
    assert tm("5:30 pm") == ["17:30"]
    assert tm("sanje 6 gante") == ["18:00"]
    assert tm("raat 9 baje") == ["21:00"]


def test_full_order_with_correction():
    text = (
        "Bhaiya, Saturday ko do kilo chocolate cake chahiye, nahi nahi, dedh kilo, aur address wahi "
        "Kuvempunagar wala, advance 500 kar dungi. Upar Happy Birthday Riya likhna, eggless."
    )
    f = extract(text, TODAY).fields
    assert f["item"].value == "chocolate cake"
    assert f["quantity"].value == {"amount": 1.5, "unit": "kg"}
    assert f["quantity"].status == OK
    assert text[f["quantity"].start : f["quantity"].end] == "dedh kilo"
    assert f["delivery_date"].value == "2026-12-05"
    assert f["delivery_time"].status == MISSING
    assert f["address"].value == "Kuvempunagar"
    assert f["advance"].value == 500
    assert f["notes"].value == ['Write "Happy Birthday Riya"', "Eggless"]


def test_kannada_english_order():
    f = extract(
        "Namaskara, naanu Kavya, ondu kilo red velvet cake beku, naale sanje 6 gante, Vijayanagar 2nd stage", TODAY
    ).fields
    assert f["item"].value == "red velvet cake"
    assert f["quantity"].value == {"amount": 1, "unit": "kg"}
    assert f["delivery_date"].value == "2026-11-30"
    assert f["delivery_time"].value == "18:00"
    assert f["address"].value == "Vijayanagar 2nd stage"
    assert f["customer_name"].value == "Kavya"


def test_price_vs_advance():
    f = extract("teen sau chalis ka bill hai, advance de do 200, Sunday 5:30 pm, 3 kurta", TODAY).fields
    assert f["price"].value == 340
    assert f["advance"].value == 200
    assert f["quantity"].value == {"amount": 3, "unit": "pcs"}


def test_unexplained_conflict_is_flagged_not_guessed():
    f = extract("do kilo cake aur teen kilo cake", TODAY).fields
    assert f["quantity"].status == CHECK


def test_nothing_invented():
    f = extract("hello didi kaise ho", TODAY).fields
    for key in ("item", "quantity", "delivery_date", "delivery_time"):
        assert f[key].status == MISSING and f[key].value is None
    assert "price" not in f and "advance" not in f


def test_advance_without_amount_is_flagged():
    f = extract("ek cake kal, advance bhej dungi", TODAY).fields
    assert f["advance"].value is None and f["advance"].status == CHECK


def test_cross_check_flags_disagreement():
    a = extract("dedh kilo cake kal", TODAY)
    b = extract("do kilo cake kal", TODAY)
    merged = merge_cross_check(a, b)
    assert merged.fields["quantity"].status == CHECK
    assert "2 kg" in merged.fields["quantity"].reason


def test_commands():
    p = parse_command("time shaam 5 baje", TODAY)
    assert p.changes["delivery_time"].value == "17:00"
    p = parse_command("date Saturday nahi, Sunday hai", TODAY)
    assert p.changes["delivery_date"].value == "2026-12-06"
    p = parse_command("address 12th cross Kuvempunagar", TODAY)
    assert p.changes["address"].value == "12th cross Kuvempunagar"
    p = parse_command("advance mil gaya", TODAY)
    assert p.mark_paid
    p = parse_command("hmm theek hai", TODAY)
    assert not p.understood
    assert readback(p, "hi").startswith("Samajh nahi")


def test_queries():
    assert parse_query("Saturday ke kitne orders hain?", TODAY).intent == "count_by_date"
    q = parse_query("Ramesh ka address kya tha?", TODAY)
    assert (q.intent, q.customer, q.field) == ("customer_field", "Ramesh", "address")
    assert parse_query("kiska payment baaki hai", TODAY).intent == "pending_payments"
    assert parse_query("kal ki delivery batao", TODAY).intent == "list_by_date"
    assert parse_query("red velvet", TODAY).intent == "search"


def test_upi_and_whatsapp_links():
    assert valid_vpa("riya@okaxis")
    assert not valid_vpa("not a vpa")
    link = upi_link("riya@okaxis", "Riya Bakes", 500, "Order 7")
    assert link.startswith("upi://pay?pa=riya@okaxis") and "am=500.00" in link and "cu=INR" in link
    assert whatsapp_link("hi", "98450 00001").startswith("https://wa.me/919845000001?text=hi")


def test_confirmation_message():
    fields = extract("Saturday ko dedh kilo chocolate cake, shaam 5 baje, Kuvempunagar, advance 500", TODAY).to_dict()
    r = build_confirmation(
        order_id=7, fields=fields, reply="haan ji order pakka", business_name="Riya Bakes", vpa="riya@okaxis", today=TODAY
    )
    assert r["message"].startswith("Haan ji order pakka.")
    assert "Order: 1.5 kg chocolate cake" in r["message"]
    assert "Delivery: Sat, 5 Dec, 5:00 PM" in r["message"]
    assert r["upi_link"] and "am=500.00" in r["upi_link"]
    r2 = build_confirmation(order_id=7, fields=fields, reply="", business_name="Riya Bakes", vpa="", today=TODAY)
    assert r2["upi_link"] is None


# ---------------------------------------------------------------- plan section 5 regressions (today = 1 Dec 2026)
DEC1 = date(2026, 12, 1)


def fx(text: str):
    return extract(text, DEC1)


def test_total_and_advance_are_told_apart():
    f = fx("Ek cake chahiye, total 1800, advance 500").fields
    assert f["price"].value == 1800 and f["price"].status == OK
    assert f["advance"].value == 500 and f["advance"].status == OK


def test_date_number_is_never_money():
    f = fx("15 tareekh tak 2 blouse chahiye, rate 450").fields
    assert f["delivery_date"].value == "2026-12-15"
    assert f["price"].value == 900  # rate x 2, flagged because "rate" alone may be the total
    assert f["price"].status == CHECK


def test_per_unit_price_is_multiplied():
    ex = fx("rate 450 per blouse, 2 blouse")
    assert ex.fields["price"].value == 900 and ex.fields["price"].status == OK
    assert ex.fields["price"].reason == "2 × ₹450"
    assert len(ex.items) == 1 and ex.items[0].unit_price == 450 and ex.items[0].total == 900


def test_rate_per_kilo():
    ex = fx("chocolate cake 800 rupaye kilo, 2 kilo")
    assert ex.fields["price"].value == 1600
    assert ex.items[0].quantity == {"amount": 2, "unit": "kg"}


def test_multi_item_order_has_one_line_per_item():
    ex = fx("1 kg chocolate cake aur 12 cupcakes")
    assert [(i.item, i.quantity) for i in ex.items] == [
        ("chocolate cake", {"amount": 1, "unit": "kg"}),
        ("cupcakes", {"amount": 12, "unit": "pcs"}),
    ]
    assert ex.fields["quantity"].status == OK and ex.fields["quantity"].display == "1 kg + 12 pcs"
    assert ex.fields["item"].display == "chocolate cake, cupcakes"


def test_hundred_feet_road_address():
    ex = fx("Indiranagar 100 feet road")
    assert ex.fields["address"].value == "Indiranagar 100 feet road"
    assert ex.items == []  # "100 feet" is not an order


def test_unlisted_items_are_kept():
    ex = fx("2 kilo kaju katli kal")
    assert ex.fields["item"].value == "kaju katli"
    assert ex.fields["quantity"].value == {"amount": 2, "unit": "kg"}


def test_recurring_tiffin():
    f = fx("Monday se Friday roz 2 tiffin").fields
    assert f["recurrence"].value == {"days": [0, 1, 2, 3, 4], "label": "Every Mon–Fri"}
    assert f["delivery_date"].status == OK and f["delivery_date"].value == "2026-12-02"
    f = fx("Sunday chhod ke roz ek tiffin").fields
    assert f["recurrence"].value["days"] == [0, 1, 2, 3, 4, 5]


def test_payment_said_in_a_note():
    f = fx("advance 500 bhej diya").fields
    assert f["paid"].value == {"amount": 500, "method": None} and f["paid"].status == CHECK
    f = fx("GPay kar diya").fields
    assert f["paid"].value == {"amount": None, "method": "GPay"}
    assert "paid" not in fx("advance bhej dungi kal").fields  # a promise is not a payment


def test_small_spoken_number_is_not_money():
    f = fx("teen sau chalis ka bill hai, advance de do 200").fields
    assert f["price"].value == 340 and f["advance"].value == 200


def test_correction_keeps_exact_span_for_tap_to_hear():
    text = "do kilo chocolate cake chahiye, nahi nahi, dedh kilo"
    f = fx(text).fields
    assert text[f["quantity"].start : f["quantity"].end] == "dedh kilo"


def test_question_with_ne():
    q = parse_query("Ramesh ne kya order kiya tha?", DEC1)
    assert (q.intent, q.customer, q.field) == ("customer_field", "Ramesh", "item")


def test_week_and_month_ranges():
    q = parse_query("Is hafte ke orders", DEC1)
    assert (q.intent, q.date_from, q.date_to) == ("list_by_range", date(2026, 11, 30), date(2026, 12, 6))
    q = parse_query("agle hafte kitne orders hain", DEC1)
    assert (q.intent, q.date_from) == ("count_by_range", date(2026, 12, 7))
    q = parse_query("is mahine kitna kamaya", DEC1)
    assert (q.intent, q.date_from, q.date_to) == ("revenue", date(2026, 12, 1), date(2026, 12, 31))


def test_revenue_question():
    assert parse_query("Total kitna kamaya?", DEC1).intent == "revenue"


def test_multi_item_confirmation_lists_each_line():
    ex = fx("1 kg chocolate cake aur 12 cupcakes, kal")
    r = build_confirmation(
        order_id=3, fields=ex.to_dict(), reply="", business_name="B", vpa="", today=DEC1, items=ex.items_dict()
    )
    assert "- 1 kg chocolate cake" in r["message"] and "- 12 pcs cupcakes" in r["message"]


@pytest.mark.parametrize(
    "said,expected",
    [
        ("haan", "yes"),
        ("Haan ji, bilkul sahi hai", "yes"),
        ("theek hai", "yes"),
        ("sahi hai na", "yes"),  # "na" here is a tag, not a no
        ("हाँ ठीक है", "yes"),
        ("houdu sari", "yes"),
        ("ಹೌದು", "yes"),
        ("yes correct", "yes"),
        ("nahi nahi galat hai", "no"),
        ("sahi nahi hai", "no"),
        ("sari illa", "no"),
        ("ಇಲ್ಲ", "no"),
        ("नहीं", "no"),
        ("not right", "no"),
        ("beda", "no"),
        ("haan nahi", None),  # mixed: ask again, never guess yes
        ("ok ruko", None),
        ("kal subah", None),
        ("", None),
    ],
)
def test_spoken_yes_no(said, expected):
    from app.nlp.yesno import classify

    assert classify(said) == expected


# Failures found by the accuracy harness (eval/scripts.jsonl), kept as regressions.
@pytest.mark.parametrize(
    "text,field,expected",
    [
        ("Ondu kilo alla, eradu kilo butterscotch cake, nadiddu Sunday.", "quantity", "2 kg"),
        ("Make it 3 kg, sorry, actually 2.5 kg, the truffle cake", "quantity", "2.5 kg"),
        ("photo cake eradu kilo, shanivaara sanje 5 gante", "delivery_date", "Sat, 5 Dec"),
        ("Naalku blouse holibeku, 15 tareeku olage, ondakke 400.", "price", "₹1600"),
        ("Aunty kal se 2 tiffin roz chahiye, 120 ka ek tiffin", "price", "₹240"),
        ("Aunty kal se 2 tiffin roz chahiye, 120 ka ek tiffin", "item", "tiffin"),
        ("Kal 2 kilo cake, time 6 baje, nahi nahi 7 baje rakh do.", "delivery_time", "7:00 PM"),
        ("truffle cake for Friday evening 7.", "delivery_time", "7:00 PM"),
        ("Total 1200 bola tha na, nahi 1100 kar do, do kilo cake", "price", "₹1100"),
        ("Aadha kilo vanilla cake aaj shaam 7 baje, Gokulam third stage.", "address", "Gokulam third stage"),
        ("Please send 4 lunch tiffins to Infosys gate 3 at 12:30 tomorrow, 110 each.", "price", "₹440"),
        ("Please send 4 lunch tiffins to Infosys gate 3 at 12:30 tomorrow, 110 each.", "address", "Infosys gate 3"),
        ("I'd like 2 blouses stitched by next Monday, 500 per blouse.", "price", "₹1000"),
        ("Ek salwar suit silna hai, 800 silai, agle Monday tak", "item", "salwar suit"),
        ("Ek salwar suit silna hai, 800 silai, agle Monday tak", "price", "₹800"),
        ("ek kilo, haan chocolate truffle, shaam ko 6 baje", "item", "chocolate truffle"),
        ("Do you have eggless cakes? I want one for my son's birthday.", "item", "eggless cakes"),
    ],
)
def test_harness_regressions(text, field, expected):
    ex = extract(text, TODAY)
    assert ex.fields[field].display == expected, (field, ex.fields[field].display)


@pytest.mark.parametrize(
    "text,expected,status",
    [
        ("cake kal 9 pm", "9:00 PM", "ok"),
        ("cake kal 9 p.m.", "9:00 PM", "ok"),  # how dictation often writes it
        ("cake kal 9 P. M.", "9:00 PM", "ok"),
        ("kal 9:30 p.m.", "9:30 PM", "ok"),
        ("10 a.m. kal", "10:00 AM", "ok"),
        ("kal at 9 tonight", "9:00 PM", "ok"),
        ("kal 9 in the night", "9:00 PM", "ok"),
        ("kal raat 9 baje", "9:00 PM", "ok"),
        ("subah 9 baje", "9:00 AM", "ok"),
        ("kal 9 baje", "9:00 AM", "check"),  # no part of day said: shown for checking, not trusted
        ("dedh kilo kar do. Shaam 5 baje tak", "5:00 PM", "ok"),
    ],
)
def test_am_pm(text, expected, status):
    f = extract(text, TODAY).fields["delivery_time"]
    assert (f.display, f.status) == (expected, status)
