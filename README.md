# ScamBreaker — explainable scam-call intervention prototype

ScamBreaker turns call transcripts into explainable risk assessments and practical safety guidance. This project follows the uploaded five-slide pitch deck's planned flow: audio → Whisper transcription → FastAPI detection engine → React dashboard / WebSocket updates → PDF evidence report. It also implements the three requested differentiators:

1. **Cross-Call Intelligence** — calls have separate `call_id`s and can share a `session_id`; evidence is persisted per session, escalation is assessed across calls, and unrelated sessions remain isolated.
2. **Security Warning Bypass** — detects attempts to make a victim ignore security warnings, while avoiding common benign/quoted/negated mentions.
3. **Multilingual Intelligence** — phrase matching for English, Hindi, Hinglish and Kannada-English code-switching. The UI explicitly labels this as phrase matching, not full language understanding.

> Prototype disclaimer: risk is an assessment, not proof of fraud. ScamBreaker cannot verify caller identity. Native phone-call audio capture is not included. Audio upload uses optional `faster-whisper`; text transcript analysis works without it.

## Requirements

- Python 3.10+
- Node.js 18+
- Optional: `ffmpeg` for broader audio-format support
- Optional: Telegram bot token and chat ID for consent-based alerts

## Professional edition additions

- Login and registration screens with PBKDF2 password hashing and signed 12-hour bearer sessions.
- Protected API routes after sign-in.
- Live microphone transcription in supported Chrome/Edge browsers using the browser Web Speech API.
- Select English (India), Hindi or Kannada recognition locale.
- Stop & Analyze submits the transcript to the same detection engine and creates a call record and PDF report.
- Optional Faster-Whisper audio upload endpoint remains available for prerecorded audio / server-side transcription.

**Live-audio note:** Browser speech recognition support and language quality depend on browser/OS settings and may use the browser vendor's speech service. Microphone permission is required. Use localhost or HTTPS. This prototype does not capture native cellular-call audio; it listens to audio the user deliberately provides to the microphone. For a production deployment, add HTTPS, secure HttpOnly cookies, CSRF protection, rate limiting, account recovery, consent/retention controls, encrypted storage, and a reviewed authentication implementation. Change `SCAMBREAKER_SECRET` before deployment.

## Run locally

### 1. Backend

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

### 2. Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL printed in the terminal (normally http://localhost:5173).

## Demo walkthrough

1. Open **Cross-Call Intelligence** and use the **Run two-call demo** button. It submits a bank-security call and a follow-up fake-cybercrime call under one shared session.
2. Inspect the escalation explanation. Then run the same sample under a new session to demonstrate isolation.
3. Open **Security Warning Bypass** and run a warning-manipulation sample. Compare it with the benign example.
4. Open **Multilingual Intelligence** and try the provided Hindi, Hinglish and Kannada-English examples.
5. Open **Analyze a Call**, enter a transcript or upload audio. Each call gets a distinct call ID; choose an existing session ID to link it to earlier calls.
6. Download a PDF evidence report from the latest analysis.

## API

- `POST /analyze` — JSON `{ "transcript": "...", "session_id": "...", "call_id": "...", "language_hint": "auto" }`
- `POST /transcribe` — audio upload; requires optional `faster-whisper`
- `GET /sessions/{session_id}` — session timeline and accumulated evidence
- `GET /calls/{call_id}` — individual call record
- `GET /report/{call_id}` — downloadable PDF report
- `POST /alerts/telegram` — send an alert only when `consent: true` and Telegram env vars are configured
- `WS /ws/{session_id}` — session updates

## Configuration

Copy `backend/.env.example` to `backend/.env` if needed. Environment variables:
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`

No secrets are required for local text-based demo.

## Design and safety notes

- Cross-call memory is scoped strictly by `session_id`; a new session never reads another session's evidence.
- `call_id` is always distinct for each analysis unless explicitly supplied by a client.
- Language identification is lightweight script/phrase heuristics. Phrase matching is transparent and shown alongside the original transcript.
- Security-warning detection looks for imperative bypass language and filters common quoted, negated or educational mentions. It is still a heuristic and should be evaluated against legitimate calls.
- The system recommends pausing, not sharing OTP/PIN/passwords, independently contacting the bank/agency through official channels, and involving a trusted person.
- Family/Telegram alerts require explicit consent.
- Minimal prototype storage: SQLite database at `backend/scambreaker.db`. Delete it to clear demo data.

## Team / pitch alignment

Team ctrl+she: Aishwarya, Deepti Biradar, Apeksha Sabhahith, Afra Muskan Sheik  
Theme: Trust, Privacy & Digital Provenance

The uploaded pitch deck's page 3 architecture assigns transcription, detection, dashboard/alerts and reporting/evaluation as P1–P4 workstreams. This implementation brings those parts into one local prototype.
