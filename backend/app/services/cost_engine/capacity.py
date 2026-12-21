# Committed Capacity Optimization Service
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional
from app.services.cost_engine.pricing import ModelInfo
from app.schemas import WorkloadItem


# Assignment assumption: flat 20% discount for committed capacity
COMMITTED_CAPACITY_DISCOUNT = Decimal("0.20")


def calculate_capacity_savings(
    workload: WorkloadItem,
    model: ModelInfo,
    base_cost: Optional[Decimal] = None,
) -> dict:
    """
    Calculate committed capacity savings.
    Uses assignment's assumed flat 20% discount.

    If `base_cost` is provided, the 20% discount is applied to that cost
    (the running cost after previous optimization levers) instead of the
    full recommended-model baseline. This prevents double-counting when
    capacity is applied after caching, batch, or routing have already
    reduced the cost.
    """
    monthly_requests = workload.monthly_requests
    monthly_input_tokens = monthly_requests * workload.average_input_tokens
    monthly_output_tokens = monthly_requests * workload.average_output_tokens

    # Baseline cost (no discount) - full recommended-model cost
    baseline_cost = (
        Decimal(str(monthly_input_tokens))
        / Decimal("1000000")
        * Decimal(str(model.input_price_per_million))
        + Decimal(str(monthly_output_tokens))
        / Decimal("1000000")
        * Decimal(str(model.output_price_per_million))
    )

    # Determine the cost to discount: running_cost if provided, else baseline
    cost_to_discount = base_cost if base_cost is not None else baseline_cost

    # Discounted cost
    discounted_cost = cost_to_discount * (Decimal("1") - COMMITTED_CAPACITY_DISCOUNT)
    savings = cost_to_discount - discounted_cost

    return {
        "discount_percentage": float(COMMITTED_CAPACITY_DISCOUNT * 100),
        "baseline_cost": baseline_cost.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        "discounted_cost": discounted_cost.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        "estimated_savings": max(savings, Decimal("0")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        "assumptions": [
            f"Committed capacity discount (assignment assumption): {COMMITTED_CAPACITY_DISCOUNT * 100}%",
            "This is an assignment assumption, not an actual provider discount",
            "Actual committed capacity discounts vary by provider and contract terms",
            f"Discount applies to {'running cost after prior levers' if base_cost is not None else 'total monthly cost (input + output)'}",
        ],
        "supported": True,
    }
