import re
from typing import Dict, List

# Explicit phrase rules: transparent, auditable, and intentionally not presented as full NLP.
RULES = [
    # English
    ("authority_impersonation", "Fake authority", 24, [
        "i am from cbi", "i'm from cbi", "calling from cbi", "this is a cbi officer",
        "i am from the cybercrime department", "cyber crime department", "police officer",
        "bank security department", "your account is under investigation",
    ]),
    ("isolation", "Isolation", 18, [
        "do not tell anyone", "don't tell anyone", "tell no one", "keep this confidential",
        "do not tell your family", "kisi ko mat batana", "yaarigu helbedi",
    ]),
    ("urgency", "Urgency / threat", 18, [
        "transfer money now", "immediately transfer", "your account will be blocked",
        "account block ho jayega", "nimma account block agutte", "abhi paise transfer karo",
    ]),
    ("credential_theft", "Credential theft", 30, [
        "share your otp", "tell me your otp", "otp tell", "otp heli", "otp batao",
        "share your pin", "tell me your password",
    ]),
    ("financial_exploitation", "Financial exploitation", 24, [
        "transfer money", "send the money", "pay to clear your name",
        "abhi paise transfer karo", "send funds to secure your account",
    ]),
    # Hindi / Hinglish / Kannada-English
    ("authority_impersonation", "Fake authority", 24, [
        "main cbi se bol raha hoon", "main cyber crime se bol raha hoon",
        "aap cbi se baat kar rahe hain",
    ]),
    ("isolation", "Isolation", 18, [
        "kisi ko mat batana", "ghar walon ko mat batana", "yaarigu helbedi",
        "mane avarige helbedi",
    ]),
    ("urgency", "Urgency / threat", 18, [
        "abhi paise transfer karo", "nimma account block agutte", "account block agutte",
    ]),
    ("credential_theft", "Credential theft", 30, [
        "otp heli", "otp kodi", "otp batao", "otp share madi",
    ]),
]

WARNING_PATTERNS = [
    r"\bignore (?:the )?(?:security|bank|phone|scam)?\s*(?:warning|alert|notification)\b",
    r"\bdismiss (?:the )?(?:bank|security|phone)?\s*(?:alert|warning|notification)\b",
    r"\bdisable (?:your )?(?:phone|device)?\s*(?:protection|security|antivirus)\b",
    r"\bdo not listen to (?:the )?(?:scam )?warning\b",
    r"\byour security notification is false\b",
    r"\bsecurity warning.{0,35}(?:false|fake|ignore|dismiss)\b",
    r"\bwarning.{0,25}(?:ignore|dismiss|turn off)\b",
]
BENIGN_CONTEXT = [
    "the app warned me not to ignore", "never ignore the security warning",
    "do not ignore the warning", "the caller said to ignore", # discussion/reporting context
    "example of a scam phrase", "we should not disable protection",
]
NEGATIVE_PREFIX = [
    r"\bdo not\b", r"\bdon't\b", r"\bnever\b", r"\bshould not\b",
    r"\bmust not\b", r"\bavoid\b", r"\bnot to\b",
]

def _language(transcript: str) -> str:
    t = transcript.lower()
    devanagari = len(re.findall(r"[\u0900-\u097F]", transcript))
    kannada = len(re.findall(r"[\u0C80-\u0CFF]", transcript))
    latin = len(re.findall(r"[A-Za-z]", transcript))
    hints_hi = ["main ", "kisi ko", "mat batana", "abhi paise", "otp batao"]
    hints_kn = ["nimma", "yaarigu", "helbedi", "agutte", "madi"]
    hi = any(x in t for x in hints_hi)
    kn = any(x in t for x in hints_kn) or kannada > 0
    if devanagari and latin: return "Hindi-English mixture"
    if devanagari: return "Hindi"
    if hi and kn: return "Hindi/Kannada-English mixture"
    if kn and latin: return "Kannada-English mixture"
    if hi: return "Hinglish"
    if kn: return "Kannada-English mixture"
    return "English" if latin else "Unknown / unsupported"

def _warning_matches(text: str) -> List[str]:
    t = text.lower()
    matches = []
    # Do not flag instructional safety advice or a transcript describing what a caller said.
    if any(x in t for x in BENIGN_CONTEXT):
        return []
    for pattern in WARNING_PATTERNS:
        for m in re.finditer(pattern, t, flags=re.I):
            before = t[max(0, m.start()-28):m.start()]
            if any(re.search(p + r"\s*$", before) for p in NEGATIVE_PREFIX):
                continue
            phrase = text[m.start():m.end()]
            if phrase not in matches:
                matches.append(phrase)
    return matches

def analyze_transcript(transcript: str) -> Dict:
    text = transcript.strip()
    low = text.lower()
    flags = []
    seen = set()
    for category, label, weight, phrases in RULES:
        for phrase in phrases:
            idx = low.find(phrase)
            if idx >= 0 and (category, phrase) not in seen:
                # A simple negation guard reduces false positives in educational/denial contexts.
                prefix = low[max(0, idx-24):idx]
                if re.search(r"(not|never|don't|do not)\s+$", prefix):
                    continue
                flags.append({
                    "category": category, "label": label, "phrase": text[idx:idx+len(phrase)],
                    "weight": weight, "reason": _reason(category), "source": "phrase_match"
                })
                seen.add((category, phrase))
    warning_phrases = _warning_matches(text)
    for phrase in warning_phrases:
        flags.append({
            "category": "security_warning_bypass", "label": "Security warning bypass",
            "phrase": phrase, "weight": 22,
            "reason": "The speaker is directing the victim to disregard a device, bank or security-app warning.",
            "source": "imperative_phrase_match"
        })
    unique = []
    used = set()
    for f in flags:
        key = (f["category"], f["phrase"].lower())
        if key not in used:
            unique.append(f); used.add(key)
    score = min(100, sum(f["weight"] for f in unique))
    if score >= 55: risk = "HIGH"
    elif score >= 25: risk = "MEDIUM"
    else: risk = "LOW"
    categories = sorted(set(f["label"] for f in unique))
    return {
        "language": _language(text),
        "transcript": text,
        "flags": unique,
        "base_score": score,
        "base_risk": risk,
        "categories": categories,
        "method_note": "Phrase matching and lightweight script/keyword heuristics; not complete language understanding."
    }

def _reason(category: str) -> str:
    return {
        "authority_impersonation": "The caller claims institutional authority, which can be used to create fear and compliance.",
        "isolation": "The caller discourages the victim from seeking a second opinion or help.",
        "urgency": "The caller creates time pressure or threatens an adverse consequence.",
        "credential_theft": "The caller requests a one-time password or other secret credential.",
        "financial_exploitation": "The caller pressures the victim to transfer or send money.",
    }.get(category, "This phrase matches a known manipulation pattern.")
