# Optimizer Service - Combines all optimization levers
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Dict, Any
from app.services.cost_engine.pricing import (
    get_model_by_id,
    get_quality_compatible_models,
    get_cheapest_compatible_model,
    ModelInfo,
)
from app.services.cost_engine.calculator import calculate_baseline_cost, calculate_annual_cost
from app.services.cost_engine.caching import calculate_caching_savings
from app.services.cost_engine.batch import calculate_batch_savings
from app.services.cost_engine.routing import calculate_routing_savings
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

    alternatives = []
    for model in compatible[:3]:
        input_cost, output_cost, total_cost = calculate_baseline_cost(workload, model)
        alternatives.append({
            "provider_id": model.provider_id,
            "model_id": model.model_id,
            "display_name": model.display_name,
            "tier": model.tier,
            "monthly_cost": float(total_cost),
            "annual_cost": float(calculate_annual_cost(total_cost)),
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
    if model.input_price_per_million < baseline_model.input_price_per_million:
        tradeoffs.append(f"Cheaper input tokens (${model.input_price_per_million}/M vs ${baseline_model.input_price_per_million}/M)")
    if model.output_price_per_million < baseline_model.output_price_per_million:
        tradeoffs.append(f"Cheaper output tokens (${model.output_price_per_million}/M vs ${baseline_model.output_price_per_million}/M)")
    if not model.batch_supported and baseline_model.batch_supported:
        tradeoffs.append("No batch processing support")
    if model.cache_read_price_per_million is None and baseline_model.cache_read_price_per_million is not None:
        tradeoffs.append("No prompt caching support")
    return tradeoffs if tradeoffs else ["Similar capabilities"]


def optimize_workload(workload: WorkloadItem) -> WorkloadOptimizationResult:
    """
    Optimize a single workload item.
    Applies optimization levers in sequence to prevent double-counting.
    """
    # Get current model
    current_model = get_model_by_id(workload.provider_id, workload.model_id)
    if not current_model:
        raise ValueError(f"Model not found: {workload.provider_id}/{workload.model_id}")

    # Calculate current cost
    current_input_cost, current_output_cost, current_total_cost = calculate_baseline_cost(workload, current_model)
    current_annual_cost = calculate_annual_cost(current_total_cost)

    current_cost = CostBreakdown(
        input_token_cost=current_input_cost,
        output_token_cost=current_output_cost,
        total_monthly_cost=current_total_cost,
        total_annual_cost=current_annual_cost,
    )

    # Find recommended model (cheapest quality-compatible)
    recommended_model = get_cheapest_compatible_model(
        workload.task_type,
        workload.quality_requirement,
        exclude_provider=workload.provider_id,
        exclude_model=workload.model_id,
    )

    # If no better model found, use current model
    if not recommended_model:
        recommended_model = current_model

    # Calculate recommended model baseline cost
    rec_input_cost, rec_output_cost, rec_total_cost = calculate_baseline_cost(workload, recommended_model)
    rec_annual_cost = calculate_annual_cost(rec_total_cost)

    # Start with model substitution as the base
    running_cost = rec_total_cost
    lever_breakdown = []

    # 1. Model substitution savings
    model_sub_savings = current_total_cost - rec_total_cost
    if model_sub_savings > 0:
        lever_breakdown.append(OptimizationLever(
            name="Model Substitution",
            description=f"Switch from {current_model.display_name} to {recommended_model.display_name}",
            monthly_savings=model_sub_savings.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
            percentage_savings=float((model_sub_savings / current_total_cost * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if current_total_cost > 0 else 0.0,
            assumptions=[
                f"Recommended model: {recommended_model.provider_id}/{recommended_model.model_id} ({recommended_model.tier})",
                f"Quality requirement: {workload.quality_requirement.value}",
                "Assumes recommended model meets quality requirements for the task type",
            ],
        ))

    # 2. Prompt caching (applies to recommended model cost)
    caching_result = calculate_caching_savings(workload, current_model, recommended_model)
    if caching_result["supported"] and caching_result["estimated_savings"] > 0:
        lever_breakdown.append(OptimizationLever(
            name="Prompt Caching",
            description="Cache repeated prompt prefixes",
            monthly_savings=caching_result["estimated_savings"],
            percentage_savings=float((caching_result["estimated_savings"] / running_cost * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if running_cost > 0 else 0.0,
            assumptions=caching_result["assumptions"],
        ))
        running_cost -= caching_result["estimated_savings"]

    # 3. Batch processing (applies to cost after caching)
    batch_result = calculate_batch_savings(workload, recommended_model)
    if batch_result["supported"] and batch_result["estimated_savings"] > 0:
        lever_breakdown.append(OptimizationLever(
            name="Batch Processing",
            description="Process eligible requests asynchronously with batch discount",
            monthly_savings=batch_result["estimated_savings"],
            percentage_savings=float((batch_result["estimated_savings"] / running_cost * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if running_cost > 0 else 0.0,
            assumptions=batch_result["assumptions"],
        ))
        running_cost -= batch_result["estimated_savings"]

    # 4. Model routing (applies to cost after batch)
    routing_result = calculate_routing_savings(workload, current_model, recommended_model)
    if routing_result["supported"] and routing_result["estimated_savings"] > 0:
        lever_breakdown.append(OptimizationLever(
            name="Model Routing",
            description=f"Route {routing_result['traffic_split_percentage']:.0f}% of traffic to cheaper model",
            monthly_savings=routing_result["estimated_savings"],
            percentage_savings=float((routing_result["estimated_savings"] / running_cost * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if running_cost > 0 else 0.0,
            assumptions=routing_result["assumptions"],
        ))
        running_cost -= routing_result["estimated_savings"]

    # 5. Committed capacity (applies to final running cost)
    capacity_result = calculate_capacity_savings(workload, recommended_model)
    if capacity_result["estimated_savings"] > 0:
        lever_breakdown.append(OptimizationLever(
            name="Committed Capacity",
            description=f"Assumed {capacity_result['discount_percentage']:.0f}% discount for committed usage",
            monthly_savings=capacity_result["estimated_savings"],
            percentage_savings=float((capacity_result["estimated_savings"] / running_cost * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if running_cost > 0 else 0.0,
            assumptions=capacity_result["assumptions"],
        ))
        running_cost -= capacity_result["estimated_savings"]

    # Final optimized cost
    final_monthly_cost = max(running_cost, Decimal("0"))
    final_annual_cost = calculate_annual_cost(final_monthly_cost)

    recommended_cost = CostBreakdown(
        input_token_cost=rec_input_cost,
        output_token_cost=rec_output_cost,
        total_monthly_cost=final_monthly_cost.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        total_annual_cost=final_annual_cost,
    )

    monthly_savings = current_total_cost - final_monthly_cost
    annual_savings = current_annual_cost - final_annual_cost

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


def optimize_workloads(workloads: List[WorkloadItem]) -> List[WorkloadOptimizationResult]:
    """Optimize multiple workloads."""
    results = []
    for i, workload in enumerate(workloads):
        result = optimize_workload(workload)
        result.workload_index = i
        results.append(result)
    return results
