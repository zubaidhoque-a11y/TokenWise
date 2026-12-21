# Caching Optimization Service
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional
from app.services.cost_engine.pricing import ModelInfo
from app.schemas import WorkloadItem


# Assumptions
CACHE_HIT_RATE_ASSUMPTION = 0.8  # 80% cache hit rate for repeated prefixes


def calculate_caching_savings(
    workload: WorkloadItem,
    current_model: ModelInfo,
    recommended_model: ModelInfo,
    eligible_input_tokens: Optional[int] = None,
) -> dict:
    """
    Calculate prompt caching savings.
    Only applies to repeated-prefix tokens.
    Assumes 80% cache hit rate for eligible tokens.

    If `eligible_input_tokens` is provided, it overrides the token count
    derived from the workload. This allows the optimizer to partition
    traffic between caching and other levers without double-counting.
    """
    monthly_input_tokens = workload.monthly_requests * workload.average_input_tokens
    if eligible_input_tokens is not None:
        eligible_tokens = eligible_input_tokens
    else:
        eligible_tokens = int(monthly_input_tokens * (workload.repeated_prefix_share / 100))

    # Check if recommended model supports caching
    if (
        recommended_model.cache_read_price_per_million is None
        or recommended_model.cache_write_price_per_million is None
    ):
        return {
            "eligible_tokens": eligible_tokens,
            "assumed_cache_hit_rate": CACHE_HIT_RATE_ASSUMPTION,
            "cache_reads": 0,
            "cache_writes": 0,
            "baseline_cost": Decimal("0"),
            "cached_cost": Decimal("0"),
            "estimated_savings": Decimal("0"),
            "assumptions": [
                f"Repeated-prefix share: {workload.repeated_prefix_share}%",
                f"Cache hit rate assumption: {CACHE_HIT_RATE_ASSUMPTION * 100}%",
                "Recommended model does not support prompt caching (no cache pricing available)",
            ],
            "supported": False,
        }

    # Cache write: first time we see the prefix (1 - hit_rate) of eligible tokens
    # Cache read: hit_rate of eligible tokens
    cache_writes = int(
        Decimal(str(eligible_tokens))
        * (Decimal("1") - Decimal(str(CACHE_HIT_RATE_ASSUMPTION)))
    )
    cache_reads = int(
        Decimal(str(eligible_tokens)) * Decimal(str(CACHE_HIT_RATE_ASSUMPTION))
    )

    # Baseline cost for eligible tokens (using regular input pricing)
    baseline_cost = (
        Decimal(str(eligible_tokens))
        / Decimal("1000000")
        * Decimal(str(recommended_model.input_price_per_million))
    )

    # Cached cost: cache writes at write price + cache reads at read price
    cached_write_cost = (
        Decimal(str(cache_writes))
        / Decimal("1000000")
        * Decimal(str(recommended_model.cache_write_price_per_million))
    )
    cached_read_cost = (
        Decimal(str(cache_reads))
        / Decimal("1000000")
        * Decimal(str(recommended_model.cache_read_price_per_million))
    )
    cached_cost = cached_write_cost + cached_read_cost

    savings = baseline_cost - cached_cost

    return {
        "eligible_tokens": eligible_tokens,
        "assumed_cache_hit_rate": CACHE_HIT_RATE_ASSUMPTION,
        "cache_reads": cache_reads,
        "cache_writes": cache_writes,
        "baseline_cost": baseline_cost.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        "cached_cost": cached_cost.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        "estimated_savings": max(savings, Decimal("0")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        "assumptions": [
            f"Repeated-prefix share: {workload.repeated_prefix_share}%",
            f"Cache hit rate assumption: {CACHE_HIT_RATE_ASSUMPTION * 100}%",
            "Cache writes charged at cache_write_price_per_million",
            "Cache reads charged at cache_read_price_per_million",
        ],
        "supported": True,
    }
