"""Spoken yes / no after a read-back, in Hinglish, Kannada (romanised or script) and English.

The answer is "yes", "no" or None (not sure). None means ask again: a wrong "yes" would
save a change the owner did not want, so anything mixed or unclear is never a yes.
"""

from __future__ import annotations

import re

YES = {
    # Hindi / Hinglish
    "haan", "han", "ha", "haa", "haanji", "hanji", "ji", "jee", "hmm", "hm", "theek", "thik", "sahi",
    "bilkul", "pakka", "done", "chalega", "chalo", "हाँ", "हां", "जी", "ठीक", "सही", "बिल्कुल", "पक्का",
    # Kannada
    "houdu", "howdu", "hawdu", "sari", "sariyagide", "aaytu", "ayitu", "aagli", "agli", "ಹೌದು", "ಸರಿ", "ಆಯ್ತು",
    # English
    "yes", "yeah", "yep", "yup", "ok", "okay", "okey", "correct", "right", "confirm", "sure", "fine", "perfect",
}  # fmt: skip

NO = {
    "nahi", "nahin", "nai", "na", "naa", "mat", "galat", "ruko", "ruk", "badlo", "नहीं", "नही", "ना", "गलत", "रुको",
    "illa", "beda", "tappu", "ಇಲ್ಲ", "ಬೇಡ", "ತಪ್ಪು",
    "no", "nope", "nah", "wrong", "cancel", "stop", "dont", "don't", "not", "wait", "change",
}  # fmt: skip

# A negator right after a yes word turns it round: "sahi nahi", "sari illa", "theek nahi hai".
AFTER_NEGATORS = {"nahi", "nahin", "nai", "illa", "नहीं", "नही", "ಇಲ್ಲ"}
# "na" after a yes is a tag, as in "sahi hai na" (it's right, isn't it).
TAGS = {"na", "naa", "ना"}
# Only words that describe the read-back can be negated; "haan nahi" stays unclear.
NEGATABLE = {
    "theek", "thik", "sahi", "sari", "sariyagide", "correct", "right", "ok", "okay", "fine", "chalega", "pakka",
    "ठीक", "सही", "पक्का", "ಸರಿ",
}  # fmt: skip
# A negator right before turns it round too: "not right", "not correct".
BEFORE_NEGATORS = {"not", "dont", "don't", "no"}
FILLER = {"hai", "he", "h", "है", "ide", "ಇದೆ", "it", "is", "that's", "thats", "its", "it's", "bhai", "ji"}


def _tokens(text: str) -> list[str]:
    # split on spaces and punctuation only: \w would cut Devanagari and Kannada vowel signs
    return [t for t in re.split(r"[\s,.!?;:\"()\-।]+", (text or "").lower()) if t]


def classify(text: str) -> str | None:
    """Return "yes", "no" or None for a short spoken answer."""
    tokens = _tokens(text)
    if not tokens:
        return None
    votes: list[str] = []
    skip: set[int] = set()
    for i, tok in enumerate(tokens):
        if i in skip:
            continue
        if tok in YES:
            # look past filler words for a negator: "sahi nahi", "theek hai nahi"
            j = i + 1
            while j < len(tokens) and tokens[j] in FILLER:
                j += 1
            if tok in NEGATABLE and j < len(tokens) and tokens[j] in AFTER_NEGATORS:
                votes.append("no")
                skip.add(j)
                continue
            if i > 0 and tokens[i - 1] in BEFORE_NEGATORS and (i - 1) not in skip:
                votes[-1:] = ["no"]  # "not right": the "not" vote and this word are one "no"
                continue
            if tok in ("ji", "hmm", "hm") and len(tokens) > 1:
                continue  # politeness or a pause only counts when said alone
            votes.append("yes")
        elif tok in NO:
            if tok in TAGS and votes and votes[-1] == "yes":
                continue
            votes.append("no")
    if not votes:
        return None
    if all(v == "yes" for v in votes):
        return "yes"
    if all(v == "no" for v in votes):
        return "no"
    return None
