# Pakka: Analysis, Competitor Comparison and Plan to Win

Project: Pakka, a voice-first order manager for Indian home businesses (Hinglish and Kannada-English).
Hackathon: India Runs on Voice (Scaler x Wispr Flow), Small business track. Team: Dancing Burgers.
Target: the finale on 13 Dec 2026. 1st place: 7 L, 12 months of Flow Pro per member, and a pitch to investors.
Scope of this review: the whole repository (backend, language engine, front end, tests, CI), the extractor run on realistic notes, the hackathon page and similar projects.

## Decisions

1. **Goal: win the hackathon.** Every choice below is judged by whether it raises the finale score.
2. **Track is locked to Small business.** Nothing about the track or entry can change after this, so the product must fit Small business.
3. **Hero user: the home business owner** (home baker, tiffin service, tailor). This is the sharpest pitch, has the most code already built, and fits the locked track.
4. **"For everyone" is narrowed to "every voice note in your business".** Customers, suppliers and helpers all send voice notes. Pakka handles all of them, which shows breadth without leaving the track. A general consumer app is set aside (section 4).
5. **Wispr Flow is the main transcriber** for all speech, including incoming notes. Sarvam becomes optional (section 3).
6. **Real users: try, with a fallback.** Aim for 3 to 5 real owners. If that fails, use role-played notes and say so openly (section 8).

## 1. Where Pakka stands

Pakka is better engineered than most hackathon entries. It extracts fields with rules first, never invents values, links each field to the audio seconds it came from, cross-checks numbers with a second speech model, and runs with zero keys. Lint is clean.

Locally, 4 tests fail. All four fail because ffmpeg is not installed on the machine used for this review, and those tests do not skip when it is missing. CI installs ffmpeg, so they should pass there.

Biggest advantage: Pakka reads the customer's voice note. Nearly every competitor found parses the owner's own speech.

## 2. Product assessment

### Strengths

- **Real pain.** Home businesses take orders as rambling voice notes. A missed detail (date, quantity, eggless) costs money.
- **Built for trust.** Pakka never guesses, every field plays the audio it came from, and changes are read back before saving.
- **Ends in money.** The flow goes from voice note to order card to a WhatsApp reply with a UPI link.
- **Easy to start.** Share sheet and PWA. No WhatsApp API, no ban risk.

### Weaknesses to fix

1. **It may add steps to a 30-second task.** Long-press, share, wait, check, confirm and return to WhatsApp can be slower than listening and replying. The value has to come from what happens after the parse: tomorrow's delivery list, who hasn't paid, and nothing forgotten. Those are the thinnest parts today.
2. **One note becomes one order, but real orders are conversations.** "Aur ek chhota cake bhi add kar do" an hour later creates a second order instead of updating the first. This is the biggest product gap.
3. **Sharing in works only on Android.** iPhone users cannot share a note into a web app. Fine for India's market, but say it.
4. **Fixed vocabulary.** Items outside the hand-written list, such as "kaju katli", are missed.
5. **The README overclaims voice confirmation.** See section 6.

## 3. Wispr Flow as the main transcriber

### Today

| Speech | Transcribed by |
|---|---|
| The owner speaking (fixes, replies, questions, dictated notes) | Wispr Flow, if `WISPR_API_KEY` is set |
| An incoming WhatsApp voice note | Sarvam Saaras as primary, Wispr Flow only as the cross-check |

Audio notes are switched off unless `SARVAM_API_KEY` is set.

### Target

| Speech | Transcribed by |
|---|---|
| The owner speaking | Wispr Flow (unchanged) |
| An incoming voice note | **Wispr Flow as primary.** Sarvam, when keyed, adds word timestamps and acts as the cross-check |

### Changes

1. **Config.** A Wispr key alone turns on audio notes. `speech_enabled` becomes true when either key is set. Add a setting for the primary transcriber (default `wispr`), and make `SECOND_ASR=auto` pick Sarvam when its key is set.
2. **Pipeline.** `process_audio` in `app/services.py` calls Wispr Flow first, using the business dictionary (customer names, areas, items) as `dictionary_context`. Sarvam's second pass runs only if its key is set.
3. **Language.** Send the app language to Wispr Flow (Hinglish: `hi, en`; Kannada: `kn, en`). Stop hard-coding `"hi"` in `app/asr.py`.
4. **Tap to hear.** The Wispr response has no word timestamps. Without Sarvam, use the existing `estimate_words` spread and mark timing as estimated in the UI. With Sarvam, align fields to Sarvam's timestamps.
5. **Length limits.** Wispr Flow accepts up to 25 MB per request. Test the 2 to 3 minute notes customers really send.
6. **UI and README.** Say Wispr Flow is the main transcriber and that a single key is enough.
7. **Tests.** Update `tests/test_pipeline.py` and `tests/test_wispr.py` for Wispr-primary with and without a Sarvam key, using mocked services.

### Risks to check

- **Self-corrections.** Wispr Flow removes fillers and may also clean up "do kilo, nahi nahi, dedh kilo" into "dedh kilo". That keeps the right value but removes the evidence the owner checks. Test with real notes.
- **Noisy, rambling notes.** Wispr Flow is built for one person dictating. Its accuracy on kitchen and street audio is unknown. The accuracy set (P0.6) compares Wispr Flow with Sarvam on the same notes.
- **Rewritten text.** If Wispr Flow changes script (for example Devanagari to Roman), the extractor's vocabulary must handle it.
- **No TTS.** As far as known, Wispr Flow has no text-to-speech API. Spoken answers still use the browser's voice or another service (P1.6).

### Wispr Flow story for the judges

Wispr leadership will be in the room. The strongest Wispr story is the owner never typing:

- Every voice box (fix, reply, ask, new note) goes through the Wispr Flow API with the owner's customer names and areas as context.
- Replies use the customer's own note as `conversation` context, so the reply fits the chat.
- Incoming notes are also transcribed by Wispr Flow.
- Show one concrete before/after: a name like "Kuvempunagar" spelt wrong without the dictionary and right with it.

## 4. "For everyone": narrowed to fit the track

### Why not a general consumer app

- **Wrong track.** The track is locked to Small business. A general tool fits "Everyday access" and would score lower on track fit.
- **The judges' first question would be:** "Why not forward the note to ChatGPT, or to Meta AI inside WhatsApp?" A general "upload audio and ask" tool is the most common hackathon idea, and those tools are already on every phone.
- **It loses the sharpest pitch:** "Every other team listens to the shopkeeper. Pakka listens to the customer."
- **Too much to build before 13 Dec.** It touches the data model, the screens, the LLM dependency and accounts.

### What we build instead: every voice note in the business

A home business gets voice notes from more than customers. Pakka handles each kind and turns it into the right result:

| Note from | Example | Pakka gives |
|---|---|---|
| Customer | "Saturday ko dedh kilo chocolate cake" | Order card, reply with UPI link (today) |
| Customer follow-up | "Aur ek chhota cake bhi add kar do" | Update to the open order, read back for a yes |
| Supplier | "Maida 25 kilo kal aayega, 1400 ka bill" | Purchase entry and reminder |
| Helper or delivery person | "Ramesh ji ke ghar delivered, 500 cash mila" | Order marked delivered and paid |
| Any note | Anything | "Ask this note": a spoken question, answered with the quoted words and tap-to-hear |

The "Ask this note" box gives the "get whatever you want" feeling inside the business frame. It needs an LLM key. Its answers must quote the transcript, following the existing rule in `app/llm.py`.

## 5. Bugs confirmed by running the extractor

Today is assumed to be 1 Dec 2026 in these runs.

| Customer says | Pakka gets | Cause |
|---|---|---|
| "total 1800, advance 500" | Advance "not said", price flagged | "total" is within 3 words of 500, so 500 is treated as a price |
| "15 tareekh tak, rate 450" | Price 15 rupees | A date number is read as money because "rate" is nearby |
| "rate 450 per blouse", 2 blouses | Price 450 rupees | Per-unit prices are never multiplied into a total |
| "1 kg chocolate cake aur 12 cupcakes" | One quantity, flagged | Quantities are not paired with items, so multi-item orders break |
| "Indiranagar 100 feet road" | "Indiranagar 100" | Address stops at "feet" |
| "kaju katli" | Not found | The item list is closed, so unlisted items are lost |
| "Monday se Friday roz 2 tiffin" | Date conflict | Recurring orders are not supported, which hurts the tiffin use case |
| "advance 500 bhej diya", "GPay kar diya" | Not marked paid | Payment phrases are only parsed in fix commands |
| "Ramesh ne kya order kiya tha?" | Full-text search | The question parser does not handle "ne" |
| "Is hafte ke orders" | Looks up a customer named "hafte" | Week ranges are not parsed |
| "Total kitna kamaya?" | Full-text search | Revenue questions are not supported |

Hindi in Devanagari, Kannada script and plain Hinglish all parsed correctly on simple notes.

## 6. Bugs and risks found by reading the code

- **README overclaims.** It says a voice fix is applied "only after you say yes". The app shows a tap dialog and never listens for "haan".
- **UPI link probably not tappable.** The confirmation message puts a `upi://pay?...` link in WhatsApp text. WhatsApp likely only makes http/https links tappable. Verify on a phone.
- **Wispr Flow always told the note is Hindi.** `second_pass` in `app/asr.py` hard-codes `"hi"`, even for Kannada notes. Fixed by section 3, change 3.
- **Sharing may break with an access token set.** The login cookie is `SameSite=Strict`. A share from WhatsApp is a cross-site POST, so the browser probably will not send the cookie. Verify on a phone, because the hosted demo will need a token.
- **Rate limit can be bypassed.** It keys on client IP, but uvicorn runs with `--forwarded-allow-ips='*'`, so a forged forwarded-IP header defeats it. The in-memory counter dict also grows without limit.
- **Unpaid balances are missing.** "Pending payments" only counts unpaid advances on confirmed orders. Balance due (total minus paid) is not tracked.
- **Kannada spoken answers may be silent.** Answers use the browser's built-in speech, and many Android phones have no Kannada voice.
- **Tests fail without ffmpeg.** `tests/test_pipeline.py` and the dictation tests in `tests/test_wispr.py` need a `skipif`, like the one in `tests/test_api.py`.
- **Test coverage gap.** No test exercises the front end (`app/static/app.js`, 638 lines).

## 7. Competitor comparison

Judging criteria are published per round and are not known yet. The top prize goes to the highest total score. Source: https://hackos.scaler.com/wispr

| Group | Examples | What they do well | What Pakka has that they do not |
|---|---|---|---|
| Same hackathon, Small business track | BhashaBahi, "Zero-Touch Ambient Voice Ledger", Inventa, a multi-branch inventory app (GitHub topic: wispr-flow) | Kirana ledgers and stock tracking, a crowded niche | A different user (home businesses) and a different input (incoming notes) |
| Other hackathon builds | BoloKhata (github.com/umangjain2805/BoloKhata), UdharBhai (dev.to), Kirana Copilot (devpost.com/software/kirana-copilot) | Streaming speech, spoken read-back with voice "haan" confirmation, catalog price fill-in, on-screen latency meter, WhatsApp bots that need no app install | Tap to hear each field, two-model cross-check, LLM that must cite its source words |
| Business apps | VoiceKhata, BolKhata, Udharbook AI, Kirana360, Awaaz | Billing, payment reminders, PDF reports | None of them turn an incoming voice note into an order |
| General tools | ChatGPT, Gemini, Meta AI in WhatsApp, WhatsApp's built-in voice message transcripts | On every phone already | A business record that persists: orders, dates, payments, follow-ups, with proof for every field |

To beat the Small business field, Pakka must match the best of BoloKhata (spoken yes, catalog prices, visible speed) and keep what nobody else has (incoming notes, tap-to-hear proof, follow-up handling).

Caveat: competitor details come from search snippets and one README. I did not inspect their code or demos.

## 8. Real users and evidence

Real evidence is what most entries lack, and judges and investors weigh it heavily.

**Plan A: real owners (aim for 3 to 5)**
- Sources: family and friends who run home bakeries or tiffin services, Instagram home bakers in your city, local tailors.
- Ask for 5 to 10 real order voice notes each (with the customer's permission, or re-recorded by the owner with names changed).
- Time them: replying by hand vs with Pakka. This settles weakness 1.
- Get one short quote or a 15-second video clip for the pitch.

**Plan B: if real users don't come through**
- Role-play 50 or more notes with friends and family in Hinglish and Kannada-English. Record them in real conditions: a kitchen with a pressure cooker, a road, a fan.
- Use scripts based on real order patterns: self-corrections, multiple items, missing time, follow-ups.
- Say clearly in the pitch that these are role-played. Judges trust honest numbers more than vague claims.

Either way, the same notes become the accuracy set (P0.6).

## 9. Plan

### P0: must have for the finale

1. **Wispr Flow as the main transcriber.** All changes in section 3.
2. **A fully spoken loop.** After any read-back, listen for "haan / nahi / sari / illa" so the owner never taps to confirm. Then make the README match.
3. **Follow-up notes update open orders.** When a new note sounds like a follow-up ("aur", "add kar do", "change kar do"), or names an open order's customer or item, suggest that order. The owner confirms by voice. This is the strongest demo moment, because no rival handles a conversation.
4. **Fix the extraction bugs in section 5.** Each table row becomes a regression test in `tests/test_nlp.py`. Multi-item orders with their own quantities and prices come first, because they are the most common failure.
5. **Payment that works in WhatsApp.** An https `/pay/{id}` page that redirects to UPI and shows a QR code. Track balance due (total minus paid), and mark payment when a note says "advance bhej diya".
6. **Accuracy numbers.** Per-field accuracy on the notes from section 8, the cross-check catch rate, and Wispr Flow vs Sarvam on the same audio. Put the table in the README and on a pitch slide.
7. **Small fixes.** Skip ffmpeg tests when ffmpeg is missing, fix the share cookie for share-target posts, harden the rate limiter.
8. **Hosted demo and backup.** An HTTPS URL that judges can share a note to from their own phone, seeded with demo data, plus a recorded backup video in case the venue's network fails.

### P1: differentiate, if P0 is done

1. **Catalog.** The owner speaks prices once ("chocolate cake 800 kilo") and missing prices fill in. This matches BoloKhata.
2. **Supplier and helper notes.** Purchase entries and delivered-and-paid updates (section 4).
3. **"Ask this note."** A spoken question about any note, answered with quoted words and tap-to-hear (section 4).
4. **More questions.** "Is hafte ke orders", "kitna kamaya", "Ramesh ne kya order kiya".
5. **Reminders.** Prepared WhatsApp messages for the day before delivery and for unpaid balances.
6. **Spoken answers that always work.** Use the browser voice with a fallback such as Sarvam Bulbul, so Kannada and Hindi answers are always heard.
7. **Visible speed.** Show the time from share to order card, as BoloKhata's latency meter does.

### P2: only if time allows

- Recurring tiffin subscriptions.
- More languages: Tamil, Telugu, Marathi.
- Offline upload queue.
- Front-end tests.

### Cut

- General consumer app, accounts for many users, a WhatsApp bot. Each costs a lot and either hurts track fit or breaks the "no ban risk" promise.

## 10. Finale demo and pitch

### Pitch line

"Every other team listens to the shopkeeper. Pakka listens to the customer, and the owner never types."

### 3-minute demo

1. **Problem (20 s).** A real or role-played owner's quote, and a phone full of voice notes.
2. **Order in (40 s).** Share a noisy Hinglish note with a self-correction. The card fills in. Tap "1.5 kg" and hear the customer say it.
3. **Never guesses (20 s).** Time shows as "missing". A number the two models disagree on shows as "check".
4. **Follow-up (30 s).** A second note: "aur ek chhota cake add kar do". Pakka suggests the open order, reads the change back, and the owner says "haan".
5. **Reply and payment (30 s).** The owner speaks a reply through Wispr Flow. WhatsApp opens with the summary and a working pay link.
6. **Ask (20 s).** "Kal ki kitni delivery hai? Kiska payment baaki hai?" The answer is read aloud.
7. **Proof (20 s).** The accuracy table and, if available, the time saved per order.

### Judge questions to prepare for

- "Why not ChatGPT or Meta AI?" They give a one-off answer. Pakka keeps the business record, with proof for every field, and acts on it.
- "Does it work on iPhone?" Only by upload, since iPhone has no web share target. Say it plainly.
- "What does it cost to run?" Calculate the Wispr Flow and Sarvam cost per order before the finale.
- "How would it make money?" Prepare one answer, such as a monthly price per business or a fee on UPI collections.

## 11. Open questions

- What are the finale's judging criteria? Re-rank P0 and P1 when they are published.
- What is the cost per order for Wispr Flow and Sarvam, and what are the Wispr API rate limits?
- If Wispr Flow removes self-corrections, should Pakka show only the final value, or keep Sarvam to show what was first said?
- Can follow-ups be matched reliably without the sender's number? WhatsApp shares do not include it, so matching relies on names, items and dates, with the owner confirming.

## 12. Order of work

1. Wispr Flow as the main transcriber (P0.1).
2. Extraction fixes and multi-item orders (P0.4), plus small fixes (P0.7).
3. Spoken yes/no loop (P0.2).
4. Follow-up notes (P0.3).
5. Payment page and balance due (P0.5).
6. Collect notes from users in parallel with steps 1 to 5 (section 8), then accuracy numbers (P0.6).
7. Hosted demo and backup video (P0.8). Rehearse the demo at least three times.
8. P1 items in order, only after P0 is done.
