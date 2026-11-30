"""Is a new note an update to an order already open, rather than a new order?

Real orders are conversations: "aur ek chhota cake bhi add kar do" an hour later belongs to
the cake ordered in the morning. This module only reads the words; services.py picks the
open order it most likely belongs to, and nothing is merged until the owner says yes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# "add" cues: something more for the same order
ADD_PHRASES = [
    r"\badd\b", r"\bbhi\b.*\b(de|dena|dijiye|bhejna|bhej|chahiye|kar)", r"\bek aur\b", r"\baur ek\b",
    r"\bone more\b", r"\balso\b", r"\bextra\b", r"\bsaath (mein|me)\b", r"\binnu\b", r"\bjote\b",
    r"\bkooda\b", r"\bsersi\b", r"\bplus\b",
]  # fmt: skip
# "change" cues: the same order, but different
CHANGE_PHRASES = [
    r"\bchange\b", r"\bbadal", r"\binstead\b", r"\bki jagah\b", r"\bke badle\b", r"\bshift\b",
    r"\bpostpone\b", r"\bprepone\b", r"\bupdate\b", r"\bkar do\b.*\bnahi\b", r"\bnahi\b.*\b(hai|chahiye)\b.*\b(kar|bana)",
    r"\bbadli\b", r"\bbadalaayi", r"\bchange maadi", r"\bcancel\b", r"\bmat (bhejna|banana)\b", r"\bbeda\b",
]  # fmt: skip
# words pointing back at an earlier order
REFERENCE_PHRASES = [
    r"\b(wahi|vahi|same|pehle wala|pehle wale|previous|earlier|purana)\b", r"\bjo (order|bola|kaha)\b",
    r"\bmaine (bola|kaha) tha\b", r"\b(us|usi|mere|mera|hamara|hamare) order\b", r"\busme\b", r"\busmein\b",
    r"\b\w+ (ka|ki|ke|da|dha) order\b", r"\bmy order\b", r"\bthe order\b", r"\bnanna order\b", r"\bhinde\b", r"\bmunche\b", r"\border (mein|me|main)\b",
]  # fmt: skip
CANCEL_PHRASES = [r"\bcancel\b", r"\bmat (bhejna|banana)\b", r"\bnahi chahiye\b", r"\bbeda\b", r"\bdon'?t need\b"]


@dataclass
class FollowUpCue:
    kind: str  # "add" | "change" | "cancel"
    strength: str  # "strong" (says it is an update) | "weak" (could be a new order)
    cues: list[str] = field(default_factory=list)


def _hits(patterns: list[str], text: str) -> list[str]:
    out = []
    for p in patterns:
        m = re.search(p, text)
        if m:
            out.append(m.group(0))
    return out


def detect(text: str, has_item: bool, has_date: bool) -> FollowUpCue | None:
    """Words that mark a follow-up, or None for an ordinary new order."""
    low = " " + re.sub(r"\s+", " ", (text or "").lower()) + " "
    adds, changes, refs, cancels = (_hits(p, low) for p in (ADD_PHRASES, CHANGE_PHRASES, REFERENCE_PHRASES, CANCEL_PHRASES))
    if not (adds or changes or refs):
        # A note with only a new time or date and no item is a change to something already ordered.
        if not has_item and has_date:
            return FollowUpCue("change", "weak", ["date or time only"])
        return None
    if cancels and not adds:
        kind = "cancel"
    elif changes and not adds:
        kind = "change"
    elif adds:
        kind = "add"
    else:
        kind = "add" if has_item else "change"
    strong = (
        bool(refs)
        or kind in ("change", "cancel")
        or any(c.strip().startswith(("add", "aur ek", "ek aur", "one more")) for c in adds)
    )
    # A full new order ("2 kilo cake kal shaam, aur ek box ladoo") says "aur" too: an item with
    # its own date and no pointer back is a new order, unless it says "add" outright.
    if has_item and has_date and not refs and not any(c.strip() == "add" for c in adds):
        return None
    return FollowUpCue(kind, "strong" if strong else "weak", adds + changes + refs)
