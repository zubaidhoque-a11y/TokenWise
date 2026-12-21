# Models endpoint
from fastapi import APIRouter
from app.schemas import ModelsResponse
from app.services.cost_engine import get_selectable_models

router = APIRouter()

@router.get("/models", response_model=ModelsResponse)
async def get_models():
    models = get_selectable_models()
    return ModelsResponse(models=models)
