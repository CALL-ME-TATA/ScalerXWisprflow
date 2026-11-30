"""Audio pipeline with the speech service mocked: upload -> convert -> transcribe -> cross-check -> card."""

import math
import struct
import wave
from pathlib import Path

import httpx
import pytest

from app.asr import SarvamClient
from app.audio import ffmpeg_available
from app.config import Settings
from app.db import Database
from app.services import OrderService

# The pipeline converts audio with ffmpeg; skip on machines without it (CI installs it).
pytestmark = pytest.mark.skipif(not ffmpeg_available(), reason="ffmpeg not installed")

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


# ---------------------------------------------------------------- Wispr Flow as the main transcriber
WISPR_TEXT = "Saturday ko do kilo chocolate cake, nahi nahi, dedh kilo, shaam 5 baje"
wispr_requests: list[dict] = []


def _wispr_transport(text: str):
    def handler(request: httpx.Request) -> httpx.Response:
        import json as _json

        wispr_requests.append(_json.loads(request.content))
        return httpx.Response(200, json={"id": "x", "text": text, "detected_language": "hi", "total_time": 300})

    return httpx.MockTransport(handler)


def _service(tmp_path, **kw):
    settings = Settings(data_dir=tmp_path, seed_demo_data=False, **kw)
    settings.audio_dir.mkdir(parents=True, exist_ok=True)
    db = Database(settings.db_path)
    db.init()
    return settings, db, OrderService(settings, db)


def _patch_wispr(monkeypatch, text=WISPR_TEXT):
    from app.wispr import WisprClient

    original = WisprClient.__init__

    def patched(self, settings, client=None):
        original(self, settings, httpx.Client(transport=_wispr_transport(text)))

    monkeypatch.setattr(WisprClient, "__init__", patched)
    wispr_requests.clear()


def _run(tmp_path, service, db):
    src = tmp_path / "note.wav"
    _speech_like(src)
    oid = service.create_from_audio(service.store_upload("note.wav", src.read_bytes()), None)
    service.process_audio(oid)
    return db.get_order(oid)


def test_wispr_key_alone_turns_on_audio_notes(tmp_path, monkeypatch):
    settings, db, service = _service(tmp_path, wispr_api_key="wk")
    assert settings.speech_enabled and settings.primary_asr_mode == "wispr" and settings.second_asr_mode == "none"
    _patch_wispr(monkeypatch)
    order = _run(tmp_path, service, db)
    assert order["state"] == "draft", order.get("error")
    assert order["asr"] == "wispr"
    assert order["timing"] == "estimated"  # Wispr gives no word timings
    q = order["fields"]["quantity"]
    assert q["value"] == {"amount": 1.5, "unit": "kg"} and q["t_start"] is not None
    assert order["process_ms"] is not None
    # The business dictionary and language go to Wispr Flow
    body = wispr_requests[0]
    assert body["language"] == ["hi", "en"]
    assert "Pakka" in body["context"]["dictionary_context"]


def test_wispr_uses_app_language_for_customer_notes(tmp_path, monkeypatch):
    settings, db, service = _service(tmp_path, wispr_api_key="wk")
    service.update_settings({"language": "kn"})
    _patch_wispr(monkeypatch, "ondu kilo cake naale")
    _run(tmp_path, service, db)
    assert wispr_requests[0]["language"] == ["kn", "en"]


@pytest.mark.parametrize(
    "sarvam_text,expect_status",
    [
        ("Saturday ko do kilo chocolate cake nahi nahi dedh kilo shaam 5 baje", "ok"),
        ("Saturday ko do kilo chocolate cake nahi nahi dhai kilo shaam 5 baje", "check"),
    ],
)
def test_wispr_primary_with_sarvam_cross_check_and_timestamps(tmp_path, monkeypatch, sarvam_text, expect_status):
    settings, db, service = _service(tmp_path, wispr_api_key="wk", sarvam_api_key="sk")
    assert settings.primary_asr_mode == "wispr" and settings.second_asr_mode == "sarvam"
    _patch_wispr(monkeypatch)
    global TRANSCRIPT
    original_transcript = TRANSCRIPT
    TRANSCRIPT = sarvam_text
    try:
        original_init = SarvamClient.__init__

        def patched(self, s, client=None):
            original_init(self, s, httpx.Client(transport=_mock_transport(sarvam_text)))

        monkeypatch.setattr(SarvamClient, "__init__", patched)
        order = _run(tmp_path, service, db)
    finally:
        TRANSCRIPT = original_transcript
    assert order["state"] == "draft", order.get("error")
    assert order["asr"] == "wispr+sarvam"
    assert order["transcript"] == WISPR_TEXT and order["transcript_alt"] == sarvam_text
    assert order["fields"]["quantity"]["status"] == expect_status
    if expect_status == "ok":
        assert order["timing"] == "exact"  # seconds come from Sarvam's word timestamps


def test_wispr_failure_marks_order_failed(tmp_path, monkeypatch):
    from app.wispr import WisprClient

    settings, db, service = _service(tmp_path, wispr_api_key="wk")
    original = WisprClient.__init__

    def patched(self, s, client=None):
        original(self, s, httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(401))))

    monkeypatch.setattr(WisprClient, "__init__", patched)
    order = _run(tmp_path, service, db)
    assert order["state"] == "failed" and "rejected" in order["error"]


def test_voice_followup_keeps_tap_to_hear(tmp_path, monkeypatch):
    """A follow-up voice note updates the open order; its words stay playable from the order."""
    settings, db, service = _service(tmp_path, wispr_api_key="wk")
    cust = db.create_customer("Kavya", None, settings.now_iso())
    first = service.create_from_text("ek kilo red velvet cake kal shaam 6 baje", cust["id"])
    _patch_wispr(monkeypatch, "Kavya ka order, time shaam 7 baje kar do")
    note = _run(tmp_path, service, db)
    assert note["state"] == "followup" and note["followup"]["candidates"] == [first["id"]]
    merged = service.merge_followup(note["id"], first["id"])
    t = merged["fields"]["delivery_time"]
    assert t["display"] == "7:00 PM" and t["from_order"] == note["id"] and t["t_start"] is not None
    assert merged["followup"]["merged"][0]["audio"] is True
    assert Path(db.get_order(note["id"])["audio_path"]).exists()  # kept for tap-to-hear
    # Settling the order releases the follow-up's recording too.
    service.update(first["id"], state="delivered")
    assert db.get_order(note["id"])["audio_path"] is None
