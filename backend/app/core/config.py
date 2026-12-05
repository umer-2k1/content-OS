"""Application settings, loaded once from the environment."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Every value comes from the environment. See .env.example at the repo root."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # App
    app_env: Literal["development", "staging", "production"] = "development"
    app_name: str = "Content OS"
    app_base_url: str = "http://localhost:8000"
    api_v1_prefix: str = "/api/v1"
    frontend_origin: str = "http://localhost:5173"
    log_level: str = "INFO"

    # Security
    secret_key: str = Field(default="dev-only-insecure")
    encryption_key: str = Field(default="")
    owner_pin: str = Field(default="")
    owner_email: str = Field(default="")
    owner_timezone: str = "Asia/Karachi"
    access_token_ttl_minutes: int = 15
    refresh_token_ttl_days: int = 30
    pin_max_attempts: int = 5
    pin_lockout_minutes: int = 15

    # Database
    database_url: str = Field(default="")
    database_pool_size: int = 10
    database_max_overflow: int = 5
    database_echo: bool = False

    # Telegram
    telegram_bot_token: str = ""
    telegram_webhook_secret: str = ""
    telegram_allowed_chat_ids: str = ""
    telegram_public_webhook_url: str = ""
    # override only for self-hosted Bot API servers
    telegram_api_base: str = "https://api.telegram.org"
    # e.g. http://127.0.0.1:8080 when the network blocks api.telegram.org
    telegram_proxy_url: str = ""

    # AI
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com/v1"
    custom_ai_base_url: str = ""
    custom_ai_api_key: str = ""
    default_chat_model: str = ""
    default_capture_model: str = ""
    default_vision_model: str = ""
    default_embed_model: str = ""
    ai_request_timeout_seconds: int = 45
    ai_model_fallbacks: str = ""
    # comma-separated provider order, e.g. "custom,openrouter,deepseek"
    ai_provider_order: str = "openrouter,deepseek,custom"
    # the Go gateway routes per session; any stable id works
    ai_session_id: str = "content-os"

    # Vector search (optional; ranked Postgres search is used without it)
    qdrant_url: str = ""
    qdrant_api_key: str = ""
    qdrant_collection: str = "content_os_library"
    semantic_search_enabled: bool = False

    # Storage
    storage_provider: Literal["cloudinary", "s3", "r2"] = "cloudinary"
    storage_max_upload_mb: int = 10
    cloudinary_cloud_name: str = ""
    cloudinary_api_key: str = ""
    cloudinary_api_secret: str = ""
    cloudinary_folder: str = "content-os"

    # Scraping
    instagram_scraper_mode: Literal["oembed", "graphql", "cookie"] = "oembed"
    instagram_cookie_file: str = ""
    # base64 of a Netscape cookie file, for hosts where the file cannot be committed
    instagram_cookies_b64: str = ""
    instagram_cookie: str = ""
    youtube_api_key: str = ""
    scraper_timeout_seconds: int = 30

    # Worker
    worker_enabled: bool = True
    # serverless hosts have no worker: do the work inside the request instead
    capture_sync: bool = False
    worker_concurrency: int = 2
    worker_poll_interval_seconds: int = 3
    job_max_attempts: int = 3

    @field_validator("secret_key")
    @classmethod
    def _warn_short_secret(cls, value: str) -> str:
        """A short secret is a real risk in production; never silently accept it."""
        if len(value) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters")
        return value

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def allowed_chat_ids(self) -> list[int]:
        """Telegram chat ids parsed from the comma-separated env value."""
        return [
            int(part)
            for part in (p.strip() for p in self.telegram_allowed_chat_ids.split(","))
            if part
        ]


@lru_cache
def get_settings() -> Settings:
    """Cached so import-time cost is paid once per process."""
    return Settings()


settings = get_settings()
