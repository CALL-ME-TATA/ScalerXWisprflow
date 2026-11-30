"""Speech to text for incoming customer notes.

Primary: Sarvam Saaras in code-mix mode (Hindi words in Devanagari, English in
Latin script). Chosen from the Vaani benchmark (2026), where Saaras v3 had about
half of Whisper-large-v3's word error rate on real Hindi speech and a much
smaller penalty on English words inside Hindi.

The second pass for the cross-check is either the same service in a different
output mode (transliteration) or any HTTP endpoint, such as a self-hosted
IndicConformer, that returns {"transcript": "..."}.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx

from .audio import AudioInfo, slice_wav, split_points
from .config import Settings
from .wispr import DictationContext, WisprClient, WisprError

log = logging.getLogger("pakka.asr")


class ASRError(Exception):
    pass


class KeyNotSet(ASRError):
    pass


@dataclass
class Word:
    text: str
    start: float
    end: float


@dataclass
class Transcript:
    text: str
    words: list[Word] = field(default_factory=list)
    language: str | None = None
    timing: str = "exact"  # exact | estimated


def _parse_words(data: dict[str, Any], offset: float) -> list[Word]:
    words: list[Word] = []
    if isinstance(data.get("words"), list):
        for w in data["words"]:
            try:
                words.append(
                    Word(str(w.get("text") or w.get("word") or ""), float(w["start"]) + offset, float(w["end"]) + offset)
                )
            except (KeyError, TypeError, ValueError):
                continue
        return [w for w in words if w.text.strip()]
    ts = data.get("timestamps")
    if isinstance(ts, dict) and isinstance(ts.get("words"), list):
        starts = ts.get("start_time_seconds") or []
        ends = ts.get("end_time_seconds") or []
        for chunk, s, e in zip(ts["words"], starts, ends, strict=False):
            parts = str(chunk).split()
            if not parts:
                continue
            step = (float(e) - float(s)) / len(parts)
            for k, p in enumerate(parts):
                words.append(Word(p, offset + float(s) + k * step, offset + float(s) + (k + 1) * step))
    return words


def estimate_words(text: str, start: float, end: float) -> list[Word]:
    """Spread words across the speech region, weighted by length, when the API gives no timings."""
    parts = text.split()
    if not parts or end <= start:
        return []
    total = sum(len(p) + 1 for p in parts)
    out, t = [], start
    for p in parts:
        d = (end - start) * (len(p) + 1) / total
        out.append(Word(p, t, t + d))
        t += d
    return out


class SarvamClient:
    def __init__(self, settings: Settings, client: httpx.Client | None = None):
        if not settings.sarvam_enabled:
            raise KeyNotSet("Sarvam key not set")
        self.settings = settings
        self.client = client or httpx.Client(timeout=httpx.Timeout(60.0, connect=10.0))

    def _post(self, wav: bytes, mode: str) -> dict[str, Any]:
        key = self.settings.sarvam_api_key.get_secret_value() if self.settings.sarvam_api_key else ""
        data = {"model": self.settings.sarvam_model, "mode": mode, "with_timestamps": "true", "language_code": "unknown"}
        last: Exception | None = None
        for attempt in range(3):
            try:
                resp = self.client.post(
                    self.settings.sarvam_url,
                    headers={"api-subscription-key": key},
                    data=data,
                    files={"file": ("note.wav", wav, "audio/wav")},
                )
            except httpx.HTTPError as exc:
                last = exc
            else:
                if resp.status_code == 200:
                    return resp.json()
                if resp.status_code in (401, 403):
                    raise ASRError("The speech service rejected the API key")
                if resp.status_code not in (429, 500, 502, 503, 504):
                    raise ASRError(f"Speech service error {resp.status_code}")
                last = ASRError(f"Speech service busy ({resp.status_code})")
            time.sleep(0.6 * (2**attempt))
        raise ASRError(f"Speech service unavailable: {last}")

    def transcribe(self, wav_path: Path, info: AudioInfo, mode: str | None = None) -> Transcript:
        mode = mode or self.settings.sarvam_mode
        texts: list[str] = []
        words: list[Word] = []
        language = None
        timing = "exact"
        for start, end in split_points(info, self.settings.asr_chunk_seconds):
            data = self._post(slice_wav(wav_path, start, end), mode)
            text = str(data.get("transcript") or "").strip()
            language = language or data.get("language_code")
            chunk_words = _parse_words(data, start)
            if text and not chunk_words:
                chunk_words = estimate_words(text, start, end)
                timing = "estimated"
            texts.append(text)
            words.extend(chunk_words)
        return Transcript(" ".join(t for t in texts if t), words, language, timing)


class HttpASRClient:
    """Any endpoint that accepts a WAV upload as `file` and returns {"transcript": "..."}."""

    def __init__(self, url: str, client: httpx.Client | None = None):
        self.url = url
        self.client = client or httpx.Client(timeout=60.0)

    def transcribe(self, wav_path: Path, info: AudioInfo, mode: str | None = None) -> Transcript:
        texts = []
        for start, end in split_points(info, 28.0):
            resp = self.client.post(self.url, files={"file": ("note.wav", slice_wav(wav_path, start, end), "audio/wav")})
            if resp.status_code != 200:
                raise ASRError(f"Second speech model error {resp.status_code}")
            texts.append(str(resp.json().get("transcript") or ""))
        return Transcript(" ".join(texts).strip(), timing="estimated")


# Wispr Flow takes up to 25 MB per request. Five minutes of 16 kHz WAV is about
# 9.6 MB, or 12.8 MB as base64, so longer notes are sent in five-minute pieces.
WISPR_CHUNK_SECONDS = 300.0


class WisprNoteTranscriber:
    """Customer voice notes through Wispr Flow.

    Wispr Flow returns text without word timings, so word positions are spread
    across the speech in each piece and the order's timing is marked estimated.
    """

    def __init__(self, settings: Settings, client: httpx.Client | None = None):
        self.client = WisprClient(settings, client)

    def transcribe(self, wav_path: Path, info: AudioInfo, lang: str = "hi", dictionary: list[str] | None = None) -> Transcript:
        texts: list[str] = []
        words: list[Word] = []
        language = None
        for start, end in split_points(info, WISPR_CHUNK_SECONDS):
            ctx = DictationContext(purpose="customer_note", dictionary=dictionary or [])
            try:
                result = self.client.transcribe(slice_wav(wav_path, start, end), lang, ctx)
            except WisprError as exc:
                raise ASRError(str(exc)) from exc
            if result.text:
                texts.append(result.text)
                words.extend(estimate_words(result.text, start, end))
            language = language or result.detected_language
        return Transcript(" ".join(texts), words, language, timing="estimated")


def transcribe_with(
    mode: str,
    settings: Settings,
    wav_path: Path,
    info: AudioInfo,
    lang: str = "hi",
    dictionary: list[str] | None = None,
) -> Transcript:
    """Run one engine: wispr | sarvam | sarvam-translit | http."""
    if mode == "wispr":
        return WisprNoteTranscriber(settings).transcribe(wav_path, info, lang, dictionary)
    if mode == "sarvam":
        return SarvamClient(settings).transcribe(wav_path, info)
    if mode == "sarvam-translit":
        return SarvamClient(settings).transcribe(wav_path, info, mode="translit")
    if mode == "http" and settings.second_asr_url:
        return HttpASRClient(settings.second_asr_url).transcribe(wav_path, info)
    raise KeyNotSet("No speech key set: add WISPR_API_KEY or SARVAM_API_KEY to use audio notes")


def second_pass(
    settings: Settings, wav_path: Path, info: AudioInfo, lang: str = "hi", dictionary: list[str] | None = None
) -> Transcript | None:
    """Best effort: a failure here never blocks the order, it only skips the cross-check."""
    mode = settings.second_asr_mode
    if mode == "none":
        return None
    try:
        return transcribe_with(mode, settings, wav_path, info, lang, dictionary)
    except Exception as exc:  # noqa: BLE001 - cross-check must never fail the order
        log.warning("second transcription skipped: %s", exc)
    return None
