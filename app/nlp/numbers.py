"""Spoken numbers in Hindi, Kannada and English, romanised or in native script.

Handles compounds ("teen sau chalis" = 340, "do hazaar paanch sau" = 2500),
fractions ("dedh" = 1.5, "dhai" = 2.5, "saadhe teen" = 3.5, "sawa paanch" = 5.25,
"paune chaar" = 3.75, "dedh sau" = 150) and digits ("1.5", "2,000", "₹500").
"""

from __future__ import annotations

from .tokens import Token

BASIC: dict[str, float] = {
    # Hindi (romanised)
    "ek": 1,
    "do": 2,
    "teen": 3,
    "tin": 3,
    "char": 4,
    "chaar": 4,
    "paanch": 5,
    "panch": 5,
    "pach": 5,
    "chhe": 6,
    "che": 6,
    "chhah": 6,
    "chah": 6,
    "saat": 7,
    "sat": 7,
    "aath": 8,
    "ath": 8,
    "nau": 9,
    "das": 10,
    "dus": 10,
    "gyarah": 11,
    "barah": 12,
    "baarah": 12,
    "terah": 13,
    "chaudah": 14,
    "pandrah": 15,
    "solah": 16,
    "satrah": 17,
    "atharah": 18,
    "unnis": 19,
    "bees": 20,
    "bis": 20,
    "pachchis": 25,
    "pachees": 25,
    "tees": 30,
    "chalis": 40,
    "chaalis": 40,
    "pachas": 50,
    "pachaas": 50,
    "sattar": 70,
    "assi": 80,
    "nabbe": 90,
    # English
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "fifteen": 15,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
    # Kannada (romanised)
    "ondu": 1,
    "eradu": 2,
    "mooru": 3,
    "muru": 3,
    "naalku": 4,
    "nalku": 4,
    "aidu": 5,
    "aaru": 6,
    "elu": 7,
    "entu": 8,
    "ombattu": 9,
    "hattu": 10,
    "ippattu": 20,
    "aivattu": 50,
    # Devanagari
    "एक": 1,
    "दो": 2,
    "तीन": 3,
    "चार": 4,
    "पांच": 5,
    "पाँच": 5,
    "छह": 6,
    "छः": 6,
    "सात": 7,
    "आठ": 8,
    "नौ": 9,
    "दस": 10,
    "बीस": 20,
    "तीस": 30,
    "चालीस": 40,
    "पचास": 50,
    # Kannada script
    "ಒಂದು": 1,
    "ಎರಡು": 2,
    "ಮೂರು": 3,
    "ನಾಲ್ಕು": 4,
    "ಐದು": 5,
    "ಆರು": 6,
    "ಏಳು": 7,
    "ಎಂಟು": 8,
    "ಒಂಬತ್ತು": 9,
    "ಹತ್ತು": 10,
}

# Words that are a number on their own and also combine with a multiplier ("dedh sau" = 150).
FRACTIONS: dict[str, float] = {
    "dedh": 1.5,
    "dhai": 2.5,
    "aadha": 0.5,
    "adha": 0.5,
    "aadhi": 0.5,
    "adhi": 0.5,
    "half": 0.5,
    "paav": 0.25,
    "pav": 0.25,
    "quarter": 0.25,
    "ardha": 0.5,
    "ondoovare": 1.5,
    "डेढ": 1.5,
    "ढाई": 2.5,
    "आधा": 0.5,
    "आधी": 0.5,
    "ಅರ್ಧ": 0.5,
}

# Prefixes that modify the next number: saadhe teen = 3.5, sawa paanch = 5.25, paune chaar = 3.75.
PREFIX_DELTA: dict[str, float] = {
    "saadhe": 0.5,
    "sawa": 0.25,
    "savva": 0.25,
    "paune": -0.25,
    "pone": -0.25,
    "साढे": 0.5,
    "सवा": 0.25,
    "पौने": -0.25,
}

MULTIPLIERS: dict[str, float] = {
    "sau": 100,
    "hundred": 100,
    "nooru": 100,
    "सौ": 100,
    "ನೂರು": 100,
    "hazaar": 1000,
    "thousand": 1000,
    "saavira": 1000,
    "हजार": 1000,
    "ಸಾವಿರ": 1000,
    "lakh": 100000,
    "lac": 100000,
    "लाख": 100000,
}


def _digit_value(norm: str) -> float | None:
    if not norm or not norm[0].isdigit() or ":" in norm:
        return None
    cleaned = norm.replace(",", "")
    try:
        return float(cleaned)
    except ValueError:
        return None


def word_value(norm: str) -> float | None:
    """Value of a single token if it is a plain number (not a multiplier/prefix)."""
    d = _digit_value(norm)
    if d is not None:
        return d
    if norm in BASIC:
        return float(BASIC[norm])
    if norm in FRACTIONS:
        return FRACTIONS[norm]
    return None


def is_number_start(tokens: list[Token], i: int) -> bool:
    return parse_number(tokens, i) is not None


def parse_number(tokens: list[Token], i: int) -> tuple[float, int] | None:
    """Parse a spoken or written number starting at tokens[i].

    Returns (value, next_index) or None. Stops before a second, separate number
    ("do teen" is not 5).
    """
    total = 0.0
    cur = 0.0
    seen = False
    j = i
    n = len(tokens)
    while j < n:
        norm = tokens[j].norm
        if norm in PREFIX_DELTA and j + 1 < n:
            base = word_value(tokens[j + 1].norm)
            if base is None or (cur and cur % 100):
                break
            cur += base + PREFIX_DELTA[norm]
            seen = True
            j += 2
            continue
        if norm in MULTIPLIERS:
            if not seen:
                break
            m = MULTIPLIERS[norm]
            if m >= 1000:
                total += (cur or 1) * m
                cur = 0
            else:
                cur = (cur or 1) * m
            j += 1
            continue
        v = word_value(norm)
        if v is None:
            break
        # Only extend a number after a multiplier ("teen sau" + "chalis", "do hazaar" + "500").
        # Otherwise the next number is a separate one: "do teen" is not 5, "de do 500" is not 502.
        if seen and not ((cur > 0 and cur % 100 == 0 and v < 100) or (cur == 0 and total > 0)):
            break
        cur += v
        seen = True
        j += 1
    if not seen:
        return None
    value = total + cur
    return (int(value) if value == int(value) else round(value, 2), j)


def format_number(value: float) -> str:
    if value == int(value):
        return str(int(value))
    return f"{value:g}"
