from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "ArborAI Backend"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = "production"
    SECRET_KEY: str = "supersecretkeychangeinproduction"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 8
    # Runtime connection. Use a role that is NOT a superuser and has no BYPASSRLS,
    # otherwise PostgreSQL ignores the tenant isolation policies.
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/arborai"
    # Schema owner connection for migrations and startup schema maintenance.
    # When set, the runtime role in DATABASE_URL is created/updated from it at startup.
    MIGRATION_DATABASE_URL: Optional[str] = None
    STRIPE_API_KEY: Optional[str] = None
    STRIPE_WEBHOOK_SECRET: Optional[str] = None
    STRIPE_PRICE_STARTER: Optional[str] = None
    STRIPE_PRICE_GROWTH: Optional[str] = None
    STRIPE_PRICE_SCALE: Optional[str] = None
    SUPABASE_URL: Optional[str] = None
    SUPABASE_KEY: Optional[str] = None
    SENTRY_DSN: Optional[str] = None
    ALLOWED_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:4000",
        "http://127.0.0.1:4000",
        "https://arborai.com"
    ]

    RESEND_API_KEY: Optional[str] = None
    RESEND_FROM_EMAIL: str = "onboarding@resend.dev"
    RESEND_FROM_NAME: str = "ArborAI"
    RESEND_TEST_RECIPIENT: Optional[str] = None

    GEMINI_API_KEY: Optional[str] = None

    # Emails of platform operators allowed to use the incident-response API
    # (/incident/*), which acts on every tenant. Empty means nobody.
    # Set as JSON, e.g. PLATFORM_ADMIN_EMAILS='["ops@example.com"]'
    PLATFORM_ADMIN_EMAILS: list[str] = []

    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: str = "lax"

    @field_validator("RESEND_API_KEY")
    def validate_resend_api_key(cls, v):
        if not v or not v.strip():
            raise ValueError("RESEND_API_KEY is missing. Application must fail fast.")
        return v

    class Config:
        case_sensitive = True
        env_file = ".env"

settings = Settings()

