# AI Response Parser and Validator
from typing import Optional
from app.schemas import ProviderId, TaskType, QualityRequirement
from app.services.ai.exceptions import AIValidationError, AIInvalidResponseError
from app.services.cost_engine.pricing import get_model_by_id, load_catalog


def validate_provider(provider: str) -> ProviderId:
    """Validate and convert provider string to ProviderId enum."""
    try:
        return ProviderId(provider.lower())
    except ValueError:
        valid = [p.value for p in ProviderId]
        raise AIValidationError(
            f"Invalid provider '{provider}'. Valid providers: {', '.join(valid)}"
        )


def validate_task_type(task_type: str) -> TaskType:
    """Validate and convert task type string to TaskType enum."""
    try:
        return TaskType(task_type.lower())
    except ValueError:
        valid = [t.value for t in TaskType]
        raise AIValidationError(
            f"Invalid task_type '{task_type}'. Valid types: {', '.join(valid)}"
        )


def validate_quality_requirement(quality: str) -> QualityRequirement:
    """Validate and convert quality requirement string to QualityRequirement enum."""
    try:
        return QualityRequirement(quality.lower())
    except ValueError:
        valid = [q.value for q in QualityRequirement]
        raise AIValidationError(
            f"Invalid quality_requirement '{quality}'. Valid values: {', '.join(valid)}"
        )


def validate_model_exists(provider: ProviderId, model_id: str) -> bool:
    """Check if model exists in catalog for the given provider."""
    model = get_model_by_id(provider.value, model_id)
    return model is not None


def is_model_selectable(
    provider: ProviderId, model_id: str
) -> tuple[bool, Optional[str]]:
    """Check if a model is selectable for optimization.

    A model is selectable if it exists in the catalog, has valid input/output
    pricing, and is not retired, shut down, or enterprise-only.

    Returns (is_selectable, reason) where reason explains why it's not selectable.
    """
    model = get_model_by_id(provider.value, model_id)
    if model is None:
        return False, f"Model '{model_id}' not found for provider '{provider.value}'"

    if model.input_price_per_million is None or model.output_price_per_million is None:
        return False, (
            f"Model '{model_id}' has no available pricing "
            f"(availability: {model.availability or 'unknown'}). "
            f"Please select a different model."
        )

    availability = model.availability
    if availability in ("retired", "shut_down", "enterprise_only"):
        return False, (
            f"Model '{model_id}' is {availability} and cannot be used for optimization. "
            f"Please select a different model."
        )

    return True, None


def get_valid_models_for_provider(provider: ProviderId) -> list[str]:
    """Get list of valid model IDs for a provider."""
    catalog = load_catalog()
    return [m["model_id"] for m in catalog if m["provider_id"] == provider.value]


def get_selectable_models_for_provider(provider: ProviderId) -> list[str]:
    """Get list of selectable (priced, available) model IDs for a provider."""
    catalog = load_catalog()
    selectable = []
    for m in catalog:
        if m["provider_id"] != provider.value:
            continue
        if m.get("input_price_per_million") is None or m.get("output_price_per_million") is None:
            continue
        availability = m.get("availability")
        if availability in ("retired", "shut_down", "enterprise_only"):
            continue
        selectable.append(m["model_id"])
    return selectable


def parse_workload_extraction(raw: dict) -> dict:
    """
    Parse and validate the raw AI extraction output.

    Args:
        raw: Raw dictionary from AI response

    Returns:
        Validated and normalized extraction result

    Raises:
        AIInvalidResponseError: If response structure is invalid
        AIValidationError: If validation fails
    """
    # Validate top-level structure
    required_keys = ["workloads", "missing_information", "assumptions", "requires_user_review"]
    for key in required_keys:
        if key not in raw:
            raise AIInvalidResponseError(f"Missing required key in AI response: {key}")

    if not isinstance(raw["workloads"], list):
        raise AIInvalidResponseError("workloads must be an array")

    if len(raw["workloads"]) == 0:
        raise AIValidationError("At least one workload must be extracted")

    validated_workloads = []
    all_missing = set(raw.get("missing_information", []))
    all_assumptions = set(raw.get("assumptions", []))
    requires_review = raw.get("requires_user_review", True)

    for idx, wl in enumerate(raw["workloads"]):
        validated = validate_single_workload(wl, idx)
        validated_workloads.append(validated)

        # Collect inferred and confirmation fields
        for field in validated.get("inferred_fields", []):
            all_assumptions.add(f"Workload {idx+1}: Inferred {field}")
        for field in validated.get("needs_confirmation", []):
            all_missing.add(f"Workload {idx+1}: Confirm {field}")

    return {
        "workloads": validated_workloads,
        "missing_information": sorted(all_missing),
        "assumptions": sorted(all_assumptions),
        "requires_user_review": requires_review or len(all_missing) > 0,
    }


def validate_single_workload(wl: dict, index: int) -> dict:
    """Validate a single workload entry."""
    required_fields = ["provider", "model", "task_type", "quality_requirement", "inferred_fields", "needs_confirmation"]
    for field in required_fields:
        if field not in wl:
            raise AIInvalidResponseError(f"Workload {index+1}: Missing required field '{field}'")

    # Validate provider
    provider = validate_provider(wl["provider"])

    # Validate model exists in catalog
    model_id = wl["model"]
    if not validate_model_exists(provider, model_id):
        valid_models = get_valid_models_for_provider(provider)
        raise AIValidationError(
            f"Workload {index+1}: Model '{model_id}' not found for provider '{provider.value}'. "
            f"Valid models: {', '.join(valid_models)}"
        )

    # Check if model is selectable (has valid pricing and is not retired/unavailable)
    selectable, reason = is_model_selectable(provider, model_id)
    if not selectable:
        # Add model to needs_confirmation so the user can select an active alternative
        needs_confirmation = wl.get("needs_confirmation", [])
        if not isinstance(needs_confirmation, list):
            needs_confirmation = []
        if reason not in needs_confirmation:
            needs_confirmation.append(reason)
        wl["needs_confirmation"] = needs_confirmation
        wl.setdefault("inferred_fields", [])
        if "model" not in wl["inferred_fields"]:
            wl["inferred_fields"].append("model")

    # Validate task_type
    validate_task_type(wl["task_type"])

    # Validate quality_requirement
    validate_quality_requirement(wl["quality_requirement"])

    # Validate numeric fields
    if "monthly_requests" in wl and wl["monthly_requests"] is not None:
        if not isinstance(wl["monthly_requests"], int) or wl["monthly_requests"] < 0:
            raise AIValidationError(f"Workload {index+1}: monthly_requests must be a non-negative integer")

    if "avg_input_tokens" in wl and wl["avg_input_tokens"] is not None:
        if not isinstance(wl["avg_input_tokens"], int) or wl["avg_input_tokens"] < 0:
            raise AIValidationError(f"Workload {index+1}: avg_input_tokens must be a non-negative integer")

    if "avg_output_tokens" in wl and wl["avg_output_tokens"] is not None:
        if not isinstance(wl["avg_output_tokens"], int) or wl["avg_output_tokens"] < 0:
            raise AIValidationError(f"Workload {index+1}: avg_output_tokens must be a non-negative integer")

    if "repeated_prefix_percentage" in wl and wl["repeated_prefix_percentage"] is not None:
        val = wl["repeated_prefix_percentage"]
        if not isinstance(val, int) or val < 0 or val > 100:
            raise AIValidationError(f"Workload {index+1}: repeated_prefix_percentage must be 0-100")

    if "batch_eligible_percentage" in wl and wl["batch_eligible_percentage"] is not None:
        val = wl["batch_eligible_percentage"]
        if not isinstance(val, int) or val < 0 or val > 100:
            raise AIValidationError(f"Workload {index+1}: batch_eligible_percentage must be 0-100")

    # Ensure inferred_fields and needs_confirmation are arrays
    inferred = wl.get("inferred_fields", [])
    if not isinstance(inferred, list):
        inferred = []

    needs_confirmation = wl.get("needs_confirmation", [])
    if not isinstance(needs_confirmation, list):
        needs_confirmation = []

    # Build validated workload with defaults for optional fields
    validated = {
        "provider": provider.value,
        "model": model_id,
        "monthly_requests": wl.get("monthly_requests"),
        "avg_input_tokens": wl.get("avg_input_tokens"),
        "avg_output_tokens": wl.get("avg_output_tokens"),
        "task_type": wl["task_type"],
        "quality_requirement": wl["quality_requirement"],
        "repeated_prefix_percentage": wl.get("repeated_prefix_percentage", 0),
        "batch_eligible_percentage": wl.get("batch_eligible_percentage", 0),
        "inferred_fields": inferred,
        "needs_confirmation": needs_confirmation,
    }

    return validated


def convert_to_workload_items(extraction: dict) -> list[dict]:
    """
    Convert validated extraction to WorkloadItem format for optimization.

    Only includes workloads that have all required fields (no None values).
    """
    items = []
    for wl in extraction["workloads"]:
        # Check if all required fields are present
        required = ["monthly_requests", "avg_input_tokens", "avg_output_tokens"]
        missing = [f for f in required if wl.get(f) is None]

        if missing:
            # Skip incomplete workloads - they need user review
            continue

        items.append({
            "provider_id": wl["provider"],
            "model_id": wl["model"],
            "monthly_requests": wl["monthly_requests"],
            "average_input_tokens": wl["avg_input_tokens"],
            "average_output_tokens": wl["avg_output_tokens"],
            "task_type": wl["task_type"],
            "quality_requirement": wl["quality_requirement"],
            "repeated_prefix_share": wl["repeated_prefix_percentage"],
            "batch_eligible_share": wl["batch_eligible_percentage"],
        })

    return items