# Pakka: Analysis, Competitor Comparison and Plan

Project: Pakka, today a voice-first order manager for Indian home businesses (Hinglish and Kannada-English).
Hackathon: India Runs on Voice (Scaler x Wispr Flow). Team: Dancing Burgers.
Scope of this review: the whole repository (backend, language engine, front end, tests, CI), the extractor run on realistic notes, the hackathon page and similar projects.

## Decisions

1. **Wispr Flow is the main transcriber** for all speech, including incoming voice notes. Sarvam becomes optional. See section 2.
2. **Pakka is for everyone, not only businesses.** Anyone can upload a voice note, audio file or transcript and ask for what they want from it. Business orders become one use case among many. See section 3.

## 1. Where Pakka stands

Pakka is better engineered than most hackathon entries. It extracts fields with rules first, never invents values, links each field to the audio seconds it came from, cross-checks numbers with a second speech model, and runs with zero keys. Lint is clean.

Locally, 4 tests fail. All four fail because ffmpeg is not installed on the machine used for this review, and those tests do not skip when it is missing. CI installs ffmpeg, so they should pass there.

Today the whole app is built around one job: turning a customer's order note into an order card. The data model (`orders`, `customers`), the extractor (`app/nlp/extract.py`), the question parser and the UI all assume orders. Section 3 explains how to widen this.

## 2. Direction: Wispr Flow as the main transcriber

### Today

| Speech | Transcribed by |
|---|---|
| The user speaking (fixes, replies, questions, dictated notes) | Wispr Flow, if `WISPR_API_KEY` is set |
| An incoming WhatsApp voice note | Sarvam Saaras as primary, Wispr Flow only as the cross-check |

Audio notes are switched off unless `SARVAM_API_KEY` is set.

### Target

| Speech | Transcribed by |
|---|---|
| The user speaking | Wispr Flow (unchanged) |
| An incoming voice note or uploaded audio | **Wispr Flow as primary.** Sarvam, when keyed, adds word timestamps and acts as the cross-check |

### Changes

1. **Config.** A Wispr key alone turns on audio notes. `speech_enabled` becomes true when either key is set. Add a setting for the primary transcriber (default `wispr`), and make `SECOND_ASR=auto` pick Sarvam when its key is set.
2. **Pipeline.** `process_audio` in `app/services.py` calls Wispr Flow first, using the user's dictionary (names of people, places, items) as `dictionary_context`. Sarvam's second pass runs only if its key is set.
3. **Language.** Send the app language to Wispr Flow (Hinglish: `hi, en`; Kannada: `kn, en`). Stop hard-coding `"hi"` in `app/asr.py`.
4. **Tap to hear.** The Wispr response has no word timestamps. Without Sarvam, use the existing `estimate_words` spread and mark timing as estimated in the UI. With Sarvam, align to Sarvam's timestamps.
5. **Length limits.** Wispr Flow accepts up to 25 MB per request. Decide whether long recordings are sent whole or split. Notes from everyday users can be much longer than order notes (meetings, lectures, family voice notes), so test 2-minute and 20-minute audio.
6. **UI and README.** The settings page, the missing-key notices, the README tables and the architecture diagram should say Wispr Flow is the main transcriber, and that a single key is enough.
7. **Tests.** Update `tests/test_pipeline.py` and `tests/test_wispr.py` for Wispr-primary with and without a Sarvam key, using mocked services.

### Risks to check

- **Self-corrections.** Wispr Flow is built for one person dictating and removes fillers. It may also clean up "do kilo, nahi nahi, dedh kilo" into "dedh kilo". That gives the right value but removes the evidence the user checks. Test with real notes.
- **Noisy, rambling, multi-speaker audio.** Wispr Flow's accuracy on kitchens, roads, shops and group conversations is unknown. Wispr Flow is not known to separate speakers, which matters for meetings and calls. The accuracy set (P0.3) should compare Wispr Flow with Sarvam on the same audio.
- **Rewritten text.** If Wispr Flow rewrites words or script (for example Devanagari to Roman), the rules must handle it.
- **No TTS.** As far as known, Wispr Flow has no text-to-speech API. Spoken answers still use the browser's voice or another service (P1.7).

## 3. Direction: Pakka for everyone

### The idea

Anyone can give Pakka a voice note, an audio file or a transcript, then say or pick what they want from it. Every answer stays tied to the exact words and seconds it came from, so the user can tap and hear the proof.

Examples:

| Who | Gives Pakka | Asks for |
|---|---|---|
| Home baker | Customer's WhatsApp order note | Order card, reply with UPI link (today's feature) |
| Parent | School group voice note | "Kal kya laana hai?" as a to-do list and a reminder |
| Student | Lecture recording | Summary, key points, a quiz |
| Elder | Doctor's spoken instructions | Medicine times in Kannada, read aloud |
| Family member | Long voice note from a relative | Short summary, reply draft |
| Worker | Meeting or call recording | Action items, who said what, a follow-up message |
| Anyone | Mixed Hindi-English note | Translation into English, Hindi or Kannada |

### What it asks for: outputs

Each output is a "recipe". A recipe turns a transcript into a result and cites its source.

- **Built in:** Summary, To-do list, Reminder or calendar event, Reply draft, Translation, Key points, Shopping list, Expense list, and Order card (the current business feature).
- **Custom ask:** the user speaks any request through Wispr Flow ("isme se sirf dates nikaal do", "Ramesh ne kya bola?"). The LLM answers, and must quote the transcript for every claim.
- **Across all notes:** "Pichle hafte Amma ne kya bola tha medicine ke baare mein?" searches every saved note, not one.

### Changes

1. **Data model.** Rename the core record from `orders` to `notes`. A note has a source (voice note, upload, recording, pasted transcript), a transcript, word timings and many saved outputs. Orders become one output type, with their fields kept as they are. `customers` becomes `people`. This needs a migration in `app/db.py`, which is at `SCHEMA_VERSION = 1` with no migration code yet.
2. **Transcript upload.** Accept pasted text and transcript files (`.txt`, `.srt`, `.vtt`, WhatsApp chat export `.txt`). Subtitle files carry timestamps, so tap-to-hear works when the audio is also uploaded.
3. **Recipe engine.** A new module turns a transcript and a recipe into a cited result. The current rule-based extractor stays as the Order card recipe and the Order card keeps working with no LLM key. All other recipes need an LLM. Keep the existing rule from `app/llm.py`: any claim that cannot be traced to the transcript is dropped or marked.
4. **Long transcripts.** The current LLM call sends the whole transcript in one request. Long recordings need chunking and a summary-of-summaries step, plus a cost and length cap per note.
5. **UI.** The home screen becomes a list of notes, not orders. A note screen shows the transcript with tap-to-hear, a row of recipe chips, a voice box ("What do you want from this note?"), and saved results. The business features (order list, digest, UPI, customers) move into an optional "Business mode" in Settings so they don't clutter the screen for everyone else.
6. **Actions on results.** Every result can be copied, sent on WhatsApp, read aloud, or saved as a reminder. Reminders need a scheduler and web push notifications, which the app doesn't have today.
7. **Accounts.** Today Pakka is a single-owner app with one optional shared access token (`ACCESS_TOKEN`). "Anyone can upload" on a hosted site needs real accounts, per-user data, storage limits and per-user rate limits. A lighter option for the hackathon is one self-hosted instance per person, as today. See open questions.
8. **Privacy.** Personal notes (health, family, money) are more sensitive than orders. Keep the current rules (delete audio after use unless kept, keys stay on the server), add per-note delete and a "delete everything" button, and state clearly which services receive the audio (Wispr Flow, Sarvam, the LLM provider).
9. **Languages.** Recipes run through the LLM, so they work in more languages than the hand-written rules. Hindi, Kannada and English stay first. Tamil, Telugu, Marathi and Bengali become cheap to add for recipes, not for the Order card rules.

### Trade-offs

- **Loses the sharpest pitch.** The current advantage is "Pakka listens to the customer". A general "upload audio and ask" tool competes with ChatGPT, Gemini, Otter, TurboScribe, and WhatsApp's own voice message transcripts. Pakka needs a reason to win against them (see the competitor section).
- **Needs an LLM.** Today the demo runs with zero keys. Most new recipes need an LLM key, so the zero-key demo shrinks to the Order card and search.
- **Track fit.** The hackathon has five tracks. A tool for everyone fits "Everyday access" better than "Small business". Changing track may not be allowed after submission.
- **Scope.** This is the largest change in the plan and touches the data model, the API, the UI and the README.

Suggested middle path: build the general note-and-recipe core, but demo it through two or three sharp stories (for example home baker, parent, elder) instead of "it does anything".

## 4. Bugs confirmed by running the extractor

Today is assumed to be 1 Dec 2026 in these runs. These affect the Order card recipe.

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
| "Is hafte ke orders" | Looks up a person named "hafte" | Week ranges are not parsed |
| "Total kitna kamaya?" | Full-text search | Revenue questions are not supported |

Hindi in Devanagari, Kannada script and plain Hinglish all parsed correctly on simple notes.

## 5. Bugs and risks found by reading the code

- **README overclaims.** It says a voice fix is applied "only after you say yes". The app shows a tap dialog and never listens for "haan". In a voice-first contest this will be noticed.
- **UPI link probably not tappable.** The confirmation message puts a `upi://pay?...` link in WhatsApp text. WhatsApp likely only makes http/https links tappable. Verify on a phone.
- **Wispr Flow always told the note is Hindi.** `second_pass` in `app/asr.py` hard-codes `"hi"`, even for Kannada notes. Fixed by section 2, change 3.
- **Sharing may break with an access token set.** The login cookie is `SameSite=Strict`. A share from WhatsApp is a cross-site POST, so the browser probably will not send the cookie. Verify on a phone.
- **Rate limit can be bypassed.** It keys on client IP, but uvicorn runs with `--forwarded-allow-ips='*'`, so a forged forwarded-IP header defeats it. The in-memory counter dict also grows without limit. This matters more if the app is opened to everyone.
- **Unpaid balances are missing.** "Pending payments" only counts unpaid advances on confirmed orders. Balance due (total minus paid) is not tracked.
- **Kannada spoken answers may be silent.** Answers use the browser's built-in speech, and many Android phones have no Kannada voice.
- **Tests fail without ffmpeg.** `tests/test_pipeline.py` and the dictation tests in `tests/test_wispr.py` need a `skipif`, like the one in `tests/test_api.py`.
- **Test coverage gap.** No test exercises the front end (`app/static/app.js`, 638 lines).

## 6. Competitor comparison

The hackathon ranks teams by highest total score. Criteria are published per round. The finale is on campus on 13 Dec 2026. Prizes: 1st place 7 L, 2nd 5 L, 3rd 3 L, 1.25 L each for 4th to 15th, plus a Singapore trip and Wispr interview access. Source: https://hackos.scaler.com/wispr

| Group | Examples | What they do well | What Pakka has that they do not |
|---|---|---|---|
| Same hackathon, Small business track | BhashaBahi, "Zero-Touch Ambient Voice Ledger", Inventa, a multi-branch inventory app (GitHub topic: wispr-flow) | Kirana ledgers and stock tracking, a crowded niche | A different user (home businesses) and a different input (incoming notes) |
| Same hackathon, other tracks | Voice-first Chrome side panel for older people, elder hearing and memory check, Boloo OPD intake, ASHA visit register (GitHub topics: wispr-flow, sarvam-ai) | One sharp job for one group of people | Works on any voice note, with cited, tap-to-hear answers |
| Other hackathon builds | BoloKhata (github.com/umangjain2805/BoloKhata), UdharBhai (dev.to), Kirana Copilot (devpost.com/software/kirana-copilot) | Streaming speech, spoken read-back with voice "haan" confirmation, catalog price fill-in, on-screen latency meter, WhatsApp bots that need no app install | Tap to hear each field, two-model cross-check, LLM that must cite its source words |
| Business apps | VoiceKhata, BolKhata, Udharbook AI, Kirana360, Awaaz | Billing, payment reminders, PDF reports | None of them turn an incoming voice note into an order |
| General tools (new with the "for everyone" direction) | ChatGPT, Gemini, Otter, TurboScribe, WhatsApp's built-in voice message transcripts | Huge reach, strong general models, no setup | Indian code-mixed speech, a dictionary of the user's own names and places, tap-to-hear proof for every answer, WhatsApp share-in, results that act (WhatsApp reply, UPI, reminder), and a fully spoken loop |

Pakka wins on trust and on Indian code-mixed speech. Against business apps it loses on everything after the first parse: multi-item orders, prices, balances, reminders and measured accuracy. Against general tools it loses on reach and model strength, so the pitch must lead with proof (tap to hear), Indian languages and actions, not with "it can answer anything".

Caveat: competitor details come from search snippets and one README. I did not inspect their code or demos.

## 7. Plan

### P0: before the next submission

1. **Make Wispr Flow the main transcriber.** All changes in section 2.
2. **Build the note-and-recipe core.** Section 3, changes 1 to 3 and 5: notes data model, transcript upload, recipe engine with citations, note screen with recipe chips and a voice box. Ship Summary, To-do list, Reply draft, Translation and Order card first.
3. **Publish accuracy numbers.** Build a labeled set of real audio across the demo stories (orders, school notes, doctor instructions), including noisy audio. Report per-field accuracy for the Order card, citation accuracy for the other recipes, and Wispr Flow vs Sarvam on the same audio. No competitor found publishes accuracy numbers.
4. **Close the voice loop.** After any read-back, listen for "haan / nahi / sari / illa" so a change needs no tap.
5. **Fix the Order card bugs in section 4.** Each table row becomes a regression test in `tests/test_nlp.py`.
6. **Fix the small bugs.** Skip ffmpeg tests when ffmpeg is missing, make the share cookie work for share-target posts, harden the rate limiter, and make the README match what the app does.
7. **Prepare the demo.** Host it on an HTTPS URL so judges can share a note from their own phone, and record a backup demo video.

### P1: differentiate

1. **Actions on results.** Reminders with web push, calendar events, WhatsApp send, read aloud (section 3, change 6).
2. **Ask across all notes.** Spoken questions over every saved note, with cited answers.
3. **Long recordings.** Chunking and summary-of-summaries (section 3, change 4).
4. **Business mode upgrades.** Line items with their own quantity and price; a catalog the owner speaks once ("chocolate cake 800 kilo"); balance due; marking payment when the customer says "advance bhej diya"; matching the name in the note to a saved person; delivery and payment reminders.
5. **UPI that works in WhatsApp.** An https `/pay/{id}` page that redirects to UPI and shows a QR code.
6. **Privacy controls.** Per-note delete, "delete everything", and a clear list of which services receive audio (section 3, change 8).
7. **Better spoken answers.** Wispr Flow has no text-to-speech, so use the browser voice with a fallback such as Sarvam Bulbul, so Kannada and Hindi answers are always heard.

### P2: only if time allows

- Accounts for a shared hosted instance (section 3, change 7).
- More languages for recipes: Tamil, Telugu, Marathi, Bengali.
- Speaker labels for meetings and calls.
- Recurring tiffin subscriptions in Business mode.
- Offline upload queue.
- Official WhatsApp bot. This conflicts with the current "no ban risk, no account access" promise, so it is a deliberate choice.

### Pitch

"Forward any voice note to Pakka and ask for what you need, in your own language. Every answer comes with the exact words it came from, so you can hear the proof."

Wispr Flow hears every voice in the app, the note and the user, with the user's own names and places as context. Demo two or three real stories (home baker, parent, elder) instead of a feature list. Back it with the accuracy table and interviews with 3 to 5 real users.

## 8. Open questions

- Which round is this for? Round 2 gives every team the same problem statement (27 Nov 2026) and Pakka may not fit it.
- Which track? "For everyone" fits "Everyday access" better than "Small business". Can the track still be changed?
- What are the judging criteria and the next deadline? These decide what to cut.
- What does "get whatever they want" cover? Pick the first recipes to ship, and decide whether free-form custom asks are in scope for the hackathon.
- Is an LLM key acceptable as a requirement for most recipes, or must the zero-key demo stay broad?
- Hosted accounts for everyone, or one self-hosted instance per person for now?
- Should Business mode stay in the product, or be dropped to keep the app simple?
- Are real voice notes available for the accuracy set? If not, they must be recorded or synthesized.
- Wispr Flow API limits: rate limits, pricing, maximum length, and whether word timestamps can be requested.
- If Wispr Flow removes self-corrections, should Pakka show only the final value, or keep Sarvam to show what was first said?

## 9. Suggested order of work

1. Wispr Flow as the main transcriber (P0.1), since everything else depends on it.
2. Notes data model and migration (P0.2, section 3 change 1), since recipes and the UI build on it.
3. Recipe engine with citations and the first five recipes (P0.2).
4. Note screen, recipe chips and voice box (P0.2), then the spoken yes/no loop (P0.4).
5. Order card bug fixes and small bug fixes (P0.5, P0.6).
6. Accuracy set and published numbers (P0.3).
7. Demo preparation (P0.7), then P1 items in order.
