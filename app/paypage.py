"""The customer's pay page: an https link that works inside WhatsApp, with a UPI button and a QR code.

WhatsApp does not open upi:// links, so the confirmation message links here instead. The page
shows only what the customer already knows: the items, the day and the amounts.
"""

from __future__ import annotations

from html import escape
from typing import Any

import segno

from .nlp.i18n import t

STYLE = """
@font-face{font-family:Anek;font-weight:100 800;font-stretch:75% 125%;font-display:swap;
 src:url(/static/fonts/anek-latin-latin-wdth-normal.woff2) format("woff2")}
@font-face{font-family:Anek;font-weight:100 800;font-display:swap;
 src:url(/static/fonts/anek-devanagari-devanagari-wght-normal.woff2) format("woff2");
 unicode-range:U+0900-097F,U+1CD0-1CF9,U+200C-200D,U+20A8,U+20B9,U+25CC,U+A830-A839,U+A8E0-A8FF}
@font-face{font-family:Anek;font-weight:100 800;font-display:swap;
 src:url(/static/fonts/anek-kannada-kannada-wght-normal.woff2) format("woff2");
 unicode-range:U+0C80-0CFF,U+1CD0,U+1CD2,U+1CDA,U+1CF2,U+200C-200D,U+20B9,U+25CC}
*{box-sizing:border-box}
body{margin:0;font-family:Anek,system-ui,sans-serif;color:#0f1419;background:#eceee9;font-size:17px;line-height:1.45}
main{max-width:440px;margin:0 auto;padding:1rem}
.board{background:#ffc20e;border:3px solid #0f1419;border-radius:10px;padding:.9rem 1.1rem}
.board h1{margin:0;font-size:2rem;font-weight:800;font-stretch:75%;line-height:1.05}
.board p{margin:.3rem 0 0;font-weight:600}
.card{background:#fff;border:2px solid #0f1419;border-radius:10px;padding:1rem 1.1rem;margin-top:.9rem}
.card ul{margin:0;padding:0;list-style:none}
.card li{padding:.15rem 0}
.due{text-align:center}
.due .label{margin:0;font-weight:700;color:#3c4450}
.due .amount{margin:.1rem 0 .9rem;font-size:3.25rem;font-weight:800;font-stretch:75%;line-height:1;font-variant-numeric:tabular-nums}
.pay{display:block;background:#0b7a3b;color:#fff;text-decoration:none;font-weight:800;font-size:1.25rem;
 border-radius:8px;padding:.95rem 1rem;min-height:48px}
.pay:focus-visible{outline:3px solid #0b3f91;outline-offset:3px}
.qr{margin:1rem auto .2rem;width:220px;height:220px}
.qr svg{width:100%;height:100%}
.hint{color:#596270;font-size:.94rem;margin:.4rem 0 0}
.vpa{font-weight:700;user-select:all;word-break:break-all}
.done{color:#0b7a3b;font-weight:800;font-size:1.3rem;margin:.3rem 0}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
td{padding:.35rem 0;border-top:1px solid #d2d7cf}
tr:first-child td{border-top:0}
td:last-child{text-align:right;font-weight:700}
"""


def _rs(v: float | None) -> str:
    if v is None:
        return "—"
    return f"₹{v:,.0f}" if float(v).is_integer() else f"₹{v:,.2f}"


def render(page: dict[str, Any], lang: str) -> str:
    m = page["money"]
    name = escape(page["business"])
    summary = "".join(f"<li>{escape(line)}</li>" for line in page["summary"] if line.strip())
    if m["due"]:
        label = t({"advance": "pay_advance", "balance": "pay_balance"}.get(m["due_kind"], "pay_full_amount"), lang)
        if page["upi_link"]:
            qr = segno.make(page["upi_link"], error="m").svg_inline(scale=5, border=2, dark="#0f1419", omitsize=True)
            how = (
                f'<a class="pay" href="{escape(page["upi_link"])}">{escape(t("pay_button", lang, amount=_rs(m["due"])))}</a>'
                f'<div class="qr" role="img" aria-label="UPI QR code">{qr}</div>'
                f'<p class="hint">{escape(t("pay_scan", lang))}</p>'
                f'<p class="hint">{escape(t("pay_upi_id", lang))}: <span class="vpa">{escape(page["vpa"] or "")}</span></p>'
            )
        else:
            how = f'<p class="hint">{escape(t("pay_no_upi", lang, name=page["business"]))}</p>'
        due = f'<p class="label">{escape(label)}</p><p class="amount">{_rs(m["due"])}</p>{how}'
    else:
        due = f'<p class="done">{escape(t("pay_done", lang))}</p>'
    rows = ""
    if m["total"] is not None:
        rows = (
            f"<table><tr><td>{escape(t('pay_total', lang))}</td><td>{_rs(m['total'])}</td></tr>"
            f"<tr><td>{escape(t('pay_paid', lang))}</td><td>{_rs(m['paid'])}</td></tr>"
            f"<tr><td>{escape(t('pay_left', lang))}</td><td>{_rs(m['balance'])}</td></tr></table>"
        )
    after = f'<p class="hint">{escape(t("pay_after", lang, name=page["business"]))}</p>' if m["due"] else ""
    return f"""<!doctype html>
<html lang="{"kn" if lang == "kn" else "hi" if lang == "hi" else "en"}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<meta name="referrer" content="no-referrer">
<title>{escape(t("pay_title", lang))} · {name}</title>
<style>{STYLE}</style>
</head>
<body>
<main>
<header class="board"><h1>{name}</h1><p>{escape(t("pay_title", lang))} · #{page["order_id"]}</p></header>
<section class="card"><ul>{summary}</ul></section>
<section class="card due">{due}</section>
{f'<section class="card">{rows}{after}</section>' if rows or after else ""}
</main>
</body>
</html>"""
