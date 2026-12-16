import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    APP_NAME: str = "PDEA's Baburaoji Gholap College Portal"
    APP_ENV: str = os.getenv("APP_ENV", "production").strip()
    PORT: int = int(os.getenv("PORT", "8000"))

    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()

    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "").strip()
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip()

    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./data/bgc_enterprise_v8.db").strip()
    AUTH_SECRET_KEY: str = os.getenv("AUTH_SECRET_KEY", "").strip()

    SMTP_HOST: str = os.getenv("SMTP_HOST", "smtp.gmail.com").strip()
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER: str = os.getenv("SMTP_USER", "").strip()
    SMTP_APP_PASSWORD: str = os.getenv("SMTP_APP_PASSWORD", "").strip()
    SMTP_FROM_NAME: str = os.getenv("SMTP_FROM_NAME", "BGC Sangvi Campus Security").strip()
    FIREBASE_WEB_API_KEY: str = os.getenv("FIREBASE_WEB_API_KEY", "").strip()

    CLOUDINARY_CLOUD_NAME: str = os.getenv("CLOUDINARY_CLOUD_NAME", "").strip()
    CLOUDINARY_UPLOAD_PRESET: str = os.getenv("CLOUDINARY_UPLOAD_PRESET", "").strip()

    DEFAULT_ADMIN_PASSWORD: str = os.getenv("DEFAULT_ADMIN_PASSWORD", "").strip()
    DEFAULT_FACULTY_PASSWORD: str = os.getenv("DEFAULT_FACULTY_PASSWORD", "").strip()
    DEFAULT_STUDENT_PASSWORD: str = os.getenv("DEFAULT_STUDENT_PASSWORD", "").strip()

    OTP_MAX_ATTEMPTS: int = int(os.getenv("OTP_MAX_ATTEMPTS", "5"))
    OTP_EXPIRY_MINUTES: int = int(os.getenv("OTP_EXPIRY_MINUTES", "10"))
    MAX_UPLOAD_MB: int = int(os.getenv("MAX_UPLOAD_MB", "5"))


settings = Settings()
