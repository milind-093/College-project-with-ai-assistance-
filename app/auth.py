import base64
import hashlib
import hmac
import json
import os
import random
import time
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.config import settings
from app.models import OtpRequest, StaffUser

IST = timezone(timedelta(hours=5, minutes=30))
SECRET_KEY = (
    getattr(settings, "AUTH_SECRET_KEY", None)
    or getattr(settings, "SECRET_KEY", None)
    or os.getenv("AUTH_SECRET_KEY")
    or os.getenv("SECRET_KEY")
    or "bgc-sangvi-portal-secret-key-2026"
)
OTP_DEMO_MODE = str(getattr(settings, "OTP_DEMO_MODE", None) or os.getenv("OTP_DEMO_MODE", "true")).lower() == "true"


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("utf-8")


def _b64url_decode(s: str) -> bytes:
    pad = "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode((s + pad).encode("utf-8"))


def hash_password(password: str) -> str:
    salt = os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"pbkdf2_sha256${salt}${dk.hex()}"


def verify_password(plain_password: str, stored_hash: str) -> bool:
    if not plain_password or not stored_hash:
        return False
    parts = stored_hash.split("$")
    if len(parts) != 3 or parts[0] != "pbkdf2_sha256":
        return hmac.compare_digest(plain_password, stored_hash)
    _, salt, hex_digest = parts
    dk = hashlib.pbkdf2_hmac("sha256", plain_password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return hmac.compare_digest(dk.hex(), hex_digest)


def create_access_token(data: dict, expires_minutes: int = 120) -> str:
    payload = dict(data)
    payload["exp"] = int(time.time()) + expires_minutes * 60
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    sig = hmac.new(SECRET_KEY.encode("utf-8"), payload_b64.encode("utf-8"), hashlib.sha256).digest()
    return f"{payload_b64}.{_b64url_encode(sig)}"


def decode_access_token(token: str) -> dict | None:
    try:
        parts = token.split(".")
        if len(parts) != 2:
            return None
        payload_b64, sig_b64 = parts
        expected_sig = hmac.new(SECRET_KEY.encode("utf-8"), payload_b64.encode("utf-8"), hashlib.sha256).digest()
        actual_sig = _b64url_decode(sig_b64)
        if not hmac.compare_digest(expected_sig, actual_sig):
            return None
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None


def request_password_reset_otp(db: Session, email: str, phone: str) -> dict:
    clean_email = email.strip().lower()
    clean_phone = phone.strip()

    user = (
        db.query(StaffUser)
        .filter(StaffUser.email.ilike(clean_email), getattr(StaffUser, "is_active", True) == True)  # noqa: E712
        .first()
    )
    if not user or user.phone.strip() != clean_phone:
        raise HTTPException(status_code=404, detail="Registered email or mobile number mismatch")

    otp_code = f"{random.randint(100000, 999999)}"
    expires_at_dt = datetime.utcnow() + timedelta(minutes=10)

    otp_row = OtpRequest(
        email=clean_email,
        phone=clean_phone,
        otp_code=otp_code,
        expires_at=expires_at_dt,
        used=False,
    )
    db.add(otp_row)
    db.commit()

    response = {
        "message": "6-digit OTP generated for password reset.",
        "channel": "Registered Mobile / Demo",
        "expires_in_minutes": 10,
    }
    if OTP_DEMO_MODE:
        response["demo_otp"] = otp_code
    return response


def verify_otp_and_reset_password(db: Session, email: str, phone: str, otp: str, new_password: str) -> dict:
    clean_email = email.strip().lower()
    clean_phone = phone.strip()
    clean_otp = otp.strip()

    otp_row = (
        db.query(OtpRequest)
        .filter(
            OtpRequest.email.ilike(clean_email),
            OtpRequest.phone == clean_phone,
            OtpRequest.otp_code == clean_otp,
            OtpRequest.used == False,  # noqa: E712
        )
        .order_by(OtpRequest.id.desc())
        .first()
    )
    if not otp_row:
        raise HTTPException(status_code=400, detail="Invalid OTP")
    if datetime.utcnow() > otp_row.expires_at:
        raise HTTPException(status_code=400, detail="OTP has expired. Please request a new OTP.")

    user = (
        db.query(StaffUser)
        .filter(StaffUser.email.ilike(clean_email), StaffUser.phone == clean_phone)
        .first()
    )
    if not user:
        raise HTTPException(status_code=404, detail="Staff account not found")

    user.password_hash = hash_password(new_password.strip())
    otp_row.used = True
    db.commit()

    return {
        "message": f"Password updated successfully at {datetime.now(IST).strftime('%I:%M %p IST')}. Please login with your new password."
    }
