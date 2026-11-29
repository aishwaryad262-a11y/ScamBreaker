
# Authentication and live-audio workflow

## Authentication
- Users register with name, email and password.
- Passwords are stored as PBKDF2-HMAC-SHA256 hashes with random salts.
- A signed bearer token expires after 12 hours.
- API endpoints (except registration, login, docs and health root) require a valid token.
- This is a hackathon/local prototype authentication layer, not a production identity platform.

## Live microphone
The React client uses the browser Web Speech API (`SpeechRecognition` / `webkitSpeechRecognition`) in continuous mode with interim results. User selects English (India), Hindi or Kannada. Transcript text is added to the transcript editor while listening. When the user presses Stop & Analyze, the transcript is sent to `POST /analyze`, then session evidence and the PDF report are available.

## Boundaries
- Browser speech recognition is not uniformly supported; Chrome/Edge are recommended.
- The browser may send audio to its speech service depending on implementation and settings.
- Microphone permission and localhost/HTTPS are required.
- This is not native phone-call interception or cellular call recording.
- For a true production live-streaming Whisper pipeline, use secure WebSocket audio chunks to a server-side streaming ASR service; the included Faster-Whisper route handles uploaded recordings, not low-latency streaming.
