# Judge demo and testing checklist

- [ ] Start backend and frontend in separate terminals.
- [ ] Verify `/docs` loads.
- [ ] Run two-call demo and confirm two distinct call IDs, one shared session ID.
- [ ] Confirm call 2 references call 1 evidence and reports escalation.
- [ ] Analyze a fresh transcript under a different session ID; confirm no prior evidence is carried over.
- [ ] Run warning-bypass sample; inspect exact trigger phrases, reasons and risk contributions.
- [ ] Run benign warning sample; confirm no warning-bypass rule fires.
- [ ] Run Hindi, Hinglish and Kannada-English samples; inspect original transcript, language label and matched phrases.
- [ ] Generate and inspect PDF.
- [ ] Confirm Telegram alert is blocked without consent and unavailable without credentials.
- [ ] Test ordinary legitimate calls to measure false positives and missed indicators.

## Evaluation measures (do not invent results)
- Scam indicators detected
- False positives on legitimate calls
- Missed indicators
- Correctness of evidence and explanations
- Time-to-first-warning

No accuracy, latency or real-world effectiveness claim is made by this prototype.
