# Health endpoint
import logging
import os
import re
import socket
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.core.database import get_db
from app.core.config import settings
from app.schemas import HealthResponse

logger = logging.getLogger(__name__)

router = APIRouter()

# Temporary diagnostic endpoint — remove after use.
# Protected by the DIAGNOSTIC_SECRET environment variable.
_DIAGNOSTIC_SECRET = os.environ.get("DIAGNOSTIC_SECRET", "")


def _validate_diagnostic_secret(secret: Optional[str]) -> None:
    if not _DIAGNOSTIC_SECRET or secret != _DIAGNOSTIC_SECRET:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized",
        )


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


@router.get("/diagnostics/dns")
async def dns_diagnostic(secret: Optional[str] = Query(default=None)) -> Dict[str, Any]:
    """Temporary diagnostic endpoint to test DNS resolution of the database hostname.

    Protected by the DIAGNOSTIC_SECRET environment variable.
    Never exposes credentials, full URLs, or resolved IP addresses.
    Remove this endpoint after diagnostic use.
    """
    _validate_diagnostic_secret(secret)

    result: Dict[str, Any] = {"hostname": None, "status": "error", "error_category": None}

    try:
        url = make_url(settings.DATABASE_URL)
    except Exception:
        result["error_category"] = "parse_error"
        return result

    hostname = url.host
    port = url.port or 5432
    result["hostname"] = hostname

    try:
        socket.getaddrinfo(hostname, port)
        result["status"] = "ok"
    except socket.gaierror:
        result["error_category"] = "dns_resolution_failed"
    except Exception:
        result["error_category"] = "connection_error"

    return result
