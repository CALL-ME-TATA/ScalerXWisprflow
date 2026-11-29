"""Wispr Flow voice interface API.

Pakka uses Wispr Flow for everything the owner says (fixes, replies, questions,
dictated notes), and optionally as the second "ear" that cross-checks an incoming
customer note.

Context makes Flow better at Indian names and places: Pakka sends the owner's
customer names, areas and items as `dictionary_context`, the text already in the
box as `textbox_contents`, and, when replying, the customer's note as the
`conversation`, so the reply is formatted for that chat.

API: POST https://platform-api.wisprflow.ai/api/v1/dash/api
     Authorization: Bearer <key>
     {"audio": <base64 16 kHz WAV>, "language": [...], "context": {...}}
  -> {"id", "text", "detected_language", "total_time", "generated_tokens"}
"""

from __future__ import annotations

import base64
import logging
import time
from dataclasses import dataclass, field
from typing import Any

import httpx

from .config import Settings

log = logging.getLogger("pakka.wispr")

MAX_AUDIO_BYTES = 25 * 1024 * 1024
LANGUAGES = {"hi": ["hi", "en"], "kn": ["kn", "en"], "en": ["en"]}


class WisprError(Exception):
    pass


class WisprKeyNotSet(WisprError):
    pass


@dataclass
class DictationContext:
    purpose: str = "note"  # ask | fix | reply | note | customer_note
    dictionary: list[str] = field(default_factory=list)
    before_text: str = ""
    selected_text: str = ""
    after_text: str = ""
    conversation_id: str | None = None
    participants: list[str] = field(default_factory=list)
    messages: list[dict[str, str]] = field(default_factory=list)
    user_first_name: str | None = None

    def to_api(self) -> dict[str, Any]:
        ctx: dict[str, Any] = {
            "app": {"name": "Pakka", "type": "other"},
            "dictionary_context": sorted({w for w in self.dictionary if w and len(w) < 60})[:200],
            "textbox_contents": {
                "before_text": self.before_text[-2000:],
                "selected_text": self.selected_text[:2000],
                "after_text": self.after_text[:2000],
            },
        }
        if self.user_first_name:
            ctx["user_first_name"] = self.user_first_name
        if self.conversation_id and self.messages:
            ctx["conversation"] = {
                "id": self.conversation_id,
                "participants": self.participants,
                "messages": self.messages[-10:],
            }
        return ctx


@dataclass
class Dictation:
    text: str
    detected_language: str | None
    total_time_ms: int | None


class WisprClient:
    def __init__(self, settings: Settings, client: httpx.Client | None = None):
        if not settings.wispr_enabled:
            raise WisprKeyNotSet("Wispr Flow key not set: add WISPR_API_KEY to dictate through the Wispr Flow API")
        self.settings = settings
        self.client = client or httpx.Client(timeout=httpx.Timeout(45.0, connect=10.0))

    def languages(self, lang: str) -> list[str]:
        if self.settings.wispr_languages:
            return [x.strip() for x in self.settings.wispr_languages.split(",") if x.strip()]
        return LANGUAGES.get(lang, ["hi", "en"])

    def transcribe(self, wav: bytes, lang: str = "hi", context: DictationContext | None = None) -> Dictation:
        if len(wav) > MAX_AUDIO_BYTES:
            raise WisprError("Recording is longer than Wispr Flow accepts (25 MB)")
        key = self.settings.wispr_api_key.get_secret_value() if self.settings.wispr_api_key else ""
        body = {
            "audio": base64.b64encode(wav).decode("ascii"),
            "language": self.languages(lang),
            "context": (context or DictationContext()).to_api(),
        }
        last: Exception | None = None
        for attempt in range(3):
            try:
                resp = self.client.post(self.settings.wispr_url, headers={"Authorization": f"Bearer {key}"}, json=body)
            except httpx.HTTPError as exc:
                last = exc
            else:
                if resp.status_code == 200:
                    data = resp.json()
                    return Dictation(
                        text=str(data.get("text") or "").strip(),
                        detected_language=data.get("detected_language"),
                        total_time_ms=data.get("total_time"),
                    )
                if resp.status_code == 401:
                    raise WisprError("Wispr Flow rejected the API key")
                if resp.status_code in (400, 413):
                    detail = _detail(resp)
                    raise WisprError(f"Wispr Flow could not use this recording: {detail}")
                last = WisprError(f"Wispr Flow error {resp.status_code}")
                if resp.status_code not in (429, 500, 502, 503, 504):
                    raise last
            time.sleep(0.5 * (2**attempt))
        raise WisprError(f"Wispr Flow unavailable: {last}")


def _detail(resp: httpx.Response) -> str:
    try:
        return str(resp.json().get("detail") or resp.status_code)
    except ValueError:
        return str(resp.status_code)
