# Models endpoint
from fastapi import APIRouter
from app.schemas import ModelsResponse
from app.services.cost_engine import get_all_models

router = APIRouter()

@router.get("/models", response_model=ModelsResponse)
async def get_models():
    models = get_all_models()
    return ModelsResponse(models=models)
