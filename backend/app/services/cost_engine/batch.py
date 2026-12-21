# Batch Processing Optimization Service
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional
from app.services.cost_engine.pricing import ModelInfo
from app.schemas import WorkloadItem


def calculate_batch_savings(
    workload: WorkloadItem,
    model: ModelInfo,
    eligible_requests: Optional[int] = None,
) -> dict:
    """
    Calculate batch processing savings.
    Only applies to requests eligible for delayed processing.
    Uses provider's batch discount if available.

    If `eligible_requests` is provided, it overrides the request count
    derived from the workload. This allows the optimizer to partition
    traffic between batching and other levers without double-counting.
    """
    if not model.batch_supported or model.batch_discount is None:
        return {
            "batch_eligible_requests": 0,
            "batch_discount": 0,
            "baseline_cost": Decimal("0"),
            "batch_cost": Decimal("0"),
            "estimated_savings": Decimal("0"),
            "assumptions": [
                f"Batch-eligible share: {workload.batch_eligible_share}%",
                "Model does not support batch processing or batch pricing unavailable",
            ],
            "supported": False,
        }

    monthly_requests = workload.monthly_requests
    if eligible_requests is not None:
        batch_eligible_requests = eligible_requests
    else:
        batch_eligible_requests = int(monthly_requests * (workload.batch_eligible_share / 100))
    sync_requests = monthly_requests - batch_eligible_requests

    # Total monthly tokens
    monthly_input_tokens = monthly_requests * workload.average_input_tokens
    monthly_output_tokens = monthly_requests * workload.average_output_tokens

    # Baseline cost (all requests at regular price)
    baseline_cost = (
        Decimal(str(monthly_input_tokens))
        / Decimal("1000000")
        * Decimal(str(model.input_price_per_million))
        + Decimal(str(monthly_output_tokens))
        / Decimal("1000000")
        * Decimal(str(model.output_price_per_million))
    )

    # Batch cost: sync requests at regular price, batch requests at discounted price
    sync_input_tokens = sync_requests * workload.average_input_tokens
    sync_output_tokens = sync_requests * workload.average_output_tokens
    batch_input_tokens = batch_eligible_requests * workload.average_input_tokens
    batch_output_tokens = batch_eligible_requests * workload.average_output_tokens

    sync_cost = (
        Decimal(str(sync_input_tokens))
        / Decimal("1000000")
        * Decimal(str(model.input_price_per_million))
        + Decimal(str(sync_output_tokens))
        / Decimal("1000000")
        * Decimal(str(model.output_price_per_million))
    )

    batch_discount = Decimal(str(model.batch_discount))
    batch_cost = (
        Decimal(str(batch_input_tokens))
        / Decimal("1000000")
        * Decimal(str(model.input_price_per_million))
        * (Decimal("1") - batch_discount)
        + Decimal(str(batch_output_tokens))
        / Decimal("1000000")
        * Decimal(str(model.output_price_per_million))
        * (Decimal("1") - batch_discount)
    )

    total_batch_cost = sync_cost + batch_cost
    savings = baseline_cost - total_batch_cost

    return {
        "batch_eligible_requests": batch_eligible_requests,
        "batch_discount": float(model.batch_discount),
        "baseline_cost": baseline_cost.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        "batch_cost": total_batch_cost.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        "estimated_savings": max(savings, Decimal("0")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        "assumptions": [
            f"Batch-eligible share: {workload.batch_eligible_share}%",
            f"Batch discount: {model.batch_discount * 100}% (from provider pricing)",
            "Batch discount applies to both input and output tokens",
            "Synchronous requests charged at regular price",
        ],
        "supported": True,
    }
