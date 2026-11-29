
import os
import uuid
import json
from pathlib import Path

from fastapi import (
    FastAPI,
    HTTPException,
    UploadFile,
    File,
    WebSocket,
    WebSocketDisconnect
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from .detector import analyze_transcript
from . import store
from .report import make_report
from . import auth


# ==================================================
# INITIALIZATION
# ==================================================

load_dotenv()

app = FastAPI(
    title="ScamBreaker API",
    version="1.0.0",
    description="Explainable scam-call intervention prototype"
)

connections = {}


# ==================================================
# REQUEST MODELS
# ==================================================

class AnalyzeRequest(BaseModel):
    transcript: str = Field(min_length=1, max_length=30000)
    session_id: str | None = None
    call_id: str | None = None
    language_hint: str = "auto"


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str
    password: str


# ==================================================
# DATABASE STARTUP
# ==================================================

@app.on_event("startup")
def startup():
    store.init_db()


# ==================================================
# AUTHENTICATION MIDDLEWARE
# ==================================================

@app.middleware("http")
async def protect_api(request, call_next):

    public_routes = (
        "/",
        "/auth/register",
        "/auth/login",
        "/docs",
        "/openapi.json",
        "/redoc"
    )

    # Allow browser CORS preflight requests
    if request.method == "OPTIONS":
        return await call_next(request)

    # Allow public routes
    if (
        request.url.path in public_routes
        or request.url.path.startswith("/docs")
    ):
        return await call_next(request)

    # Validate bearer token
    header = request.headers.get("authorization", "")

    user = (
        auth.get_user(header[7:])
        if header.startswith("Bearer ")
        else None
    )

    if not user:
        from fastapi.responses import JSONResponse

        return JSONResponse(
            status_code=401,
            content={
                "detail": "Please sign in to continue"
            }
        )

    request.state.user = user

    return await call_next(request)


# ==================================================
# CORS CONFIGURATION
# IMPORTANT: Keep this AFTER protect_api.
# This makes CORS the outermost middleware.
# ==================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://10.210.85.38:5174",
        "https://scam-breaker-five.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# ==================================================
# ROOT ROUTE
# ==================================================

@app.get("/")
def root():

    return {
        "service": "ScamBreaker API",
        "status": "running",
        "docs": "/docs"
    }


# ==================================================
# REGISTER
# ==================================================

@app.post("/auth/register")
def register(req: RegisterRequest):

    user = auth.register(
        req.name,
        req.email,
        req.password
    )

    return {
        "user": user,
        **auth.login(req.email, req.password)
    }


# ==================================================
# LOGIN
# ==================================================

@app.post("/auth/login")
def login(req: LoginRequest):

    return auth.login(
        req.email,
        req.password
    )


# ==================================================
# CURRENT USER
# ==================================================

@app.get("/auth/me")
def me(
    user=__import__("fastapi").Depends(auth.require_user)
):

    return {
        "user": user
    }


# ==================================================
# CROSS-CALL INTELLIGENCE
# ==================================================

def aggregate(session_calls, current_analysis):

    earlier = []

    # Consider ALL previously saved calls in this session
    for call_item in session_calls:

        for flag in call_item["result"]["analysis"]["flags"]:

            earlier.append({
                **flag,
                "call_id": call_item["call_id"]
            })

    current = current_analysis["flags"]

    # Detect authority impersonation in earlier calls
    earlier_auth = any(
        flag["category"] == "authority_impersonation"
        for flag in earlier
    )

    # Detect pressure or manipulation in current call
    current_threat = any(
        flag["category"] in (
            "urgency",
            "isolation",
            "financial_exploitation",
            "credential_theft"
        )
        for flag in current
    )

    # Detect escalation across calls
    escalation = bool(
        earlier_auth and current_threat
    )

    # Carry forward limited previous evidence
    carry = min(
        30,
        sum(flag["weight"] for flag in earlier) // 3
    )

    score = min(
        100,
        current_analysis["base_score"] + carry
    )

    if escalation:
        score = min(100, score + 15)

    if score >= 55:
        risk = "HIGH"
    elif score >= 25:
        risk = "MEDIUM"
    else:
        risk = "LOW"

    explanations = []

    if earlier:
        explanations.append(
            f"{len(earlier)} earlier evidence item(s) "
            f"from this same session contribute "
            f"up to {carry} additional points."
        )

    if escalation:
        explanations.append(
            "Escalation detected: an earlier authority/trust-building "
            "signal is followed by current pressure, intimidation, "
            "secrecy or a request for money/credentials."
        )

    if not earlier:
        explanations.append(
            "No earlier calls are linked to this session; "
            "this assessment uses the current call only."
        )

    return (
        score,
        risk,
        earlier,
        escalation,
        explanations
    )


# ==================================================
# ANALYZE CALL
# ==================================================

@app.post("/analyze")
async def analyze(req: AnalyzeRequest):

    session_id = req.session_id or str(uuid.uuid4())
    call_id = req.call_id or str(uuid.uuid4())

    # Analyze current transcript
    analysis = analyze_transcript(req.transcript)

    # Retrieve previous calls from this exact session
    existing = store.get_session(session_id)

    (
        score,
        risk,
        earlier,
        escalation,
        explanations
    ) = aggregate(existing, analysis)

    result = {

        "analysis": analysis,

        "final_score": score,

        "final_risk": risk,

        "earlier_evidence": earlier,

        "escalation_detected": escalation,

        "cross_call_explanation": explanations,

        "safety_actions": [

            "Pause. Do not transfer money while under pressure.",

            "Never share OTPs, PINs, passwords or remote-access codes.",

            "End the call and independently contact the bank/agency "
            "through its official website or number.",

            "Speak to a trusted person; do not keep the conversation secret."

        ],

        "disclaimer": (
            "Risk is an assessment, not proof of fraud. "
            "ScamBreaker does not verify caller identity."
        )
    }

    # Save the current call
    store.save_call(
        call_id,
        session_id,
        req.transcript,
        result
    )

    saved_call = store.get_call(call_id)

    payload = {

        "call_id": call_id,

        "session_id": session_id,

        "created_at": saved_call["created_at"],

        "result": result

    }

    # Notify connected WebSocket clients
    for ws in connections.get(session_id, set()).copy():

        try:
            await ws.send_json(payload)

        except Exception:
            connections[session_id].discard(ws)

    return payload


# ==================================================
# SESSION HISTORY
# ==================================================

@app.get("/sessions/{session_id}")
def session(session_id: str):

    calls = store.get_session(session_id)

    if not calls:
        raise HTTPException(
            status_code=404,
            detail="No calls found for this session"
        )

    latest = calls[-1]["result"]

    return {

        "session_id": session_id,

        "calls": calls,

        "call_count": len(calls),

        "latest_risk": latest["final_risk"],

        "latest_score": latest["final_score"]

    }


# ==================================================
# INDIVIDUAL CALL DETAILS
# ==================================================

@app.get("/calls/{call_id}")
def call(call_id: str):

    item = store.get_call(call_id)

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Call not found"
        )

    return item


# ==================================================
# PDF REPORT
# ==================================================

@app.get("/report/{call_id}")
def report(call_id: str):

    item = store.get_call(call_id)

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Call not found"
        )

    pdf = make_report(
        item,
        store.get_session(item["session_id"])
    )

    return StreamingResponse(
        pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition":
            f'attachment; filename="scambreaker-{call_id[:8]}.pdf"'
        }
    )


# ==================================================
# AUDIO TRANSCRIPTION - FASTER WHISPER
# ==================================================

@app.post("/transcribe")
async def transcribe(
    audio: UploadFile = File(...),
    session_id: str | None = None
):

    suffix = (
        Path(audio.filename or "audio.wav").suffix
        or ".wav"
    )

    temp = (
        Path(__file__).resolve().parents[1]
        / f"upload-{uuid.uuid4().hex}{suffix}"
    )

    temp.write_bytes(await audio.read())

    try:

        from faster_whisper import WhisperModel

        model = WhisperModel(
            "base",
            device="cpu",
            compute_type="int8"
        )

        segments, info = model.transcribe(
            str(temp),
            beam_size=3
        )

        transcript = " ".join(
            segment.text.strip()
            for segment in segments
        )

        if not transcript:
            raise HTTPException(
                status_code=422,
                detail="No speech detected"
            )

        return await analyze(
            AnalyzeRequest(
                transcript=transcript,
                session_id=session_id
            )
        )

    except ImportError:

        raise HTTPException(
            status_code=501,
            detail=(
                "Audio transcription requires faster-whisper. "
                "Install backend requirements and retry."
            )
        )

    finally:
        temp.unlink(missing_ok=True)


# ==================================================
# TELEGRAM ALERT
# ==================================================

@app.post("/alerts/telegram")
async def telegram_alert(body: dict):

    if body.get("consent") is not True:
        raise HTTPException(
            status_code=403,
            detail="Explicit consent is required before sending an alert"
        )

    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat = os.getenv("TELEGRAM_CHAT_ID")

    if not token or not chat:
        raise HTTPException(
            status_code=503,
            detail=(
                "Telegram is not configured. "
                "Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID."
            )
        )

    import urllib.request

    message = (
        f"ScamBreaker alert: {body.get('risk', 'UNKNOWN')} risk. "
        "Pause, do not share OTPs or transfer money. "
        "Verify independently."
    )

    data = json.dumps({
        "chat_id": chat,
        "text": message
    }).encode()

    request = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=data,
        headers={
            "Content-Type": "application/json"
        }
    )

    with urllib.request.urlopen(
        request,
        timeout=10
    ) as response:

        return json.loads(response.read())


# ==================================================
# WEBSOCKET
# ==================================================

@app.websocket("/ws/{session_id}")
async def websocket_endpoint(
    ws: WebSocket,
    session_id: str
):

    token = ws.query_params.get("token", "")

    if not auth.get_user(token):
        await ws.close(code=1008)
        return

    await ws.accept()

    connections.setdefault(
        session_id,
        set()
    ).add(ws)

    try:

        await ws.send_json({
            "type": "connected",
            "session_id": session_id
        })

        while True:
            await ws.receive_text()

    except WebSocketDisconnect:

        connections.get(
            session_id,
            set()
        ).discard(ws)
