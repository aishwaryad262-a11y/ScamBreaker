# Architecture and implementation map

The uploaded pitch deck (page 3) describes the planned pipeline:
1. Audio input (microphone or prerecorded file)
2. Whisper transcription
3. FastAPI detection engine
4. React dashboard with WebSocket updates
5. ReportLab PDF evidence report and evaluation

This repository implements that plan as a local prototype:
- `backend/app/main.py`: FastAPI routes, session aggregation, WebSocket, optional Whisper and Telegram.
- `backend/app/detector.py`: auditable phrase rules, warning-bypass context filtering and language heuristic.
- `backend/app/store.py`: SQLite call persistence keyed by `call_id` and indexed by `session_id`.
- `backend/app/report.py`: downloadable PDF evidence report.
- `frontend/src/App.jsx`: dashboard, challenge-specific views, sample scenarios and consent flow.

## Cross-call model
A call is one immutable event identified by `call_id`. A conversation thread is identified by `session_id`. The detector reads earlier calls only through `get_session(session_id)`. A session ID is therefore the explicit memory boundary.

## Risk calculation
Current phrase weights form the base score (capped at 100). Prior evidence contributes one-third of its summed weights, capped at 30. If prior evidence includes fake authority and the current call includes pressure, isolation, threats, financial exploitation or credential theft, an additional 15-point escalation contribution is added. Bands: LOW <25, MEDIUM 25–54, HIGH ≥55. This is a transparent demo heuristic, not a calibrated probability.

## Warning bypass
Imperative phrases such as “ignore the security warning” and “dismiss the bank alert” are matched. Safety advice such as “never ignore a security warning” and explanatory contexts are filtered. This is intentionally conservative but not a complete natural-language model.

## Multilingual coverage
The rules include the demonstration phrases supplied in the request. Language labels are heuristic and are not a claim of full language understanding. Add variants only after testing with native speakers and legitimate-call counterexamples.
