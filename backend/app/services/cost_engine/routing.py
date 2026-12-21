# Model Routing Optimization Service
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional
from app.services.cost_engine.pricing import ModelInfo, get_quality_compatible_models
from app.schemas import WorkloadItem, TaskType, QualityRequirement


# Routing assumption: route a percentage of traffic to cheaper model
# based on quality requirement
ROUTING_TRAFFIC_SPLIT = {
    QualityRequirement.MUST_STAY_FRONTIER: 0.0,  # No routing for frontier-only
    QualityRequirement.GOOD_ENOUGH: 0.3,  # 30% to cheaper model
    QualityRequirement.CHEAPEST_THAT_WORKS: 0.5,  # 50% to cheaper model
}


def calculate_routing_savings(
    workload: WorkloadItem,
    current_model: ModelInfo,
    recommended_model: ModelInfo,
    routed_requests: Optional[int] = None,
) -> dict:
    """
    Calculate model routing savings.
    Routes a percentage of suitable requests to a quality-compatible model
    that is cheaper than the current model (but not the recommended model,
    which is reserved for full model substitution).

    Routing is logically distinct from substitution:
    - Substitution moves ALL traffic to the cheapest quality-compatible model.
    - Routing moves a SPLIT of traffic to a cheaper-than-current alternative,
      keeping the rest on the current model.

    If `routed_requests` is provided, it overrides the traffic split
    derived from the workload. This allows the optimizer to partition
    traffic between routing and other levers without double-counting.
    """
    traffic_split = ROUTING_TRAFFIC_SPLIT.get(workload.quality_requirement, 0.0)

    if traffic_split == 0.0:
        return {
            "traffic_split_percentage": 0.0,
            "routed_requests": 0,
            "routing_model": None,
            "baseline_cost": Decimal("0"),
            "routed_cost": Decimal("0"),
            "estimated_savings": Decimal("0"),
            "assumptions": [
                f"Quality requirement: {workload.quality_requirement.value}",
                "No routing applied for 'must_stay_frontier' quality requirement",
            ],
            "supported": False,
        }

    # Find quality-compatible models cheaper than current model,
    # excluding the recommended model (reserved for substitution).
    compatible_models = get_quality_compatible_models(
        workload.task_type,
        workload.quality_requirement,
        exclude_provider=current_model.provider_id,
        exclude_model=current_model.model_id,
    )

    # Remove the recommended model so routing stays distinct from substitution
    compatible_models = [
        m
        for m in compatible_models
        if not (
            m.provider_id == recommended_model.provider_id
            and m.model_id == recommended_model.model_id
        )
    ]

    # Filter to models cheaper than current model
    current_combined = (current_model.input_price_per_million or 0.0) + (
        current_model.output_price_per_million or 0.0
    )
    cheaper_than_current = [
        m
        for m in compatible_models
        if (m.input_price_per_million or 0.0) + (m.output_price_per_million or 0.0) < current_combined
    ]

    if not cheaper_than_current:
        return {
            "traffic_split_percentage": traffic_split * 100,
            "routed_requests": 0,
            "routing_model": None,
            "baseline_cost": Decimal("0"),
            "routed_cost": Decimal("0"),
            "estimated_savings": Decimal("0"),
            "assumptions": [
                f"Quality requirement: {workload.quality_requirement.value}",
                f"Traffic split assumption: {traffic_split * 100}%",
                "No quality-compatible model cheaper than current model "
                "(excluding recommended model) found for routing",
            ],
            "supported": False,
        }

    # Pick the cheapest model cheaper than current (excluding recommended)
    routing_model = min(
        cheaper_than_current,
        key=lambda m: (m.input_price_per_million or 0.0) + (m.output_price_per_million or 0.0),
    )

    monthly_requests = workload.monthly_requests
    if routed_requests is not None:
        routed = routed_requests
    else:
        routed = int(monthly_requests * traffic_split)
    remaining_requests = monthly_requests - routed

    monthly_input_tokens = monthly_requests * workload.average_input_tokens
    monthly_output_tokens = monthly_requests * workload.average_output_tokens

    # Baseline: routed portion at current model price
    routed_input_tokens = routed * workload.average_input_tokens
    routed_output_tokens = routed * workload.average_output_tokens

    routed_current_cost = (
        Decimal(str(routed_input_tokens))
        / Decimal("1000000")
        * Decimal(str(current_model.input_price_per_million))
        + Decimal(str(routed_output_tokens))
        / Decimal("1000000")
        * Decimal(str(current_model.output_price_per_million))
    )

    # Routed cost: same traffic at routing model price
    routed_model_cost = (
        Decimal(str(routed_input_tokens))
        / Decimal("1000000")
        * Decimal(str(routing_model.input_price_per_million))
        + Decimal(str(routed_output_tokens))
        / Decimal("1000000")
        * Decimal(str(routing_model.output_price_per_million))
    )

    savings = routed_current_cost - routed_model_cost

    return {
        "traffic_split_percentage": traffic_split * 100,
        "routed_requests": routed,
        "routing_model": f"{routing_model.provider_id}/{routing_model.model_id}",
        "baseline_cost": routed_current_cost.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        "routed_cost": routed_model_cost.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        "estimated_savings": max(savings, Decimal("0")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        "assumptions": [
            f"Quality requirement: {workload.quality_requirement.value}",
            f"Traffic split assumption: {traffic_split * 100}%",
            f"Routed to: {routing_model.provider_id}/{routing_model.model_id}",
            "Routing assumes workload can be safely split between models",
            "User must validate routing safety for their specific use case",
            "Routing model is cheaper than current model but not the cheapest "
            "(reserved for model substitution)",
        ],
        "supported": True,
    }
