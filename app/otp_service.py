import asyncio
import smtplib
from email.message import EmailMessage
from app.config import settings


def _send_smtp_sync(to_email: str, otp_code: str, user_name: str, expiry_minutes: int) -> tuple[bool, str]:
    if not settings.SMTP_USER or not settings.SMTP_APP_PASSWORD:
        return False, "SMTP credentials not configured"

    msg = EmailMessage()
    msg["Subject"] = f"BGC Sangvi Portal - Password Reset OTP: {otp_code}"
    msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_USER}>"
    msg["To"] = to_email
    body = (
        f"Dear {user_name},\n\n"
        f"Your 6-digit verification OTP to reset your Baburaoji Gholap College Portal password is:\n\n"
        f"    {otp_code}\n\n"
        f"This OTP is valid for {expiry_minutes} minutes. Do not share it with anyone.\n\n"
        f"Regards,\nPDEA's Baburaoji Gholap College IT Cell, Sangvi, Pune"
    )
    msg.set_content(body)

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=12) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_APP_PASSWORD)
            server.send_message(msg)
        return True, "Email delivered"
    except Exception:
        return False, "Unable to send email OTP right now"


async def dispatch_real_time_otp(
    to_email: str,
    otp_code: str,
    user_name: str,
    expiry_minutes: int | None = None,
) -> dict:
    ttl = expiry_minutes if expiry_minutes is not None else settings.OTP_EXPIRY_MINUTES
    email_sent, reason = await asyncio.to_thread(_send_smtp_sync, to_email, otp_code, user_name, ttl)
    return {
        "email_delivered": email_sent,
        "delivery_channel": "Email OTP" if email_sent else "Unavailable",
        "detail": reason,
    }
