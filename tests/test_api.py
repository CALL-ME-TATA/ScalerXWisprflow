import math
import struct
import wave
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.audio import analyse, convert_to_wav, ffmpeg_available, split_points
from app.config import get_settings


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("SEED_DEMO_DATA", "false")
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("ACCESS_TOKEN", raising=False)
    get_settings.cache_clear()
    from app.main import _hits, app

    _hits.clear()
    with TestClient(app) as c:
        yield c
    get_settings.cache_clear()


def test_starts_without_keys(client):
    assert client.get("/api/health").json()["status"] == "ok"
    cfg = client.get("/api/config").json()
    assert cfg["speech"] is False and "wispr_api_key" in cfg["speech_message"].lower()
    assert cfg["primary_asr"] == "none" and cfg["second_asr"] == "none"
    page = client.get("/")
    assert page.status_code == 200 and "Pakka" in page.text
    assert client.get("/manifest.webmanifest").json()["share_target"]["action"] == "/share-target"


def test_audio_without_key_says_key_not_set(client):
    r = client.post("/api/orders/audio", files={"file": ("a.ogg", b"x" * 500, "audio/ogg")})
    assert r.status_code == 503 and "audio notes are off" in r.json()["detail"].lower()


def test_full_text_flow(client):
    c = client.post("/api/customers", json={"name": "Ramesh", "phone": "9845000001"}).json()
    o = client.post(
        "/api/orders/text",
        json={
            "text": "Saturday ko do kilo chocolate cake, nahi nahi, dedh kilo, Kuvempunagar wala address, advance 500",
            "customer_id": c["id"],
        },
    ).json()
    assert o["state"] == "draft"
    assert o["fields"]["quantity"]["display"] == "1.5 kg"
    assert o["fields"]["delivery_time"]["status"] == "missing"

    p = client.post(f"/api/orders/{o['id']}/command", json={"text": "time shaam 5 baje", "lang": "hi"}).json()
    assert p["understood"] and "Sahi hai?" in p["readback"]
    o = client.post(f"/api/orders/{o['id']}/apply", json={"changes": p["changes"]}).json()
    assert o["fields"]["delivery_time"]["value"] == "17:00" and o["delivery_time"] == "17:00"

    client.put("/api/settings", json={"business_name": "Riya Bakes", "upi_vpa": "riya@okaxis"})
    r = client.post(f"/api/orders/{o['id']}/confirm", json={"reply": "haan ji ho jayega", "lang": "en"}).json()
    assert r["order"]["state"] == "confirmed"
    # WhatsApp does not open upi:// links, so the message carries the https pay page
    assert "Pay ₹500 advance by UPI: http://testserver/pay/" in r["message"]
    assert r["upi_link"].startswith("upi://pay?pa=riya@okaxis") and "am=500" in r["upi_link"]
    assert r["whatsapp_link"].startswith("https://wa.me/919845000001")
    assert "Address: Kuvempunagar" in r["message"]
    page = client.get(r["pay_url"].replace("http://testserver", ""))
    assert page.status_code == 200 and "text/html" in page.headers["content-type"]
    assert "Riya Bakes" in page.text and "₹500" in page.text and "upi://pay?pa=riya@okaxis" in page.text
    assert "<svg" in page.text and "9845000001" not in page.text  # QR code, and no phone number
    assert "Kuvempunagar" not in page.text  # nor the address
    assert page.headers["cache-control"] == "no-store"
    assert client.get("/pay/0123456789abcdef0123").status_code == 404

    a = client.post("/api/ask", json={"text": "Ramesh ka address kya tha?", "lang": "en"}).json()
    assert a["intent"] == "customer_field" and "Kuvempunagar" in a["answer"]
    a = client.post("/api/ask", json={"text": "kiska payment baaki hai", "lang": "en"}).json()
    assert a["intent"] == "pending_payments" and len(a["orders"]) == 1

    o = client.patch(f"/api/orders/{o['id']}", json={"advance_paid": True}).json()
    assert o["advance_paid"] is True
    a = client.post("/api/ask", json={"text": "kiska payment baaki hai", "lang": "en"}).json()
    assert a["orders"] == []


def test_validation_and_not_found(client):
    assert client.post("/api/orders/text", json={"text": ""}).status_code == 422
    assert client.get("/api/orders/999").status_code == 404
    assert client.post("/api/orders/text", json={"text": "cake", "customer_id": 999}).status_code == 422
    assert client.put("/api/settings", json={"language": "fr"}).status_code == 422


def test_security_headers(client):
    r = client.get("/api/health")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert "default-src 'self'" in r.headers["Content-Security-Policy"]


def test_access_token(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("ACCESS_TOKEN", "s3cret")
    monkeypatch.setenv("SEED_DEMO_DATA", "false")
    get_settings.cache_clear()
    from app.main import _hits, app

    _hits.clear()
    with TestClient(app) as c:
        assert c.get("/api/orders").status_code == 401
        assert c.get("/api/health").status_code == 200
        assert c.post("/api/login", json={"token": "nope"}).status_code == 401
        assert c.post("/api/login", json={"token": "s3cret"}).status_code == 200
        assert c.get("/api/orders").status_code == 200
    get_settings.cache_clear()


def _tone(path: Path, seconds: float, silence_lead: float = 1.0) -> None:
    rate = 16000
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        frames = bytearray()
        for n in range(int(rate * (silence_lead + seconds + 1.0))):
            t = n / rate
            on = silence_lead <= t < silence_lead + seconds
            frames += struct.pack("<h", int(8000 * math.sin(2 * math.pi * 220 * t)) if on else 0)
        w.writeframes(bytes(frames))


def test_audio_analysis_and_chunking(tmp_path):
    p = tmp_path / "tone.wav"
    _tone(p, 70.0)
    info = analyse(p)
    assert 69 <= info.voiced_seconds <= 71
    assert 0.5 <= info.speech_start <= 1.0
    chunks = split_points(info, 28.0)
    assert len(chunks) >= 3 and all(e - s <= 28.0 + 1e-6 for s, e in chunks)
    assert chunks[0][0] == info.speech_start and chunks[-1][1] == info.speech_end
    assert all(a[1] == b[0] for a, b in zip(chunks, chunks[1:], strict=False))  # contiguous, nothing dropped


@pytest.mark.skipif(not ffmpeg_available(), reason="ffmpeg not installed")
def test_convert_to_wav(tmp_path):
    src = tmp_path / "in.wav"
    _tone(src, 2.0)
    out = tmp_path / "out.wav"
    convert_to_wav(src, out, 600)
    assert analyse(out).voiced_seconds > 1.5


def test_old_database_is_migrated_without_losing_orders(tmp_path):
    import sqlite3

    from app.db import SCHEMA, SCHEMA_VERSION, Database

    path = tmp_path / "old.db"
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    conn.execute("INSERT INTO meta(key, value) VALUES ('schema_version', '1')")
    conn.execute(
        "INSERT INTO orders(state, source, transcript, created_at, updated_at) VALUES ('draft', 'text', 'ek cake', 'x', 'x')"
    )
    conn.commit()
    conn.close()
    db = Database(path)
    db.init()
    db.init()  # running again is a no-op
    order = db.get_order(1)
    assert order["transcript"] == "ek cake" and order["items"] == [] and order["payments"] == []
    with db.connect() as c:
        assert c.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()[0] == str(SCHEMA_VERSION)


def test_week_and_revenue_questions(client):
    o1 = client.post("/api/orders/text", json={"text": "aaj 2 blouse, rate 450 per blouse"}).json()
    assert o1["items"][0]["total"] == 900 and o1["fields"]["price"]["value"] == 900
    o2 = client.post("/api/orders/text", json={"text": "aaj ek cake, total 1800, advance 500"}).json()
    for o in (o1, o2):
        client.post(f"/api/orders/{o['id']}/confirm", json={"reply": "ok", "lang": "en"})
    client.patch(f"/api/orders/{o2['id']}", json={"advance_paid": True})
    a = client.post("/api/ask", json={"text": "is hafte ke orders", "lang": "en"}).json()
    assert a["intent"] == "list_by_range" and len(a["orders"]) == 2
    a = client.post("/api/ask", json={"text": "is hafte kitna kamaya", "lang": "en"}).json()
    assert a["intent"] == "revenue"
    assert "₹2700" in a["answer"] and "₹500 received" in a["answer"]
    a = client.post("/api/ask", json={"text": "Total kitna kamaya?", "lang": "hi"}).json()
    assert a["answer"].startswith("Ab tak")


def test_recurring_order_is_stored(client):
    o = client.post("/api/orders/text", json={"text": "Monday se Friday roz 2 tiffin, rate 120 per tiffin"}).json()
    assert o["recurrence"] == {"days": [0, 1, 2, 3, 4], "label": "Every Mon–Fri"}
    assert o["items"][0]["total"] == 240


def test_rate_limiter_is_bounded_and_global():
    from app.main import RateLimiter

    rl = RateLimiter(max_clients=3)
    for k in range(10):
        assert rl.allow(f"ip{k}", per_client=5, global_limit=100)
    assert len(rl.hits) == 3  # oldest clients are dropped, memory stays bounded
    rl.clear()
    assert all(rl.allow("a", 2, 100) for _ in range(2)) and not rl.allow("a", 2, 100)
    rl.clear()
    assert all(rl.allow(f"x{k}", 5, 3) for k in range(3)) and not rl.allow("new", 5, 3)


def test_forged_forwarded_header_does_not_reset_limit(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("SEED_DEMO_DATA", "false")
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "3")
    monkeypatch.delenv("ACCESS_TOKEN", raising=False)
    get_settings.cache_clear()
    from app.main import _hits, app

    _hits.clear()
    with TestClient(app) as c:
        codes = [
            c.post("/api/customers", json={"name": "x"}, headers={"X-Forwarded-For": f"10.0.0.{k}"}).status_code for k in range(5)
        ]
    assert codes[:3] == [201, 201, 201] and codes[3:] == [429, 429]
    get_settings.cache_clear()


def test_share_without_cookie_waits_in_inbox(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("ACCESS_TOKEN", "s3cret")
    monkeypatch.setenv("SEED_DEMO_DATA", "false")
    get_settings.cache_clear()
    from app.main import _hits, app

    _hits.clear()
    with TestClient(app) as c:
        r = c.post("/share-target", data={"text": "kal 2 kilo cake"}, follow_redirects=False)
        assert r.status_code == 303 and r.headers["location"].startswith("/#/new?share=")
        token = r.headers["location"].split("share=")[1]
        assert c.post(f"/api/shares/{token}/claim").status_code == 401  # still needs sign-in
        c.post("/api/login", json={"token": "s3cret"})
        claimed = c.post(f"/api/shares/{token}/claim")
        assert claimed.status_code == 201
        order = c.get(f"/api/orders/{claimed.json()['id']}").json()
        assert order["fields"]["quantity"]["display"] == "2 kg"
        assert c.post(f"/api/shares/{token}/claim").status_code == 404  # only once
        assert c.post("/api/shares/../../etc/claim").status_code in (404, 405)
    get_settings.cache_clear()


def test_followup_note_adds_to_open_order(client):
    kavya = client.post("/api/customers", json={"name": "Kavya"}).json()
    first = client.post(
        "/api/orders/text", json={"text": "ek kilo red velvet cake kal shaam 6 baje, total 900", "customer_id": kavya["id"]}
    ).json()
    assert first["state"] == "draft"
    note = client.post("/api/orders/text", json={"text": "Kavya ka order: aur ek chhota cake bhi add kar do, 300 ka"}).json()
    assert note["state"] == "followup"
    assert note["followup"]["kind"] == "add" and note["followup"]["candidates"][0] == first["id"]
    # the follow-up waits outside the order list's counts but is still listed
    assert note["id"] in [o["id"] for o in client.get("/api/orders").json()]

    pre = client.post(f"/api/orders/{note['id']}/followup/preview", json={"target_id": first["id"], "lang": "hi"}).json()
    assert pre["understood"] and "Kavya ke order mein jodun" in pre["readback"] and "chhota cake" in pre["readback"]

    merged = client.post(f"/api/orders/{note['id']}/followup/merge", json={"target_id": first["id"]}).json()
    assert merged["fields"]["item"]["display"] == "red velvet cake, chhota cake"
    assert merged["fields"]["quantity"]["display"] == "1 kg + 1 pcs"
    assert merged["fields"]["price"]["display"] == "₹1200" and merged["fields"]["price"]["from_order"] == note["id"]
    assert merged["fields"]["delivery_time"]["display"] == "6:00 PM"  # untouched
    assert merged["items"][-1]["from_order"] == note["id"]
    assert merged["followup"]["merged"][0]["transcript"].startswith("Kavya ka order")
    # the merged note is kept (for tap-to-hear) but leaves the list
    assert client.get(f"/api/orders/{note['id']}").json()["state"] == "merged"
    assert note["id"] not in [o["id"] for o in client.get("/api/orders").json()]
    # merging twice is refused
    assert client.post(f"/api/orders/{note['id']}/followup/merge", json={"target_id": first["id"]}).status_code == 422


def test_followup_time_change_and_keep_separate(client):
    first = client.post("/api/orders/text", json={"text": "2 kilo chocolate cake Saturday shaam 5 baje, Kuvempunagar"}).json()
    change = client.post("/api/orders/text", json={"text": "wahi order, time shaam 7 baje kar do"}).json()
    assert change["state"] == "followup" and change["followup"]["kind"] == "change"
    pre = client.post(f"/api/orders/{change['id']}/followup/preview", json={"target_id": first["id"], "lang": "en"}).json()
    assert pre["readback"].startswith("Change order #") and "time 7:00 PM" in pre["readback"]
    merged = client.post(f"/api/orders/{change['id']}/followup/merge", json={"target_id": first["id"]}).json()
    assert merged["fields"]["delivery_time"]["display"] == "7:00 PM" and merged["delivery_time"] == "19:00"
    assert merged["fields"]["item"]["display"] == "chocolate cake"

    # A note that only looks like a follow-up can be kept as a new order.
    other = client.post("/api/orders/text", json={"text": "aur ek box ladoo bhi chahiye"}).json()
    assert other["state"] == "followup"
    kept = client.post(f"/api/orders/{other['id']}/followup/separate").json()
    assert kept["state"] == "draft" and kept["followup"] == {}


def test_new_orders_are_not_followups(client):
    client.post("/api/orders/text", json={"text": "ek kilo cake kal shaam"})
    full = client.post("/api/orders/text", json={"text": "2 kilo chocolate cake aur 1 kilo red velvet, Saturday shaam"}).json()
    assert full["state"] == "draft"
    plain = client.post("/api/orders/text", json={"text": "Ramesh ji ke liye 50 ladoo Sunday ko"}).json()
    assert plain["state"] == "draft"


def test_followup_cancel(client):
    first = client.post("/api/orders/text", json={"text": "ek kilo cake kal shaam 6 baje"}).json()
    note = client.post("/api/orders/text", json={"text": "wahi order cancel kar do, ab nahi chahiye"}).json()
    assert note["followup"]["kind"] == "cancel"
    done = client.post(f"/api/orders/{note['id']}/followup/merge", json={"target_id": first["id"]}).json()
    assert done["state"] == "cancelled"


def test_balance_due_and_payments(client):
    client.put("/api/settings", json={"business_name": "Riya Bakes", "upi_vpa": "riya@okaxis"})
    o = client.post("/api/orders/text", json={"text": "2 kilo cake kal shaam 5 baje, total 1200, advance 300"}).json()
    m = o["money"]
    assert (m["total"], m["paid"], m["due"], m["due_kind"]) == (1200, 0, 300, "advance")
    o = client.post(f"/api/orders/{o['id']}/payments", json={"amount": 300, "method": "cash"}).json()
    assert o["money"]["due"] == 900 and o["money"]["due_kind"] == "balance" and o["money"]["balance"] == 900
    client.post(f"/api/orders/{o['id']}/confirm", json={"reply": "", "lang": "en"})
    a = client.post("/api/ask", json={"text": "kiska payment baaki hai", "lang": "en"}).json()
    assert len(a["orders"]) == 1 and "900" in a["answer"]
    link = client.post(f"/api/orders/{o['id']}/pay-link").json()["url"]
    assert "₹900" in client.get(link.replace("http://testserver", "")).text

    # "advance bhej diya" later: a claim to check, not money in hand
    note = client.post("/api/orders/text", json={"text": "baaki 900 GPay kar diya hai"}).json()
    assert note["state"] == "followup" and note["followup"]["kind"] == "payment"
    pre = client.post(f"/api/orders/{note['id']}/followup/preview", json={"target_id": o["id"], "lang": "en"}).json()
    assert "says ₹900 was paid" in pre["readback"]
    o = client.post(f"/api/orders/{note['id']}/followup/merge", json={"target_id": o["id"]}).json()
    assert o["money"]["claimed"] == 900 and o["money"]["due"] == 900
    o = client.post(f"/api/orders/{o['id']}/payments/1/confirm", json={}).json()
    assert o["money"]["due"] == 0 and o["money"]["paid"] == 1200
    assert "Pura payment ho gaya" in client.get(link.replace("http://testserver", "")).text
    o = client.delete(f"/api/orders/{o['id']}/payments/1").json()
    assert o["money"]["due"] == 900
    assert client.post(f"/api/orders/{o['id']}/payments", json={"amount": -5}).status_code == 422


def test_starts_without_lifespan_like_vercel(tmp_path, monkeypatch):
    """Serverless hosts may skip the lifespan hook: the first request starts the app."""
    import asyncio

    import httpx

    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.delenv("ACCESS_TOKEN", raising=False)
    get_settings.cache_clear()
    from app.main import _hits, app

    _hits.clear()
    app.state.service = None

    async def go():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as c:
            assert (await c.get("/api/health")).status_code == 200
            assert "Pakka" in (await c.get("/")).text
            r = await c.post("/api/orders/text", json={"text": "ek kilo cake kal shaam 6 baje"})
            assert r.status_code == 201

    asyncio.run(go())
    assert (tmp_path / "pakka.db").exists()
    get_settings.cache_clear()


def test_serverless_uses_tmp(monkeypatch):
    from app.config import get_settings as gs

    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.delenv("DATA_DIR", raising=False)
    gs.cache_clear()
    try:
        assert str(gs().data_dir) == "/tmp/pakka"
    finally:
        gs.cache_clear()
