"""Pakka HTTP API and web app."""

from __future__ import annotations

import hmac
import logging
import threading
import time
import uuid
from collections import OrderedDict, deque
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import BackgroundTasks, Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from . import __version__
from .audio import ffmpeg_available
from .config import Settings, get_settings
from .db import Database
from .paypage import render as render_pay_page
from .schemas import (
    ApplyIn,
    AskIn,
    CommandIn,
    ConfirmIn,
    CustomerIn,
    CustomerPatch,
    LoginIn,
    MergeIn,
    OrderPatch,
    PaymentConfirmIn,
    PaymentIn,
    SettingsIn,
    TextNoteIn,
)
from .services import Invalid, NotFound, OrderService, money_summary
from .wispr import WisprKeyNotSet

STATIC_DIR = Path(__file__).parent / "static"
COOKIE = "pakka_token"


def setup_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


def build_service(settings: Settings) -> OrderService:
    db = Database(settings.db_path)
    db.init()
    return OrderService(settings, db)


_start_lock = threading.Lock()


def boot(app: FastAPI, force: bool = False) -> None:
    """Open the database and seed demo data once. Also called on first request, for hosts
    (some serverless platforms) that do not run the lifespan hook."""
    with _start_lock:
        if getattr(app.state, "service", None) is not None and not force:
            return
        settings = get_settings()
        setup_logging(settings.log_level)
        service = build_service(settings)
        service.seed()
        app.state.settings = settings
        app.state.service = service


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    boot(app, force=True)
    settings = app.state.settings
    logging.getLogger("pakka").info(
        "Pakka %s started (speech=%s, llm=%s, ffmpeg=%s)",
        __version__,
        settings.speech_enabled,
        settings.llm_enabled,
        ffmpeg_available(),
    )
    yield


app = FastAPI(
    title="Pakka", version=__version__, lifespan=lifespan, docs_url="/api/docs", redoc_url=None, openapi_url="/api/openapi.json"
)


# ------------------------------------------------------------------ middleware
class RateLimiter:
    """Sliding one-minute window per client plus a global cap, with bounded memory.

    The client address comes from the socket unless the proxy in front is trusted
    (FORWARDED_ALLOW_IPS), so a forged X-Forwarded-For header cannot reset the count.
    """

    def __init__(self, max_clients: int = 5000):
        self.hits: OrderedDict[str, deque[float]] = OrderedDict()
        self.all: deque[float] = deque()
        self.max_clients = max_clients

    def clear(self) -> None:
        self.hits.clear()
        self.all.clear()

    def allow(self, key: str, per_client: int, global_limit: int) -> bool:
        now = time.monotonic()
        while self.all and now - self.all[0] > 60:
            self.all.popleft()
        if len(self.all) >= global_limit:
            return False
        q = self.hits.pop(key, deque())
        while q and now - q[0] > 60:
            q.popleft()
        self.hits[key] = q  # most recently seen goes last
        while len(self.hits) > self.max_clients:
            self.hits.popitem(last=False)
        if len(q) >= per_client:
            return False
        q.append(now)
        self.all.append(now)
        return True


_limiter = RateLimiter()
_hits = _limiter  # tests clear it between runs


@app.middleware("http")
async def guard(request: Request, call_next: Any) -> Response:
    if getattr(request.app.state, "service", None) is None:
        boot(request.app)  # the host skipped lifespan
    settings: Settings = request.app.state.settings
    request_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:12]
    path = request.url.path
    # Rate limit writes per client IP.
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        ip = request.client.host if request.client else "unknown"
        if not _limiter.allow(ip, settings.rate_limit_per_minute, settings.rate_limit_per_minute * 10):
            return JSONResponse({"detail": "Too many requests, slow down"}, status_code=429)
    # Optional access token for a deployed instance.
    if settings.auth_enabled and path.startswith("/api/") and path not in ("/api/health", "/api/config", "/api/login"):
        expected = settings.access_token.get_secret_value() if settings.access_token else ""
        supplied = request.cookies.get(COOKIE) or request.headers.get("authorization", "").removeprefix("Bearer ").strip()
        if not hmac.compare_digest(supplied, expected):
            return JSONResponse({"detail": "Access token required"}, status_code=401)
    start = time.perf_counter()
    response: Response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Permissions-Policy"] = "microphone=(self), camera=(), geolocation=()"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data:; media-src 'self' blob:; style-src 'self' 'unsafe-inline'; "
        "script-src 'self'; connect-src 'self'; manifest-src 'self'; frame-ancestors 'none'"
    )
    logging.getLogger("pakka.http").info(
        "%s %s %s %.0fms id=%s", request.method, path, response.status_code, (time.perf_counter() - start) * 1000, request_id
    )
    return response


def svc(request: Request) -> OrderService:
    return request.app.state.service


def run(fn: Any, *args: Any, **kwargs: Any) -> Any:
    try:
        return fn(*args, **kwargs)
    except NotFound as exc:
        raise HTTPException(404, str(exc)) from exc
    except Invalid as exc:
        raise HTTPException(422, str(exc)) from exc


# ------------------------------------------------------------------ system
@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__}


@app.get("/api/config")
def config(request: Request) -> dict[str, Any]:
    s: Settings = request.app.state.settings
    return {
        "speech": s.speech_enabled,
        "speech_message": None
        if s.speech_enabled
        else "Audio notes are off: add a Wispr Flow key (WISPR_API_KEY). Typed or dictated notes still work.",
        "wispr": s.wispr_enabled,
        "wispr_message": None
        if s.wispr_enabled
        else "Wispr Flow key not set: use the Wispr Flow app or the browser mic to dictate.",
        "llm": s.llm_enabled,
        "primary_asr": s.primary_asr_mode,
        "second_asr": s.second_asr_mode,
        "max_dictation_seconds": s.max_dictation_seconds,
        "ffmpeg": ffmpeg_available(),
        "auth_required": s.auth_enabled,
        "max_upload_mb": s.max_upload_mb,
        "version": __version__,
    }


@app.post("/api/login")
def login(body: LoginIn, request: Request) -> Response:
    s: Settings = request.app.state.settings
    expected = s.access_token.get_secret_value() if s.access_token else ""
    if not s.auth_enabled or not hmac.compare_digest(body.token, expected):
        raise HTTPException(401, "Wrong token")
    resp = JSONResponse({"ok": True})
    resp.set_cookie(
        COOKIE, body.token, httponly=True, samesite="lax", secure=request.url.scheme == "https", max_age=60 * 60 * 24 * 180
    )
    return resp


@app.get("/api/settings")
def get_app_settings(service: OrderService = Depends(svc)) -> dict[str, str]:
    return service.app_settings()


@app.put("/api/settings")
def put_app_settings(body: SettingsIn, service: OrderService = Depends(svc)) -> dict[str, str]:
    return run(service.update_settings, body.model_dump(exclude_none=True))


# ------------------------------------------------------------------ customers
@app.get("/api/customers")
def customers(service: OrderService = Depends(svc)) -> list[dict[str, Any]]:
    return service.db.list_customers()


@app.post("/api/customers", status_code=201)
def create_customer(body: CustomerIn, service: OrderService = Depends(svc)) -> dict[str, Any]:
    return service.db.create_customer(body.name.strip(), (body.phone or "").strip() or None, service.settings.now_iso())


@app.patch("/api/customers/{customer_id}")
def patch_customer(customer_id: int, body: CustomerPatch, service: OrderService = Depends(svc)) -> dict[str, Any]:
    c = service.db.update_customer(customer_id, body.name, body.phone)
    if not c:
        raise HTTPException(404, "Customer not found")
    return c


# ------------------------------------------------------------------ orders
@app.get("/api/orders")
def orders(
    service: OrderService = Depends(svc),
    state: str | None = None,
    date: str | None = None,
    upcoming: bool = False,
) -> list[dict[str, Any]]:
    states = [s for s in (state or "").split(",") if s] or None
    from_date = service.settings.today().isoformat() if upcoming else None
    found = [{**o, "money": money_summary(o)} for o in service.db.list_orders(states=states, on_date=date, from_date=from_date)]
    # Follow-up notes already merged live inside their order, not in the list.
    return found if states else [o for o in found if o["state"] != "merged"]


@app.post("/api/orders/text", status_code=201)
def create_text_order(body: TextNoteIn, service: OrderService = Depends(svc)) -> dict[str, Any]:
    return run(service.create_from_text, body.text, body.customer_id)


async def _accept_audio(service: OrderService, background: BackgroundTasks, file: UploadFile, customer_id: int | None) -> int:
    if not service.settings.speech_enabled:
        raise HTTPException(503, "Audio notes are off: add a Wispr Flow key (WISPR_API_KEY), or dictate the note as text")
    limit = service.settings.max_upload_mb * 1024 * 1024
    content = await file.read(limit + 1)
    if len(content) > limit:
        raise HTTPException(413, f"Audio is larger than {service.settings.max_upload_mb} MB")
    path = run(service.store_upload, file.filename or "note.ogg", content)
    order_id = run(service.create_from_audio, path, customer_id)
    background.add_task(service.process_audio, order_id)
    return order_id


@app.post("/api/orders/audio", status_code=202)
async def create_audio_order(
    background: BackgroundTasks,
    file: UploadFile = File(...),
    customer_id: int | None = Form(default=None),
    service: OrderService = Depends(svc),
) -> dict[str, Any]:
    order_id = await _accept_audio(service, background, file, customer_id)
    return {"id": order_id, "state": "processing"}


def _authenticated(request: Request) -> bool:
    s: Settings = request.app.state.settings
    if not s.auth_enabled:
        return True
    expected = s.access_token.get_secret_value() if s.access_token else ""
    supplied = request.cookies.get(COOKIE) or request.headers.get("authorization", "").removeprefix("Bearer ").strip()
    return hmac.compare_digest(supplied, expected)


@app.post("/share-target")
async def share_target(request: Request, background: BackgroundTasks, service: OrderService = Depends(svc)) -> Response:
    """Android share sheet entry point: WhatsApp -> Share -> Pakka.

    A share is a cross-site POST, so with an access token set the browser does not send
    the login cookie. The file is then parked in a small inbox and nothing is processed
    until the signed-in app claims it.
    """
    form = await request.form()
    upload = next((v for v in form.values() if isinstance(v, UploadFile) or hasattr(v, "filename")), None)
    signed_in = _authenticated(request)
    if upload is None:
        text = " ".join(str(form.get(k) or "") for k in ("title", "text", "url")).strip()
        if text and signed_in:
            order = run(service.create_from_text, text, None)
            return RedirectResponse(f"/#/orders/{order['id']}", status_code=303)
        if text:
            token = run(service.park_share, "note.txt", text.encode("utf-8")[:8000])
            return RedirectResponse(f"/#/new?share={token}", status_code=303)
        return RedirectResponse("/#/new?share=empty", status_code=303)
    if not signed_in:
        content = await upload.read(service.settings.max_upload_mb * 1024 * 1024 + 1)
        try:
            token = service.park_share(upload.filename or "note.ogg", content)
        except Invalid:
            return RedirectResponse("/#/new?error=413", status_code=303)
        return RedirectResponse(f"/#/new?share={token}", status_code=303)
    try:
        order_id = await _accept_audio(service, background, upload, None)  # type: ignore[arg-type]
    except HTTPException as exc:
        return RedirectResponse(f"/#/new?error={exc.status_code}", status_code=303)
    return RedirectResponse(f"/#/orders/{order_id}", status_code=303)


@app.post("/api/shares/{token}/claim", status_code=201)
def claim_share(token: str, background: BackgroundTasks, service: OrderService = Depends(svc)) -> dict[str, Any]:
    """The signed-in app picks up a note that was shared before the login cookie was available."""
    result = run(service.claim_share, token)
    if result.get("process"):
        background.add_task(service.process_audio, result["id"])
    return {"id": result["id"]}


@app.get("/api/orders/{order_id}")
def get_order(order_id: int, service: OrderService = Depends(svc)) -> dict[str, Any]:
    return run(service._get, order_id)


@app.post("/api/orders/{order_id}/followup/preview")
def followup_preview(order_id: int, body: MergeIn, service: OrderService = Depends(svc)) -> dict[str, Any]:
    """Read-back for adding a follow-up note to an open order."""
    return run(service.followup_preview, order_id, body.target_id, body.lang)


@app.post("/api/orders/{order_id}/followup/merge")
def followup_merge(order_id: int, body: MergeIn, service: OrderService = Depends(svc)) -> dict[str, Any]:
    """The owner said yes: the follow-up note updates the open order."""
    return run(service.merge_followup, order_id, body.target_id)


@app.post("/api/orders/{order_id}/followup/separate")
def followup_separate(order_id: int, service: OrderService = Depends(svc)) -> dict[str, Any]:
    """The owner says it is a new order after all."""
    return run(service.keep_separate, order_id)


@app.get("/api/orders/{order_id}/audio")
def order_audio(order_id: int, service: OrderService = Depends(svc)) -> FileResponse:
    order = run(service._get, order_id)
    path = order.get("audio_path")
    if not path or not Path(path).exists() or order["state"] == "processing":
        raise HTTPException(404, "No audio for this order")
    return FileResponse(path, media_type="audio/wav", headers={"Cache-Control": "private, max-age=300"})


@app.patch("/api/orders/{order_id}")
def patch_order(order_id: int, body: OrderPatch, service: OrderService = Depends(svc)) -> dict[str, Any]:
    return run(service.update, order_id, **body.model_dump(exclude_unset=True))


@app.delete("/api/orders/{order_id}", status_code=204)
def delete_order(order_id: int, service: OrderService = Depends(svc)) -> Response:
    run(service.delete, order_id)
    return Response(status_code=204)


@app.post("/api/orders/{order_id}/retry", status_code=202)
def retry_order(order_id: int, background: BackgroundTasks, service: OrderService = Depends(svc)) -> dict[str, Any]:
    order = run(service._get, order_id)
    if order["source"] != "audio" or not order.get("audio_path") or not Path(order["audio_path"]).exists():
        raise HTTPException(422, "Nothing to retry")
    service.db.update_order(order_id, service.settings.now_iso(), state="processing", error=None)
    background.add_task(service.process_audio, order_id)
    return {"id": order_id, "state": "processing"}


@app.post("/api/orders/{order_id}/command")
def command(order_id: int, body: CommandIn, service: OrderService = Depends(svc)) -> dict[str, Any]:
    return run(service.propose, order_id, body.text, body.lang)


@app.post("/api/orders/{order_id}/apply")
def apply_changes(order_id: int, body: ApplyIn, service: OrderService = Depends(svc)) -> dict[str, Any]:
    return run(service.apply, order_id, body.changes, body.mark_paid)


@app.post("/api/orders/{order_id}/confirm")
def confirm(order_id: int, body: ConfirmIn, request: Request, service: OrderService = Depends(svc)) -> dict[str, Any]:
    return run(service.confirm, order_id, body.reply, body.lang, str(request.base_url))


# ------------------------------------------------------------------ payments
@app.post("/api/orders/{order_id}/payments", status_code=201)
def add_payment(order_id: int, body: PaymentIn, service: OrderService = Depends(svc)) -> dict[str, Any]:
    """The owner records money received (cash, UPI, anything)."""
    return run(service.add_payment, order_id, body.amount, body.method)


@app.post("/api/orders/{order_id}/payments/{index}/confirm")
def confirm_payment(order_id: int, index: int, body: PaymentConfirmIn, service: OrderService = Depends(svc)) -> dict[str, Any]:
    """A payment the customer said they made is checked and real."""
    return run(service.confirm_payment, order_id, index, body.amount)


@app.delete("/api/orders/{order_id}/payments/{index}")
def remove_payment(order_id: int, index: int, service: OrderService = Depends(svc)) -> dict[str, Any]:
    return run(service.remove_payment, order_id, index)


@app.post("/api/orders/{order_id}/pay-link")
def pay_link(order_id: int, request: Request, service: OrderService = Depends(svc)) -> dict[str, Any]:
    """The https pay page for this order, to share on WhatsApp."""
    return {"url": run(service.pay_url, order_id, str(request.base_url))}


@app.get("/pay/{token}", include_in_schema=False)
def pay_page(token: str, service: OrderService = Depends(svc)) -> Response:
    """Public: the customer's pay page. The token is unguessable; it shows no phone or address."""
    try:
        page = service.pay_page(token)
    except NotFound:
        return Response("This payment link is not valid.", status_code=404, media_type="text/plain")
    lang = service.app_settings().get("language") or "hi"
    return Response(
        render_pay_page(page, lang),
        media_type="text/html",
        headers={"Cache-Control": "no-store", "X-Robots-Tag": "noindex"},
    )


# ------------------------------------------------------------------ dictation (Wispr Flow)
@app.post("/api/dictate")
async def dictate(
    file: UploadFile = File(...),
    purpose: str = Form(default="note"),
    lang: str = Form(default="hi"),
    order_id: int | None = Form(default=None),
    before_text: str = Form(default="", max_length=4000),
    service: OrderService = Depends(svc),
) -> dict[str, Any]:
    """The owner's speech -> clean text through the Wispr Flow API, with business context."""
    if purpose not in ("ask", "fix", "reply", "note", "confirm"):
        raise HTTPException(422, "Unknown purpose")
    if not service.settings.wispr_enabled:
        raise HTTPException(503, "Wispr Flow key not set: add WISPR_API_KEY, or dictate with the Wispr Flow app")
    content = await file.read(25 * 1024 * 1024 + 1)
    if len(content) > 25 * 1024 * 1024:
        raise HTTPException(413, "Recording is too long")
    try:
        return run(
            service.dictate,
            content,
            file.filename or "dictation.webm",
            purpose,
            lang if lang in ("en", "hi", "kn") else "hi",
            order_id,
            before_text,
        )
    except WisprKeyNotSet as exc:
        raise HTTPException(503, str(exc)) from exc


@app.post("/api/yesno")
async def yes_no(
    file: UploadFile | None = File(default=None),
    text: str = Form(default="", max_length=500),
    lang: str = Form(default="hi"),
    readback: str = Form(default="", max_length=1000),
    order_id: int | None = Form(default=None),
    service: OrderService = Depends(svc),
) -> dict[str, Any]:
    """The owner's spoken haan / nahi after a read-back.

    Send the browser's own transcript as text, or the recording as file (heard by Wispr Flow
    with the read-back as context). The answer is yes, no, or null when unclear.
    """
    if file is not None:
        if not service.settings.wispr_enabled:
            raise HTTPException(503, "Wispr Flow key not set: tap Yes or No instead")
        content = await file.read(5 * 1024 * 1024 + 1)
        if len(content) > 5 * 1024 * 1024:
            raise HTTPException(413, "Recording is too long")
        try:
            heard = run(
                service.dictate,
                content,
                file.filename or "answer.webm",
                "confirm",
                lang if lang in ("en", "hi", "kn") else "hi",
                order_id,
                readback,
            )
        except WisprKeyNotSet as exc:
            raise HTTPException(503, str(exc)) from exc
        text = heard["text"]
    return service.answer_yes_no(text)


# ------------------------------------------------------------------ questions
@app.post("/api/ask")
def ask(body: AskIn, service: OrderService = Depends(svc)) -> dict[str, Any]:
    return service.ask(body.text, body.lang)


@app.get("/api/digest")
def digest(lang: str = "hi", service: OrderService = Depends(svc)) -> dict[str, Any]:
    return service.digest(lang if lang in ("en", "hi", "kn") else "hi")


# ------------------------------------------------------------------ web app
@app.get("/sw.js", include_in_schema=False)
def service_worker() -> FileResponse:
    return FileResponse(
        STATIC_DIR / "sw.js",
        media_type="application/javascript",
        headers={"Cache-Control": "no-cache", "Service-Worker-Allowed": "/"},
    )


@app.get("/manifest.webmanifest", include_in_schema=False)
def manifest() -> FileResponse:
    return FileResponse(STATIC_DIR / "manifest.webmanifest", media_type="application/manifest+json")


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html", headers={"Cache-Control": "no-cache"})


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
