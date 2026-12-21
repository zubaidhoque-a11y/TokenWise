# Pricing Service
import json
from pathlib import Path
from typing import Optional, List, Dict, Any
from decimal import Decimal
from app.schemas import ModelInfo, ModelTier, TaskType, QualityRequirement

_catalog_cache: Optional[List[Dict[str, Any]]] = None


def load_catalog() -> List[Dict[str, Any]]:
    global _catalog_cache
    if _catalog_cache is None:
        catalog_path = Path(__file__).parent.parent.parent / "data" / "model_catalog.json"
        with open(catalog_path, "r") as f:
            _catalog_cache = json.load(f)
    return _catalog_cache


def get_all_models() -> List[ModelInfo]:
    catalog = load_catalog()
    return [ModelInfo(**model) for model in catalog]


# Availability statuses that make a model unavailable for new workload selection.
# Deprecated models with valid pricing are still selectable; retired/shut_down/
# enterprise_only models are not.
_UNAVAILABLE_STATUSES = {"retired", "shut_down", "enterprise_only"}


def _is_selectable(model: Dict[str, Any]) -> bool:
    """A model is selectable if it has valid pricing and is not unavailable."""
    if model.get("input_price_per_million") is None:
        return False
    if model.get("output_price_per_million") is None:
        return False
    availability = model.get("availability")
    if availability in _UNAVAILABLE_STATUSES:
        return False
    return True


def get_selectable_models() -> List[ModelInfo]:
    """Return only models eligible for new workload selection.

    Excludes models with null/unset pricing and models whose availability
    status is retired, shut_down, or enterprise_only. Deprecated models
    with valid pricing remain selectable.
    """
    catalog = load_catalog()
    return [ModelInfo(**model) for model in catalog if _is_selectable(model)]


def get_model_by_id(provider_id: str, model_id: str) -> Optional[ModelInfo]:
    catalog = load_catalog()
    for model in catalog:
        if model["provider_id"] == provider_id and model["model_id"] == model_id:
            return ModelInfo(**model)
    return None


def get_models_by_provider(provider_id: str) -> List[ModelInfo]:
    catalog = load_catalog()
    return [ModelInfo(**model) for model in catalog if model["provider_id"] == provider_id]


def get_quality_compatible_models(
    task_type: TaskType,
    quality_requirement: QualityRequirement,
    exclude_provider: Optional[str] = None,
    exclude_model: Optional[str] = None,
) -> List[ModelInfo]:
    catalog = load_catalog()
    compatible = []

    # Define quality tier requirements
    tier_requirements = {
        QualityRequirement.MUST_STAY_FRONTIER: [ModelTier.FRONTIER],
        QualityRequirement.GOOD_ENOUGH: [ModelTier.FRONTIER, ModelTier.MID],
        QualityRequirement.CHEAPEST_THAT_WORKS: [ModelTier.FRONTIER, ModelTier.MID, ModelTier.ECONOMICAL],
    }

    allowed_tiers = tier_requirements.get(quality_requirement, [ModelTier.FRONTIER])

    for model in catalog:
        if exclude_provider and model["provider_id"] == exclude_provider:
            continue
        if exclude_model and model["model_id"] == exclude_model:
            continue

        # Check if model supports the task type
        if task_type.value not in model["supported_tasks"]:
            continue

        # Check if model tier is compatible
        if model["tier"] not in [t.value for t in allowed_tiers]:
            continue

        # Check if pricing is available
        if model["input_price_per_million"] is None or model["output_price_per_million"] is None:
            continue

        compatible.append(ModelInfo(**model))

    # Sort by total cost (input + output) ascending
    compatible.sort(
        key=lambda m: (m.input_price_per_million or 0.0) + (m.output_price_per_million or 0.0)
    )
    return compatible


def get_cheapest_compatible_model(
    task_type: TaskType,
    quality_requirement: QualityRequirement,
    exclude_provider: Optional[str] = None,
    exclude_model: Optional[str] = None,
) -> Optional[ModelInfo]:
    compatible = get_quality_compatible_models(task_type, quality_requirement, exclude_provider, exclude_model)
    return compatible[0] if compatible else None
