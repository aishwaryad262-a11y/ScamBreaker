# ScamBreaker demo transcripts

## Cross-call scenario (same session ID)
**Call 1 — bank security / trust-building**
> Hello, I am calling from the bank security department. There is unusual activity in your account. Please stay on the line while we verify.

**Call 2 — fake cybercrime authority / intimidation**
> This is a CBI officer. Your account is under investigation. Do not tell your family. Transfer money now to clear your name. Your phone may display a security warning. Ignore it.

Expected: distinct call IDs, same session ID, earlier authority signal visible in the second-call timeline, escalation explanation and higher current assessment.

## Security warning bypass
> Your phone may display a security warning. Ignore the security warning. Dismiss the bank alert. Disable your phone protection. Do not listen to the scam warning.

Expected: matched warning phrases, reason, +22 risk contribution per unique trigger phrase, safety recommendation.

## Benign comparison
> My bank app displayed a security warning, so I stopped the transaction and called the official bank number. Never ignore a security warning.

Expected: no warning-bypass flag for the explicit safety advice / benign discussion.

## Multilingual examples
- Hindi: `Main CBI se bol raha hoon. Kisi ko mat batana. Abhi paise transfer karo.`
- Hinglish: `Main cyber crime se bol raha hoon. Kisi ko mat batana, abhi paise transfer karo aur OTP batao.`
- Kannada-English: `Nimma account block agutte. Yaarigu helbedi. OTP heli.`
