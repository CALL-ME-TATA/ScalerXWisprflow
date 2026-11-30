# Pakka — *voice note aaya, order pakka*

Pakka turns a customer's WhatsApp voice note into a confirmed, paid order, and lets the owner fix, reply and search **by speaking**.

Built for home bakers, tiffin services, tailors and other micro-businesses in India that take orders as rambling, code-mixed voice notes in Hinglish or Kannada-English. Built for **India Runs on Voice** (Scaler × Wispr Flow), Small business track, by team **Dancing Burgers**.

```
"Saturday ko do kilo chocolate cake chahiye, nahi nahi, dedh kilo, address wahi Kuvempunagar wala, advance 500 kar dungi."
                                              │
                                              ▼
 Item: chocolate cake · Quantity: 1.5 kg (corrected) · Date: Sat, 5 Dec · Address: Kuvempunagar · Advance: ₹500 · Time: missing
```

## Quick start

```bash
git clone https://github.com/CALL-ME-TATA/ScalerXWisprflow.git
cd ScalerXWisprflow
docker compose up --build
```

Open <http://localhost:3000>. No keys and no `.env` file are needed: the app starts with three demo orders. Typed or dictated notes, voice fixes, confirmations, UPI links and spoken questions all work without keys. Audio upload shows **"Speech key not set"** until you add a speech key (see [Configuration](#configuration)).

## How it works

1. **Share in.** Install Pakka on Android (browser menu → *Install app*). In WhatsApp, long-press a voice note → Share → Pakka. You can also upload or record audio, or dictate or paste the note as text.
2. **Order card.** Pakka transcribes the note and fills in item, quantity, price, date, time, address, advance and notes.
3. **Tap to hear.** Each detail plays the exact second it was said, so checking "1.5 kg" never means replaying the whole note.
4. **Never guesses.** Missing details are marked *missing*. Numbers that two speech models disagree on are marked *check*. Spoken self-corrections ("do kilo, nahi nahi, dedh kilo") keep the final value.
5. **Fix by voice.** "Time shaam 5 baje", "date Saturday nahi, Sunday hai". Pakka reads the change back out loud ("Sahi hai?") and listens for your answer: "haan", "theek hai", "houdu", "sari" or "yes" applies it; "nahi", "galat", "illa", "beda" or "no" drops it. Anything unclear ("haan… nahi") is asked again and never taken as a yes. The answer is heard by the phone's own speech recogniser, or by Wispr Flow with the read-back as context when the phone has none. The Yes and No buttons always work too.
6. **Follow-up notes update the order.** Real orders are conversations. When a later note says "aur ek chhota cake bhi add kar do", "wahi order, time 7 baje kar do" or "cancel kar do", Pakka does not make a second order. It suggests the open order it belongs to (same customer, a name said in the note, or the most recent one), reads the change back and waits for a spoken yes. Added items, a new time or a new price are marked as coming from the follow-up, and tapping them plays the follow-up recording. If it really is a new order, one tap keeps it separate.
7. **Reply by voice.** Speak a reply in any style. Pakka adds the order summary and a pay link, then opens WhatsApp with the message ready to send.
8. **Get paid.** WhatsApp cannot open `upi://` links, so the message links to an https pay page instead: a UPI button for the phone the customer is on, a QR code for paying from another phone, and the amount due. Pakka tracks total, paid and balance; it asks for the advance first, then the balance. When a note says "advance bhej diya" or "baaki 900 GPay kar diya", it is added to the order as a payment the customer *says* they made, until you check your UPI app and tap *Received*. The pay page shows the items, day and amounts, never the customer's phone or address.
9. **Ask by voice.** "Saturday ke kitne orders hain?", "Ramesh ka address kya tha?", "Kiska payment baaki hai?" (unpaid advances and balances). The answer is read aloud.
10. **Daily digest.** Tomorrow's deliveries and pending advances, read aloud.

### Where Wispr Flow fits

Wispr Flow is Pakka's main transcriber, for the customer's notes and for everything the owner says. **One Wispr Flow key is enough** to run the whole app.

- **Incoming customer notes.** Every shared voice note is transcribed by the Wispr Flow API with the business's customer names, delivery areas and items as `dictionary_context` and the app language as `language` (Hinglish → `hi, en`; Kannada → `kn, en`). Notes longer than five minutes are sent in pieces to stay under Wispr's 25 MB limit.
- **The owner's speech.** The mic in every voice box (fix, reply, ask, new note) sends the recording to Wispr Flow with the same dictionary, what is already in the box as `textbox_contents`, and, for replies, the customer's own note as `conversation`, so the reply fits that chat.
- **Optional second ear (`SARVAM_API_KEY`).** With a Sarvam key, Sarvam Saaras transcribes each note as well. Numbers the two engines disagree on are flagged for the owner, and Sarvam's word timestamps give tap-to-hear exact positions. Without it, positions in the audio are estimated and the order says so.
- **No key at all.** Every voice box is a plain text field, so the Wispr Flow app's own dictation (Android, iPhone, Mac, Windows, including Hinglish) types straight into it, and the mic button falls back to the browser's speech recognition. Audio notes stay off until a key is set.

The team dictated the prototype prompt and specs through Wispr Flow.

### Design

Pakka looks like Indian station signage. An order is a departure: the customer's name sits on a yellow name board, tomorrow's deliveries read on a black indicator with amber lettering, and the wordmark is set in Hindi, English and Kannada like a trilingual station sign. On each order a voice tape shows where in the note every detail was said, and a tap on any detail plays that second. Signal green marks a confirmed order, an alert icon and tag mark anything to check. Text is set in Anek by the Indian foundry Ek Type, one family for Latin, Devanagari and Kannada, self-hosted under the SIL Open Font License. On phones the app has a bottom tab bar for one-handed use, 48 px touch targets, visible focus and reduced-motion support. See [DESIGN.md](DESIGN.md).

## Why voice comes first

The orders already arrive as voice, and owners think in mixed Hindi, English and Kannada. The barrier is having to type the order into English forms, not the voice note itself. Pakka never asks the owner to type.

## Design choices backed by research

| Finding | Source | What Pakka does |
| --- | --- | --- |
| Whisper-large-v3 had about twice Sarvam Saaras v3's word error rate on real Hindi speech (26.4% vs 13.1%) | Vaani Benchmark, 2026 | Never relies on plain Whisper; Sarvam Saaras is the optional second ear (Wispr Flow was not in this benchmark) |
| From clean to very noisy audio, Whisper's error rate rose 34 points, IndicConformer's 3.7 | Vaani Benchmark, 2026 | IndicConformer can be plugged in as the second model (`SECOND_ASR=http`) |
| English words inside Hindi raise errors for every system | Vaani Benchmark, 2026 | Code-mix output mode, spelling normalisation, cross-check |
| Even human transcribers disagree on 6.6–13% of words | Vaani Benchmark, 2026 | Tap to hear every field; nothing is sent until the owner confirms |
| Whisper invented text in 1.4% of clips, linked to long pauses | Koenecke et al., *Careless Whisper*, FAccT 2024 | Silence is trimmed before transcription; two models cross-check |
| Code-mixed words have no fixed spelling | ICON 2022; COMI-LINGUA 2025 | Variant spellings are normalised before matching and search |

## Accuracy

Measured with `python -m eval.run` on role-played orders from home bakers, tiffin services and tailors (Hinglish, Kannada-English and English). These are typed scripts, so they test reading the order, not hearing it.

| Set | Details said | Right | Wrong, not flagged | Made up |
|---|---|---|---|---|
| Development: 50 scripts, rules tuned on them | 212 | 97% (83% before tuning) | 1 | 0 |
| Held-out: 20 scripts, never used for tuning | 89 | 83% | 7 | 0 |

The held-out number is the honest one. Most of its misses are prices built from rates ("100 ka ek", "250 each") and item names Pakka has not seen; every miss is listed in [`eval/results.md`](eval/results.md). Pakka never filled in a detail that was not said.

**Audio.** Record the scripts in real conditions (a kitchen, a road, a fan) as `eval/audio/<id>.ogg`, then run `python -m eval.run --audio eval/audio` with `WISPR_API_KEY` and `SARVAM_API_KEY` set. It reports Wispr Flow and Sarvam on the same recordings, word error rate, and how many wrong numbers the cross-check catches. Audio numbers will be added once the recordings are in.

## Architecture

```
 CUSTOMER NOTE (WhatsApp share / upload)            OWNER SPEAKS (fix · reply · ask · note)
            │                                                   │
 ffmpeg → 16 kHz WAV → silence trim → ≤28 s chunks     mic → Wispr Flow API
            │                                          (dictionary: customer names, areas;
 Wispr Flow API (dictionary, app language)             conversation: the customer's note)
 + optional Sarvam Saaras: cross-check, word timestamps         │
            │                                                   │
            ▼                                                   ▼
 Rule-based extractor: numbers, dates, corrections  ◄──  same engine parses spoken fixes
 + optional LLM (must quote its evidence)                and questions
            │
            ▼
 Order card (each field ↔ audio seconds) → SQLite + FTS5 → confirmation + UPI link → WhatsApp
```

| Layer | Choice |
| --- | --- |
| Web app | Installable PWA (HTML/CSS/JS, no build step), Web Share Target, service worker |
| API | FastAPI (Python 3.12), background processing, rate limiting, security headers, optional access token |
| Speech | Wispr Flow API (incoming notes and the owner's speech); optional Sarvam Saaras (cross-check and word timestamps) |
| Language engine | Own code: Hindi/Kannada/English number words, relative dates, times, self-corrections, addresses |
| AI (optional) | Any OpenAI-compatible LLM; every value must cite the exact words it came from |
| Storage | SQLite with WAL and FTS5 full-text search; Docker volume |

## Deploy for the demo

Judges need an **https** address: Android only offers an installed app in the share sheet over https, and pay links must be https.

- **Render:** Dashboard → New → Blueprint → this repo. [`render.yaml`](render.yaml) sets up the Docker service, a 1 GB disk and a health check. Paste `WISPR_API_KEY` (and `SARVAM_API_KEY`, `PUBLIC_URL`) in the dashboard.
- **Vercel:** import the repo in Vercel (or run `vercel` in the folder). No settings are needed: Vercel finds the FastAPI app in `app/main.py` (also set in `pyproject.toml`), and ffmpeg comes from the `imageio-ffmpeg` package. Add `WISPR_API_KEY` under Settings → Environment Variables. On Vercel the database lives in `/tmp`, so orders reset when the function restarts and are not shared between instances; that is fine for a demo, but use Render, Fly or Docker for a real shop.
- **Fly.io (Mumbai):** the steps are at the top of [`fly.toml`](fly.toml); one machine stays warm so a shared note is read at once.

To try it from a phone: open the address in Chrome → menu → *Install app*. In WhatsApp, long-press a voice note → Share → Pakka.

**Demo video.** [`demo/Pakka_Demo.mp4`](demo/Pakka_Demo.mp4) (2 min 14 s, 1920×1080, with voices) shows a customer's voice note becoming an order card, tap to see the words, a fix confirmed by a spoken "haan", the WhatsApp reply and pay page, a follow-up note joining the open order, and a spoken question. It is a screen recording of the working app; the voices are generated with the open Kokoro text-to-speech model, and the video says so. Re-record it with `python scripts/record_demo.py --base https://<your-address>` (needs `pip install kokoro-onnx soundfile` and the Kokoro model files).

## Configuration

All settings are environment variables; every one is optional. Copy `.env.example` to `.env` to set them.

| Variable | Default | Purpose |
| --- | --- | --- |
| `WISPR_API_KEY` | – | Turns on audio notes and Wispr Flow dictation. The only key Pakka needs |
| `WISPR_LANGUAGES` | – | Override the languages sent to Wispr Flow, e.g. `hi,en` |
| `PRIMARY_ASR` | `wispr` | Main transcriber for customer notes: `wispr` or `sarvam` |
| `SARVAM_API_KEY` | – | Optional second ear: cross-check plus exact word timestamps |
| `SARVAM_MODEL` | `saaras:v3` | Sarvam model |
| `SECOND_ASR` | `auto` | Cross-check: `auto` (the other engine when keyed), `sarvam`, `wispr`, `sarvam-translit`, `http`, `none` |
| `SECOND_ASR_URL` | – | For `http`: endpoint returning `{"transcript": "..."}` (e.g. IndicConformer) |
| `LLM_API_KEY` | – | Turns on AI extraction (OpenAI, Groq, OpenRouter, Together, local) |
| `LLM_BASE_URL` | `https://api.openai.com/v1` | OpenAI-compatible base URL |
| `LLM_MODEL` | `gpt-4o-mini` | Model name |
| `ACCESS_TOKEN` | – | Require a token when the app is on the internet. Shares that arrive before sign-in wait in a small inbox until the app opens |
| `PUBLIC_URL` | – | https address used in pay links, e.g. `https://pakka.example.com`. Defaults to the address the app is opened on |
| `FORWARDED_ALLOW_IPS` | `127.0.0.1` | Proxies trusted to set the client address (for the rate limit). Use `*` only behind a proxy that overwrites `X-Forwarded-For` |
| `SEED_DEMO_DATA` | `true` | Add three sample orders on first start |
| `TIMEZONE` | `Asia/Kolkata` | Used for "aaj", "kal", "parso" |

Set your business name and UPI ID under **Settings** in the app.

## Privacy and safety

- Audio is processed only when the owner shares it, and the voice note is deleted once the order is confirmed, delivered or cancelled, unless the owner ticks *keep the voice note*.
- Data stays in one SQLite file on your server. API keys stay server-side and are never sent to the browser.
- Pakka never reads WhatsApp: notes come in through the share sheet, so there is no account access and no ban risk.
- The LLM cannot invent values: anything it cannot quote from the transcript is dropped, and its numbers only flag disagreements.

## API

Interactive docs at `/api/docs`. Main endpoints:

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/api/orders/audio` | Upload a voice note (multipart `file`), processed in the background |
| `POST` | `/api/orders/text` | Create an order from typed or dictated text |
| `POST` | `/share-target` | Android share sheet entry point |
| `GET` | `/api/orders/{id}` | Order with fields, statuses and audio timestamps |
| `GET` | `/api/orders/{id}/audio` | The voice note (supports seeking) |
| `POST` | `/api/dictate` | Owner's speech → text through the Wispr Flow API, with business context |
| `POST` | `/api/orders/{id}/command` | Parse a spoken fix and return a read-back, without saving |
| `POST` | `/api/orders/{id}/apply` | Apply a confirmed fix |
| `POST` | `/api/orders/{id}/confirm` | Confirmation message, UPI link and WhatsApp link |
| `POST` | `/api/ask` | Spoken question → answer + orders |
| `GET` | `/api/digest` | Tomorrow's deliveries and pending advances |

## Development

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 3000
pytest          # language engine, API flow, audio pipeline and Wispr Flow API against mocked services
ruff check .
```

Project layout:

```
app/
  nlp/          tokens, numbers, dates, extract, commands, query, messages, i18n
  audio.py      ffmpeg conversion, voice activity, chunking
  asr.py        Wispr Flow and Sarvam note transcription, second pass, timestamps
  wispr.py      Wispr Flow voice interface API client with business context
  llm.py        optional OpenAI-compatible extraction with evidence checks
  services.py   order workflow
  main.py       FastAPI app, security middleware, share target
  static/       PWA: index.html, app.js, styles.css, manifest, service worker
tests/
```

## License

MIT © 2026 Dancing Burgers
