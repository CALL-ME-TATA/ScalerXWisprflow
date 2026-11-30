# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Existing: plain HTML/CSS/JS PWA served by FastAPI (`app/static/`), no build step. Keep it that way.

## Users

Home bakers, tiffin services, tailors and other micro-business owners in India (Hinglish and Kannada-English speakers). They take orders as rambling, code-mixed WhatsApp voice notes, often one-handed on an Android phone in a kitchen or workshop, with flour on their hands and in uneven light. They think and speak in mixed Hindi, English and Kannada, and do not want to type orders into English forms. (Inferred from README; not interviewed.)

## Product Purpose

Pakka turns a customer's WhatsApp voice note into a confirmed, paid order, and lets the owner fix, reply and search by speaking. Success: the owner never types, never re-listens to a whole note to check one number, and sends a confirmation with a UPI link in under a minute. Built for India Runs on Voice (Scaler x Wispr Flow), Small business track, team Dancing Burgers.

## Positioning

Every extracted detail (item, quantity, date, address, advance) is tied to the exact second it was said, so verifying "1.5 kg" is one tap. The system never guesses: missing values are marked missing, numbers two speech models disagree on are marked check, and spoken self-corrections keep the final value. Voice fixes are read back ("Sahi hai?") and applied only after yes.

## Operating Context

- Entry: Android share sheet from WhatsApp (Web Share Target PWA), audio upload or record, or typed/dictated text.
- Owner speech goes through Wispr Flow (API when keyed, else the Wispr app typing into any field, else the browser's recognition).
- Flows: order list, order card (fields with audio timestamps, transcript with highlight, ask-customer prompt, fix by voice, confirm with spoken reply, WhatsApp send, copy, mark advance paid, mark delivered, cancel, delete), new order, customers, settings, spoken ask ("Saturday ke kitne orders hain?"), tomorrow digest read aloud.
- Three UI languages: Hinglish (Roman), English, Kannada script. Language switch in the app bar.
- Order states: processing, draft, check (draft with flagged fields), unclear, failed, confirmed (Pakka), delivered, cancelled.
- Field statuses: ok, check, missing.

## Capabilities and Constraints

- Must keep working: all routes (`#/`, `#/new`, `#/orders/:id`, `#/customers`, `#/settings`), every API call in `app/static/app.js`, the service worker, the manifest and share target, the access-token login dialog, speech synthesis read-backs.
- Self-hosted fonts only (OFL). Mukta (Latin + Devanagari) and Noto Sans Kannada are present; any replacement face must cover Latin, Devanagari and Kannada and be self-hosted.
- Terminology: "Pakka" = confirmed. Never say "AI-powered" to the owner. Hinglish copy is Roman script.
- Accessibility: 48 px touch targets, visible focus, reduced-motion support, bottom tab bar on phones.
- The product never invents values; the interface must make "missing" and "check" unmistakable and never visually equal to "ok".

## Brand Commitments

Name: Pakka ("voice note aaya, order pakka"). Existing app icon at `app/static/icons/`. No other binding visual commitments; the current look (ballpoint-blue notebook ledger) is evidence only and is to be replaced.

## Evidence on Hand

Three seeded demo orders (synthetic). No real customers, testimonials or metrics. Research table in README (Vaani Benchmark, Careless Whisper) is documentation, not UI copy.

## Product Principles

1. Voice first, never typing: every input is speakable; nothing asks the owner to type an order.
2. Never guess: doubt is shown, not hidden.
3. Proof is one tap away: any value plays the second it was said.
4. Nothing is sent or changed until the owner says yes.
5. The owner's language is the interface's language.

## Accessibility & Inclusion

Users read Roman Hinglish, Devanagari-adjacent loanwords and Kannada script. Low-end Android, bright kitchens, one-handed, possibly low literacy in English. Large type, strong contrast, icon-plus-label controls.
