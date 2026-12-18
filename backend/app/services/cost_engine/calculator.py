# Calculator Service
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional
from app.services.cost_engine.pricing import get_model_by_id, ModelInfo
from app.schemas import WorkloadItem


def calculate_monthly_tokens(workload: WorkloadItem) -> tuple[int, int]:
    monthly_input_tokens = workload.monthly_requests * workload.average_input_tokens
    monthly_output_tokens = workload.monthly_requests * workload.average_output_tokens
    return monthly_input_tokens, monthly_output_tokens


def calculate_baseline_cost(
    workload: WorkloadItem,
    model: ModelInfo,
) -> tuple[Decimal, Decimal, Decimal]:
    monthly_input_tokens, monthly_output_tokens = calculate_monthly_tokens(workload)

    input_cost = (
        Decimal(str(monthly_input_tokens))
        / Decimal("1000000")
        * Decimal(str(model.input_price_per_million))
    )
    output_cost = (
        Decimal(str(monthly_output_tokens))
        / Decimal("1000000")
        * Decimal(str(model.output_price_per_million))
    )

    total_cost = input_cost + output_cost

    return (
        input_cost.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        output_cost.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        total_cost.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
    )


def calculate_annual_cost(monthly_cost: Decimal) -> Decimal:
    return (monthly_cost * Decimal("12")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
