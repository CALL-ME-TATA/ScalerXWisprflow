"""Tokenisation for code-mixed Hinglish / Kannada-English text.

Tokens keep their character offsets so every extracted field can point back
to the exact words (and, through word timestamps, the exact audio) it came from.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

# Latin words, Devanagari words, Kannada words, numbers (with . , : separators) and the rupee sign.
_TOKEN_RE = re.compile(
    r"₹"
    r"|\d+(?:[.,:]\d+)*"
    r"|[A-Za-z]+(?:'[A-Za-z]+)?"
    r"|[ऀ-ॿ]+"
    r"|[ಀ-೿]+"
)

# Common spelling variants in romanised Hindi/Kannada. Code-mixed text has no
# fixed spelling, so we map variants to one canonical form before matching.
_VARIANTS: dict[str, str] = {
    "nahin": "nahi",
    "nai": "nahi",
    "nahii": "nahi",
    "nhi": "nahi",
    "nehi": "nahi",
    "dedhh": "dedh",
    "derh": "dedh",
    "dedd": "dedh",
    "deddh": "dedh",
    "dhaai": "dhai",
    "dhae": "dhai",
    "dhaii": "dhai",
    "saade": "saadhe",
    "sade": "saadhe",
    "sadhe": "saadhe",
    "saadey": "saadhe",
    "shaam": "shaam",
    "sham": "shaam",
    "shyam": "shaam",
    "subha": "subah",
    "subhah": "subah",
    "bje": "baje",
    "baj": "baje",
    "bajey": "baje",
    "kilo": "kilo",
    "kg": "kilo",
    "kgs": "kilo",
    "killo": "kilo",
    "kilogram": "kilo",
    "kilograms": "kilo",
    "hazar": "hazaar",
    "hajar": "hazaar",
    "hajaar": "hazaar",
    "hazzar": "hazaar",
    "rupaye": "rupees",
    "rupaiye": "rupees",
    "rupay": "rupees",
    "rupee": "rupees",
    "rupe": "rupees",
    "rupayi": "rupees",
    "rs": "rupees",
    "inr": "rupees",
    "parson": "parso",
    "parsoo": "parso",
    "tareekh": "tarikh",
    "tarik": "tarikh",
    "taarikh": "tarikh",
    "addres": "address",
    "adress": "address",
    "adres": "address",
    "advanse": "advance",
    "advans": "advance",
    "edvance": "advance",
    "chahie": "chahiye",
    "chaiye": "chahiye",
    "chahiyee": "chahiye",
}


@dataclass(frozen=True)
class Token:
    text: str  # original text
    norm: str  # normalised form used for matching
    start: int  # char offset in the source text
    end: int


def normalize_word(word: str) -> str:
    w = unicodedata.normalize("NFC", word).strip().lower()
    # Treat the nukta form and the plain form of Devanagari letters alike.
    w = w.replace("़", "")
    return _VARIANTS.get(w, w)


def tokenize(text: str) -> list[Token]:
    text = unicodedata.normalize("NFC", text or "")
    raw = [Token(m.group(0), normalize_word(m.group(0)), m.start(), m.end()) for m in _TOKEN_RE.finditer(text)]
    # Dictation writes "9 p.m." or "9 P. M."; join the letters back into one "pm" / "am" token.
    out: list[Token] = []
    k = 0
    while k < len(raw):
        a = raw[k]
        if (
            k + 1 < len(raw)
            and a.norm in ("a", "p")
            and raw[k + 1].norm == "m"
            and re.fullmatch(r"\.?\s?", text[a.end : raw[k + 1].start] or "")
        ):
            b = raw[k + 1]
            out.append(Token(text[a.start : b.end], a.norm + "m", a.start, b.end))
            k += 2
            continue
        out.append(a)
        k += 1
    return out


def span_text(text: str, tokens: list[Token], i: int, j: int) -> str:
    """Original text covering tokens[i:j]."""
    if i >= j:
        return ""
    return text[tokens[i].start : tokens[j - 1].end]
