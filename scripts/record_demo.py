"""Record the backup demo video: python scripts/record_demo.py [--base http://localhost:3000]

Start a fresh app first (demo data on, a UPI ID set), for example:
  DATA_DIR=/tmp/pakka-demo SEED_DEMO_DATA=true uvicorn app.main:app --port 3000

The phone's speech recogniser is stubbed so the recording is repeatable: the "haan" the
owner says is typed in by this script, and the video says so on its first card.
Output: demo/Pakka_Demo.mp4 (needs playwright with Chrome or Chromium, and ffmpeg).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import shutil
import subprocess
import urllib.request
from pathlib import Path

from playwright.async_api import Page, async_playwright

W, H = 390, 844
OUT = Path(__file__).resolve().parent.parent / "demo"

# Repeatable voice: speech synthesis ends at once, recognition "hears" window.__say.
STUB = """
if (window.speechSynthesis) window.speechSynthesis.speak = (u) => setTimeout(() => u.onend && u.onend(), 900);
window.webkitSpeechRecognition = window.SpeechRecognition = class {
  start() { setTimeout(() => { this.onresult && this.onresult({ results: [[{ transcript: window.__say || 'haan' }]] });
                               this.onend && this.onend(); }, 1600); }
  abort() {}
};
"""

CAPTION = """
(text) => {
  let el = document.getElementById('demo-caption');
  if (!el) {
    el = document.createElement('div');
    el.id = 'demo-caption';
    el.style.cssText = 'position:fixed;left:10px;right:10px;top:10px;z-index:9999;background:#0f1419;color:#ffc20e;' +
      'font:700 17px Anek,system-ui,sans-serif;padding:11px 14px;border-radius:8px;border:2px solid #ffc20e;' +
      'line-height:1.3;text-align:left';
    document.body.appendChild(el);
  }
  el.textContent = text;
  el.style.display = text ? 'block' : 'none';
}
"""


async def cap(pg: Page, text: str, ms: int = 2600) -> None:
    await pg.evaluate(CAPTION, text)
    await pg.wait_for_timeout(ms)


def post(base: str, path: str, body: dict | None = None, method: str = "POST") -> dict:
    req = urllib.request.Request(
        base + path,
        data=json.dumps(body or {}).encode(),
        method=method,
        headers={"content-type": "application/json"},
    )
    return json.load(urllib.request.urlopen(req))


async def record(base: str) -> Path:
    post(base, "/api/settings", {"business_name": "Riya Bakes", "upi_vpa": "riyabakes@okaxis", "language": "hi"}, "PUT")
    raw = OUT / "raw"
    shutil.rmtree(raw, ignore_errors=True)
    async with async_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        b = await p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else await p.chromium.launch()
        ctx = await b.new_context(
            viewport={"width": W, "height": H}, record_video_dir=str(raw), record_video_size={"width": W, "height": H}
        )
        await ctx.add_init_script(STUB)
        pg = await ctx.new_page()

        await pg.goto(base + "/#/")
        await pg.wait_for_timeout(1200)
        await cap(
            pg,
            "Pakka: a customer's WhatsApp voice note becomes an order. Screen recording; the owner's voice is simulated.",
            3600,
        )

        # The order card, from a note with a self-correction
        await pg.goto(base + "/#/orders/1")
        await pg.wait_for_timeout(1000)
        await cap(pg, "Ramesh said “do kilo, nahi nahi, dedh kilo”. Pakka kept 1.5 kg.", 2600)
        await pg.locator(".facts li").nth(1).locator("button").click()
        await cap(pg, "Tap any detail to see (and, for a voice note, hear) the customer's own words.", 3000)
        await cap(pg, "The time was never said, so it is marked missing. Pakka never guesses.", 2800)

        # Fix by voice, confirmed by a spoken "haan"
        fix = pg.locator(".voice-input").nth(0)
        await fix.scroll_into_view_if_needed()
        await cap(pg, "Owner: “time shaam 5 baje”", 1200)
        await fix.type("time shaam 5 baje", delay=45)
        await pg.evaluate("window.__say = 'haan ji, sahi hai'")
        await fix.locator("xpath=ancestor::form[1]").locator("button[type=submit]").click()
        await cap(pg, "Pakka reads it back and listens. The owner just says “haan”.", 4200)
        await cap(pg, "Saved: 5:00 PM.", 1800)

        # Confirm and send, with a pay link that works inside WhatsApp
        reply = pg.locator(".voice-input").nth(1)
        await reply.scroll_into_view_if_needed()
        await reply.type("Haan ji, ho jayega", delay=40)
        await reply.locator("xpath=ancestor::form[1]").locator("button[type=submit]").click()
        await pg.wait_for_timeout(1200)
        await pg.locator("pre.message").scroll_into_view_if_needed()
        await cap(pg, "Order pakka. The WhatsApp reply is ready, with an https pay link.", 3400)
        link = post(base, "/api/orders/1/pay-link")["url"]
        await pg.goto(link)
        await pg.wait_for_timeout(900)
        await cap(pg, "The customer taps it: a UPI button, a QR code, the amount due. No phone or address shown.", 3600)
        await pg.evaluate("window.scrollTo({top: 400, behavior: 'smooth'})")
        await pg.wait_for_timeout(1500)

        # A follow-up note updates the open order
        await pg.goto(base + "/#/new")
        await pg.wait_for_timeout(900)
        await cap(pg, "An hour later Kavya sends another note.", 1600)
        note = pg.locator(".voice-input").first
        await note.type("Kavya ka order: aur ek chhota cake bhi add kar do, 300 ka", delay=30)
        await note.locator("xpath=ancestor::form[1]").locator("button[type=submit]").click()
        await pg.wait_for_timeout(1300)
        await cap(pg, "Not a new order: Pakka spots the follow-up and suggests Kavya's open order.", 3200)
        await pg.evaluate("window.__say = 'haan'")
        await pg.locator(".fu-target").first.click()
        await cap(pg, "Read back, then a spoken “haan”…", 4000)
        await pg.wait_for_timeout(800)
        await cap(pg, "…and the cake is added to the same order. Its words stay on the order to check.", 3600)
        await pg.locator(".fu-notes").scroll_into_view_if_needed()
        await cap(pg, "Pakka: voice note aaya, order pakka.", 2600)
        await ctx.close()
        await b.close()
    video = next(raw.glob("*.webm"))
    out = OUT / "Pakka_Demo.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)],
        check=True,
    )  # fmt: skip
    shutil.rmtree(raw, ignore_errors=True)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:3000")
    args = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    print(asyncio.run(record(args.base.rstrip("/"))))


if __name__ == "__main__":
    main()
