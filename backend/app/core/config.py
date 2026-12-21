# Application
from pydantic_settings import BaseSettings
from typing import Optional, List
from pydantic import ConfigDict, field_validator


class Settings(BaseSettings):
    APP_NAME: str = "TokenWise"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/tokenwise"

    # Supabase
    SUPABASE_URL: Optional[str] = None
    SUPABASE_SERVICE_KEY: Optional[str] = None

    # Groq
    GROQ_API_KEY: Optional[str] = None
    GROQ_MODEL: str = "qwen/qwen3.8-27b"
    AI_PROVIDER: str = "groq"
    AI_REQUEST_TIMEOUT_SECONDS: int = 30

    # Brevo (formerly Sendinblue) for transactional emails
    BREVO_API_KEY: Optional[str] = None
    EMAIL_FROM: str = "onboarding@tokenwise.example"
    EMAIL_FROM_NAME: str = "TokenWise"

    # Security
    SECRET_KEY: str = "dev-secret-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # CORS
    CORS_ORIGINS: str = "*"
    CORS_ALLOW_CREDENTIALS: bool = True

    # Rate limiting
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW_SECONDS: int = 60

    # Public frontend base URL (for Open Graph canonical URLs)
    PUBLIC_BASE_URL: str = "http://localhost:5173"

    # LLM spending protection
    MAX_DAILY_LLM_COST_USD: float = 5.0
    LLM_SPENDING_TIMEZONE: str = "UTC"

    @field_validator("CORS_ORIGINS")
    @classmethod
    def _parse_cors_origins(cls, v: str) -> str:
        """Return as-is; main.py parses into a list."""
        return v

    def is_production(self) -> bool:
        """Return True if running in production environment."""
        return self.APP_ENV == "production"

    def validate_production_config(self) -> List[str]:
        """
        Validate required production configuration.

        Returns a list of human-readable error messages for any missing or
        insecure settings. Empty list means all valid.
        """
        errors: List[str] = []

        if not self.is_production():
            return errors

        # SECRET_KEY must not be the development default
        if self.SECRET_KEY == "dev-secret-change-in-production":
            errors.append(
                "SECRET_KEY must be changed from the development default in production"
            )
        if len(self.SECRET_KEY) < 32:
            errors.append(
                "SECRET_KEY must be at least 32 characters in production"
            )

        # DEBUG must be False in production
        if self.DEBUG:
            errors.append("DEBUG must be False in production")

        # CORS: wildcard origins with credentials is insecure in production
        cors_origins = [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]
        if "*" in cors_origins and self.CORS_ALLOW_CREDENTIALS:
            errors.append(
                "CORS wildcard origin (*) with allow_credentials=True is insecure in production; "
                "specify explicit origins or disable credentials"
            )

        # Required API keys for production
        if not self.GROQ_API_KEY:
            errors.append("GROQ_API_KEY is required in production")
        if not self.BREVO_API_KEY:
            errors.append("BREVO_API_KEY is required in production")

        # DATABASE_URL must not use default localhost credentials in production
        if "localhost" in self.DATABASE_URL and "postgres:postgres@" in self.DATABASE_URL:
            errors.append(
                "DATABASE_URL appears to use default localhost credentials; "
                "configure a production database URL"
            )

        # PUBLIC_BASE_URL must not be localhost in production
        if "localhost" in self.PUBLIC_BASE_URL:
            errors.append(
                "PUBLIC_BASE_URL must be set to the public frontend URL in production"
            )

        return errors

    def log_production_warnings(self) -> None:
        """Log warnings for configuration that should be reviewed in production."""
        import logging

        logger = logging.getLogger(__name__)

        if self.is_production():
            errors = self.validate_production_config()
            for error in errors:
                logger.error("PRODUCTION CONFIG ERROR: %s", error)
            if errors:
                raise RuntimeError(
                    f"Production configuration validation failed: {'; '.join(errors)}"
                )
        else:
            if self.DEBUG:
                logger.warning("DEBUG is enabled (development mode)")
            if self.SECRET_KEY == "dev-secret-change-in-production":
                logger.warning(
                    "Using development SECRET_KEY default; change before production deployment"
                )
            if "*" in [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]:
                logger.warning(
                    "CORS allows all origins (*); restrict to explicit origins in production"
                )

    model_config = ConfigDict(
        env_file = ".env",
        case_sensitive = True,
    )


settings = Settings()