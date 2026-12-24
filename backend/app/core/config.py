from functools import lru_cache

from pydantic import EmailStr, Field, TypeAdapter, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)
    environment: str = "development"
    database_url: str = "sqlite:///./scanshield.db"
    cors_origins: list[str] = []
    access_minutes: int = 30
    refresh_days: int = 14
    rate_limit: int = 120
    auth_rate_limit: int = 15
    safe_threshold: int = 30
    high_threshold: int = 70
    smtp_host: str = ""
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_user: str = ""
    smtp_password: str = Field(default="", repr=False)
    mail_from: str = ""
    mail_from_name: str = Field(default="", max_length=100, pattern=r"^[^\r\n]*$")
    model_path: str = ""
    speech_model_path: str = ""
    reputation_provider: str = "disabled"
    reputation_api_key: str = Field(default="", repr=False)
    reputation_noncommercial_use: bool = False
    max_audio_bytes: int = 10 * 1024 * 1024
    max_audio_seconds: int = 180

    @model_validator(mode="after")
    def check(self):
        if not 0 <= self.safe_threshold < self.high_threshold <= 100:
            raise ValueError("Invalid risk thresholds")
        if min(self.access_minutes, self.refresh_days, self.rate_limit, self.auth_rate_limit) < 1:
            raise ValueError("Session and rate limits must be positive")
        if self.environment not in {"development", "test", "production"}:
            raise ValueError("Unknown environment")
        if self.reputation_provider not in {"disabled", "google-safe-browsing", "google-web-risk"}:
            raise ValueError("Unknown reputation provider")
        if (
            self.reputation_provider == "google-safe-browsing"
            and not self.reputation_noncommercial_use
        ):
            raise ValueError("Google Safe Browsing requires noncommercial use acknowledgement")
        if self.smtp_host:
            if bool(self.smtp_user) != bool(self.smtp_password):
                raise ValueError("Set both SMTP_USER and SMTP_PASSWORD or neither")
            self.mail_from = str(TypeAdapter(EmailStr).validate_python(self.mail_from))
        if self.reputation_api_key and (
            not self.reputation_api_key.isascii()
            or not self.reputation_api_key.isprintable()
            or any(c.isspace() for c in self.reputation_api_key)
        ):
            raise ValueError("Invalid reputation key format")
        if self.environment == "production":
            if self.reputation_provider != "disabled" and not self.reputation_api_key:
                raise ValueError("Selected reputation provider requires an API key")
            if not self.database_url.startswith("postgresql"):
                raise ValueError("Production requires PostgreSQL")
            if not self.smtp_host or not self.mail_from:
                raise ValueError("Production requires SMTP_HOST and MAIL_FROM")
            if "*" in self.cors_origins:
                raise ValueError("Wildcard CORS forbidden in production")
        return self


@lru_cache
def settings():
    return Settings()
