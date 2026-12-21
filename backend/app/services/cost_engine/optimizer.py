# Optimizer Service - Combines all optimization levers
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Dict, Any, Optional
from app.services.cost_engine.pricing import (
    get_model_by_id,
    get_quality_compatible_models,
    get_cheapest_compatible_model,
    ModelInfo,
)
from app.services.cost_engine.calculator import calculate_baseline_cost, calculate_annual_cost
from app.services.cost_engine.caching import (
    CACHE_HIT_RATE_ASSUMPTION,
    calculate_caching_savings,
)
from app.services.cost_engine.batch import calculate_batch_savings
from app.services.cost_engine.routing import (
    calculate_routing_savings,
    ROUTING_TRAFFIC_SPLIT,
)
from app.services.cost_engine.capacity import calculate_capacity_savings
from app.schemas import WorkloadItem, WorkloadOptimizationResult, CostBreakdown, OptimizationLever


def get_alternative_models(
    workload: WorkloadItem,
    current_model: ModelInfo,
    recommended_model: ModelInfo,
) -> List[Dict[str, Any]]:
    """Get top 3 alternative models with pricing and trade-offs."""
    compatible = get_quality_compatible_models(
        workload.task_type,
        workload.quality_requirement,
        exclude_provider=current_model.provider_id,
        exclude_model=current_model.model_id,
    )

    # Rank alternatives by total effective cost (includes caching + batch)
    scored = sorted(
        compatible,
        key=lambda m: (
            effective_monthly_cost(workload, m),
            (m.input_price_per_million or 0.0) + (m.output_price_per_million or 0.0),
            m.provider_id,
            m.model_id,
        ),
    )

    alternatives = []
    for model in scored[:3]:
        input_cost, output_cost, total_cost = calculate_baseline_cost(workload, model)
        alternatives.append({
            "provider_id": model.provider_id,
            "model_id": model.model_id,
            "display_name": model.display_name,
            "tier": model.tier,
            "monthly_cost": float(total_cost),
            "annual_cost": float(calculate_annual_cost(total_cost)),
            "effective_monthly_cost": float(
                effective_monthly_cost(workload, model).quantize(
                    Decimal("0.01"), rounding=ROUND_HALF_UP
                )
            ),
            "input_price_per_million": model.input_price_per_million,
            "output_price_per_million": model.output_price_per_million,
            "tradeoffs": get_model_tradeoffs(model, recommended_model),
        })
    return alternatives


def get_model_tradeoffs(model: ModelInfo, baseline_model: ModelInfo) -> List[str]:
    """Generate trade-off descriptions for alternative models."""
    tradeoffs = []
    if model.tier != baseline_model.tier:
        tradeoffs.append(f"Quality tier: {model.tier} vs {baseline_model.tier}")
    if model.provider_id != baseline_model.provider_id:
        tradeoffs.append(f"Different provider: {model.provider_id}")
    if (model.input_price_per_million or 0.0) < (baseline_model.input_price_per_million or 0.0):
        tradeoffs.append(f"Cheaper input tokens (${model.input_price_per_million}/M vs ${baseline_model.input_price_per_million}/M)")
    if (model.output_price_per_million or 0.0) < (baseline_model.output_price_per_million or 0.0):
        tradeoffs.append(f"Cheaper output tokens (${model.output_price_per_million}/M vs ${baseline_model.output_price_per_million}/M)")
    if not model.batch_supported and baseline_model.batch_supported:
        tradeoffs.append("No batch processing support")
    if model.cache_read_price_per_million is None and baseline_model.cache_read_price_per_million is not None:
        tradeoffs.append("No prompt caching support")
    return tradeoffs if tradeoffs else ["Similar capabilities"]


def _partition_traffic(
    workload: WorkloadItem,
) -> Dict[str, Any]:
    """
    Partition workload traffic into mutually exclusive groups to prevent
    double-counting across optimization levers.

    Partitioning rules:
    1. Batch-eligible requests → batch pricing for ALL tokens (input + output).
       Batch takes priority over caching.
    2. Non-batch requests → split between routing and non-routing.
    3. Non-batch, non-routed requests → cache-eligible input gets cache pricing;
       rest gets regular pricing.

    Returns a dict with the traffic counts for each partition.
    """
    monthly_requests = workload.monthly_requests
    monthly_input_tokens = monthly_requests * workload.average_input_tokens
    monthly_output_tokens = monthly_requests * workload.average_output_tokens

    # Batch-eligible requests (batch takes priority over caching)
    batch_eligible_requests = int(monthly_requests * workload.batch_eligible_share / 100)
    non_batch_requests = monthly_requests - batch_eligible_requests

    # Routing: split non-batch traffic between routing model and recommended model
    traffic_split = ROUTING_TRAFFIC_SPLIT.get(workload.quality_requirement, 0.0)
    routed_requests = int(non_batch_requests * traffic_split)
    non_routed_non_batch = non_batch_requests - routed_requests

    # Cache-eligible input tokens (total)
    cache_eligible_input = int(monthly_input_tokens * workload.repeated_prefix_share / 100)

    # Overlap: cache-eligible input tokens that belong to batch-eligible requests.
    # Batch wins, so these tokens are excluded from caching.
    batch_eligible_input = batch_eligible_requests * workload.average_input_tokens
    cache_eligible_batch_overlap = int(batch_eligible_input * workload.repeated_prefix_share / 100)

    # Cache-eligible input from non-batch requests
    cache_eligible_non_batch = max(cache_eligible_input - cache_eligible_batch_overlap, 0)

    # Of non-batch cache-eligible input, only the non-routed portion gets caching.
    # Routed requests go to the routing model (no caching).
    if non_batch_requests > 0:
        cache_eligible_non_routed = int(
            cache_eligible_non_batch * non_routed_non_batch / non_batch_requests
        )
    else:
        cache_eligible_non_routed = 0

    return {
        "batch_eligible_requests": batch_eligible_requests,
        "non_batch_requests": non_batch_requests,
        "routed_requests": routed_requests,
        "non_routed_non_batch": non_routed_non_batch,
        "cache_eligible_input": cache_eligible_input,
        "cache_eligible_batch_overlap": cache_eligible_batch_overlap,
        "cache_eligible_non_batch": cache_eligible_non_batch,
        "cache_eligible_non_routed": cache_eligible_non_routed,
        "batch_eligible_input": batch_eligible_input,
        "batch_eligible_output": batch_eligible_requests * workload.average_output_tokens,
        "monthly_input_tokens": monthly_input_tokens,
        "monthly_output_tokens": monthly_output_tokens,
        "traffic_split": traffic_split,
    }


def _compute_substitution_savings(
    workload: WorkloadItem,
    current_model: ModelInfo,
    recommended_model: ModelInfo,
    non_routed_non_batch_requests: int,
) -> Decimal:
    """Calculate savings from moving non-routed, non-batch traffic to recommended model."""
    if non_routed_non_batch_requests <= 0:
        return Decimal("0")

    input_tokens = non_routed_non_batch_requests * workload.average_input_tokens
    output_tokens = non_routed_non_batch_requests * workload.average_output_tokens

    cost_at_current = (
        Decimal(str(input_tokens)) / Decimal("1000000")
        * Decimal(str(current_model.input_price_per_million))
        + Decimal(str(output_tokens)) / Decimal("1000000")
        * Decimal(str(current_model.output_price_per_million))
    )
    cost_at_recommended = (
        Decimal(str(input_tokens)) / Decimal("1000000")
        * Decimal(str(recommended_model.input_price_per_million))
        + Decimal(str(output_tokens)) / Decimal("1000000")
        * Decimal(str(recommended_model.output_price_per_million))
    )

    return max(cost_at_current - cost_at_recommended, Decimal("0"))


def effective_monthly_cost(
    workload: WorkloadItem,
    model: ModelInfo,
) -> Decimal:
    """
    Total effective monthly cost of running the workload on a single model,
    including applicable caching and batch discounts.

    Batch takes priority over caching where traffic overlaps. Models without
    caching or batch support receive no corresponding discount.

    Uses full Decimal precision; callers may quantize for display.
    """
    monthly_requests = workload.monthly_requests
    monthly_input_tokens = monthly_requests * workload.average_input_tokens
    monthly_output_tokens = monthly_requests * workload.average_output_tokens

    # Batch-eligible requests (batch takes priority over caching)
    batch_eligible_requests = int(monthly_requests * workload.batch_eligible_share / 100)
    non_batch_requests = monthly_requests - batch_eligible_requests

    batch_input_tokens = batch_eligible_requests * workload.average_input_tokens
    batch_output_tokens = batch_eligible_requests * workload.average_output_tokens

    # Cache-eligible input tokens, excluding batch-eligible overlap
    cache_eligible_input = int(monthly_input_tokens * workload.repeated_prefix_share / 100)
    batch_eligible_input = batch_eligible_requests * workload.average_input_tokens
    cache_eligible_batch_overlap = int(batch_eligible_input * workload.repeated_prefix_share / 100)

    # Routing: split non-batch traffic between routing model and recommended model.
    # Routed traffic is excluded from caching on this model (matches pipeline).
    traffic_split = ROUTING_TRAFFIC_SPLIT.get(workload.quality_requirement, 0.0)
    non_batch_requests = monthly_requests - batch_eligible_requests
    routed_requests = int(non_batch_requests * traffic_split)
    non_routed_non_batch = non_batch_requests - routed_requests

    # Cache-eligible non-batch input (excluding batch overlap)
    cache_eligible_non_batch = max(cache_eligible_input - cache_eligible_batch_overlap, 0)

    # Of non-batch cache-eligible input, only non-routed portion gets caching
    if non_batch_requests > 0:
        cache_eligible_non_routed = int(
            cache_eligible_non_batch * non_routed_non_batch / non_batch_requests
        )
    else:
        cache_eligible_non_routed = 0

    # ----- Input cost -----
    input_cost = Decimal("0")

    # Batch-eligible input: batch-discounted rate if supported, else standard
    if batch_input_tokens > 0:
        batch_rate = Decimal(str(model.input_price_per_million))
        if model.batch_supported and model.batch_discount is not None:
            batch_rate *= Decimal("1") - Decimal(str(model.batch_discount))
        input_cost += (
            Decimal(str(batch_input_tokens)) / Decimal("1000000") * batch_rate
        )

    # Cache-eligible non-routed input: cache write/read if supported, else standard
    if cache_eligible_non_routed > 0:
        if (
            model.cache_read_price_per_million is not None
            and model.cache_write_price_per_million is not None
        ):
            cache_writes = int(
                Decimal(str(cache_eligible_non_routed))
                * (Decimal("1") - Decimal(str(CACHE_HIT_RATE_ASSUMPTION)))
            )
            cache_reads = int(
                Decimal(str(cache_eligible_non_routed))
                * Decimal(str(CACHE_HIT_RATE_ASSUMPTION))
            )
            input_cost += (
                Decimal(str(cache_writes)) / Decimal("1000000")
                * Decimal(str(model.cache_write_price_per_million))
            )
            input_cost += (
                Decimal(str(cache_reads)) / Decimal("1000000")
                * Decimal(str(model.cache_read_price_per_million))
            )
        else:
            input_cost += (
                Decimal(str(cache_eligible_non_routed)) / Decimal("1000000")
                * Decimal(str(model.input_price_per_million))
            )

    # Remaining input (non-batch, non-cache-eligible, plus routed): standard rate
    remaining_input = (
        monthly_input_tokens - batch_input_tokens - cache_eligible_non_routed
    )
    if remaining_input > 0:
        input_cost += (
            Decimal(str(remaining_input)) / Decimal("1000000")
            * Decimal(str(model.input_price_per_million))
        )

    # ----- Output cost -----
    output_cost = Decimal("0")

    # Batch-eligible output: batch-discounted if supported
    if batch_output_tokens > 0:
        out_rate = Decimal(str(model.output_price_per_million))
        if model.batch_supported and model.batch_discount is not None:
            out_rate *= Decimal("1") - Decimal(str(model.batch_discount))
        output_cost += (
            Decimal(str(batch_output_tokens)) / Decimal("1000000") * out_rate
        )

    # Non-batch output: standard rate (caching only affects input)
    non_batch_output = non_batch_requests * workload.average_output_tokens
    if non_batch_output > 0:
        output_cost += (
            Decimal(str(non_batch_output)) / Decimal("1000000")
            * Decimal(str(model.output_price_per_million))
        )

    return input_cost + output_cost


def optimize_workload(workload: WorkloadItem) -> WorkloadOptimizationResult:
    """
    Optimize a single workload item.
    Applies optimization levers sequentially with traffic partitioning to
    prevent double-counting between levers.

    Calculation starts from current_total_cost and each lever reduces the
    running cost for its own traffic portion:
    1. Model substitution: non-routed, non-batch traffic → cheapest compatible model
    2. Model routing: routed non-batch traffic → cheaper-than-current quality-compatible model
    3. Prompt caching: cache-eligible input tokens (non-batch, non-routed only)
    4. Batch processing: batch-eligible requests at discounted price
    5. Committed capacity: 20% of running cost after all prior levers
    """
    # Get current model
    current_model = get_model_by_id(workload.provider_id, workload.model_id)
    if not current_model:
        raise ValueError(f"Model not found: {workload.provider_id}/{workload.model_id}")

    # Current model must have pricing to calculate baseline cost.
    # Retired/unavailable models (e.g. claude-3-5-sonnet-20241022,
    # deepseek-chat) have null prices and cannot be costed.
    if current_model.input_price_per_million is None or current_model.output_price_per_million is None:
        raise ValueError(
            f"Model {workload.provider_id}/{workload.model_id} has no available pricing "
            f"(availability: {current_model.availability}). Cannot calculate optimization."
        )

    # Calculate current cost
    current_input_cost, current_output_cost, current_total_cost = calculate_baseline_cost(workload, current_model)
    current_annual_cost = calculate_annual_cost(current_total_cost)

    current_cost = CostBreakdown(
        input_token_cost=current_input_cost,
        output_token_cost=current_output_cost,
        total_monthly_cost=current_total_cost,
        total_annual_cost=current_annual_cost,
    )

    # Find recommended model: cheapest by total effective cost (includes
    # applicable caching and batch discounts), not standard prices alone.
    # The current model is a valid candidate when it satisfies compatibility.
    compatible_models = get_quality_compatible_models(
        workload.task_type,
        workload.quality_requirement,
    )

    if not compatible_models:
        recommended_model = current_model
    else:
        # Deterministic tie-break: effective cost, then standard cost,
        # then provider, then model id.
        # All compatible models have non-None prices (filtered by
        # get_quality_compatible_models).
        scored = sorted(
            compatible_models,
            key=lambda m: (
                effective_monthly_cost(workload, m),
                (m.input_price_per_million or 0.0)
                + (m.output_price_per_million or 0.0),
                m.provider_id,
                m.model_id,
            ),
        )
        recommended_model = scored[0]

    # Calculate recommended model baseline cost (all traffic at recommended price)
    rec_input_cost, rec_output_cost, rec_total_cost = calculate_baseline_cost(workload, recommended_model)
    rec_annual_cost = calculate_annual_cost(rec_total_cost)

    # Traffic partitioning to prevent double-counting
    partition = _partition_traffic(workload)

    # Start from current cost - each lever reduces running cost for its traffic portion
    running_cost = current_total_cost
    lever_breakdown = []

    # 1. Model substitution: all non-routed traffic (batch-eligible + non-batch)
    #    → recommended model. Batch-eligible traffic is also moved to the
    #    recommended model; the batch lever then applies an additional
    #    discount on top if the recommended model supports batch pricing.
    all_non_routed_requests = (
        partition["batch_eligible_requests"]
        + partition["non_routed_non_batch"]
    )
    sub_savings_raw = _compute_substitution_savings(
        workload,
        current_model,
        recommended_model,
        all_non_routed_requests,
    )
    sub_savings = sub_savings_raw.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if sub_savings > 0:
        lever_breakdown.append(OptimizationLever(
            name="Model Substitution",
            description=f"Switch non-routed traffic from {current_model.display_name} to {recommended_model.display_name}",
            monthly_savings=sub_savings,
            percentage_savings=float((sub_savings / current_total_cost * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if current_total_cost > 0 else 0.0,
            assumptions=[
                f"Recommended model: {recommended_model.provider_id}/{recommended_model.model_id} ({recommended_model.tier})",
                f"Quality requirement: {workload.quality_requirement.value}",
                "Assumes recommended model meets quality requirements for the task type",
            ],
        ))
    running_cost -= sub_savings

    # 2. Model routing: routed non-batch traffic → cheaper-than-current quality-compatible model
    routing_result = calculate_routing_savings(
        workload,
        current_model,
        recommended_model,
        routed_requests=partition["routed_requests"],
    )
    if routing_result["supported"] and routing_result["estimated_savings"] > 0:
        lever_breakdown.append(OptimizationLever(
            name="Model Routing",
            description=f"Route {routing_result['traffic_split_percentage']:.0f}% of non-batch traffic to {routing_result['routing_model']}",
            monthly_savings=routing_result["estimated_savings"],
            percentage_savings=float((routing_result["estimated_savings"] / current_total_cost * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if current_total_cost > 0 else 0.0,
            assumptions=routing_result["assumptions"],
        ))
        running_cost -= routing_result["estimated_savings"]

    # 3. Prompt caching: cache-eligible input tokens (non-batch, non-routed only)
    caching_result = calculate_caching_savings(
        workload,
        current_model,
        recommended_model,
        eligible_input_tokens=partition["cache_eligible_non_routed"],
    )
    if caching_result["supported"] and caching_result["estimated_savings"] > 0:
        lever_breakdown.append(OptimizationLever(
            name="Prompt Caching",
            description="Cache repeated prompt prefixes",
            monthly_savings=caching_result["estimated_savings"],
            percentage_savings=float((caching_result["estimated_savings"] / current_total_cost * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if current_total_cost > 0 else 0.0,
            assumptions=caching_result["assumptions"],
        ))
        running_cost -= caching_result["estimated_savings"]

    # 4. Batch processing: batch-eligible requests only
    batch_result = calculate_batch_savings(
        workload,
        recommended_model,
        eligible_requests=partition["batch_eligible_requests"],
    )
    if batch_result["supported"] and batch_result["estimated_savings"] > 0:
        lever_breakdown.append(OptimizationLever(
            name="Batch Processing",
            description="Process eligible requests asynchronously with batch discount",
            monthly_savings=batch_result["estimated_savings"],
            percentage_savings=float((batch_result["estimated_savings"] / current_total_cost * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if current_total_cost > 0 else 0.0,
            assumptions=batch_result["assumptions"],
        ))
        running_cost -= batch_result["estimated_savings"]

    # 5. Committed capacity: 20% of running cost after all prior levers
    capacity_result = calculate_capacity_savings(
        workload,
        recommended_model,
        base_cost=running_cost,
    )
    if capacity_result["estimated_savings"] > 0:
        lever_breakdown.append(OptimizationLever(
            name="Committed Capacity",
            description=f"Assumed {capacity_result['discount_percentage']:.0f}% discount for committed usage",
            monthly_savings=capacity_result["estimated_savings"],
            percentage_savings=float((capacity_result["estimated_savings"] / current_total_cost * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if current_total_cost > 0 else 0.0,
            assumptions=capacity_result["assumptions"],
        ))
        running_cost -= capacity_result["estimated_savings"]

    # Compute actual input/output cost breakdown from traffic partitions.
    # Committed capacity is applied proportionally inside the breakdown so that
    # input_token_cost + output_token_cost == total_monthly_cost exactly.
    capacity_discount = None
    if capacity_result["estimated_savings"] > 0:
        capacity_discount = Decimal("0.20")
    final_input_cost, final_output_cost = _compute_final_breakdown(
        workload,
        partition,
        recommended_model,
        routing_result,
        caching_result,
        batch_result,
        capacity_discount=capacity_discount,
    )

    # Final optimized cost derived from the breakdown so input + output == total
    final_monthly_cost = (final_input_cost + final_output_cost).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    final_annual_cost = calculate_annual_cost(final_monthly_cost)

    # Authoritative total savings from accurate breakdown
    monthly_savings = current_total_cost - final_monthly_cost
    annual_savings = current_annual_cost - final_annual_cost

    # Reconcile lever savings with authoritative total: adjust the last
    # non-zero lever so the sum of lever savings equals monthly_savings.
    # This prevents presenting a sum of lever estimates that doesn't match
    # the actual total savings due to per-lever quantization.
    lever_savings_sum = sum(lever.monthly_savings for lever in lever_breakdown)
    if lever_breakdown and lever_savings_sum != monthly_savings:
        difference = monthly_savings - lever_savings_sum
        for lever in reversed(lever_breakdown):
            if lever.monthly_savings > 0:
                lever.monthly_savings += difference
                lever.percentage_savings = float(
                    (lever.monthly_savings / current_total_cost * 100).quantize(
                        Decimal("0.01"), rounding=ROUND_HALF_UP
                    )
                ) if current_total_cost > 0 else 0.0
                break

    recommended_cost = CostBreakdown(
        input_token_cost=final_input_cost,
        output_token_cost=final_output_cost,
        total_monthly_cost=final_monthly_cost.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        total_annual_cost=final_annual_cost,
    )

    monthly_savings = current_total_cost - final_monthly_cost
    annual_savings = current_annual_cost - final_annual_cost

    # Reconcile lever savings with authoritative total: adjust the last
    # non-zero lever so the sum of lever savings equals monthly_savings.
    # This prevents presenting a sum of lever estimates that doesn't match
    # the actual total savings due to per-lever quantization.
    lever_savings_sum = sum(lever.monthly_savings for lever in lever_breakdown)
    if lever_breakdown and lever_savings_sum != monthly_savings:
        difference = monthly_savings - lever_savings_sum
        for lever in reversed(lever_breakdown):
            if lever.monthly_savings > 0:
                lever.monthly_savings += difference
                lever.percentage_savings = float(
                    (lever.monthly_savings / current_total_cost * 100).quantize(
                        Decimal("0.01"), rounding=ROUND_HALF_UP
                    )
                ) if current_total_cost > 0 else 0.0
                break

    # Generate recommendation reason
    if recommended_model.model_id == current_model.model_id:
        reason = "Current model is already the cheapest quality-compatible option."
    else:
        reason = (
            f"Recommended {recommended_model.display_name} ({recommended_model.tier}) "
            f"as cheapest model meeting {workload.quality_requirement.value} "
            f"for {workload.task_type.value} tasks."
        )

    return WorkloadOptimizationResult(
        workload_index=0,  # Will be set by caller
        current_model=f"{current_model.provider_id}/{current_model.model_id}",
        recommended_model=f"{recommended_model.provider_id}/{recommended_model.model_id}",
        current_cost=current_cost,
        recommended_cost=recommended_cost,
        monthly_savings=monthly_savings.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        annual_savings=annual_savings.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        recommendation_reason=reason,
        alternative_models=get_alternative_models(workload, current_model, recommended_model),
        lever_breakdown=lever_breakdown,
    )


def _compute_final_breakdown(
    workload: WorkloadItem,
    partition: Dict[str, Any],
    recommended_model: ModelInfo,
    routing_result: dict,
    caching_result: dict,
    batch_result: dict,
    capacity_discount: Optional[Decimal] = None,
) -> tuple[Decimal, Decimal]:
    """
    Compute the actual input/output cost breakdown after all optimization levers.

    Each traffic portion is priced at its respective model/rate:
    - Batch-eligible: recommended model with batch discount
    - Routed: routing model at regular price
    - Non-routed, non-batch: recommended model at regular price (minus caching on eligible input)
    - Committed capacity: applied proportionally to input and output
    """
    final_input = Decimal("0")
    final_output = Decimal("0")

    # ----- Batch-eligible: recommended model (batch discount if supported) -----
    if partition["batch_eligible_requests"] > 0:
        batch_rate_in = Decimal(str(recommended_model.input_price_per_million))
        batch_rate_out = Decimal(str(recommended_model.output_price_per_million))
        if recommended_model.batch_supported and recommended_model.batch_discount is not None:
            disc = Decimal("1") - Decimal(str(recommended_model.batch_discount))
            batch_rate_in *= disc
            batch_rate_out *= disc
        final_input += (
            Decimal(str(partition["batch_eligible_input"]))
            / Decimal("1000000")
            * batch_rate_in
        )
        final_output += (
            Decimal(str(partition["batch_eligible_output"]))
            / Decimal("1000000")
            * batch_rate_out
        )

    # ----- Routed: routing model if supported, else recommended model -----
    if partition["routed_requests"] > 0:
        routed_input = partition["routed_requests"] * workload.average_input_tokens
        routed_output = partition["routed_requests"] * workload.average_output_tokens
        if routing_result["supported"]:
            routing_model_str = routing_result["routing_model"]
            if routing_model_str:
                provider_id, model_id = routing_model_str.split("/", 1)
                routing_model = get_model_by_id(provider_id, model_id)
                if routing_model:
                    final_input += (
                        Decimal(str(routed_input))
                        / Decimal("1000000")
                        * Decimal(str(routing_model.input_price_per_million))
                    )
                    final_output += (
                        Decimal(str(routed_output))
                        / Decimal("1000000")
                        * Decimal(str(routing_model.output_price_per_million))
                    )
                    # Routed traffic is fully accounted for; skip below.
                    routed_accounted = True
                else:
                    routed_accounted = False
            else:
                routed_accounted = False
        else:
            routed_accounted = False
        if not routed_accounted:
            final_input += (
                Decimal(str(routed_input))
                / Decimal("1000000")
                * Decimal(str(recommended_model.input_price_per_million))
            )
            final_output += (
                Decimal(str(routed_output))
                / Decimal("1000000")
                * Decimal(str(recommended_model.output_price_per_million))
            )

    # ----- Non-routed, non-batch: recommended model price -----
    if partition["non_routed_non_batch"] > 0:
        non_routed_input = partition["non_routed_non_batch"] * workload.average_input_tokens
        non_routed_output = partition["non_routed_non_batch"] * workload.average_output_tokens
        final_input += (
            Decimal(str(non_routed_input))
            / Decimal("1000000")
            * Decimal(str(recommended_model.input_price_per_million))
        )
        final_output += (
            Decimal(str(non_routed_output))
            / Decimal("1000000")
            * Decimal(str(recommended_model.output_price_per_million))
        )

    # Subtract caching savings from input cost
    if caching_result["supported"] and caching_result["estimated_savings"] > 0:
        final_input -= caching_result["estimated_savings"]

    # Apply committed capacity proportionally to input and output so that
    # input + output == total_monthly_cost exactly.
    if capacity_discount is not None:
        final_input *= Decimal("1") - capacity_discount
        final_output *= Decimal("1") - capacity_discount

    return final_input, final_output


def optimize_workloads(workloads: List[WorkloadItem]) -> List[WorkloadOptimizationResult]:
    """Optimize multiple workloads."""
    results = []
    for i, workload in enumerate(workloads):
        result = optimize_workload(workload)
        result.workload_index = i
        results.append(result)
    return results
