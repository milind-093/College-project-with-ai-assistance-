import asyncio
import smtplib
from email.message import EmailMessage
from app.config import settings


def _send_smtp_sync(to_email: str, otp_code: str, user_name: str) -> bool:
    if not settings.SMTP_USER or not settings.SMTP_APP_PASSWORD:
        return False

    msg = EmailMessage()
    msg["Subject"] = f"BGC Sangvi Portal - Password Reset OTP: {otp_code}"
    msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_USER}>"
    msg["To"] = to_email
    msg.set_content(
        f"Dear {user_name},

"
        f"Your 6-digit verification OTP to reset your Baburaoji Gholap College Portal password is:

"
        f"    {otp_code}

"
        f"This OTP is valid for 5 minutes. Do not share it with anyone.

"
        f"Regards,
PDEA's Baburaoji Gholap College IT Cell, Sangvi, Pune"
    )

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=12) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_APP_PASSWORD)
            server.send_message(msg)
        return True
    except Exception:
        return False


async def dispatch_real_time_otp(to_email: str, otp_code: str, user_name: str) -> dict:
    email_sent = await asyncio.to_thread(_send_smtp_sync, to_email, otp_code, user_name)
    return {
        "email_delivered": email_sent,
        "delivery_channel": "Real-Time SMTP Email OTP" if email_sent else "Local/Demo OTP Mode",
    }
