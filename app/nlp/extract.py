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
from datetime import date, timedelta
from typing import Any

from .dates import (
    AM_WORDS,
    DATE_WORDS,
    MONTHS,
    PM_WORDS,
    RELATIVE_DAYS,
    TIME_WORDS,
    WEEKDAYS,
    explicit_period,
    find_dates,
    find_times,
    format_date,
    format_time,
)
from .numbers import format_number, parse_number, word_value
from .tokens import Token, span_text, tokenize

OK, CHECK, MISSING = "ok", "check", "missing"

FIELD_ORDER = [
    "item",
    "quantity",
    "price",
    "advance",
    "paid",
    "delivery_date",
    "delivery_time",
    "recurrence",
    "address",
    "notes",
    "customer_name",
]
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
    "truffle",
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
    # sizes read as part of the item: "ek chhota cake", "bada box"
    "chhota",
    "chota",
    "chhoti",
    "choti",
    "chhote",
    "chote",
    "bada",
    "badi",
    "bade",
    "small",
    "big",
    "medium",
    "mini",
    "large",
    "sanna",
    "dodda",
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
    "jar",
}

CURRENCY = {"₹", "rupees", "ರೂಪಾಯಿ", "रुपये", "रुपए", "bucks"}
TOTAL_WORDS = {
    "total", "bill", "kul", "overall", "final", "milake", "milakar", "together", "sab", "poora", "pura",
    "silai", "silayi", "stitching", "ottu",
}  # fmt: skip
RATE_WORDS = {
    "rate", "per", "each", "har", "pratyeka", "daam", "keemat", "kimat", "price", "cost", "charge", "charges",
    "ondakke", "ondakkey", "onduge",
}  # fmt: skip
PRICE_WORDS = TOTAL_WORDS | RATE_WORDS | {"amount"}
ADVANCE_WORDS = {"advance", "token", "booking", "pehle", "upfront", "ಮುಂಗಡ", "एडवांस"}
# A payment the customer says is already done ("advance bhej diya", "GPay kar diya"); promises
# ("bhej dungi") do not count.
PAY_METHODS = {
    "gpay": "GPay",
    "googlepay": "GPay",
    "phonepe": "PhonePe",
    "paytm": "Paytm",
    "upi": "UPI",
    "cash": "cash",
    "online": "online",
    "neft": "bank transfer",
    "imps": "bank transfer",
}
PAY_CONTEXT = {"advance", "payment", "paisa", "paise", "amount", "money", "rupees", "transfer", "token"} | set(PAY_METHODS)
PAY_DONE = {
    "diya",
    "diye",
    "di",
    "kiya",
    "kardiya",
    "kardi",
    "bheja",
    "bheje",
    "bhej",
    "paid",
    "sent",
    "transferred",
    "done",
    "mila",
    "mile",
    "received",
    "aa",
    "kalisiddini",
    "kalsidini",
    "maadidini",
    "ಕಳಿಸಿದ್ದೀನಿ",
}
PAY_FUTURE = {
    "dunga",
    "dungi",
    "denge",
    "dena",
    "karunga",
    "karungi",
    "karenge",
    "karna",
    "bhejunga",
    "bhejungi",
    "bhejenge",
    "will",
    "later",
    "baad",
    "kalisteeni",
    "maadteeni",
}

TIME_AND_DATE_WORDS = set(WEEKDAYS) | set(RELATIVE_DAYS) | set(MONTHS) | TIME_WORDS | AM_WORDS | PM_WORDS | DATE_WORDS

# Words that never name an ordered item (used to bound open-vocabulary item names).
ITEM_STOP = {
    "chahiye",
    "chaiye",
    "hai",
    "hain",
    "tha",
    "thi",
    "aur",
    "and",
    "ka",
    "ki",
    "ke",
    "ko",
    "se",
    "tak",
    "par",
    "pe",
    "mein",
    "me",
    "bhi",
    "please",
    "plz",
    "bhejo",
    "bhej",
    "bhejna",
    "dena",
    "de",
    "do",
    "dijiye",
    "karo",
    "kar",
    "kardo",
    "beku",
    "kodi",
    "bekagide",
    "nahi",
    "no",
    "haan",
    "yes",
    "ok",
    "okay",
    "theek",
    "wala",
    "wali",
    "wale",
    "for",
    "with",
    "on",
    "the",
    "a",
    "an",
    "is",
    "of",
    "to",
    "baje",
    "gante",
    "ghante",
    "tarikh",
    "date",
    "din",
    "days",
    "day",
    "time",
    "minute",
    "minutes",
    "hour",
    "hours",
    "log",
    "logon",
    "people",
    "baar",
    "times",
    "saal",
    "mahina",
    "mahine",
    "address",
    "advance",
    "rate",
    "total",
    "bill",
    "per",
    "each",
    "rupees",
    "jaldi",
    "abhi",
    "ready",
    "rakhna",
    "rakhiye",
    "banana",
    "banake",
    "bana",
    "chahie",
    "lena",
    "le",
    "lo",
    "denge",
    "dungi",
    "dunga",
    "feet",
    "ft",
    "foot",
    "floor",
    "number",
    "flat",
    "house",
    "ghar",
    "galli",
    "kaam",
    "baat",
    "call",
    "message",
    "msg",
    "sawal",
    "problem",
    "dikkat",
    "request",
    "help",
    "madad",
    "option",
    "second",
    "sec",
    "seconds",
    "photo",
    "pic",
    "video",
    "reply",
    "jawab",
}
ITEM_STOP |= {"gpay", "googlepay", "phonepe", "paytm", "upi", "cash", "neft", "imps", "online", "transfer"}
# verbs, fillers and day words that follow a quantity but are never the item
ITEM_STOP |= {
    "roz", "rozana", "daily", "agle", "agla", "next", "haan", "han", "ji", "ok", "okay", "hmm",
    "kalisi", "kalisiddini", "kalsi", "kodi", "kodtira", "holibeku", "holiyabeku", "beku", "bekagide", "maadi",
    "silai", "silayi", "silna", "stitching", "stitched", "you", "have", "want", "need",
}  # fmt: skip
# "bhej do", "kar do", "likh do": here "do" is the verb "give", not the number two.
VERB_BEFORE_DO = {
    "bhej",
    "de",
    "kar",
    "likh",
    "rakh",
    "bata",
    "dikha",
    "bol",
    "la",
    "le",
    "bana",
    "pack",
    "ready",
    "confirm",
    "send",
    "daal",
    "dal",
    "chhod",
    "ho",
    "kardo",
    "dena",
}


def _verb_do(tokens: list[Token], i: int) -> bool:
    return tokens[i].norm == "do" and i > 0 and tokens[i - 1].norm in VERB_BEFORE_DO


ADDRESS_WORDS = {"address", "pata", "patta", "vilasa", "ವಿಳಾಸ", "पता", "location", "ghar"}
ORDINAL_WORDS = {"first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth"}
PLACE_SUFFIX = re.compile(
    r"(nagar|nagara|layout|puram|pura|palya|halli|colony|road|cross|main|circle|extension|block|stage|"
    r"sector|chowk|market|bazaar|gali|street|lane|apartment|apartments|tower|towers|society|enclave|vihar|"
    r"garden|gardens|mohalla|gate|ನಗರ|नगर)$"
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
class LineItem:
    """One thing ordered, with its own quantity and price."""

    item: str | None
    quantity: dict[str, Any] | None = None
    unit_price: float | None = None
    total: float | None = None
    status: str = OK
    reason: str | None = None
    start: int | None = None
    end: int | None = None
    t_start: float | None = None
    t_end: float | None = None
    item_span: tuple[int, int] | None = None  # char span of the item words
    qty_span: tuple[int, int] | None = None  # char span of the quantity words

    @property
    def display(self) -> str:
        qty = f"{format_number(self.quantity['amount'])} {self.quantity['unit']}" if self.quantity else ""
        if self.item and qty.lower().endswith(self.item.lower()):
            return qty
        return " ".join(x for x in (qty, self.item or "") if x)

    def to_dict(self) -> dict[str, Any]:
        return {**asdict(self), "display": self.display}


@dataclass
class Extraction:
    fields: dict[str, Field] = field(default_factory=dict)
    items: list[LineItem] = field(default_factory=list)

    def to_dict(self) -> dict[str, dict[str, Any]]:
        return {k: self.fields[k].to_dict() for k in FIELD_ORDER if k in self.fields}

    def items_dict(self) -> list[dict[str, Any]]:
        return [i.to_dict() for i in self.items]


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


def _clause_break(text: str, tokens: list[Token], a: int, b: int) -> bool:
    """True when sentence punctuation separates token a from token b (a < b)."""
    if a < 0 or b >= len(tokens) or a >= b:
        return False
    return any(ch in text[tokens[a].end : tokens[b].start] for ch in ".;!?")


def _quantities(tokens: list[Token], text: str, taken: set[int]) -> list[Candidate]:
    """Amounts with a unit ("dedh kilo") or a count before an item ("12 cupcakes", "2 kurta")."""
    out: list[Candidate] = []
    i = 0
    while i < len(tokens):
        if i in taken:
            i += 1
            continue
        parsed = None if _verb_do(tokens, i) else parse_number(tokens, i)
        if not parsed:
            i += 1
            continue
        value, j = parsed
        prev = tokens[i - 1].norm if i > 0 else ""
        money_before = prev in CURRENCY | PRICE_WORDS | ADVANCE_WORDS
        if j < len(tokens) and not money_before and not any(k in taken for k in range(i, j)):
            unit = UNITS.get(tokens[j].norm)
            if unit:
                out.append(Candidate({"amount": value, "unit": unit}, f"{format_number(value)} {unit}", i, j + 1))
                i = j + 1
                continue
            # A count before an item: known ("3 kurta") or not ("12 macarons", "5 samose").
            k = j
            while k < len(tokens) and tokens[k].norm in FLAVOURS and k - j < 3:
                k += 1
            nxt = tokens[k] if k < len(tokens) else None
            countable = (
                nxt is not None
                and value == int(value)
                and 1 <= value < 1000
                and not _clause_break(text, tokens, j - 1, k)
                and (nxt.norm in ITEMS or _open_noun(nxt) or (k > j and nxt.norm in UNITS))  # "4 lunch tiffins"
            )
            if countable:
                out.append(Candidate({"amount": value, "unit": "pcs"}, f"{format_number(value)} pcs", i, j))
        i = max(j, i + 1)
    return out


def _open_noun(tok: Token) -> bool:
    n = tok.norm
    return (
        tok.text.isalpha()
        and len(n) >= 3
        and n not in ITEM_STOP
        and n not in UNITS
        and n not in CURRENCY
        and n not in PRICE_WORDS
        and n not in ADVANCE_WORDS
        and n not in CORRECTION_MARKERS
        and n not in TIME_AND_DATE_WORDS
        and n not in ADDRESS_WORDS
        and word_value(n) is None
        and not PLACE_SUFFIX.search(n)
    )


def _items(tokens: list[Token], text: str, qtys: list[Candidate], taken: set[int]) -> list[Candidate]:
    """Item names: from the known list (with flavours), or the words right after a quantity."""
    out: list[Candidate] = []
    covered: set[int] = set()
    for k, tok in enumerate(tokens):
        if (tok.norm not in ITEMS and _sing(tok.norm) not in ITEMS) or k in taken or k in covered:
            continue
        s = k
        while s > 0 and tokens[s - 1].norm in FLAVOURS and k - s < 3 and not _clause_break(text, tokens, s - 1, s):
            s -= 1
        e = k + 1
        if e < len(tokens) and _sing(tokens[e].norm) in ITEMS and tokens[e].norm != tok.norm:  # "cake pops", "saree fall"
            e += 1
        covered.update(range(s, e))
        label = span_text(text, tokens, s, e)
        out.append(Candidate(label.lower(), label, s, e))
    # Open vocabulary: "2 kilo kaju katli", "12 macarons" - up to three words after the quantity.
    for q in qtys:
        s = q.j
        while s < len(tokens) and tokens[s].norm in FLAVOURS and s - q.j < 3 and s not in covered:
            s += 1
        if s < len(tokens) and s in covered:
            continue  # the known-item pass already has it
        s = q.j
        e = s
        while (
            e < len(tokens)
            and e - s < 3
            and e not in covered
            and e not in taken
            and (_open_noun(tokens[e]) or tokens[e].norm in FLAVOURS)
        ):
            if e > s and _clause_break(text, tokens, e - 1, e):
                break
            e += 1
        if e > s:
            label = span_text(text, tokens, s, e)
            out.append(Candidate(label.lower(), label, s, e))
    return sorted(out, key=lambda c: c.i)


def _line_items(tokens: list[Token], text: str, qtys: list[Candidate], items: list[Candidate]) -> list[LineItem]:
    """Pair every item with its own quantity, in the order they were said.

    "1 kg chocolate cake aur 12 cupcakes" -> two lines. A quantity said after a
    correction ("do kilo cake, nahi nahi, dedh kilo") replaces the previous line's
    quantity; an item said after a correction replaces the previous line's item.
    """
    events = sorted([(c.i, "q", c) for c in qtys] + [(c.i, "i", c) for c in items], key=lambda e: e[0])
    lines: list[LineItem] = []
    line_spans: list[list[int]] = []  # token span per line
    pending: Candidate | None = None
    last_end = 0

    def span(c: Candidate) -> tuple[int, int]:
        return tokens[c.i].start, tokens[c.j - 1].end

    def attach_unpaired(q: Candidate, corrected: bool) -> None:
        if lines and corrected:
            lines[-1].quantity, lines[-1].reason, lines[-1].qty_span = q.value, "Corrected by the speaker", span(q)
            line_spans[-1][1] = max(line_spans[-1][1], q.j)
        elif lines and lines[-1].quantity is None:
            lines[-1].quantity, lines[-1].qty_span = q.value, span(q)
            line_spans[-1][1] = max(line_spans[-1][1], q.j)
        elif lines and lines[-1].quantity != q.value:
            lines[-1].status, lines[-1].reason = CHECK, "Two different quantities were said"
        elif not lines:
            lines.append(LineItem(None, q.value, qty_span=span(q)))
            line_spans.append([q.i, q.j])

    pending_corrected = False
    for _, kind, c in events:
        corrected = _has_marker_between(tokens, last_end, c.i)
        if kind == "q":
            if pending is not None and corrected and not lines:
                # "ondu kilo alla, eradu kilo cake": the first quantity was taken back
                pass
            elif pending is not None:
                attach_unpaired(pending, pending_corrected)
            pending, pending_corrected = c, corrected
        else:
            near = pending is not None and c.i - pending.j <= 4 and not _clause_break(text, tokens, pending.j - 1, c.i)
            if corrected and lines and not near:
                lines[-1].item, lines[-1].reason, lines[-1].item_span = c.value, "Corrected by the speaker", span(c)
                line_spans[-1][1] = max(line_spans[-1][1], c.j)
            elif near and pending is not None:
                lines.append(LineItem(c.value, pending.value, item_span=span(c), qty_span=span(pending)))
                line_spans.append([pending.i, c.j])
                pending = None
            else:
                if pending is not None:
                    attach_unpaired(pending, pending_corrected)
                    pending = None
                lines.append(LineItem(c.value, None, item_span=span(c)))
                line_spans.append([c.i, c.j])
        last_end = c.j
    if pending is not None:
        attach_unpaired(pending, pending_corrected)

    # The same item twice with different quantities and no correction is a doubt, not two lines.
    seen: dict[str, int] = {}
    for idx, ln in enumerate(lines):
        if ln.item and ln.item in seen:
            for x in (seen[ln.item], idx):
                lines[x].status, lines[x].reason = CHECK, "Same item said twice: check the quantity"
        elif ln.item:
            seen[ln.item] = idx
    for ln, (i, j) in zip(lines, line_spans, strict=True):
        ln.start, ln.end = tokens[i].start, tokens[j - 1].end
    return lines


def _money(tokens: list[Token], text: str, taken: set[int]) -> dict[str, list[Candidate]]:
    """Every amount not already used by a quantity, date or time, labelled by its nearest keyword.

    Roles: "advance", "total", "rate" (per unit; Candidate.value = (amount, target word or None))
    and "amount" (a plain sum of money with no keyword).
    """
    roles: dict[str, list[Candidate]] = {"advance": [], "total": [], "rate": [], "amount": []}
    last: tuple[str, int, str | None] | None = None  # role, end token, rate target of the last amount
    n = len(tokens)
    i = 0
    while i < n:
        if i in taken:
            i += 1
            continue
        parsed = parse_number(tokens, i)
        if not parsed:
            i += 1
            continue
        value, j = parsed
        if any(k in taken for k in range(i, j)) or value < 1:
            i = max(j, i + 1)
            continue
        s = i - 1 if i > 0 and tokens[i - 1].norm in CURRENCY else i
        e = j + 1 if j < n and tokens[j].norm in CURRENCY else j
        if value < 10 and s == i and e == j:
            i = max(j, i + 1)  # "de do 200": a small spoken number without ₹ is a word, not money
            continue
        cand_display = f"₹{format_number(value)}"
        # "450 per blouse", "800 rupaye kilo", "120 ka ek tiffin": a price per unit
        k = e
        while k < n and tokens[k].norm in {"ka", "ki", "ke", "/", "ek"}:
            k += 1
        per_target = None
        if k < n and tokens[k].norm in {"per", "each", "har", "prati"} and k + 1 < n:
            per_target = tokens[k + 1].norm
        elif k < n and (tokens[k].norm in UNITS or tokens[k].norm in ITEMS) and k != j:
            per_target = tokens[k].norm
        # nearest keyword before (3 words) or after (2 words), never across a sentence break
        best: tuple[int, str] | None = None
        for dist in range(1, 4):
            for idx in (s - dist, e - 1 + dist):
                if idx < 0 or idx >= n or (idx > e - 1 and dist > 2):
                    continue
                if idx < s and _clause_break(text, tokens, idx, s):
                    continue
                if idx > e - 1 and _clause_break(text, tokens, e - 1, idx):
                    continue
                w = tokens[idx].norm
                role = "advance" if w in ADVANCE_WORDS else "total" if w in TOTAL_WORDS else "rate" if w in RATE_WORDS else None
                if role and best is None:
                    best = (dist, role)
            if best:
                break
        role = best[1] if best else None
        if per_target and role != "advance":
            role = "rate"
        has_currency = s != i or e != j
        # "300 ka", "500 wala": a bare number said as what something costs
        priced = (j < n and tokens[j].norm in {"ka", "ki", "ke", "wala", "wali", "wale"} and per_target is None) or (
            j < n and tokens[j].norm in PAY_METHODS
        )  # "500 GPay kar diya"
        if role is None and (has_currency or priced):
            role = "amount"
        # "total 1200 bola tha, nahi 1100 kar do": a bare number right after a correction
        # replaces the amount before it, in the same role
        if role is None and last is not None and i - last[1] <= 6 and _has_marker_between(tokens, last[1], i):
            role = last[0]
            if role == "rate":
                per_target = per_target or last[2]
        if role == "rate":
            roles["rate"].append(Candidate((value, per_target), cand_display, s, e))
        elif role:
            roles[role].append(Candidate(value, cand_display, s, e))
        if role:
            last = (role, e, per_target)
        i = max(j, i + 1)
    return roles


def _sing(word: str) -> str:
    """ "blouses" -> "blouse", "tiffins" -> "tiffin" (good enough for matching)."""
    return word[:-1] if len(word) > 3 and word.endswith("s") and not word.endswith("ss") else word


def _price_from_lines(lines: list[LineItem], rates: list[Candidate], tokens: list[Token]) -> tuple[float, str, str] | None:
    """Total from per-unit rates: "rate 450 per blouse" x 2 blouses = 900.

    Returns (total, display, status) or None when the rates cannot be tied to the items.
    """
    if not rates or not lines:
        return None
    total = 0.0
    parts: list[str] = []
    explicit_per = True
    for ln in lines:
        match = None
        for r in rates:
            amount, target = r.value
            unit = UNITS.get(target or "", None)
            if target and ln.item and _sing(target) in {_sing(w) for w in ln.item.split()}:
                match = r
            elif target and unit and ln.quantity and ln.quantity["unit"] == unit:
                match = r
            elif target is None and len(lines) == 1 and len(rates) == 1:
                match = r
                explicit_per = False
            if match:
                break
        if match is None or ln.quantity is None:
            return None
        amount = match.value[0]
        ln.unit_price = amount
        ln.total = round(amount * ln.quantity["amount"], 2)
        total += ln.total
        parts.append(f"{format_number(ln.quantity['amount'])} × ₹{format_number(amount)}")
    status = OK if explicit_per or all(ln.quantity and ln.quantity["amount"] == 1 for ln in lines) else CHECK
    return total, " + ".join(parts), status


def _recurrence(tokens: list[Token], text: str, today: date) -> tuple[Field, date, set[int]] | None:
    """Repeating orders: "Monday se Friday roz 2 tiffin", "rozana", "har Sunday", "Sunday chhod ke"."""
    norms = [t.norm for t in tokens]
    days: set[int] | None = None
    used: set[int] = set()
    first_tok, last_tok = None, None
    for k in range(len(tokens) - 2):
        a, mid, b = norms[k], norms[k + 1], norms[k + 2]
        if a in WEEKDAYS and mid in {"se", "to", "till", "inda", "ಇಂದ", "-"} and b in WEEKDAYS:
            lo, hi = WEEKDAYS[a], WEEKDAYS[b]
            days = {d % 7 for d in range(lo, lo + ((hi - lo) % 7) + 1)}
            used.update({k, k + 2})
            first_tok, last_tok = k, k + 3
            break
    daily_words = {"roz", "rozana", "daily", "everyday", "pratidin", "dinaa", "ಪ್ರತಿದಿನ", "रोज", "रोज़ाना"}
    if days is None:
        for k, w in enumerate(norms):
            if w in daily_words or (w in {"har", "every"} and k + 1 < len(norms) and norms[k + 1] in {"din", "day"}):
                days = set(range(7))
                first_tok, last_tok = k, k + 1
                break
            if w in {"har", "every"} and k + 1 < len(norms) and norms[k + 1] in WEEKDAYS:
                days = {WEEKDAYS[norms[k + 1]]}
                used.add(k + 1)
                first_tok, last_tok = k, k + 2
                break
            if w == "weekdays":
                days = {0, 1, 2, 3, 4}
                first_tok, last_tok = k, k + 1
                break
    if days is None:
        return None
    # "Sunday off", "Sunday chhod ke", "except Sunday", "Sunday nahi"
    for k, w in enumerate(norms):
        if w in WEEKDAYS and k not in used:
            around = set(norms[max(0, k - 1) : k + 3])
            if around & {"off", "chhod", "chhodke", "except", "nahi", "chutti", "holiday", "bina"}:
                days.discard(WEEKDAYS[w])
                used.add(k)
    if not days:
        return None
    start = today + timedelta(days=1)
    if "kal" in norms or "tomorrow" in norms or "naale" in norms:
        start = today + timedelta(days=1)
    for _ in range(7):
        if start.weekday() in days:
            break
        start += timedelta(days=1)
    names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    ordered = sorted(days)
    if len(ordered) == 7:
        label = "Every day"
    elif ordered == list(range(ordered[0], ordered[-1] + 1)) and len(ordered) > 2:
        label = f"Every {names[ordered[0]]}–{names[ordered[-1]]}"
    else:
        label = "Every " + ", ".join(names[d] for d in ordered)
    off = [names[d] for d in range(7) if d not in days]
    if len(ordered) >= 5 and off and len(ordered) != 5:
        label = f"Every day except {', '.join(off)}"
    s_i = first_tok if first_tok is not None else 0
    e_i = last_tok if last_tok is not None else s_i + 1
    fld = Field({"days": ordered, "label": label}, label, OK, tokens[s_i].start, tokens[e_i - 1].end)
    return fld, start, used


def _payment_claim(tokens: list[Token], text: str, money: dict[str, list[Candidate]]) -> Field | None:
    """The customer says a payment is already made: "advance 500 bhej diya", "GPay kar diya"."""
    norms = [t.norm for t in tokens]
    for k, w in enumerate(norms):
        if w not in PAY_DONE:
            continue
        window = range(max(0, k - 6), k)
        if not any(norms[x] in PAY_CONTEXT or parse_number(tokens, x) for x in window):
            continue
        if any(norms[x] in PAY_FUTURE for x in range(max(0, k - 2), min(len(norms), k + 3))):
            continue
        if w in {"aa", "mila", "mile"} and not any(norms[x] in PAY_CONTEXT for x in window):
            continue
        method = next((PAY_METHODS[norms[x]] for x in window if norms[x] in PAY_METHODS), None)
        amount = None
        start_tok = min(x for x in window if norms[x] in PAY_CONTEXT or parse_number(tokens, x))
        for role in ("advance", "amount", "total"):
            for c in money.get(role, []):
                # "advance 500 bhej diya" or "advance bhej diya 500"
                if start_tok - 2 <= c.i < k or (k < c.i <= k + 2 and amount is None):
                    amount = c.value
        label = " ".join(x for x in (f"₹{format_number(amount)}" if amount else "", f"by {method}" if method else "") if x)
        display = f"{label or 'Payment'} (customer says paid)"
        return Field(
            {"amount": amount, "method": method},
            display,
            CHECK,
            tokens[start_tok].start,
            tokens[k].end,
            "Customer says paid: check your UPI app",
        )
    return None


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
            and tokens[s - 1].norm not in UNITS
            and parse_number(tokens, s - 1) is None
            and not any(ch in text[tokens[s - 1].end : tokens[s].start] for ch in ",.;!?")
        ):
            s -= 1
        if e > s:
            label = span_text(text, tokens, s, e)
            return Candidate(label, label, s, e)
    # No keyword: look for place-name tokens ("Kuvempunagar", "12th cross, Saraswathipuram")
    date_words = set(WEEKDAYS) | set(RELATIVE_DAYS) | set(MONTHS)
    road_parts = {"st", "nd", "rd", "th", "cross", "main", "stage", "block", "road", "phase", "sector", "feet", "ft"}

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
                and k - s < 4
                and joined(s - 1, s)
                and tokens[s - 1].norm not in date_words
                and tokens[s - 1].norm not in ADDRESS_FILLER | ADDRESS_STOP | CORRECTION_MARKERS
                and (
                    tokens[s - 1].text[:1].isupper()
                    or tokens[s - 1].norm.isdigit()
                    or tokens[s - 1].norm in {"st", "nd", "rd", "th", "feet", "ft"} | ORDINAL_WORDS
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
                    or tokens[e].norm in {"st", "nd", "rd", "th", "feet", "ft"} | ORDINAL_WORDS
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

    # Dates and times claim their numbers first, so "15 tareekh" or "5 baje" is never money.
    recurrence = _recurrence(tokens, text, today)
    rec_used = recurrence[2] if recurrence else set()
    dates = [h for h in find_dates(tokens, today) if h.i not in rec_used]
    times = find_times(tokens)
    taken: set[int] = set()
    for h in dates:
        taken.update(range(h.i, h.j))
    for h in times:
        taken.update(range(h.i, h.j))
    taken.update(rec_used)

    # "120 ka ek tiffin", "600 ka ek": "ek <item>" after a price is the unit of a rate
    per_unit: set[int] = set()
    for k in range(len(tokens) - 2):
        if parse_number(tokens, k) and tokens[k + 1].norm in {"ka", "ki", "ke"} and tokens[k + 2].norm in {"ek", "one", "ondu"}:
            per_unit.update({k + 2, k + 3})
    qtys = _quantities(tokens, text, taken | per_unit)
    q_taken = {k for q in qtys for k in range(q.i, q.j)}
    # "450 per blouse": the word after "per" names the unit of a rate, not another item
    per_targets = {k + 1 for k, t in enumerate(tokens) if t.norm in {"per", "each", "prati"} and k + 1 < len(tokens)}
    per_targets |= per_unit
    items = _items(tokens, text, qtys, taken | per_targets)
    lines = _line_items(tokens, text, qtys, items)
    ex.items = lines

    named = [ln for ln in lines if ln.item]
    if len(lines) == 1:
        ln = lines[0]
        if ln.item:
            i_s, i_e = ln.item_span or (ln.start, ln.end)
            f["item"] = Field(ln.item, ln.item, OK, i_s, i_e)
        if ln.quantity:
            qd = f"{format_number(ln.quantity['amount'])} {ln.quantity['unit']}"
            q_s, q_e = ln.qty_span or (ln.start, ln.end)
            f["quantity"] = Field(ln.quantity, qd, ln.status, q_s, q_e, ln.reason)
    elif len(lines) > 1:
        status = CHECK if any(ln.status == CHECK for ln in lines) else OK
        reason = next((ln.reason for ln in lines if ln.status == CHECK), None)
        f["item"] = Field(
            [ln.item for ln in named], ", ".join(ln.item or "" for ln in named), status, lines[0].start, lines[-1].end, reason
        )
        if all(ln.quantity for ln in lines):
            qd = " + ".join(f"{format_number(ln.quantity['amount'])} {ln.quantity['unit']}" for ln in lines if ln.quantity)
            f["quantity"] = Field([ln.quantity for ln in lines], qd, status, lines[0].start, lines[-1].end, reason)

    money = _money(tokens, text, taken | q_taken)
    total = _pick(money["total"], tokens, text)
    from_rates = _price_from_lines(lines, money["rate"], tokens)
    if total:
        f["price"] = total
        if from_rates and abs(from_rates[0] - total.value) > 0.5:
            total.status, total.reason = CHECK, f"Rates add up to ₹{format_number(from_rates[0])}"
    elif from_rates:
        amount, how, status = from_rates
        r0 = money["rate"][0]
        reason = how if status == OK else f"{how}: check if the rate was per piece"
        f["price"] = Field(
            amount, f"₹{format_number(amount)}", status, tokens[r0.i].start, tokens[money["rate"][-1].j - 1].end, reason
        )
    else:
        plain = money["amount"] + [Candidate(c.value[0], c.display, c.i, c.j) for c in money["rate"]]
        price = _pick(sorted(plain, key=lambda c: c.i), tokens, text)
        if price:
            f["price"] = price

    adv = _pick(money["advance"], tokens, text)
    if adv:
        f["advance"] = adv
    elif any(t.norm in ADVANCE_WORDS for t in tokens):
        k = next(k for k, t in enumerate(tokens) if t.norm in ADVANCE_WORDS)
        f["advance"] = Field(
            None, "Amount not said", CHECK, tokens[k].start, tokens[k].end, "Advance mentioned without an amount"
        )

    paid = _payment_claim(tokens, text, money)
    if paid:
        f["paid"] = paid
        pr = f.get("price")
        # "500 GPay kar diya": the sum paid is not the order's price
        if pr is not None and pr.start is not None and paid.start <= pr.start < paid.end and not money["total"]:
            del f["price"]
        if "advance" in f and f["advance"].value is None and paid.value.get("amount"):
            f["advance"] = Field(paid.value["amount"], f"₹{format_number(paid.value['amount'])}", OK, paid.start, paid.end)

    if recurrence:
        rec_field, start, _ = recurrence
        f["recurrence"] = rec_field
        explicit = [h for h in dates if h.value >= today]
        first = explicit[0].value if explicit else start
        f["delivery_date"] = Field(
            first.isoformat(),
            format_date(first, today),
            OK,
            rec_field.start,
            rec_field.end,
            f"First delivery; repeats {rec_field.display.lower()}",
        )
    else:
        d = _pick([Candidate(h.value, format_date(h.value, today), h.i, h.j) for h in dates], tokens, text)
        if d:
            d.value = d.value.isoformat()
            f["delivery_date"] = d

    tcands = [Candidate(h.value, format_time(h.value), h.i, h.j) for h in times]
    # "6 baje, nahi nahi 7 baje": a corrected bare hour keeps the part of day of the one it replaces
    for a, b in zip(tcands, tcands[1:], strict=False):
        if (
            b.value.hour < 12
            and a.value.hour >= 12
            and not explicit_period(tokens, b.i, b.j)
            and _has_marker_between(tokens, a.j, b.i + 1)
            and abs(b.value.hour + 12 - a.value.hour) <= 4
        ):
            b.value = b.value.replace(hour=b.value.hour + 12)
            b.display = format_time(b.value)
    t = _pick(tcands, tokens, text)
    if t:
        # "9 baje" with no subah/shaam/am/pm: morning is only a guess, so ask the owner to check
        said = next((c for c in reversed(tcands) if c.display == t.display), None)
        if said is not None and t.status == OK and 7 <= t.value.hour <= 11 and not explicit_period(tokens, said.i, said.j):
            t.status = CHECK
            t.reason = "Morning or evening? Not said; read as morning"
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
