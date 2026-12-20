# Application
from pydantic_settings import BaseSettings
from typing import Optional
from pydantic import ConfigDict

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

    # Rate limiting
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW_SECONDS: int = 60

    # Public frontend base URL (for Open Graph canonical URLs)
    PUBLIC_BASE_URL: str = "http://localhost:5173"

    # LLM spending protection
    MAX_DAILY_LLM_COST_USD: float = 5.0

    model_config = ConfigDict(
        env_file = ".env",
        case_sensitive = True,
    )

settings = Settings()
