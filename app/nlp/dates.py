"""Relative and explicit dates and times in Hinglish, Kannada-English and English.

"kal" is read as tomorrow: orders are about the future. Weekday names resolve
to the next such day after today. Times use day-part words ("shaam 5 baje")
and fall back to business-hours defaults when no day part is said.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, time, timedelta

from .numbers import parse_number
from .tokens import Token

RELATIVE_DAYS: dict[str, int] = {
    "aaj": 0,
    "today": 0,
    "ivattu": 0,
    "ಇವತ್ತು": 0,
    "आज": 0,
    "tonight": 0,
    "kal": 1,
    "tomorrow": 1,
    "naale": 1,
    "nale": 1,
    "ನಾಳೆ": 1,
    "कल": 1,
    "parso": 2,
    "naadiddu": 2,
    "ನಾಡಿದ್ದು": 2,
    "परसों": 2,
    "परसो": 2,
}

WEEKDAYS: dict[str, int] = {
    "monday": 0,
    "mon": 0,
    "somvar": 0,
    "somwar": 0,
    "somavara": 0,
    "सोमवार": 0,
    "ಸೋಮವಾರ": 0,
    "tuesday": 1,
    "tue": 1,
    "tues": 1,
    "mangalvar": 1,
    "mangalwar": 1,
    "mangalavara": 1,
    "मंगलवार": 1,
    "ಮಂಗಳವಾರ": 1,
    "wednesday": 2,
    "wed": 2,
    "budhvar": 2,
    "budhwar": 2,
    "budhavara": 2,
    "बुधवार": 2,
    "ಬುಧವಾರ": 2,
    "thursday": 3,
    "thu": 3,
    "thurs": 3,
    "guruvar": 3,
    "guruwar": 3,
    "guruvara": 3,
    "brihaspativar": 3,
    "गुरुवार": 3,
    "ಗುರುವಾರ": 3,
    "friday": 4,
    "fri": 4,
    "shukravar": 4,
    "shukrawar": 4,
    "shukravara": 4,
    "शुक्रवार": 4,
    "ಶುಕ್ರವಾರ": 4,
    "saturday": 5,
    "sat": 5,
    "shanivar": 5,
    "shaniwar": 5,
    "shanivara": 5,
    "शनिवार": 5,
    "ಶನಿವಾರ": 5,
    "sunday": 6,
    "sun": 6,
    "ravivar": 6,
    "raviwar": 6,
    "itvaar": 6,
    "itwar": 6,
    "ravivara": 6,
    "bhanuvara": 6,
    "रविवार": 6,
    "ಭಾನುವಾರ": 6,
    # Kannada as often typed or transcribed, with a long "aa"
    "somavaara": 0,
    "mangalavaara": 1,
    "budhavaara": 2,
    "guruvaara": 3,
    "shukravaara": 4,
    "shanivaara": 5,
    "ravivaara": 6,
    "bhanuvaara": 6,
}

MONTHS: dict[str, int] = {
    "january": 1,
    "jan": 1,
    "february": 2,
    "feb": 2,
    "march": 3,
    "mar": 3,
    "april": 4,
    "apr": 4,
    "may": 5,
    "june": 6,
    "jun": 6,
    "july": 7,
    "jul": 7,
    "august": 8,
    "aug": 8,
    "september": 9,
    "sep": 9,
    "sept": 9,
    "october": 10,
    "oct": 10,
    "november": 11,
    "nov": 11,
    "december": 12,
    "dec": 12,
}

ORDINAL_SUFFIX = {"st", "nd", "rd", "th"}
DATE_WORDS = {"tarikh", "date", "taarik", "tareekh", "taarikh", "tareek", "tareeku", "tarikhu", "dinanka"}
# "12th cross", "2nd stage", "4th main" are addresses, not dates.
PLACE_NOUNS = {
    "cross",
    "main",
    "stage",
    "block",
    "road",
    "floor",
    "phase",
    "sector",
    "street",
    "lane",
    "avenue",
    "layout",
    "ward",
    "house",
    "flat",
    "door",
}

TIME_WORDS = {"baje", "o'clock", "oclock", "gante", "ghante", "gantege", "ಗಂಟೆ", "ಗಂಟೆಗೆ", "बजे"}
AM_WORDS = {"am", "subah", "morning", "savere", "beligge", "belagge", "सुबह", "ಬೆಳಿಗ್ಗೆ"}
PM_WORDS = {
    "pm",
    "shaam",
    "evening",
    "sanje",
    "saanje",
    "ಸಂಜೆ",
    "शाम",
    "raat",
    "night",
    "tonight",
    "afternoon",
    "ratri",
    "raatri",
    "रात",
    "ರಾತ್ರಿ",
    "dopahar",
    "dupahar",
    "afternoon",
    "madhyahna",
    "दोपहर",
    "ಮಧ್ಯಾಹ್ನ",
}
NIGHT_WORDS = {"raat", "night", "ratri", "raatri", "रात", "ರಾತ್ರಿ"}


@dataclass(frozen=True)
class DateHit:
    value: date
    i: int  # first token index
    j: int  # one past the last token index


@dataclass(frozen=True)
class TimeHit:
    value: time
    i: int
    j: int


def next_weekday(today: date, weekday: int) -> date:
    days = (weekday - today.weekday()) % 7
    return today + timedelta(days=days or 7)


def _day_of_month(today: date, day: int, month: int | None) -> date | None:
    try:
        if month:
            d = date(today.year, month, day)
            return d if d >= today else date(today.year + 1, month, day)
        d = date(today.year, today.month, day)
        if d >= today:
            return d
        m = today.month % 12 + 1
        y = today.year + (1 if today.month == 12 else 0)
        return date(y, m, day)
    except ValueError:
        return None


def find_dates(tokens: list[Token], today: date) -> list[DateHit]:
    hits: list[DateHit] = []
    n = len(tokens)
    i = 0
    while i < n:
        norm = tokens[i].norm
        # "day after tomorrow"
        if norm == "day" and i + 2 < n and tokens[i + 1].norm == "after" and tokens[i + 2].norm == "tomorrow":
            hits.append(DateHit(today + timedelta(days=2), i, i + 3))
            i += 3
            continue
        if norm in RELATIVE_DAYS:
            hits.append(DateHit(today + timedelta(days=RELATIVE_DAYS[norm]), i, i + 1))
            i += 1
            continue
        if norm in WEEKDAYS:
            # "sat" / "sun" / "mar" are only dates when not ordinary words; keep short forms
            # only when capitalised in the source.
            if len(norm) <= 3 and not tokens[i].text[:1].isupper():
                i += 1
                continue
            hits.append(DateHit(next_weekday(today, WEEKDAYS[norm]), i, i + 1))
            i += 1
            continue
        # Month name then day: "December 15"
        if norm in MONTHS and i + 1 < n and tokens[i + 1].norm.isdigit():
            d = _day_of_month(today, int(tokens[i + 1].norm), MONTHS[norm])
            if d:
                j = i + 2
                if j < n and tokens[j].norm in ORDINAL_SUFFIX:
                    j += 1
                hits.append(DateHit(d, i, j))
                i = j
                continue
        # Day then month / ordinal / "tarikh": "15 December", "15th", "5 tarikh", "15/12"
        if norm.isdigit() and 1 <= int(norm) <= 31:
            j = i + 1
            month = None
            matched = False
            if j < n and tokens[j].norm in ORDINAL_SUFFIX:
                j += 1
                matched = True
            if j < n and tokens[j].norm in PLACE_NOUNS:
                i = j + 1
                continue
            if j < n and tokens[j].norm in MONTHS:
                month = MONTHS[tokens[j].norm]
                j += 1
                matched = True
            elif j < n and tokens[j].norm in DATE_WORDS:
                j += 1
                matched = True
            if matched:
                d = _day_of_month(today, int(norm), month)
                if d:
                    hits.append(DateHit(d, i, j))
                    i = j
                    continue
        i += 1
    return hits


def _has_word(tokens: list[Token], i: int, j: int, words: set[str]) -> str | None:
    for k in range(max(0, i), min(len(tokens), j)):
        if tokens[k].norm in words:
            return tokens[k].norm
    return None


def find_times(tokens: list[Token]) -> list[TimeHit]:
    hits: list[TimeHit] = []
    n = len(tokens)
    i = 0
    while i < n:
        tok = tokens[i]
        # "5:30" style
        if ":" in tok.norm and tok.norm.replace(":", "").isdigit():
            hh, _, mm = tok.norm.partition(":")
            j = i + 1
            if j < n and (tokens[j].norm in AM_WORDS | PM_WORDS | TIME_WORDS):
                j += 1
            t = _make_time(float(hh) + int(mm[:2] or 0) / 60, tokens, i, j)
            if t:
                hits.append(TimeHit(t, i, j))
            i = j
            continue
        parsed = parse_number(tokens, i)
        if parsed:
            value, j = parsed
            if j < n and tokens[j].norm in (TIME_WORDS | {"am", "pm"}):
                j += 1
                if j < n and tokens[j].norm in {"am", "pm"}:
                    j += 1
                t = _make_time(value, tokens, i, j)
                if t:
                    # Pull a day-part word just before into the span ("shaam 5 baje").
                    start = i - 1 if i > 0 and tokens[i - 1].norm in AM_WORDS | PM_WORDS else i
                    hits.append(TimeHit(t, start, j))
                i = j
                continue
            # "9 tonight", "9 in the night", "8 at night": a bare hour, then the part of day
            k = j
            while k < n and k - j < 2 and tokens[k].norm in {"in", "the", "at", "ko", "ke", "me", "mein"}:
                k += 1
            # digits only: "kar do. Shaam 5 baje" must not read "do" (two) as 2 pm
            if 1 <= value <= 12 and tokens[i].text.isdigit() and k < n and tokens[k].norm in AM_WORDS | PM_WORDS:
                t = _make_time(value, tokens, i, k + 1)
                if t:
                    hits.append(TimeHit(t, i, k + 1))
                    i = k + 1
                    continue
            # "evening 7", "shaam 6": a day-part word then a bare hour at the end of a phrase
            if (
                i > 0
                and tokens[i - 1].norm in AM_WORDS | PM_WORDS
                and 1 <= value <= 12
                and (j == n or tokens[j].norm in {"tak", "pe", "par", "ko", "ke", "ge", "and", "aur", "at"})
            ):
                t = _make_time(value, tokens, i, j)
                if t:
                    hits.append(TimeHit(t, i - 1, j))
            i = max(j, i + 1)
            continue
        i += 1
    return hits


def explicit_period(tokens: list[Token], i: int, j: int) -> bool:
    """True when "subah", "shaam", "am", "pm" etc. is said next to a time."""
    return bool(_has_word(tokens, i - 2, j + 2, AM_WORDS) or _has_word(tokens, i - 2, j + 2, PM_WORDS))


def _make_time(value: float, tokens: list[Token], i: int, j: int) -> time | None:
    if value <= 0 or value >= 24:
        return None
    hour = int(value)
    minute = int(round((value - hour) * 60))
    if minute == 60:
        hour, minute = hour + 1, 0
    am = _has_word(tokens, i - 2, j + 2, AM_WORDS)
    pm = _has_word(tokens, i - 2, j + 2, PM_WORDS)
    if hour < 12:
        if pm:
            hour += 12
        elif not am and 1 <= hour <= 6:
            hour += 12  # deliveries at "5 baje" mean 5 pm unless morning is said
    if hour == 24:
        hour = 12
    try:
        return time(hour % 24, minute)
    except ValueError:
        return None


def format_date(d: date, today: date | None = None) -> str:
    label = d.strftime("%a, %d %b").replace(" 0", " ")
    if today:
        if d == today:
            return f"Today ({label})"
        if d == today + timedelta(days=1):
            return f"Tomorrow ({label})"
    return label


def format_time(t: time) -> str:
    h = t.hour % 12 or 12
    suffix = "AM" if t.hour < 12 else "PM"
    return f"{h}:{t.minute:02d} {suffix}"
