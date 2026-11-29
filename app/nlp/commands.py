"""Spoken corrections to an order card: "time shaam 5 baje", "date Saturday nahi, Sunday hai",
"address 12th cross Kuvempunagar", "advance 500", "note eggless".

Nothing changes until the owner says yes: this module only proposes changes
and the read-back sentence ("Time 5:00 PM. Sahi hai?").
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

from .extract import ADDRESS_WORDS, CHECK, MISSING, OK, Field, extract
from .i18n import t
from .tokens import tokenize

_KEYWORDS = {
    "address": ADDRESS_WORDS,
    "notes": {"note", "notes", "likhna", "likh", "write", "message"},
    "item": {"item", "cake", "order", "product"},
    "price": {"price", "rate", "total", "bill"},
    "advance": {"advance", "token"},
}
_PAID = re.compile(r"\b(advance|payment|paisa|paise|amount)\b.*\b(mil gaya|aa gaya|aagaya|received|paid|done|bandide)\b", re.I)


@dataclass
class Proposal:
    changes: dict[str, Field] = field(default_factory=dict)
    mark_paid: bool = False

    @property
    def understood(self) -> bool:
        return bool(self.changes) or self.mark_paid


def _after_keyword(text: str, words: set[str]) -> tuple[str, int, int] | None:
    tokens = tokenize(text)
    for k, tok in enumerate(tokens):
        if tok.norm in words and k + 1 < len(tokens):
            rest = tokens[k + 1 :]
            while rest and rest[0].norm in {"hai", "is", "ko", "change", "karo", "kar", "do", "set", "to", ":"}:
                rest = rest[1:]
            while rest and rest[-1].norm in {"hai", "karo", "kar", "do", "please", "set"}:
                rest = rest[:-1]
            if rest:
                return text[rest[0].start : rest[-1].end], rest[0].start, rest[-1].end
    return None


def parse_command(text: str, today: date) -> Proposal:
    proposal = Proposal()
    if not text or not text.strip():
        return proposal
    if _PAID.search(text):
        proposal.mark_paid = True

    ex = extract(text, today).fields
    for key, f in ex.items():
        if f.status == MISSING or f.value is None or key == "customer_name":
            continue
        f.status = OK if f.status != CHECK or key == "item" else CHECK
        proposal.changes[key] = f

    # Free-text fields take the words after their keyword, even without a place name.
    for key in ("address", "notes"):
        hit = _after_keyword(text, _KEYWORDS[key])
        if hit:
            value, s, e = hit
            if key == "notes":
                proposal.changes[key] = Field([value], value, OK, s, e, source="voice")
            elif key not in proposal.changes or len(value) > len(proposal.changes[key].display):
                proposal.changes[key] = Field(value, value, OK, s, e, source="voice")

    for f in proposal.changes.values():
        f.source = "voice"
        f.reason = "Changed by voice"
    return proposal


def readback(proposal: Proposal, lang: str = "en") -> str:
    if not proposal.understood:
        return t("not_understood", lang)
    parts = [f"{t('field_' + k, lang)}: {f.display}" for k, f in proposal.changes.items()]
    if proposal.mark_paid:
        parts.append(t("advance_received", lang))
    return ". ".join(parts) + ". " + t("is_this_right", lang)
