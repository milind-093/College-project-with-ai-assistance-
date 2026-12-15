import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    APP_NAME: str = "PDEA's Baburaoji Gholap College Portal"
    APP_ENV: str = os.getenv("APP_ENV", "production")
    PORT: int = int(os.getenv("PORT", "8000"))

    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()

    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "").strip()
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip()

    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./data/bgc_enterprise_v8.db").strip()
    AUTH_SECRET_KEY: str = os.getenv("AUTH_SECRET_KEY", "BGC_SANGVI_ENTERPRISE_SECRET_2026_CHANGE_ME").strip()

    SMTP_HOST: str = os.getenv("SMTP_HOST", "smtp.gmail.com").strip()
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER: str = os.getenv("SMTP_USER", "").strip()
    SMTP_APP_PASSWORD: str = os.getenv("SMTP_APP_PASSWORD", "").strip()
    SMTP_FROM_NAME: str = os.getenv("SMTP_FROM_NAME", "BGC Sangvi Campus Security").strip()
    FIREBASE_WEB_API_KEY: str = os.getenv("FIREBASE_WEB_API_KEY", "").strip()

    CLOUDINARY_CLOUD_NAME: str = os.getenv("CLOUDINARY_CLOUD_NAME", "").strip()
    CLOUDINARY_UPLOAD_PRESET: str = os.getenv("CLOUDINARY_UPLOAD_PRESET", "").strip()

    DEFAULT_ADMIN_PASSWORD: str = os.getenv("DEFAULT_ADMIN_PASSWORD", "Admin@BGC2026").strip()
    DEFAULT_FACULTY_PASSWORD: str = os.getenv("DEFAULT_FACULTY_PASSWORD", "Faculty@BGC2026").strip()


settings = Settings()
