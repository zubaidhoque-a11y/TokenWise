# Main FastAPI application
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.v1 import api_router
from app.api.v1 import share
from app.middleware.rate_limit import RateLimitMiddleware

logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.APP_NAME,
    description="LLM Cost Optimization Platform",
    version="0.1.0",
    docs_url="/docs" if not settings.is_production() else None,
    redoc_url="/redoc" if not settings.is_production() else None,
)

# Rate limiting (per-IP sliding window)
app.add_middleware(RateLimitMiddleware)

# CORS — parse comma-separated origins from configuration
cors_origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
allow_credentials = settings.CORS_ALLOW_CREDENTIALS

# Production security: never combine wildcard origins with credentials
if settings.is_production() and "*" in cors_origins and allow_credentials:
    logger.error(
        "CORS wildcard origin with credentials is insecure in production. "
        "Disabling credentials; specify explicit CORS_ORIGINS instead."
    )
    allow_credentials = False

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Validate production configuration at startup
settings.log_production_warnings()

# Include API router
app.include_router(api_router, prefix=settings.API_V1_PREFIX)

# Include Open Graph share page router (serves HTML, not JSON API)
app.include_router(share.router)

@app.get("/")
async def root():
    return {"message": "TokenWise API", "version": "0.1.0"}
