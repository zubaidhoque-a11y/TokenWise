# API v1 router
from fastapi import APIRouter
from app.api.v1 import health, models, optimize, intake

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(models.router, tags=["models"])
api_router.include_router(optimize.router, tags=["optimize"])
api_router.include_router(intake.router, tags=["intake"])
