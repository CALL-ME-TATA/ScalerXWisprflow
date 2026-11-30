"""Accuracy harness: how often does Pakka get each order detail right?

Two modes:

  python -m eval.run                 # text: the scripts as typed (extraction only)
  python -m eval.run --audio DIR     # audio: recordings named <id>.ogg/.m4a/.wav/... in DIR,
                                     # transcribed by every engine that has a key

The audio mode reports per-field accuracy for each engine on the same recordings
(Wispr Flow vs Sarvam), word error rate against the script, and the cross-check
catch rate: of the numbers the main engine got wrong, how many the second engine
flagged as "check". Results are written to eval/results.md.

Scripts live in eval/scripts.jsonl, one per line: id, lang, tags, text and the gold
fields. Dates are relative to the reference day below (a Monday), whatever today is.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))

from app import audio  # noqa: E402
from app.asr import transcribe_with  # noqa: E402
from app.config import Settings  # noqa: E402
from app.nlp.extract import MISSING, Extraction, extract, merge_cross_check  # noqa: E402

REFERENCE_DAY = date(2026, 12, 7)  # Monday 7 Dec 2026: "kal" is 8 Dec, "Saturday" is 12 Dec
FIELDS = ["item", "quantity", "price", "advance", "delivery_date", "delivery_time", "address"]
AUDIO_EXT = (".ogg", ".opus", ".m4a", ".mp3", ".wav", ".webm", ".aac", ".amr")


# ---------------------------------------------------------------- comparing
def _words(s: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", (s or "").lower())


def _item_match(gold: str, pred: str) -> bool:
    g, p = set(_words(gold)), set(_words(pred))
    if not g or not p:
        return False
    # "cupcakes" vs "cupcake", "blouses" vs "blouse"
    g = {w.rstrip("s") for w in g}
    p = {w.rstrip("s") for w in p}
    return len(g & p) / len(g) >= 0.5


MEASURES = {"kg", "g", "l", "ml"}


def _canon(q: dict[str, Any]) -> tuple[float, str]:
    """2 dozen = 24 pcs; "5 tiffin" counts pieces like "5 pcs"."""
    amount, unit = float(q.get("amount", -1)), str(q.get("unit") or "pcs").lower()
    if unit == "dozen":
        return amount * 12, "pcs"
    return amount, unit if unit in MEASURES else "pcs"


def _qty_eq(a: Any, b: Any) -> bool:
    if not (isinstance(a, dict) and isinstance(b, dict)):
        return False
    (x, u), (y, v) = _canon(a), _canon(b)
    return abs(x - y) < 1e-6 and u == v


def same(field: str, gold: Any, pred: Any) -> bool:
    if pred is None:
        return False
    if field == "item":
        golds = gold if isinstance(gold, list) else [gold]
        preds = pred if isinstance(pred, list) else [pred]
        return len(golds) == len(preds) and all(any(_item_match(g, p) for p in preds) for g in golds)
    if field == "quantity":
        golds = gold if isinstance(gold, list) else [gold]
        preds = pred if isinstance(pred, list) else [pred]
        left = list(preds)
        for g in golds:
            hit = next((p for p in left if _qty_eq(g, p)), None)
            if hit is None:
                return False
            left.remove(hit)
        return not left
    if field in ("price", "advance"):
        try:
            return abs(float(gold) - float(pred)) < 0.5
        except (TypeError, ValueError):
            return False
    if field == "address":
        g, p = set(_words(gold)), set(_words(str(pred)))
        return bool(g) and g <= p and len(p - g) <= 3
    return str(gold) == str(pred)


def score(ex: Extraction, gold: dict[str, Any]) -> dict[str, str]:
    """Outcome per field: correct | wrong_flagged | wrong_silent | missed | extra | absent."""
    out: dict[str, str] = {}
    for f in FIELDS:
        fld = ex.fields.get(f)
        said = fld is not None and fld.status != MISSING and fld.value is not None
        g = gold.get(f)
        if g is None:
            out[f] = "extra" if said else "absent"
        elif not said:
            out[f] = "missed"
        elif same(f, g, fld.value):
            out[f] = "correct"
        else:
            out[f] = "wrong_flagged" if fld.status != "ok" else "wrong_silent"
    return out


def wer(ref: str, hyp: str) -> float:
    r, h = _words(ref), _words(hyp)
    d = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        prev, d[0] = d[0], i
        for j in range(1, len(h) + 1):
            cur = min(d[j] + 1, d[j - 1] + 1, prev + (r[i - 1] != h[j - 1]))
            prev, d[j] = d[j], cur
    return d[len(h)] / max(len(r), 1)


# ---------------------------------------------------------------- tables
def field_table(outcomes: list[dict[str, str]]) -> list[dict[str, Any]]:
    rows = []
    for f in FIELDS:
        c = defaultdict(int)
        for o in outcomes:
            c[o[f]] += 1
        said = c["correct"] + c["wrong_flagged"] + c["wrong_silent"] + c["missed"]
        rows.append(
            {
                "field": f,
                "said": said,
                "correct": c["correct"],
                "accuracy": c["correct"] / said if said else None,
                "flagged": c["wrong_flagged"],
                "silent": c["wrong_silent"],
                "missed": c["missed"],
                "extra": c["extra"],
            }
        )
    tot = {k: sum(r[k] for r in rows) for k in ("said", "correct", "flagged", "silent", "missed", "extra")}
    rows.append({"field": "**all**", **tot, "accuracy": tot["correct"] / tot["said"] if tot["said"] else None})
    return rows


def md_table(rows: list[dict[str, Any]]) -> str:
    head = "| Field | Said | Right | Accuracy | Wrong, flagged | Wrong, not flagged | Missed | Made up |\n|---|---|---|---|---|---|---|---|\n"
    body = ""
    for r in rows:
        acc = f"{r['accuracy'] * 100:.0f}%" if r["accuracy"] is not None else "–"
        body += f"| {r['field']} | {r['said']} | {r['correct']} | {acc} | {r['flagged']} | {r['silent']} | {r['missed']} | {r['extra']} |\n"
    return head + body


def failures(scripts: list[dict[str, Any]], outcomes: list[dict[str, str]], exs: list[Extraction]) -> str:
    lines = []
    for s, o, ex in zip(scripts, outcomes, exs, strict=True):
        bad = [f for f in FIELDS if o[f] not in ("correct", "absent")]
        for f in bad:
            fld = ex.fields.get(f)
            got = fld.display if fld and fld.status != MISSING else "–"
            lines.append(f"| {s['id']} | {f} | {o[f]} | {json.dumps(s['gold'].get(f), ensure_ascii=False)} | {got} |")
    if not lines:
        return "No failures.\n"
    return "| Script | Field | Outcome | Expected | Got |\n|---|---|---|---|---|\n" + "\n".join(lines) + "\n"


# ---------------------------------------------------------------- runs
def load(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def run_text(scripts: list[dict[str, Any]], title: str) -> tuple[str, dict[str, Any]]:
    exs = [extract(s["text"], REFERENCE_DAY) for s in scripts]
    outcomes = [score(ex, s["gold"]) for ex, s in zip(exs, scripts, strict=True)]
    by_lang: dict[str, list[dict[str, str]]] = defaultdict(list)
    for s, o in zip(scripts, outcomes, strict=True):
        by_lang[s["lang"]].append(o)
    table = field_table(outcomes)
    md = f"## {title}\n\n" + md_table(table)
    md += "\n| Language | Scripts | Field accuracy |\n|---|---|---|\n"
    for lang, os_ in sorted(by_lang.items()):
        t = field_table(os_)[-1]
        md += f"| {lang} | {len(os_)} | {t['accuracy'] * 100:.0f}% |\n"
    md += "\n<details><summary>Every miss</summary>\n\n" + failures(scripts, outcomes, exs) + "\n</details>\n"
    return md, {"all": table[-1]}


def run_audio(scripts: list[dict[str, Any]], folder: Path, settings: Settings, lang: str) -> str:
    by_id = {s["id"]: s for s in scripts}
    files = sorted(p for p in folder.iterdir() if p.suffix.lower() in AUDIO_EXT and p.stem in by_id)
    if not files:
        return f"## Audio\n\nNo recordings in `{folder}` named after a script id (for example `h01.ogg`).\n"
    engines = [e for e, ok in (("wispr", settings.wispr_enabled), ("sarvam", settings.sarvam_enabled)) if ok]
    if not engines:
        return "## Audio\n\nNo speech key set: add WISPR_API_KEY and, to compare, SARVAM_API_KEY.\n"
    tmp = ROOT / ".tmp"
    tmp.mkdir(exist_ok=True)
    per_engine: dict[str, dict[str, list[Any]]] = {e: {"outcomes": [], "exs": [], "wer": [], "scripts": []} for e in engines}
    caught = wrong = false_alarm = right = 0
    for f in files:
        s = by_id[f.stem]
        wav = tmp / f"{f.stem}.wav"
        audio.convert_to_wav(f, wav, settings.max_audio_seconds)
        info = audio.analyse(wav)
        exs: dict[str, Extraction] = {}
        for e in engines:
            try:
                tr = transcribe_with(e, settings, wav, info, lang, [])
            except Exception as exc:  # noqa: BLE001 - one failed call should not stop the run
                print(f"{f.name}: {e} failed: {exc}", file=sys.stderr)
                continue
            ex = extract(tr.text, REFERENCE_DAY)
            exs[e] = ex
            d = per_engine[e]
            d["outcomes"].append(score(ex, s["gold"]))
            d["exs"].append(ex)
            d["wer"].append(wer(s["text"], tr.text))
            d["scripts"].append(s)
            print(f"{f.name} [{e}] {tr.text}", file=sys.stderr)
        # cross-check: main engine first, the other as second ear
        if len(exs) == 2:
            main, second = exs[engines[0]], exs[engines[1]]
            before = score(main, s["gold"])
            checked = merge_cross_check(Extraction(fields={k: type(v)(**asdict(v)) for k, v in main.fields.items()}), second)
            after = score(checked, s["gold"])
            for k in ("quantity", "price", "advance", "delivery_date", "delivery_time"):
                if before[k] == "wrong_silent":
                    wrong += 1
                    caught += after[k] == "wrong_flagged"
                elif before[k] == "correct":
                    right += 1
                    false_alarm += checked.fields[k].status != "ok"
    md = f"## Audio: {len(files)} recordings\n\n"
    md += "| Engine | Recordings | Word error rate | Field accuracy | Wrong, not flagged |\n|---|---|---|---|---|\n"
    for e in engines:
        d = per_engine[e]
        if not d["outcomes"]:
            continue
        t = field_table(d["outcomes"])[-1]
        md += f"| {e} | {len(d['outcomes'])} | {sum(d['wer']) / len(d['wer']) * 100:.0f}% | {t['accuracy'] * 100:.0f}% | {t['silent']} |\n"
    md += '\nWord error rate counts "2" against "do" as an error, so it overstates mistakes that do not change the order.\n'
    for e in engines:
        d = per_engine[e]
        if d["outcomes"]:
            md += f"\n### {e}\n\n" + md_table(field_table(d["outcomes"]))
            md += (
                "\n<details><summary>Every miss</summary>\n\n"
                + failures(d["scripts"], d["outcomes"], d["exs"])
                + "\n</details>\n"
            )
    if wrong or right:
        md += (
            f"\n### Cross-check ({engines[0]} checked by {engines[1]})\n\n"
            f"Numbers, dates and times the main engine got wrong without a flag: {wrong}. "
            f"Flagged by the second engine: {caught} ({caught / wrong * 100:.0f}%).\n"
            if wrong
            else ""
        )
        if right:
            md += f"False alarms on right values: {false_alarm} of {right} ({false_alarm / right * 100:.0f}%).\n"
    return md


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scripts", type=Path, default=ROOT / "scripts.jsonl")
    ap.add_argument("--heldout", type=Path, default=ROOT / "heldout.jsonl", help="scripts never used to tune the rules")
    ap.add_argument("--audio", type=Path, help="folder of recordings named <script id>.<ext>")
    ap.add_argument("--lang", default="hi", help="app language sent to the engines: hi, kn or en")
    ap.add_argument("--out", type=Path, default=ROOT / "results.md")
    args = ap.parse_args()
    scripts = load(args.scripts)
    md = "# Pakka accuracy\n\n"
    md += (
        f"Scripts: `{args.scripts.name}` ({len(scripts)} role-played orders: home bakers, tiffin services, tailors; "
        "Hinglish, Kannada-English and English). Reference day: Monday 7 Dec 2026.\n\n"
        "*Accuracy* is right values over details the customer said. *Wrong, flagged* means Pakka showed the value as "
        '"check"; *wrong, not flagged* is the number that matters most, because nobody is warned. *Made up* counts '
        "details filled in that the customer never said.\n\n"
    )
    text_md, _ = run_text(scripts, f"Typed, development set: {len(scripts)} scripts (the rules were tuned on these)")
    md += text_md
    if args.heldout and args.heldout.exists():
        held = load(args.heldout)
        held_md, _ = run_text(held, f"Typed, held-out set: {len(held)} scripts (`{args.heldout.name}`)")
        md += "\n" + held_md
    if args.audio:
        settings = Settings(data_dir=ROOT / ".tmp" / "data")
        md += "\n" + run_audio(scripts, args.audio, settings, args.lang)
    args.out.write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
