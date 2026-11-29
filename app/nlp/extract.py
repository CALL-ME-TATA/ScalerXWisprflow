"""Rule-based order extraction from a code-mixed transcript.

Every field carries the character span it came from, so the UI can play the
exact audio for it. Rules never invent a value: if a field is not said it is
returned as missing. When the speaker corrects themselves ("do kilo, nahi nahi,
dedh kilo") the later value wins; two different values with no correction
between them are flagged for the owner to check.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Any

from .dates import MONTHS, RELATIVE_DAYS, WEEKDAYS, find_dates, find_times, format_date, format_time
from .numbers import format_number, parse_number
from .tokens import Token, span_text, tokenize

OK, CHECK, MISSING = "ok", "check", "missing"

FIELD_ORDER = ["item", "quantity", "price", "advance", "delivery_date", "delivery_time", "address", "notes", "customer_name"]
REQUIRED = {"item", "quantity", "delivery_date"}
FLAG_IF_MISSING = REQUIRED | {"delivery_time"}

CORRECTION_MARKERS = {
    "nahi",
    "no",
    "sorry",
    "matlab",
    "mean",
    "actually",
    "galat",
    "wrong",
    "alla",
    "illa",
    "ಅಲ್ಲ",
    "ಇಲ್ಲ",
    "नहीं",
    "नही",
    "rather",
    "instead",
    "change",
}

UNITS: dict[str, str] = {
    "kilo": "kg",
    "किलो": "kg",
    "ಕೆಜಿ": "kg",
    "ಕಿಲೋ": "kg",
    "gram": "g",
    "grams": "g",
    "gm": "g",
    "gms": "g",
    "ग्राम": "g",
    "litre": "L",
    "liter": "L",
    "litres": "L",
    "liters": "L",
    "ltr": "L",
    "लीटर": "L",
    "piece": "pcs",
    "pieces": "pcs",
    "pcs": "pcs",
    "pc": "pcs",
    "pis": "pcs",
    "nos": "pcs",
    "dozen": "dozen",
    "darjan": "dozen",
    "darzan": "dozen",
    "दर्जन": "dozen",
    "plate": "plate",
    "plates": "plate",
    "packet": "packet",
    "packets": "packet",
    "pkt": "packet",
    "box": "box",
    "boxes": "box",
    "dabba": "box",
    "dabbe": "box",
    "tiffin": "tiffin",
    "tiffins": "tiffin",
    "meter": "m",
    "metre": "m",
    "meters": "m",
    "metres": "m",
    "set": "set",
    "sets": "set",
    "pound": "lb",
    "pounds": "lb",
    "lb": "lb",
}

ITEMS = {
    "cake",
    "cakes",
    "cupcake",
    "cupcakes",
    "brownie",
    "brownies",
    "cookie",
    "cookies",
    "pastry",
    "pastries",
    "bread",
    "pizza",
    "muffin",
    "muffins",
    "donut",
    "donuts",
    "cheesecake",
    "tart",
    "pie",
    "laddu",
    "ladoo",
    "laddoo",
    "barfi",
    "burfi",
    "halwa",
    "kheer",
    "mithai",
    "sweets",
    "samosa",
    "samosas",
    "kachori",
    "thali",
    "tiffin",
    "meal",
    "meals",
    "roti",
    "rotis",
    "chapati",
    "chapatis",
    "paratha",
    "parathas",
    "biryani",
    "pulao",
    "idli",
    "dosa",
    "chutney",
    "pickle",
    "achar",
    "papad",
    "ghee",
    "paneer",
    "curd",
    "blouse",
    "blouses",
    "kurta",
    "kurtas",
    "kurti",
    "kurtis",
    "saree",
    "sarees",
    "sari",
    "dress",
    "dresses",
    "shirt",
    "shirts",
    "pant",
    "pants",
    "lehenga",
    "salwar",
    "suit",
    "suits",
    "uniform",
    "uniforms",
    "frock",
    "frocks",
    "alteration",
    "stitching",
    "fall",
    "केक",
    "ಕೇಕ್",
}
FLAVOURS = {
    "chocolate",
    "choco",
    "vanilla",
    "strawberry",
    "butterscotch",
    "pineapple",
    "black",
    "red",
    "white",
    "forest",
    "velvet",
    "truffle",
    "fruit",
    "eggless",
    "plain",
    "veg",
    "nonveg",
    "chicken",
    "mutton",
    "paneer",
    "masala",
    "cotton",
    "silk",
    "designer",
    "birthday",
    "wedding",
    "anniversary",
    "photo",
    "mango",
    "rasmalai",
    "kitkat",
    "oreo",
    "coffee",
    "lemon",
    "blueberry",
    "dry",
    "kaju",
    "badam",
    "besan",
    "motichoor",
    "aloo",
    "gobi",
    "methi",
    "lunch",
    "dinner",
    "breakfast",
    "mini",
    "jar",
}

CURRENCY = {"₹", "rupees", "ರೂಪಾಯಿ", "रुपये", "रुपए", "bucks"}
PRICE_WORDS = {"price", "rate", "total", "bill", "charge", "charges", "cost", "daam", "keemat", "kimat", "amount"}
ADVANCE_WORDS = {"advance", "token", "booking", "pehle", "upfront", "ಮುಂಗಡ", "एडवांस"}
PAID_WORDS = {"paid", "kar", "diya", "diye", "bheja", "bhej", "transfer", "kardiya"}

ADDRESS_WORDS = {"address", "pata", "patta", "vilasa", "ವಿಳಾಸ", "पता", "location", "ghar"}
PLACE_SUFFIX = re.compile(
    r"(nagar|nagara|layout|puram|pura|palya|halli|colony|road|cross|main|circle|extension|block|stage|"
    r"sector|chowk|market|bazaar|gali|street|lane|apartment|apartments|tower|towers|society|enclave|vihar|"
    r"garden|gardens|mohalla|ನಗರ|नगर)$"
)
ADDRESS_FILLER = {
    "wahi",
    "vahi",
    "same",
    "wala",
    "wali",
    "vala",
    "wale",
    "apna",
    "mera",
    "meri",
    "hamara",
    "usi",
    "the",
    "ka",
    "ke",
    "ki",
    "hai",
    "is",
    "par",
    "pe",
    "me",
    "mein",
    "my",
    "our",
    "do",
    "de",
    "dena",
    "bhejo",
    "bhejna",
    "pura",
    "full",
    "near",
    "paas",
    "hattira",
}
ADDRESS_STOP = {
    "aur",
    "and",
    "advance",
    "time",
    "delivery",
    "payment",
    "price",
    "rate",
    "kal",
    "parso",
    "aaj",
    "baje",
    "chahiye",
    "please",
    "plz",
    "thanks",
    "dhanyavad",
    "bhaiya",
    "didi",
    "akka",
    "anna",
    "ok",
    "okay",
    "theek",
    "haan",
}

NOTE_PATTERNS = [
    (re.compile(r"\begg ?less\b|\bwithout egg\b|\bbina an[dt]e\b|\bno egg\b", re.I), "Eggless"),
    (re.compile(r"\bkam (?:meetha|cheeni|sugar)\b|\bless sugar\b|\bsugar ?free\b", re.I), "Less sugar"),
    (re.compile(r"\b(?:no|bina) (?:onion|pyaz|pyaaz)\b", re.I), "No onion"),
    (re.compile(r"\b(?:no|bina) (?:garlic|lehsun|lahsun)\b", re.I), "No garlic"),
    (re.compile(r"\b(?:extra |zyada )?(?:spicy|teekha|tikha)\b", re.I), "Spicy"),
    (re.compile(r"\bkam (?:teekha|tikha|mirchi)\b|\bless spicy\b|\bmild\b", re.I), "Mild"),
]
WRITE_WORDS = {"likhna", "likh", "likhiye", "likhdo", "likhdena", "write", "bareyiri", "ಬರೆಯಿರಿ", "लिखना"}

NAME_TRIGGERS = [
    re.compile(r"\b(?:main|mai|me)\s+([A-Z][a-z]+)\s+(?:bol|baat)", re.U),
    re.compile(r"\bthis is\s+([A-Z][a-z]+)", re.U),
    re.compile(r"\bnaanu\s+([A-Z][a-z]+)", re.U),
]


@dataclass
class Field:
    value: Any
    display: str
    status: str = OK
    start: int | None = None  # char span in the transcript
    end: int | None = None
    reason: str | None = None
    source: str = "rules"
    t_start: float | None = None  # audio seconds, filled in by alignment
    t_end: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Candidate:
    value: Any
    display: str
    i: int
    j: int


@dataclass
class Extraction:
    fields: dict[str, Field] = field(default_factory=dict)

    def to_dict(self) -> dict[str, dict[str, Any]]:
        return {k: self.fields[k].to_dict() for k in FIELD_ORDER if k in self.fields}


def _has_marker_between(tokens: list[Token], a: int, b: int) -> bool:
    return any(tokens[k].norm in CORRECTION_MARKERS for k in range(max(a, 0), min(b, len(tokens))))


def _pick(cands: list[Candidate], tokens: list[Token], text: str) -> Field | None:
    """Latest value wins after a spoken correction; unexplained conflicts are flagged."""
    if not cands:
        return None
    chosen = cands[0]
    status, reason = OK, None
    for nxt in cands[1:]:
        if nxt.value == chosen.value:
            continue
        if _has_marker_between(tokens, chosen.j, nxt.i + 1):
            chosen, status, reason = nxt, OK, "Corrected by the speaker"
        else:
            status, reason = CHECK, "Two different values were said"
    return Field(chosen.value, chosen.display, status, tokens[chosen.i].start, tokens[chosen.j - 1].end, reason)


def _quantities(tokens: list[Token], text: str) -> list[Candidate]:
    out: list[Candidate] = []
    i = 0
    while i < len(tokens):
        parsed = parse_number(tokens, i)
        if not parsed:
            i += 1
            continue
        value, j = parsed
        if j < len(tokens):
            unit = UNITS.get(tokens[j].norm)
            if unit:
                out.append(Candidate({"amount": value, "unit": unit}, f"{format_number(value)} {unit}", i, j + 1))
                i = j + 1
                continue
            # "do cake", "3 kurta": a count of items
            k = j
            while k < len(tokens) and tokens[k].norm in FLAVOURS and k - j < 3:
                k += 1
            if k < len(tokens) and tokens[k].norm in ITEMS and value == int(value) and value < 1000:
                out.append(Candidate({"amount": value, "unit": "pcs"}, f"{format_number(value)} pcs", i, j))
        i = max(j, i + 1)
    return out


def _items(tokens: list[Token], text: str) -> list[Candidate]:
    out: list[Candidate] = []
    for k, tok in enumerate(tokens):
        if tok.norm not in ITEMS:
            continue
        s = k
        while s > 0 and tokens[s - 1].norm in FLAVOURS and k - s < 3:
            s -= 1
        e = k + 1
        if e < len(tokens) and tokens[e].norm in ITEMS and tokens[e].norm != tok.norm:  # "cake pops", "saree fall"
            e += 1
        label = span_text(text, tokens, s, e)
        out.append(Candidate(label.lower(), label, s, e))
    # Keep the most specific mention of each item ("chocolate cake" over a later "cake").
    best: dict[str, Candidate] = {}
    for c in out:
        head = c.value.split()[-1]
        if head not in best or len(c.value) > len(best[head].value):
            best[head] = c
    return sorted(best.values(), key=lambda c: c.i)


def _money(tokens: list[Token]) -> tuple[list[Candidate], list[Candidate], bool]:
    """Returns (price candidates, advance candidates, advance_mentioned).

    Each advance keyword takes the nearest amount within four words that is not
    explicitly a price ("teen sau chalis ka bill" is a price even next to "advance").
    """
    nums: list[tuple[float, int, int, bool]] = []  # value, i, j, has_price_signal
    i = 0
    while i < len(tokens):
        parsed = parse_number(tokens, i)
        if not parsed:
            i += 1
            continue
        value, j = parsed
        unit_next = j < len(tokens) and tokens[j].norm in UNITS
        if not unit_next and value >= 1:
            before = {tokens[k].norm for k in range(max(0, i - 3), i)}
            after = {tokens[k].norm for k in range(j, min(len(tokens), j + 3))}
            signal = bool((before | after) & (CURRENCY | PRICE_WORDS))
            nums.append((value, i, j, signal))
        i = max(j, i + 1)

    def cand(value: float, i: int, j: int) -> Candidate:
        s = i - 1 if i > 0 and tokens[i - 1].norm in CURRENCY else i
        e = j + 1 if j < len(tokens) and tokens[j].norm in CURRENCY else j
        return Candidate(value, f"₹{format_number(value)}", s, e)

    advance_idx = [k for k, t in enumerate(tokens) if t.norm in ADVANCE_WORDS]
    used: set[int] = set()
    advances: list[Candidate] = []
    for a in advance_idx:
        best = None
        for n_idx, (value, i, j, signal) in enumerate(nums):
            dist = min(abs(a - i), abs(a - (j - 1)))
            if dist <= 4 and value >= 10 and not signal and n_idx not in used:
                if best is None or dist < best[0]:
                    best = (dist, n_idx)
        if best:
            used.add(best[1])
            value, i, j, _ = nums[best[1]]
            advances.append(cand(value, i, j))
    prices = [cand(v, i, j) for n_idx, (v, i, j, signal) in enumerate(nums) if signal and n_idx not in used]
    return prices, advances, bool(advance_idx)


def _address(tokens: list[Token], text: str) -> Candidate | None:
    n = len(tokens)
    kw = [k for k, t in enumerate(tokens) if t.norm in ADDRESS_WORDS]
    for k in kw:
        # After the keyword: "address hai 12th cross Kuvempunagar"
        s = k + 1
        while s < n and tokens[s].norm in ADDRESS_FILLER:
            s += 1
        e = s
        while e < n and e - s < 8 and tokens[e].norm not in ADDRESS_STOP and tokens[e].norm not in ADDRESS_WORDS:
            e += 1
        while e > s and tokens[e - 1].norm in ADDRESS_FILLER:
            e -= 1
        if e > s and any(
            PLACE_SUFFIX.search(tokens[x].norm) or tokens[x].text[:1].isupper() or tokens[x].norm.isdigit() for x in range(s, e)
        ):
            label = span_text(text, tokens, s, e)
            return Candidate(label, label, s, e)
        # Before the keyword: "wahi Kuvempunagar wala address"
        e = k
        while e > 0 and tokens[e - 1].norm in ADDRESS_FILLER:
            e -= 1
        s = e
        while (
            s > 0
            and e - s < 6
            and tokens[s - 1].norm not in ADDRESS_FILLER | ADDRESS_STOP | CORRECTION_MARKERS
            and parse_number(tokens, s - 1) is None
        ):
            s -= 1
        if e > s:
            label = span_text(text, tokens, s, e)
            return Candidate(label, label, s, e)
    # No keyword: look for place-name tokens ("Kuvempunagar", "12th cross, Saraswathipuram")
    date_words = set(WEEKDAYS) | set(RELATIVE_DAYS) | set(MONTHS)
    road_parts = {"st", "nd", "rd", "th", "cross", "main", "stage", "block", "road", "phase", "sector"}

    def joined(a: int, b: int) -> bool:
        """Adjacent tokens a, b belong to one address unless punctuation separates them.
        A comma is allowed only after a road part ("12th cross, Saraswathipuram")."""
        gap = text[tokens[a].end : tokens[b].start]
        if any(ch in gap for ch in ".;!?"):
            return False
        return "," not in gap or tokens[a].norm in road_parts or tokens[a].norm.isdigit()

    for k, t in enumerate(tokens):
        if PLACE_SUFFIX.search(t.norm):
            s = k
            while (
                s > 0
                and k - s < 3
                and joined(s - 1, s)
                and tokens[s - 1].norm not in date_words
                and tokens[s - 1].norm not in ADDRESS_FILLER | ADDRESS_STOP | CORRECTION_MARKERS
                and (
                    tokens[s - 1].text[:1].isupper()
                    or tokens[s - 1].norm.isdigit()
                    or tokens[s - 1].norm in {"st", "nd", "rd", "th"}
                )
            ):
                s -= 1
            e = k + 1
            while (
                e < n
                and e - k < 6
                and joined(e - 1, e)
                and tokens[e].norm not in ADDRESS_STOP | date_words
                and (
                    PLACE_SUFFIX.search(tokens[e].norm)
                    or tokens[e].text[:1].isupper()
                    or tokens[e].norm.isdigit()
                    or tokens[e].norm in {"st", "nd", "rd", "th"}
                )
            ):
                e += 1
            label = span_text(text, tokens, s, e)
            return Candidate(label, label, s, e)
    return None


def _notes(tokens: list[Token], text: str) -> Field | None:
    found: list[tuple[str, int, int]] = []
    for pattern, label in NOTE_PATTERNS:
        m = pattern.search(text)
        if m:
            found.append((label, m.start(), m.end()))
    for k, t in enumerate(tokens):
        if t.norm in WRITE_WORDS and k > 0:
            e = k
            while e > 0 and tokens[e - 1].norm in {"par", "pe", "upar", "on", "mein", "me", "ye", "yeh", "ispe", "uspe"}:
                e -= 1
            s = e
            # Walk back over the message, stopping at punctuation or a non-message word.
            while s > 0 and e - s < 6:
                gap = text[tokens[s - 1].end : tokens[s].start]
                prev = tokens[s - 1].norm
                if (
                    any(ch in gap for ch in ".,!?;")
                    or prev in {"cake", "aur", "and", "nahi", "par", "pe", "upar", "ki", "ke"}
                    or parse_number(tokens, s - 1)
                ):
                    break
                s -= 1
            if e > s:
                msg = span_text(text, tokens, s, e)
                found.append((f'Write "{msg}"', tokens[s].start, tokens[k].end))
    if not found:
        return None
    found.sort(key=lambda x: x[1])
    return Field([f[0] for f in found], "; ".join(f[0] for f in found), OK, found[0][1], found[-1][2])


def _customer_name(text: str) -> Field | None:
    for pattern in NAME_TRIGGERS:
        m = pattern.search(text)
        if m:
            return Field(m.group(1), m.group(1), OK, m.start(1), m.end(1))
    return None


def extract(text: str, today: date) -> Extraction:
    tokens = tokenize(text)
    ex = Extraction()
    f = ex.fields

    item = _pick(_items(tokens, text), tokens, text)
    if item and item.status == CHECK:
        # Several different items in one note is normal (cake + cupcakes); list them, owner checks.
        items = _items(tokens, text)
        item = Field(
            [c.display for c in items],
            ", ".join(c.display for c in items),
            CHECK,
            tokens[items[0].i].start,
            tokens[items[-1].j - 1].end,
            "More than one item: check quantities",
        )
    if item:
        f["item"] = item

    qty = _pick(_quantities(tokens, text), tokens, text)
    if qty:
        f["quantity"] = qty

    prices, advances, advance_mentioned = _money(tokens)
    price = _pick(prices, tokens, text)
    if price:
        f["price"] = price
    adv = _pick(advances, tokens, text)
    if adv:
        f["advance"] = adv
    elif advance_mentioned:
        k = next(k for k, t in enumerate(tokens) if t.norm in ADVANCE_WORDS)
        f["advance"] = Field(
            None, "Amount not said", CHECK, tokens[k].start, tokens[k].end, "Advance mentioned without an amount"
        )

    dates = find_dates(tokens, today)
    d = _pick([Candidate(h.value, format_date(h.value, today), h.i, h.j) for h in dates], tokens, text)
    if d:
        d.value = d.value.isoformat()
        f["delivery_date"] = d

    times = find_times(tokens)
    t = _pick([Candidate(h.value, format_time(h.value), h.i, h.j) for h in times], tokens, text)
    if t:
        t.value = t.value.strftime("%H:%M")
        f["delivery_time"] = t

    addr = _address(tokens, text)
    if addr:
        f["address"] = Field(addr.value, addr.display, OK, tokens[addr.i].start, tokens[addr.j - 1].end)

    notes = _notes(tokens, text)
    if notes:
        f["notes"] = notes

    name = _customer_name(text)
    if name:
        f["customer_name"] = name

    for key in FLAG_IF_MISSING:
        if key not in f:
            f[key] = Field(None, "Not said", MISSING, reason="Not mentioned in the note")
    return ex


def merge_cross_check(primary: Extraction, secondary: Extraction) -> Extraction:
    """Flag numeric fields where a second transcription disagrees (the "two-ear" check)."""
    for key in ("quantity", "price", "advance", "delivery_date", "delivery_time"):
        a, b = primary.fields.get(key), secondary.fields.get(key)
        if not a or a.status == MISSING or a.value is None:
            continue
        if b is None or b.status == MISSING:
            continue  # the second model simply missed it; not a disagreement
        if a.value != b.value:
            a.status = CHECK
            a.reason = f"Second model heard {b.display}"
    return primary
