# Health endpoint
import logging
import re

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.core.database import get_db
from app.schemas import HealthResponse

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    return HealthResponse()


@router.get("/health/database")
async def database_health_check(
    session: AsyncSession = Depends(get_db),
):
    try:
        await session.execute(text("SELECT 1"))
    except Exception as exc:
        # Log diagnostic info without exposing secrets
        error_type = type(exc).__name__
        error_message = str(exc)
        # Sanitize: redact connection strings, credentials, hostnames, and IPs
        sanitized = re.sub(r"postgresql[^\s]*", "[REDACTED_URL]", error_message)
        sanitized = re.sub(
            r"://[^\s@]+:[^\s@]+@", "://[REDACTED_USER]:[REDACTED_PASSWORD]@", sanitized
        )
        # Redact standalone IPv4 addresses
        sanitized = re.sub(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", "[REDACTED_IP]", sanitized)
        # Redact standalone database hostnames (e.g., db.supabase.co)
        sanitized = re.sub(
            r"\b[a-zA-Z0-9][a-zA-Z0-9\-]*(?:\.[a-zA-Z0-9\-]+)+\.[a-zA-Z]{2,}\b",
            "[REDACTED_HOST]",
            sanitized,
        )
        logger.error(
            "Database health check failed: type=%s, error=%s",
            error_type,
            sanitized,
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection unavailable",
        )
    return {"status": "ok", "database": "connected"}
