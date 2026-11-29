# Three judge-centred challenges

## 1. The Two-Call Scam and the Coach — Cross-Call Intelligence
- Shared `session_id`, distinct `call_id` per call.
- Persisted earlier evidence and chronological timeline.
- Escalation rule: prior fake authority + current intimidation/pressure.
- Explanation states how earlier evidence contributes to current risk.
- Session-scoped database query prevents unrelated calls sharing memory.
- Coach example phrase (“Your phone may display a security warning. Ignore it.”) is caught by the security warning bypass detector.

## 2. Security Warning Manipulation
- Detects instructions to ignore warnings, dismiss bank alerts, disable protection, or disregard scam warnings.
- Shows triggering phrase, explanation, risk weight and recommended action.
- Includes benign comparison and context filters.
- Expected warning text: “The caller is attempting to influence the victim to disregard device or banking security warnings.”

## 3. Multilingual Psychological Manipulation
- English, Hindi, Hinglish, Kannada-English phrase coverage.
- Shows detected language/mix, original transcript, matched phrase, category and English explanation.
- Detection is phrase matching with lightweight language heuristics, not complete language understanding.
