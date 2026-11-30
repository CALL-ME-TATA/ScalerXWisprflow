"""Wispr Flow API integration, against a mock of the documented endpoint."""

import base64
import json
import math
import struct
import wave
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.audio import analyse, ffmpeg_available
from app.config import Settings, get_settings
from app.wispr import DictationContext, WisprClient, WisprError, WisprKeyNotSet

captured: dict = {}


def _wav(path: Path, seconds: float = 2.0) -> bytes:
    rate = 16000
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(
            b"".join(struct.pack("<h", int(9000 * math.sin(2 * math.pi * 200 * n / rate))) for n in range(int(rate * seconds)))
        )
    return path.read_bytes()


def _handler(request: httpx.Request) -> httpx.Response:
    captured["url"] = str(request.url)
    captured["auth"] = request.headers.get("authorization")
    captured["body"] = json.loads(request.content)
    return httpx.Response(
        200,
        json={"id": "0b9c", "text": "Time shaam 5 baje.", "detected_language": "hi", "total_time": 420, "generated_tokens": 9},
    )


@pytest.fixture()
def wispr_mock(monkeypatch):
    original = WisprClient.__init__

    def patched(self, settings, client=None):
        original(self, settings, httpx.Client(transport=httpx.MockTransport(_handler)))

    monkeypatch.setattr(WisprClient, "__init__", patched)
    captured.clear()


def test_request_matches_wispr_api(tmp_path, wispr_mock):
    s = Settings(data_dir=tmp_path, wispr_api_key="wk_test")
    ctx = DictationContext(
        purpose="reply",
        dictionary=["Kuvempunagar", "Ramesh"],
        before_text="Haan ji",
        conversation_id="order-1",
        participants=["Ramesh"],
        messages=[{"role": "human", "content": "dedh kilo cake"}],
    )
    r = WisprClient(s).transcribe(_wav(tmp_path / "a.wav"), "hi", ctx)
    assert r.text == "Time shaam 5 baje." and r.detected_language == "hi"
    assert captured["url"] == "https://platform-api.wisprflow.ai/api/v1/dash/api"
    assert captured["auth"] == "Bearer wk_test"
    body = captured["body"]
    assert base64.b64decode(body["audio"])[:4] == b"RIFF"
    assert body["language"] == ["hi", "en"]
    assert body["context"]["app"]["name"] == "Pakka"
    assert "Kuvempunagar" in body["context"]["dictionary_context"]
    assert body["context"]["textbox_contents"]["before_text"] == "Haan ji"
    assert body["context"]["conversation"]["messages"][0] == {"role": "human", "content": "dedh kilo cake"}


def test_language_follows_app_language(tmp_path):
    s = Settings(data_dir=tmp_path, wispr_api_key="k")
    c = WisprClient(s, httpx.Client(transport=httpx.MockTransport(_handler)))
    assert c.languages("kn") == ["kn", "en"]
    assert c.languages("en") == ["en"]
    s2 = Settings(data_dir=tmp_path, wispr_api_key="k", wispr_languages="hi")
    assert WisprClient(s2, httpx.Client(transport=httpx.MockTransport(_handler))).languages("kn") == ["hi"]


def test_no_key_and_bad_key(tmp_path):
    with pytest.raises(WisprKeyNotSet):
        WisprClient(Settings(data_dir=tmp_path))
    bad = WisprClient(
        Settings(data_dir=tmp_path, wispr_api_key="k"), httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(401)))
    )
    with pytest.raises(WisprError, match="rejected"):
        bad.transcribe(b"RIFF" + b"\0" * 200)


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("SEED_DEMO_DATA", "false")
    monkeypatch.delenv("ACCESS_TOKEN", raising=False)
    get_settings.cache_clear()
    from app.main import _hits, app

    _hits.clear()

    def make():
        get_settings.cache_clear()
        return TestClient(app)

    yield make
    get_settings.cache_clear()


def test_dictate_endpoint_without_key(client, monkeypatch, tmp_path):
    monkeypatch.delenv("WISPR_API_KEY", raising=False)
    with client() as c:
        assert c.get("/api/config").json()["wispr"] is False
        r = c.post("/api/dictate", files={"file": ("d.wav", _wav(tmp_path / "d.wav"), "audio/wav")}, data={"purpose": "ask"})
        assert r.status_code == 503 and "Wispr Flow key not set" in r.json()["detail"]


needs_ffmpeg = pytest.mark.skipif(not ffmpeg_available(), reason="ffmpeg not installed")


@needs_ffmpeg
def test_dictate_endpoint_with_context(client, monkeypatch, tmp_path, wispr_mock):
    monkeypatch.setenv("WISPR_API_KEY", "wk_live")
    with client() as c:
        assert c.get("/api/config").json()["wispr"] is True
        cust = c.post("/api/customers", json={"name": "Ramesh"}).json()
        order = c.post(
            "/api/orders/text", json={"text": "dedh kilo cake Saturday, Kuvempunagar", "customer_id": cust["id"]}
        ).json()
        r = c.post(
            "/api/dictate",
            files={"file": ("d.wav", _wav(tmp_path / "d.wav"), "audio/wav")},
            data={"purpose": "reply", "lang": "hi", "order_id": str(order["id"]), "before_text": "Haan ji"},
        )
        assert r.status_code == 200, r.text
        assert r.json() == {"text": "Time shaam 5 baje.", "detected_language": "hi", "engine": "wispr-flow", "total_time_ms": 420}
        ctx = captured["body"]["context"]
        assert "Ramesh" in ctx["dictionary_context"] and "Kuvempunagar" in ctx["dictionary_context"]
        assert ctx["conversation"]["participants"] == ["Ramesh"]
        assert "dedh kilo cake" in ctx["conversation"]["messages"][0]["content"]
        # Temporary recordings are cleaned up
        assert not list((tmp_path / "audio").glob("*"))


@needs_ffmpeg
def test_dictate_rejects_silence(client, monkeypatch, tmp_path, wispr_mock):
    monkeypatch.setenv("WISPR_API_KEY", "wk_live")
    silent = tmp_path / "s.wav"
    with wave.open(str(silent), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(b"\0\0" * 16000)
    assert analyse(silent).voiced_seconds == 0
    with client() as c:
        r = c.post("/api/dictate", files={"file": ("s.wav", silent.read_bytes(), "audio/wav")}, data={"purpose": "ask"})
        assert r.status_code == 422 and "No speech" in r.json()["detail"]


@needs_ffmpeg
def test_spoken_answer_through_wispr(client, monkeypatch, tmp_path):
    """The owner's spoken answer goes to Wispr Flow with the read-back as the conversation."""
    monkeypatch.setenv("WISPR_API_KEY", "wk_live")

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = json.loads(request.content)
        return httpx.Response(200, json={"text": "Haan ji, sahi hai.", "detected_language": "hi", "total_time": 300})

    original = WisprClient.__init__
    monkeypatch.setattr(
        WisprClient,
        "__init__",
        lambda self, settings, client=None: original(self, settings, httpx.Client(transport=httpx.MockTransport(handler))),
    )
    captured.clear()
    with client() as c:
        r = c.post(
            "/api/yesno",
            files={"file": ("a.wav", _wav(tmp_path / "a.wav"), "audio/wav")},
            data={"lang": "hi", "readback": "Time shaam 5 baje kar dun? Sahi hai?"},
        )
        assert r.status_code == 200, r.text
        assert r.json() == {"answer": "yes", "heard": "Haan ji, sahi hai."}
        ctx = captured["body"]["context"]
        assert ctx["conversation"]["participants"] == ["Pakka"]
        assert "Sahi hai?" in ctx["conversation"]["messages"][0]["content"]
        assert "haan" in ctx["dictionary_context"] and "illa" in ctx["dictionary_context"]


def test_spoken_answer_needs_key_for_audio(client, monkeypatch, tmp_path):
    monkeypatch.delenv("WISPR_API_KEY", raising=False)
    with client() as c:
        r = c.post("/api/yesno", files={"file": ("a.wav", b"RIFF0000", "audio/wav")})
        assert r.status_code == 503
        # the browser's own transcript still works without any key
        assert c.post("/api/yesno", data={"text": "nahi, galat hai"}).json()["answer"] == "no"
