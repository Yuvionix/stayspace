import os
from typing import List

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "Yadav Stays Property & Rental Platform"
    environment: str = "development"  # development, staging, production
    debug: bool = False

    # Database
    database_url: str = "sqlite:///./societyos.db"

    # Security
    secret_key: str = "dev-secret-change-me-in-production-min-32-chars-long!"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7
    algorithm: str = "HS256"
    password_reset_token_expire_minutes: int = 30

    # Storage
    storage_backend: str = "local"  # "local" or "s3"
    upload_dir: str = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "uploads")
    max_upload_size_bytes: int = 10 * 1024 * 1024  # 10 MB

    # Payment Gateway
    payment_provider: str = "manual"
    razorpay_key_id: str = ""
    razorpay_key_secret: str = ""
    razorpay_webhook_secret: str = ""

    # Localization
    default_currency: str = "INR"
    default_timezone: str = "Asia/Kolkata"

    # CORS
    cors_origins: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "https://stayspace-web.onrender.com",
    ]

    class Config:
        env_file = ".env"
        extra = "allow"


settings = Settings()


def validate_runtime_settings() -> None:
    """Fail fast when production settings are unsafe or missing."""
    if settings.environment == "production":
        missing = []
        if not settings.secret_key or settings.secret_key.startswith("dev-"):
            missing.append("SECRET_KEY")
        if not settings.database_url or settings.database_url.startswith("sqlite"):
            missing.append("DATABASE_URL")
        if settings.payment_provider == "razorpay" and (
            not settings.razorpay_key_id or not settings.razorpay_key_secret or not settings.razorpay_webhook_secret
        ):
            missing.append("RAZORPAY_KEY_ID / RAZORPAY_KEY_SECRET / RAZORPAY_WEBHOOK_SECRET")
        if missing:
            raise RuntimeError(
                "Production configuration is invalid. Missing or unsafe values: " + ", ".join(missing)
            )
