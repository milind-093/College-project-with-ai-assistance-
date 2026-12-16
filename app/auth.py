import asyncio
import base64
import hashlib
import hmac
import json
import os
import time
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.config import settings
from app.models import OtpRequest, StaffUser
from app.otp_service import dispatch_real_time_otp
from app.security import (
    create_access_token,
    decode_access_token,
    generate_numeric_otp,
    hash_otp,
    hash_password,
    is_otp_expired,
    otp_expiry_iso,
    verify_password,
)

IST = timezone(timedelta(hours=5, minutes=30))


def _run_async(coro):
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop and loop.is_running():
        import concurrent.futures

        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(asyncio.run, coro).result()
    return asyncio.run(coro)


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

    otp_code = generate_numeric_otp(6)
    otp_digest = hash_otp(otp_code, clean_email)
    expires_at_str = otp_expiry_iso(settings.OTP_EXPIRY_MINUTES)

    otp_row = OtpRequest(
        email=clean_email,
        phone=clean_phone,
        otp_code=otp_digest,
        expires_at=expires_at_str,
        attempts=0,
        used=False,
    )
    db.add(otp_row)
    db.commit()

    delivery = _run_async(
        dispatch_real_time_otp(
            to_email=user.email,
            otp_code=otp_code,
            user_name=user.full_name,
            expiry_minutes=settings.OTP_EXPIRY_MINUTES,
        )
    )
    if not delivery.get("email_delivered"):
        raise HTTPException(
            status_code=503,
            detail="Email OTP could not be delivered. Please check SMTP email settings or contact office admin.",
        )

    return {
        "message": "6-digit OTP sent to your registered email address.",
        "channel": delivery.get("delivery_channel", "Email OTP"),
        "expires_in_minutes": settings.OTP_EXPIRY_MINUTES,
    }


def verify_otp_and_reset_password(db: Session, email: str, phone: str, otp: str, new_password: str) -> dict:
    clean_email = email.strip().lower()
    clean_phone = phone.strip()
    clean_otp = otp.strip()

    otp_row = (
        db.query(OtpRequest)
        .filter(
            OtpRequest.email.ilike(clean_email),
            OtpRequest.phone == clean_phone,
            OtpRequest.used == False,  # noqa: E712
        )
        .order_by(OtpRequest.id.desc())
        .first()
    )
    if not otp_row:
        raise HTTPException(status_code=400, detail="No active OTP request found. Please request a new OTP.")

    if is_otp_expired(otp_row.expires_at):
        otp_row.used = True
        db.commit()
        raise HTTPException(status_code=400, detail="OTP has expired. Please request a new OTP.")

    current_attempts = int(getattr(otp_row, "attempts", 0) or 0)
    max_attempts = max(1, int(settings.OTP_MAX_ATTEMPTS))
    if current_attempts >= max_attempts:
        otp_row.used = True
        db.commit()
        raise HTTPException(status_code=429, detail="Maximum OTP attempts exceeded. Please request a new OTP.")

    expected_digest = hash_otp(clean_otp, clean_email)
    if not hmac.compare_digest(expected_digest, otp_row.otp_code or ""):
        otp_row.attempts = current_attempts + 1
        if otp_row.attempts >= max_attempts:
            otp_row.used = True
        db.commit()
        remaining = max(0, max_attempts - otp_row.attempts)
        raise HTTPException(
            status_code=400,
            detail=f"Invalid OTP. {remaining} attempt(s) remaining.",
        )

    user = (
        db.query(StaffUser)
        .filter(StaffUser.email.ilike(clean_email), StaffUser.phone == clean_phone)
        .first()
    )
    if not user:
        raise HTTPException(status_code=404, detail="Staff account not found")

    user.password_hash = hash_password(new_password.strip())
    if hasattr(user, "must_change_password"):
        user.must_change_password = False
    otp_row.used = True
    db.commit()

    return {
        "message": f"Password updated successfully at {datetime.now(IST).strftime('%I:%M %p IST')}. Please login with your new password."
    }
