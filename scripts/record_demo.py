"""Record the demo video: landscape 1920x1080, about two minutes, with voices.

    python scripts/record_demo.py --base http://localhost:3000

Start a fresh app first (demo data on; any WISPR_API_KEY value so the audio buttons show as on):
    DATA_DIR=/tmp/pakka-demo SEED_DEMO_DATA=true WISPR_API_KEY=demo uvicorn app.main:app --port 3000

The real app runs in a phone frame on the right; the left side says what is happening and
shows every spoken line as a subtitle. Voices are made with the open Kokoro text-to-speech
model (kokoro-onnx; model files from its GitHub releases, path in --voices-dir), and the
video says so. The phone's speech recogniser is stubbed so the owner's spoken answers line
up with the audio. Output: demo/Pakka_Demo.mp4 (needs playwright with Chromium, and ffmpeg).
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import shutil
import subprocess
import time
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import soundfile as sf
from playwright.async_api import Frame, Page, Route, async_playwright

W, H = 1920, 1080
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "demo"
WORK = OUT / ".work"

# ---------------------------------------------------------------- the spoken lines
# voice ids are Kokoro voices: af_heart narrates in English; Hindi voices play the people.
NARRATOR = ("af_heart", "en-us", 1.0)
RAMESH = ("hm_omega", "hi", 0.95)  # customer
KAVYA = ("hf_alpha", "hi", 0.95)  # customer
OWNER = ("hf_beta", "hi", 0.95)  # Riya, who runs the bakery
PAKKA = ("hm_psi", "hi", 0.95)  # the app reading back


@dataclass
class Line:
    voice: tuple[str, str, float]
    text: str  # what is synthesised
    sub: str  # subtitle as shown
    gloss: str = ""  # English meaning for Hinglish lines
    who: str = ""


LINES = {
    "n_intro": Line(NARRATOR, "In India, home bakers, tiffin services and tailors take their orders as WhatsApp voice notes. "
                    "Every note has to be replayed, written down and confirmed by hand. Pakka does that work for them.",
                    "Home bakers, tiffin services and tailors take orders as WhatsApp voice notes. Every note is replayed, "
                    "written down and confirmed by hand. Pakka does that work for them."),
    "c_ramesh": Line(RAMESH, "भैया, शनिवार को दो किलो चॉकलेट केक चाहिए, नहीं नहीं, डेढ़ किलो। एड्रेस वही कुवेम्पुनगर वाला, "
                     "एडवांस पाँच सौ कर दूँगा। ऊपर हैप्पी बर्थडे रिया लिखना, एगलेस।",
                     "Bhaiya, Saturday ko do kilo chocolate cake chahiye, nahi nahi, dedh kilo. Address wahi Kuvempunagar wala, "
                     "advance 500 kar dunga. Upar Happy Birthday Riya likhna, eggless.",
                     "Saturday, 2 kg chocolate cake. No, no, 1.5 kg. Same Kuvempunagar address, ₹500 advance. "
                     "Write “Happy Birthday Riya” on top, eggless.", "Ramesh, a customer"),
    "n_share": Line(NARRATOR, "Riya shares the note to Pakka. Wispr Flow transcribes it, and Pakka turns it into an order card.",
                    "Riya shares the note to Pakka. Wispr Flow transcribes it, and Pakka turns it into an order card."),
    "n_correct": Line(NARRATOR, "Ramesh changed his mind mid sentence, from two kilos to one and a half. Pakka kept the correction. "
                      "Tap any detail to see the exact words he used.",
                      "Ramesh changed his mind mid-sentence: 2 kg, then 1.5 kg. Pakka kept the correction. "
                      "Tap any detail to see the exact words he used."),
    "n_missing": Line(NARRATOR, "He never said a time, so Pakka marks it missing. It never guesses.",
                      "He never said a time, so Pakka marks it missing. It never guesses."),
    "n_fix": Line(NARRATOR, "Riya fixes it by voice.", "Riya fixes it by voice."),
    "o_time": Line(OWNER, "टाइम शाम पाँच बजे।", "Time shaam 5 baje.", "Make the time 5 in the evening.", "Riya, the owner"),
    "p_time": Line(PAKKA, "टाइम, शाम पाँच बजे। सही है?", "Time: 5:00 PM. Sahi hai?", "Time: 5 PM. Is that right?", "Pakka"),
    "o_yes": Line(OWNER, "हाँ जी, सही है।", "Haan ji, sahi hai.", "Yes, that's right.", "Riya, the owner"),
    "n_saved": Line(NARRATOR, "Pakka reads every change back and waits for a spoken yes. Saved: five P M.",
                    "Pakka reads every change back and waits for a spoken yes. Saved: 5 PM."),
    "n_reply": Line(NARRATOR, "Now she confirms the order with a voice reply.", "Now she confirms the order with a voice reply."),
    "o_reply": Line(OWNER, "हाँ जी, हो जाएगा, शनिवार को डिलीवर कर देंगे।", "Haan ji, ho jayega, Saturday ko deliver kar denge.",
                    "Yes, it'll be done. We'll deliver on Saturday.", "Riya, the owner"),
    "n_message": Line(NARRATOR, "Pakka writes a clean WhatsApp confirmation, with the order summary and a pay link.",
                      "Pakka writes a clean WhatsApp confirmation, with the order summary and a pay link."),
    "n_pay": Line(NARRATOR, "WhatsApp can't open UPI links, so the customer gets a pay page: a UPI button, a QR code and the "
                  "amount due. No phone number or address is shown.",
                  "WhatsApp can't open UPI links, so the customer gets a pay page: a UPI button, a QR code and the amount due. "
                  "No phone number or address is shown."),
    "n_later": Line(NARRATOR, "An hour later, Kavya sends another note.", "An hour later, Kavya sends another note."),
    "c_kavya": Line(KAVYA, "काव्या का ऑर्डर। और एक छोटा केक भी ऐड कर दो, तीन सौ का।",
                    "Kavya ka order: aur ek chhota cake bhi add kar do, 300 ka.",
                    "Kavya's order: add one small cake too, for ₹300.", "Kavya, a customer"),
    "n_update": Line(NARRATOR, "Pakka sees this is an update, not a new order, and suggests Kavya's open order.",
                     "Pakka sees this is an update, not a new order, and suggests Kavya's open order."),
    "p_add": Line(PAKKA, "काव्या के ऑर्डर में जोड़ूँ, एक छोटा केक। सही है?", "Kavya ke order mein jodun: 1 chhota cake. Sahi hai?",
                  "Add 1 small cake to Kavya's order. Is that right?", "Pakka"),
    "o_haan": Line(OWNER, "हाँ।", "Haan.", "Yes.", "Riya, the owner"),
    "n_joined": Line(NARRATOR, "One spoken yes, and the cake joins the same order. Kavya's words stay on it, so nothing is lost.",
                     "One spoken yes, and the cake joins the same order. Kavya's words stay on it, so nothing is lost."),
    "n_ask": Line(NARRATOR, "Riya can also just ask.", "Riya can also just ask."),
    "o_ask": Line(OWNER, "किसका पेमेंट बाकी है?", "Kiska payment baaki hai?", "Whose payment is still due?", "Riya, the owner"),
    "p_ask": Line(PAKKA, "एक ऑर्डर का एडवांस बाकी है, टोटल पाँच सौ रुपये।", "1 order ka advance baaki hai, total ₹500.",
                  "One order's advance is due: ₹500 in total.", "Pakka"),
    "n_end": Line(NARRATOR, "Pakka. Built on Wispr Flow, by team Dancing Burgers.", "Pakka. Built on Wispr Flow, by team Dancing Burgers."),
    "p_end": Line(PAKKA, "वॉइस नोट आया, ऑर्डर पक्का।", "Voice note aaya, order pakka.", "Voice note in, order confirmed.", "Pakka"),
}  # fmt: skip


HINDI_PAKKA = "pˈʌkːɑː"  # पक्का, as the Hindi voices say it


def synthesise(voices_dir: Path) -> dict[str, tuple[Path, float]]:
    """One wav per line, cached by text and voice."""
    from kokoro_onnx import Kokoro

    WORK.mkdir(parents=True, exist_ok=True)
    tts = None
    out = {}
    for key, ln in LINES.items():
        voice, lang, speed = ln.voice
        h = hashlib.sha1(f"{voice}|{lang}|{speed}|{ln.text}|{HINDI_PAKKA}".encode()).hexdigest()[:10]
        wav = WORK / f"{key}-{h}.wav"
        if not wav.exists():
            tts = tts or Kokoro(str(voices_dir / "kokoro-v1.0.int8.onnx"), str(voices_dir / "voices-v1.0.bin"))
            if lang.startswith("en"):
                # The English voice says "packuh"; give it the Hindi "pakkaa" instead.
                ph = tts.tokenizer.phonemize(ln.text, lang).replace("pˈækə", HINDI_PAKKA).replace("pækə", HINDI_PAKKA)
                samples, sr = tts.create(ph, voice=voice, speed=speed, lang=lang, is_phonemes=True)
            else:
                samples, sr = tts.create(ln.text, voice=voice, speed=speed, lang=lang)
            sf.write(wav, samples, sr)
            print("voiced", key, flush=True)
        out[key] = (wav, sf.info(wav).duration)
    return out


# ---------------------------------------------------------------- the stage
STAGE = (
    """<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{font-family:Anek;font-weight:100 800;font-stretch:75% 125%;src:url(/static/fonts/anek-latin-latin-wdth-normal.woff2) format("woff2")}
*{box-sizing:border-box;margin:0}
html,body{width:1920px;height:1080px;overflow:hidden;background:#0f1419;font-family:Anek,sans-serif;color:#f4f1e8}
.brand{position:absolute;left:96px;top:72px;display:flex;align-items:center;gap:18px}
.brand b{background:#ffc20e;color:#0f1419;font-size:40px;font-weight:800;font-stretch:75%;padding:4px 18px 0;border-radius:6px}
.brand span{font-size:24px;color:#b9bec6;font-weight:600}
.left{position:absolute;left:96px;top:190px;width:1000px}
.kicker{font-size:26px;font-weight:700;color:#ffc20e;min-height:34px}
h1{font-size:76px;font-weight:800;font-stretch:80%;line-height:1;margin-top:14px;color:#fff;min-height:80px}
.card{margin-top:46px;background:#1b222b;border:2px solid #2c3540;border-radius:14px;padding:28px 32px;opacity:0;transform:translateY(8px);transition:opacity .25s,transform .25s}
.card.on{opacity:1;transform:none}
.who{font-size:24px;font-weight:700;color:#ffc20e;display:flex;align-items:center;gap:14px}
.line{font-size:40px;font-weight:700;line-height:1.2;margin-top:12px;color:#fff}
.gloss{font-size:26px;line-height:1.3;margin-top:12px;color:#b9bec6}
.note{display:none;align-items:center;gap:16px;margin-top:16px;background:#0b7a3b;border-radius:28px;padding:12px 22px;width:fit-content}
.note.on{display:flex}
.note i{display:block;width:0;height:0;border-left:18px solid #fff;border-top:11px solid transparent;border-bottom:11px solid transparent}
.bars{display:flex;gap:5px;align-items:center;height:36px}
.bars s{display:block;width:6px;background:#d9f2e3;border-radius:3px;height:30%}
.note.play .bars s{animation:b .9s ease-in-out infinite}
.bars s:nth-child(3n){animation-delay:.15s}.bars s:nth-child(3n+1){animation-delay:.3s}.bars s:nth-child(4n){animation-delay:.45s}
@keyframes b{50%{height:100%}}
.note em{font-style:normal;font-size:22px;font-weight:700;color:#fff}
.sub{position:absolute;left:96px;bottom:96px;width:1000px;font-size:34px;line-height:1.3;font-weight:600;color:#fff}
.foot{position:absolute;left:96px;bottom:34px;font-size:20px;color:#7d8590}
.phone{position:absolute;right:150px;top:50%;width:466px;height:980px;margin-top:-490px;background:#000;border-radius:58px;padding:18px;box-shadow:0 0 0 3px #2c3540}
.screen{width:430px;height:944px;border-radius:42px;overflow:hidden;background:#fff}
iframe{width:390px;height:856px;border:0;transform:scale(1.1026);transform-origin:0 0}
.title{position:absolute;inset:0;background:#ffc20e;color:#0f1419;display:flex;flex-direction:column;justify-content:center;padding-left:140px}
.title.off{display:none}
.brand,.left,.sub,.foot,.phone{transition:opacity .5s}
body.intro .brand,body.intro .left,body.intro .sub,body.intro .foot,body.intro .phone{opacity:0}
.title h2{font-size:260px;font-weight:800;font-stretch:75%;line-height:.85}
.title p{font-size:64px;font-weight:700;margin-top:30px}
.title small{font-size:30px;font-weight:600;margin-top:40px}
</style></head><body class="intro">
<div class="brand"><b>Pakka</b><span>WhatsApp voice notes into confirmed orders</span></div>
<div class="left">
 <div class="kicker" id="k"></div><h1 id="t"></h1>
 <div class="card" id="card"><div class="who" id="who"></div>
  <div class="note" id="note"><i></i><div class="bars">"""
    + "<s></s>" * 22
    + """</div><em id="dur"></em></div>
  <div class="line" id="line"></div><div class="gloss" id="gloss"></div></div>
</div>
<p class="sub" id="sub"></p>
<p class="foot">Screen recording of the working app. Voices are generated with text-to-speech.</p>
<div class="phone"><div class="screen"><iframe name="app" id="app" src="/#/"></iframe></div></div>
<div class="title" id="title"><h2>Pakka</h2><p>Voice note aaya, order pakka.</p><small>Team Dancing Burgers &nbsp;/&nbsp; Built on Wispr Flow</small></div>
<script>
const $=id=>document.getElementById(id);
window.chapter=(k,t)=>{$('k').textContent=k;$('t').textContent=t};
window.sub=t=>{$('sub').textContent=t||''};
window.speaker=(o)=>{const c=$('card');
 if(!o){c.classList.remove('on');return}
 $('who').textContent=o.who;$('line').textContent=o.line;$('gloss').textContent=o.gloss||'';
 const n=$('note');n.classList.toggle('on',!!o.note);n.classList.toggle('play',!!o.note);$('dur').textContent=o.note||'';
 c.classList.add('on')};
window.stopNote=()=>$('note').classList.remove('play');
// Cut cleanly between the title card and the app: no cross-fade with both on screen.
window.titleCard=on=>{if(on){$('title').classList.remove('off');document.body.classList.add('intro')}
 else{$('title').classList.add('off');requestAnimationFrame(()=>document.body.classList.remove('intro'))}};
</script></body></html>"""
)

# Speech in the app frame: synthesis ends after __ttsMs, recognition hears __say after __listenMs.
STUB = """
if (window.speechSynthesis) window.speechSynthesis.speak = (u) => setTimeout(() => u.onend && u.onend(), window.__ttsMs || 800);
window.webkitSpeechRecognition = window.SpeechRecognition = class {
  start() { setTimeout(() => { this.onresult && this.onresult({ results: [[{ transcript: window.__say || 'haan' }]] });
                               this.onend && this.onend(); }, window.__listenMs || 1200); }
  abort() {}
};
"""


class Director:
    def __init__(self, page: Page, clips: dict[str, tuple[Path, float]]):
        self.page = page
        self.clips = clips
        self.t0 = time.monotonic()
        self.events: list[tuple[float, Path]] = []

    @property
    def app(self) -> Frame:
        frame = self.page.frame(name="app")
        assert frame is not None
        return frame

    def now(self) -> float:
        return time.monotonic() - self.t0

    def cue(self, key: str, at: float | None = None) -> float:
        """Place a line's audio on the timeline; returns its length."""
        wav, dur = self.clips[key]
        self.events.append((self.now() if at is None else at, wav))
        return dur

    async def narrate(self, key: str, during=None, gap: float = 0.5) -> None:
        ln = LINES[key]
        await self.page.evaluate("t => sub(t)", ln.sub)
        dur = self.cue(key)
        task = asyncio.create_task(during()) if during else None
        await asyncio.sleep(dur + gap)
        if task:
            await task

    async def person(self, key: str, note: bool = False, gap: float = 0.4) -> None:
        ln = LINES[key]
        dur = self.clips[key][1]
        await self.page.evaluate("t => sub(t)", "")
        await self.page.evaluate(
            "o => speaker(o)",
            {"who": ln.who, "line": ln.sub, "gloss": ln.gloss, "note": f"0:{round(dur):02d}" if note else ""},
        )
        self.cue(key)
        await asyncio.sleep(dur + gap)
        if note:
            await self.page.evaluate("stopNote()")

    async def chapter(self, kicker: str, title: str) -> None:
        await self.page.evaluate("([k, t]) => chapter(k, t)", [kicker, title])
        await self.page.evaluate("speaker(null)")

    async def spoken_confirm(self, readback: str, answer: str, click) -> None:
        """The app reads back (Pakka's voice), then hears the owner's answer."""
        rb, ans = self.clips[readback][1], self.clips[answer][1]
        await self.app.evaluate(
            "([t, l, s]) => { window.__ttsMs = t; window.__listenMs = l; window.__say = s; }",
            [int(rb * 1000) + 300, int(ans * 1000) + 500, LINES[answer].sub],
        )
        start = self.now()
        await click()
        await asyncio.sleep(0.4)
        await self.page.evaluate(
            "o => speaker(o)", {"who": LINES[readback].who, "line": LINES[readback].sub, "gloss": LINES[readback].gloss}
        )
        self.cue(readback, start + 0.45)
        await asyncio.sleep(rb + 0.6)
        await self.page.evaluate(
            "o => speaker(o)", {"who": LINES[answer].who, "line": LINES[answer].sub, "gloss": LINES[answer].gloss}
        )
        self.cue(answer, self.now() + 0.15)
        await asyncio.sleep(ans + 1.3)


def api(base: str, path: str, body: dict | None = None, method: str = "POST") -> dict:
    req = urllib.request.Request(
        base + path, data=json.dumps(body or {}).encode(), method=method, headers={"content-type": "application/json"}
    )
    return json.load(urllib.request.urlopen(req))


async def film(base: str, clips: dict[str, tuple[Path, float]]) -> tuple[Path, list[tuple[float, Path]]]:
    api(base, "/api/settings", {"business_name": "Riya Bakes", "upi_vpa": "riyabakes@okaxis", "language": "hi"}, "PUT")
    raw = WORK / "raw"
    shutil.rmtree(raw, ignore_errors=True)
    async with async_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        b = await p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else await p.chromium.launch()
        ctx = await b.new_context(
            viewport={"width": W, "height": H}, record_video_dir=str(raw), record_video_size={"width": W, "height": H}
        )
        await ctx.add_init_script(STUB)

        async def serve(route: Route) -> None:
            if route.request.url.endswith("/__stage"):
                await route.fulfill(body=STAGE, content_type="text/html")
                return
            resp = await route.fetch()
            headers = {k: v for k, v in resp.headers.items() if k.lower() not in ("x-frame-options", "content-security-policy")}
            await route.fulfill(response=resp, headers=headers)

        await ctx.route(f"{base}/**", serve)
        pg = await ctx.new_page()
        d = Director(pg, clips)
        await pg.goto(base + "/__stage")
        await pg.evaluate("document.fonts.ready")
        await pg.wait_for_timeout(1500)
        app = lambda: d.app  # noqa: E731

        # Title, then the problem
        await asyncio.sleep(2.0)
        await d.chapter("The problem", "Orders arrive as voice notes")
        await pg.evaluate("titleCard(false)")
        await asyncio.sleep(0.6)
        await d.narrate("n_intro")

        # 1. A voice note becomes an order card
        await d.chapter("1 / A customer's voice note", "Ramesh orders a cake")
        await d.person("c_ramesh", note=True)

        async def open_order() -> None:
            await asyncio.sleep(1.2)
            await app().goto(base + "/#/orders/1")

        await d.chapter("2 / The order card", "Read, checked, never guessed")
        await d.narrate("n_share", during=open_order)

        async def tap_qty() -> None:
            await asyncio.sleep(3.5)
            await app().locator(".facts li").nth(1).locator("button").click()

        await d.narrate("n_correct", during=tap_qty)

        async def show_time() -> None:
            await app().locator(".facts li").nth(3).scroll_into_view_if_needed()

        await d.narrate("n_missing", during=show_time)

        # 2. Fix by voice, confirmed by voice
        await d.chapter("3 / Fix by voice", "A spoken change, a spoken yes")
        fix = app().locator(".voice-input").nth(0)

        async def to_fix() -> None:
            await fix.scroll_into_view_if_needed()

        await d.narrate("n_fix", during=to_fix, gap=0.2)
        typing = asyncio.create_task(fix.type("time shaam 5 baje", delay=55))
        await d.person("o_time")
        await typing
        await d.spoken_confirm(
            "p_time", "o_yes", lambda: fix.locator("xpath=ancestor::form[1]").locator("button[type=submit]").click()
        )
        await d.page.evaluate("speaker(null)")
        await d.narrate("n_saved")

        # 3. Confirm with a voice reply, and the pay page
        await d.chapter("4 / Confirm and get paid", "A reply, a summary, a pay link")
        reply = app().locator(".voice-input").nth(1)

        async def to_reply() -> None:
            await reply.scroll_into_view_if_needed()

        await d.narrate("n_reply", during=to_reply, gap=0.2)
        typing = asyncio.create_task(reply.type("Haan ji, ho jayega, Saturday ko deliver kar denge", delay=30))
        await d.person("o_reply")
        await typing
        await reply.locator("xpath=ancestor::form[1]").locator("button[type=submit]").click()
        await asyncio.sleep(1.0)
        await app().locator("pre.message").scroll_into_view_if_needed()
        await d.page.evaluate("speaker(null)")
        await d.narrate("n_message")
        link = api(base, "/api/orders/1/pay-link")["url"]

        async def pay_page() -> None:
            await app().goto(link)
            await asyncio.sleep(4.5)
            await app().evaluate("window.scrollTo({top: 330, behavior: 'smooth'})")

        await d.narrate("n_pay", during=pay_page, gap=1.0)

        # 4. A follow-up note joins the open order
        await d.chapter("5 / Follow-up notes", "Real orders are conversations")
        await app().goto(base + "/#/new")
        await d.narrate("n_later")
        note = app().locator(".voice-input").first
        typing = asyncio.create_task(note.type("Kavya ka order: aur ek chhota cake bhi add kar do, 300 ka", delay=28))
        await d.person("c_kavya", note=True)
        await typing
        await note.locator("xpath=ancestor::form[1]").locator("button[type=submit]").click()
        await asyncio.sleep(1.0)
        await d.page.evaluate("speaker(null)")
        await d.narrate("n_update")
        await d.spoken_confirm("p_add", "o_haan", lambda: app().locator(".fu-target").first.click())
        await d.page.evaluate("speaker(null)")

        async def show_notes() -> None:
            await asyncio.sleep(3.0)
            await app().locator(".fu-notes").scroll_into_view_if_needed()

        await d.narrate("n_joined", during=show_notes, gap=1.0)

        # 5. Ask by voice
        await d.chapter("6 / Ask your orders", "Questions, answered out loud")
        await app().goto(base + "/#/")
        await d.narrate("n_ask", gap=0.2)
        ask = app().locator(".voice-input").first
        typing = asyncio.create_task(ask.type("Kiska payment baaki hai?", delay=45))
        await d.person("o_ask")
        await typing
        await ask.locator("xpath=ancestor::form[1]").locator("button[type=submit]").click()
        await asyncio.sleep(0.8)
        await d.person("p_ask", gap=1.2)

        # End
        await d.page.evaluate("speaker(null)")
        await d.page.evaluate("sub('')")
        await pg.evaluate("titleCard(true)")
        await asyncio.sleep(0.6)
        await d.narrate("n_end", gap=0.3)
        await d.person("p_end", gap=1.8)
        events = d.events
        await ctx.close()
        await b.close()
    return next(raw.glob("*.webm")), events


def mix(video: Path, events: list[tuple[float, Path]], out: Path) -> None:
    """Lay every line on the timeline, then normalise loudness for YouTube (-14 LUFS)."""
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(video)]
    parts = []
    for i, (t, wav) in enumerate(events, start=1):
        cmd += ["-i", str(wav)]
        ms = max(0, int(t * 1000))
        parts.append(f"[{i}:a]aresample=48000,adelay={ms}|{ms}[a{i}]")
    labels = "".join(f"[a{i}]" for i in range(1, len(events) + 1))
    graph = ";".join(parts) + f";{labels}amix=inputs={len(events)}:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
    cmd += [
        "-filter_complex", graph, "-map", "0:v", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "25",
        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-shortest", str(out),
    ]  # fmt: skip
    subprocess.run(cmd, check=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:3000")
    ap.add_argument("--voices-dir", type=Path, default=Path("/tmp/kokoro"), help="kokoro-v1.0.int8.onnx and voices-v1.0.bin")
    args = ap.parse_args()
    clips = synthesise(args.voices_dir)
    video, events = asyncio.run(film(args.base.rstrip("/"), clips))
    out = OUT / "Pakka_Demo.mp4"
    mix(video, events, out)
    shutil.rmtree(WORK / "raw", ignore_errors=True)
    print(out)


if __name__ == "__main__":
    main()
