"""Audio pipeline with the speech service mocked: upload -> convert -> transcribe -> cross-check -> card."""

import math
import struct
import wave
from pathlib import Path

import httpx
import pytest

from app.asr import SarvamClient
from app.config import Settings
from app.db import Database
from app.services import OrderService

TRANSCRIPT = "Saturday ko do kilo chocolate cake, nahi nahi, dedh kilo, shaam 5 baje"


def _speech_like(path: Path) -> None:
    rate = 16000
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        frames = bytearray()
        for n in range(rate * 6):
            t = n / rate
            on = 0.5 <= t < 5.5
            frames += struct.pack("<h", int(9000 * math.sin(2 * math.pi * 180 * t)) if on else 0)
        w.writeframes(bytes(frames))


def _mock_transport(alt: str):
    def handler(request: httpx.Request) -> httpx.Response:
        body = request.content.decode("latin-1")
        if 'name="mode"\r\n\r\ntranslit' in body:
            return httpx.Response(200, json={"transcript": alt})
        words = TRANSCRIPT.replace(",", "").split()
        step = 5.0 / len(words)
        return httpx.Response(
            200,
            json={
                "transcript": TRANSCRIPT,
                "language_code": "hi-IN",
                "words": [{"text": w, "start": round(i * step, 2), "end": round((i + 1) * step, 2)} for i, w in enumerate(words)],
            },
        )

    return httpx.MockTransport(handler)


@pytest.mark.parametrize(
    "alt,expect_status",
    [
        ("Saturday ko do kilo chocolate cake nahi nahi dedh kilo shaam 5 baje", "ok"),
        ("Saturday ko do kilo chocolate cake nahi nahi dhai kilo shaam 5 baje", "check"),
    ],
)
def test_audio_order_pipeline(tmp_path, monkeypatch, alt, expect_status):
    settings = Settings(data_dir=tmp_path, sarvam_api_key="test-key", seed_demo_data=False)
    settings.audio_dir.mkdir(parents=True, exist_ok=True)
    db = Database(settings.db_path)
    db.init()
    service = OrderService(settings, db)

    original_init = SarvamClient.__init__

    def patched(self, s, client=None):
        original_init(self, s, httpx.Client(transport=_mock_transport(alt)))

    monkeypatch.setattr(SarvamClient, "__init__", patched)

    src = tmp_path / "note.wav"
    _speech_like(src)
    path = service.store_upload("note.wav", src.read_bytes())
    oid = service.create_from_audio(path, None)
    service.process_audio(oid)

    order = db.get_order(oid)
    assert order["state"] == "draft", order.get("error")
    q = order["fields"]["quantity"]
    assert q["value"] == {"amount": 1.5, "unit": "kg"}
    assert q["status"] == expect_status
    assert q["t_start"] is not None and q["t_end"] > q["t_start"]
    assert order["fields"]["delivery_time"]["value"] == "17:00"
    assert Path(order["audio_path"]).exists()

    service.confirm(oid, "ok", "en")
    assert not Path(order["audio_path"]).exists()  # voice note deleted after confirming
