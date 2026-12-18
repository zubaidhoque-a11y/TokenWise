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
) -> dict:
    """
    Calculate model routing savings.
    Routes a percentage of suitable requests to a cheaper alternative.
    """
    traffic_split = ROUTING_TRAFFIC_SPLIT.get(workload.quality_requirement, 0.0)

    if traffic_split == 0.0:
        return {
            "traffic_split_percentage": 0.0,
            "routed_requests": 0,
            "baseline_cost": Decimal("0"),
            "routed_cost": Decimal("0"),
            "estimated_savings": Decimal("0"),
            "assumptions": [
                f"Quality requirement: {workload.quality_requirement.value}",
                "No routing applied for 'must_stay_frontier' quality requirement",
            ],
            "supported": False,
        }

    # Find a cheaper model for routing (different from recommended)
    compatible_models = get_quality_compatible_models(
        workload.task_type,
        workload.quality_requirement,
        exclude_provider=recommended_model.provider_id,
        exclude_model=recommended_model.model_id,
    )

    # Filter to models cheaper than recommended
    cheaper_models = [
        m for m in compatible_models
        if (m.input_price_per_million + m.output_price_per_million)
        < (recommended_model.input_price_per_million + recommended_model.output_price_per_million)
    ]

    if not cheaper_models:
        return {
            "traffic_split_percentage": 0.0,
            "routed_requests": 0,
            "baseline_cost": Decimal("0"),
            "routed_cost": Decimal("0"),
            "estimated_savings": Decimal("0"),
            "assumptions": [
                f"Quality requirement: {workload.quality_requirement.value}",
                f"Traffic split assumption: {traffic_split * 100}%",
                "No cheaper compatible model found for routing",
            ],
            "supported": False,
        }

    routing_model = cheaper_models[0]

    monthly_requests = workload.monthly_requests
    routed_requests = int(monthly_requests * traffic_split)
    remaining_requests = monthly_requests - routed_requests

    monthly_input_tokens = monthly_requests * workload.average_input_tokens
    monthly_output_tokens = monthly_requests * workload.average_output_tokens

    # Baseline: all requests on recommended model
    baseline_cost = (
        Decimal(str(monthly_input_tokens))
        / Decimal("1000000")
        * Decimal(str(recommended_model.input_price_per_million))
        + Decimal(str(monthly_output_tokens))
        / Decimal("1000000")
        * Decimal(str(recommended_model.output_price_per_million))
    )

    # Routed cost: split traffic
    routed_input_tokens = routed_requests * workload.average_input_tokens
    routed_output_tokens = routed_requests * workload.average_output_tokens
    remaining_input_tokens = remaining_requests * workload.average_input_tokens
    remaining_output_tokens = remaining_requests * workload.average_output_tokens

    routed_cost = (
        Decimal(str(routed_input_tokens))
        / Decimal("1000000")
        * Decimal(str(routing_model.input_price_per_million))
        + Decimal(str(routed_output_tokens))
        / Decimal("1000000")
        * Decimal(str(routing_model.output_price_per_million))
    )

    remaining_cost = (
        Decimal(str(remaining_input_tokens))
        / Decimal("1000000")
        * Decimal(str(recommended_model.input_price_per_million))
        + Decimal(str(remaining_output_tokens))
        / Decimal("1000000")
        * Decimal(str(recommended_model.output_price_per_million))
    )

    total_routed_cost = routed_cost + remaining_cost
    savings = baseline_cost - total_routed_cost

    return {
        "traffic_split_percentage": traffic_split * 100,
        "routed_requests": routed_requests,
        "routing_model": f"{routing_model.provider_id}/{routing_model.model_id}",
        "baseline_cost": baseline_cost.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        "routed_cost": total_routed_cost.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        "estimated_savings": max(savings, Decimal("0")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        "assumptions": [
            f"Quality requirement: {workload.quality_requirement.value}",
            f"Traffic split assumption: {traffic_split * 100}%",
            f"Routed to: {routing_model.provider_id}/{routing_model.model_id}",
            "Routing assumes workload can be safely split between models",
            "User must validate routing safety for their specific use case",
        ],
        "supported": True,
    }
