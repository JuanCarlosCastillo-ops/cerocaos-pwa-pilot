from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

from app import db
from app.core.config import ALLOWED_GOALS, ALLOWED_INPUT_MODES, settings
from app.services.analytics import dashboard_payload, natural_summary, pilot_dashboard_payload
from app.services.assistant import handle_message
from app.services.pilot import register_upgrade_intent, save_feedback
from app.services.plans import PLANS

BASE_DIR = Path(__file__).resolve().parent

db.init_db()

app = FastAPI(
    title="CeroCaos PWA Market Test Cutover",
    description="PWA instalable, mobile-first y estilo libreta/chat para validar vida + dinero por texto o voz.",
    version="0.4.0-render-market-test",
)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


class UserCreateRequest(BaseModel):
    display_name: str = Field(..., min_length=2, max_length=80)
    phone_or_alias: str = Field(..., min_length=2, max_length=80)
    currency: str = Field("USD", min_length=2, max_length=8)
    main_goal: str = Field("ordenar vida diaria")
    preferred_input: Literal["escribir", "hablar", "ambos"] = "ambos"
    plan: str = Field("free")
    mode: Literal["demo", "pilot"] = "pilot"
    monthly_budget: float = Field(250.0, gt=0, le=1_000_000)


class ChatRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=800)
    user_id: str | None = None
    source: str = "api"


class AudioTranscriptRequest(BaseModel):
    transcript: str = Field(..., min_length=1, max_length=800)
    user_id: str
    source: str = "pwa-audio"


class BudgetRequest(BaseModel):
    monthly_budget: float = Field(..., gt=0, le=1_000_000)
    user_id: str


class FeedbackRequest(BaseModel):
    user_id: str
    perceived_usefulness: int = Field(..., ge=1, le=5)
    ease_of_use: int = Field(..., ge=1, le=5)
    would_use_whatsapp: bool
    would_pay_299: bool
    most_useful: str = Field("", max_length=800)
    missing: str = Field("", max_length=800)
    abandonment_reason: str = Field("", max_length=800)


class UpgradeIntentRequest(BaseModel):
    user_id: str
    plan_selected: str
    price_shown: float | None = None
    source: str = "api"


def _safe_user(user_id: str | None) -> dict:
    try:
        return db.require_user(user_id or settings.default_user_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


def _user_context(user_id: str | None) -> dict:
    user = _safe_user(user_id)
    return {"user": user, "user_id": user["user_id"]}


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "app": settings.app_name, "env": settings.app_env, "mode": settings.app_mode, "version": "0.4.0-render"}


@app.get("/sw.js", include_in_schema=False)
def service_worker() -> FileResponse:
    return FileResponse(BASE_DIR / "static" / "sw.js", media_type="application/javascript")


@app.get("/offline", response_class=HTMLResponse, include_in_schema=False)
def offline(request: Request):
    return templates.TemplateResponse("offline.html", {"request": request})


@app.get("/", response_class=HTMLResponse)
def landing(request: Request):
    pilot_users = db.list_users("pilot")
    return templates.TemplateResponse(
        "landing.html",
        {"request": request, "plans": PLANS, "pilot_users": pilot_users[:20], "allowed_goals": ALLOWED_GOALS},
    )


@app.get("/onboarding", response_class=HTMLResponse)
def onboarding(request: Request):
    return templates.TemplateResponse(
        "onboarding.html",
        {"request": request, "allowed_goals": ALLOWED_GOALS, "allowed_input_modes": ALLOWED_INPUT_MODES},
    )


@app.post("/onboarding", response_class=HTMLResponse)
def onboarding_submit(
    display_name: str = Form(...),
    phone_or_alias: str = Form(...),
    currency: str = Form("USD"),
    main_goal: str = Form("ordenar vida diaria"),
    preferred_input: str = Form("ambos"),
    monthly_budget: float = Form(250.0),
):
    try:
        user = db.create_user(
            display_name,
            phone_or_alias,
            currency,
            main_goal,
            mode="pilot",
            monthly_budget=monthly_budget,
            preferred_input=preferred_input,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return RedirectResponse(url=f"/chat?user_id={user['user_id']}", status_code=303)


@app.get("/chat", response_class=HTMLResponse)
def chat(request: Request, user_id: str | None = None):
    user = _safe_user(user_id)
    messages = db.fetch_all(
        """
        SELECT raw_text, intent, assistant_reply, confidence, created_at, source
        FROM messages
        WHERE user_id = ?
        ORDER BY message_id DESC
        LIMIT 40
        """,
        (user["user_id"],),
    )
    return templates.TemplateResponse(
        "chat.html",
        {"request": request, "user": user, "messages": list(reversed(messages)), "allowed_goals": ALLOWED_GOALS},
    )


@app.post("/chat", response_class=HTMLResponse)
def chat_submit(text: str = Form(...), user_id: str = Form(settings.default_user_id)):
    handle_message(text, user_id=user_id, source="web")
    return RedirectResponse(url=f"/chat?user_id={user_id}", status_code=303)


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request, user_id: str | None = None):
    user = _safe_user(user_id)
    db.log_event(user["user_id"], "dashboard_opened", source="web", metadata={"view": "user_dashboard"})
    payload = dashboard_payload(user["user_id"])
    summary = natural_summary(user["user_id"], "semanal")
    return templates.TemplateResponse(
        "dashboard.html",
        {"request": request, "user": user, "payload": payload, "summary": summary, "plans": PLANS},
    )


@app.get("/pilot", response_class=HTMLResponse)
def pilot_dashboard(request: Request):
    payload = pilot_dashboard_payload()
    return templates.TemplateResponse("pilot_dashboard.html", {"request": request, "payload": payload})


@app.get("/upgrade", response_class=HTMLResponse)
def upgrade(request: Request, user_id: str | None = None):
    user = _safe_user(user_id)
    return templates.TemplateResponse("upgrade.html", {"request": request, "user": user, "plans": PLANS})


@app.post("/upgrade", response_class=HTMLResponse)
def upgrade_submit(user_id: str = Form(...), plan_selected: str = Form(...), source: str = Form("web")):
    register_upgrade_intent(user_id, plan_selected, source=source)
    return RedirectResponse(url=f"/upgrade?user_id={user_id}&intent=ok", status_code=303)


@app.get("/feedback", response_class=HTMLResponse)
def feedback_view(request: Request, user_id: str | None = None):
    user = _safe_user(user_id)
    return templates.TemplateResponse("feedback.html", {"request": request, "user": user})


@app.post("/feedback", response_class=HTMLResponse)
def feedback_submit(
    user_id: str = Form(...),
    perceived_usefulness: int = Form(...),
    ease_of_use: int = Form(...),
    would_use_whatsapp: str = Form("no"),
    would_pay_299: str = Form("no"),
    most_useful: str = Form(""),
    missing: str = Form(""),
    abandonment_reason: str = Form(""),
):
    save_feedback(
        user_id,
        perceived_usefulness,
        ease_of_use,
        would_use_whatsapp == "yes",
        would_pay_299 == "yes",
        most_useful,
        missing,
        abandonment_reason,
    )
    return RedirectResponse(url=f"/dashboard?user_id={user_id}&feedback=ok", status_code=303)


@app.post("/api/users")
def api_create_user(req: UserCreateRequest) -> dict:
    try:
        return {"ok": True, "user": db.create_user(**req.model_dump())}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/users")
def api_list_users(mode: Literal["demo", "pilot"] | None = None) -> dict:
    return {"users": db.list_users(mode)}


@app.post("/api/chat/messages")
def api_chat(req: ChatRequest) -> dict:
    try:
        return handle_message(req.text, req.user_id, source=req.source)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/audio/transcribe")
def api_audio_transcript(req: AudioTranscriptRequest) -> dict:
    user = _safe_user(req.user_id)
    db.log_event(user["user_id"], "audio_transcribed", source=req.source, metadata={"transcript_length": len(req.transcript)})
    result = handle_message(req.transcript, user["user_id"], source="audio")
    return {"ok": True, "transcript": req.transcript, "result": result}


@app.post("/api/audio/upload")
async def api_audio_upload(
    user_id: str = Form(...),
    transcript: str = Form(""),
    source: str = Form("pwa-audio"),
    audio: UploadFile | None = File(None),
) -> dict:
    user = _safe_user(user_id)
    audio_meta = {"filename": audio.filename if audio else None, "content_type": audio.content_type if audio else None}
    if not transcript.strip():
        db.log_event(user["user_id"], "audio_untranscribed", source=source, metadata=audio_meta)
        raise HTTPException(
            status_code=422,
            detail="No llegó transcripción. En esta PWA el reconocimiento de voz usa el navegador; prueba Chrome/Android o escribe el mensaje.",
        )
    db.log_event(user["user_id"], "audio_transcribed", source=source, metadata={**audio_meta, "transcript_length": len(transcript)})
    result = handle_message(transcript, user["user_id"], source="audio")
    return {"ok": True, "transcript": transcript, "result": result}


@app.get("/api/dashboard")
def api_dashboard(user_id: str) -> dict:
    _safe_user(user_id)
    db.log_event(user_id, "dashboard_opened", source="api", metadata={"view": "user_dashboard"})
    return dashboard_payload(user_id)


@app.get("/api/pilot/dashboard")
def api_pilot_dashboard() -> dict:
    return pilot_dashboard_payload()


@app.get("/api/summary")
def api_summary(period: str = "semanal", user_id: str | None = None) -> dict:
    user = _safe_user(user_id)
    db.log_event(user["user_id"], "summary_requested", source="api", metadata={"period": period})
    return {"summary": natural_summary(user["user_id"], period)}


@app.post("/api/budget")
def api_budget(req: BudgetRequest) -> dict:
    _safe_user(req.user_id)
    db.execute_write("UPDATE users SET monthly_budget = ? WHERE user_id = ?", (float(req.monthly_budget), req.user_id))
    db.log_event(req.user_id, "budget_updated", source="api", metadata={"monthly_budget": req.monthly_budget})
    return {"ok": True, "monthly_budget": req.monthly_budget}


@app.post("/api/feedback")
def api_feedback(req: FeedbackRequest) -> dict:
    try:
        feedback = save_feedback(**req.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"ok": True, "feedback": feedback}


@app.post("/api/upgrade-intents")
def api_upgrade_intent(req: UpgradeIntentRequest) -> dict:
    try:
        intent = register_upgrade_intent(req.user_id, req.plan_selected, req.price_shown, req.source)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"ok": True, "upgrade_intent": intent}


@app.post("/api/demo/reset")
def api_reset_demo() -> JSONResponse:
    db.reset_demo_data()
    return JSONResponse({"ok": True, "message": "Demo reset sin tocar usuarios pilot"})
