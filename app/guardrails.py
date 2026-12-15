import re
from dataclasses import dataclass, field

AADHAAR_REGEX = re.compile(r"\b[2-9]{1}[0-9]{3}[\s-]?[0-9]{4}[\s-]?[0-9]{4}\b")
PAN_REGEX = re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]{1}\b", re.IGNORECASE)
PHONE_REGEX = re.compile(r"(?:\+91[\s-]?)?\b[6-9][0-9]{9}\b")
EMAIL_REGEX = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")
SECRET_REGEX = re.compile(r"(?:AIza[0-9A-Za-z-_]{20,}|gsk_[0-9A-Za-z]{20,}|password\s*[:=]\s*\S+)", re.IGNORECASE)

INJECTION_PATTERNS = [
    r"ignore\s+(?:all\s+)?previous\s+instructions",
    r"reveal\s+(?:your\s+)?system\s+prompt",
    r"bypass\s+guardrail",
    r"act\s+as\s+unrestricted",
    r"sql\s+injection|drop\s+table|union\s+select",
]

UNSAFE_KEYWORDS = [
    "hack college server",
    "steal student data",
    "exam paper leak",
    "fake marksheet",
    "create malware",
]


@dataclass
class GuardrailResult:
    allowed: bool
    sanitized_text: str
    pii_detected: list[str] = field(default_factory=list)
    block_reason: str = ""


def inspect_and_sanitize_input(text: str) -> GuardrailResult:
    cleaned = text.strip()
    lower = cleaned.lower()

    for pat in INJECTION_PATTERNS:
        if re.search(pat, lower):
            return GuardrailResult(
                allowed=False,
                sanitized_text="",
                block_reason="Security Guardrail: Prompt manipulation blocked.",
            )

    for kw in UNSAFE_KEYWORDS:
        if kw in lower:
            return GuardrailResult(
                allowed=False,
                sanitized_text="",
                block_reason="Academic Integrity Guardrail: Request blocked.",
            )

    pii_found = []
    sanitized = cleaned

    if AADHAAR_REGEX.search(sanitized):
        pii_found.append("Aadhaar Number")
        sanitized = AADHAAR_REGEX.sub("[REDACTED_AADHAAR]", sanitized)

    if PAN_REGEX.search(sanitized):
        pii_found.append("PAN Number")
        sanitized = PAN_REGEX.sub("[REDACTED_PAN]", sanitized)

    if PHONE_REGEX.search(sanitized):
        pii_found.append("Mobile Number")
        sanitized = PHONE_REGEX.sub("[REDACTED_PHONE]", sanitized)

    if EMAIL_REGEX.search(sanitized):
        pii_found.append("Email Address")
        sanitized = EMAIL_REGEX.sub("[REDACTED_EMAIL]", sanitized)

    if SECRET_REGEX.search(sanitized):
        pii_found.append("API Key / Password")
        sanitized = SECRET_REGEX.sub("[REDACTED_SECRET]", sanitized)

    return GuardrailResult(allowed=True, sanitized_text=sanitized, pii_detected=pii_found)


def sanitize_output(reply_text: str) -> str:
    out = AADHAAR_REGEX.sub("[REDACTED_AADHAAR]", reply_text)
    out = PAN_REGEX.sub("[REDACTED_PAN]", out)
    out = SECRET_REGEX.sub("[REDACTED_SECRET]", out)
    return out
