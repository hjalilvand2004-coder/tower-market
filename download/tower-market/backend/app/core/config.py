"""تنظیمات مرکزی برنامه — همه مقادیر از متغیر محیطی یا فایل .env خوانده می‌شود."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Core
    app_name: str = "بازار خصوصی ساکنان برج"
    environment: str = "local"  # local | production
    debug: bool = True
    api_prefix: str = "/api/v1"

    # Database
    database_url: str = "sqlite:///./data/tower.db"

    # Security / JWT
    secret_key: str = "CHANGE-ME-please-generate-a-random-64-char-secret-key-before-running-in-production-0000000000000000"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 12
    refresh_token_expire_days: int = 30

    # OTP
    otp_length: int = 6
    otp_expire_seconds: int = 180
    otp_max_attempts: int = 5
    otp_request_limit: int = 3  # حداکثر درخواست در بازهٔ زمانی زیر
    otp_request_window_minutes: int = 10
    otp_dev_mode: bool = True  # در توسعه کد در پاسخ برمی‌گردد؛ در تولید false

    # Payment
    payment_provider: str = "mock"
    payment_deadline_minutes: int = 30

    # Supply chain integration
    supply_provider: str = "mock"
    supply_timeout_seconds: int = 10

    # Files
    upload_dir: str = "data/uploads"
    max_upload_mb: int = 2

    # Misc
    default_commission_percent: int = 5
    cors_origins: list[str] = ["*"]
    auto_create_tables: bool = True  # فقط توسعه؛ در تولید Alembic
    auto_seed_demo: bool = False  # نسخهٔ پرتیبل: ساخت خودکار دادهٔ دمو در اجرای اول


@lru_cache
def get_settings() -> Settings:
    return Settings()
