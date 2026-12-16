import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from datetime import datetime, timedelta, timezone
from app.config import settings

IST = timezone(timedelta(hours=5, minutes=30))


def _secret_key() -> str:
    key = settings.AUTH_SECRET_KEY or os.getenv("AUTH_SECRET_KEY", "").strip()
    if not key:
        raise RuntimeError("AUTH_SECRET_KEY environment variable is required")
    return key


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000)
    return f"{base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"


def verify_password(password: str, stored_hash: str) -> bool:
    if not password or not stored_hash:
        return False
    try:
        salt_b64, dk_b64 = stored_hash.split("$", 1)
        salt = base64.b64decode(salt_b64.encode())
        expected_dk = base64.b64decode(dk_b64.encode())
        actual_dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000)
        return hmac.compare_digest(actual_dk, expected_dk)
    except Exception:
        return False


def generate_numeric_otp(length: int = 6) -> str:
    return "".join(str(secrets.randbelow(10)) for _ in range(length))


def hash_otp(otp: str, email: str) -> str:
    msg = f"{email.strip().lower()}:{otp.strip()}".encode("utf-8")
    return hmac.new(_secret_key().encode("utf-8"), msg, hashlib.sha256).hexdigest()


def otp_expiry_iso(minutes: int | None = None) -> str:
    ttl = minutes if minutes is not None else settings.OTP_EXPIRY_MINUTES
    return (datetime.now(IST) + timedelta(minutes=ttl)).isoformat()


def is_otp_expired(expires_at_str: str | None) -> bool:
    if not expires_at_str:
        return True
    try:
        exp_dt = datetime.fromisoformat(expires_at_str)
        if exp_dt.tzinfo is None:
            exp_dt = exp_dt.replace(tzinfo=IST)
        return datetime.now(IST) > exp_dt
    except Exception:
        return True


def create_access_token(
    user_id: int | str,
    email: str,
    role: str,
    name: str = "",
    department: str = "",
    ttl_seconds: int = 86400,
) -> str:
    payload = {
        "sub": str(user_id),
        "email": email,
        "role": role,
        "name": name,
        "department": department,
        "exp": int(time.time()) + ttl_seconds,
    }
    payload_bytes = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    payload_b64 = base64.urlsafe_b64encode(payload_bytes).decode("utf-8")
    sig = hmac.new(_secret_key().encode("utf-8"), payload_b64.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload_b64}.{sig}"


def decode_access_token(token: str) -> dict | None:
    try:
        payload_b64, sig = token.split(".", 1)
        expected_sig = hmac.new(
            _secret_key().encode("utf-8"), payload_b64.encode("utf-8"), hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(sig, expected_sig):
            return None
        payload = json.loads(base64.urlsafe_b64decode(payload_b64.encode("utf-8")).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None
