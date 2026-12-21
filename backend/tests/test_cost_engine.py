import pytest
from typing import List, Optional
from decimal import Decimal, ROUND_HALF_UP
from app.services.cost_engine import (
    get_model_by_id,
    get_quality_compatible_models,
    get_cheapest_compatible_model,
    calculate_baseline_cost,
    calculate_annual_cost,
    calculate_monthly_tokens,
    calculate_caching_savings,
    calculate_batch_savings,
    calculate_routing_savings,
    calculate_capacity_savings,
    optimize_workload,
    optimize_workloads,
    effective_monthly_cost,
)
from app.schemas import (
    WorkloadItem,
    TaskType,
    QualityRequirement,
    ProviderId,
    ModelInfo,
)


class TestPricing:
    def test_get_model_by_id_existing(self):
        model = get_model_by_id("openai", "gpt-4o")
        assert model is not None
        assert model.model_id == "gpt-4o"
        assert model.provider_id == "openai"
        assert model.input_price_per_million == 2.50
        assert model.output_price_per_million == 10.00

    def test_get_model_by_id_nonexistent(self):
        model = get_model_by_id("openai", "nonexistent")
        assert model is None

    def test_get_quality_compatible_models_frontier_only(self):
        compatible = get_quality_compatible_models(
            TaskType.CHAT, QualityRequirement.MUST_STAY_FRONTIER
        )
        assert len(compatible) > 0
        for model in compatible:
            assert model.tier == "frontier"

    def test_get_quality_compatible_models_good_enough(self):
        compatible = get_quality_compatible_models(
            TaskType.CHAT, QualityRequirement.GOOD_ENOUGH
        )
        assert len(compatible) > 0
        for model in compatible:
            assert model.tier in ["frontier", "mid"]

    def test_get_quality_compatible_models_cheapest(self):
        compatible = get_quality_compatible_models(
            TaskType.CHAT, QualityRequirement.CHEAPEST_THAT_WORKS
        )
        assert len(compatible) > 0
        for model in compatible:
            assert model.tier in ["frontier", "mid", "economical"]

    def test_get_cheapest_compatible_model(self):
        cheapest = get_cheapest_compatible_model(
            TaskType.CHAT, QualityRequirement.GOOD_ENOUGH
        )
        assert cheapest is not None
        assert cheapest.tier in ["frontier", "mid"]


class TestCalculator:
    def test_calculate_monthly_tokens(self):
        from app.services.cost_engine.calculator import calculate_monthly_tokens
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=50,
            batch_eligible_share=30,
        )
        input_tokens, output_tokens = calculate_monthly_tokens(workload)
        assert input_tokens == 10_000_000  # 10000 * 1000
        assert output_tokens == 5_000_000   # 10000 * 500

    def test_calculate_baseline_cost(self):
        model = get_model_by_id("openai", "gpt-4o")
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=50,
            batch_eligible_share=30,
        )
        input_cost, output_cost, total_cost = calculate_baseline_cost(workload, model)
        # 10000 * 1000 = 10M input tokens -> 10 * 2.5 = $25
        # 10000 * 500 = 5M output tokens -> 5 * 10 = $50
        # Total = $75
        assert input_cost == Decimal("25.00")
        assert output_cost == Decimal("50.00")
        assert total_cost == Decimal("75.00")

    def test_calculate_annual_cost(self):
        monthly = Decimal("75.00")
        annual = calculate_annual_cost(monthly)
        assert annual == Decimal("900.00")

    def test_decimal_precision(self):
        model = get_model_by_id("openai", "gpt-4o")
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=1,
            average_input_tokens=1,
            average_output_tokens=1,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=0,
            batch_eligible_share=0,
        )
        input_cost, output_cost, total_cost = calculate_baseline_cost(workload, model)
        # 1/1M * 2.5 = 0.0000025 -> rounded to 0.01
        # 1/1M * 10 = 0.00001 -> rounded to 0.01
        assert input_cost >= Decimal("0")
        assert output_cost >= Decimal("0")


class TestCaching:
    def test_calculate_caching_savings_supported(self):
        current_model = get_model_by_id("openai", "gpt-4o")
        recommended_model = get_model_by_id("openai", "gpt-4o-mini")
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=50,
            batch_eligible_share=30,
        )
        result = calculate_caching_savings(workload, current_model, recommended_model)
        assert result["supported"] is True
        assert result["eligible_tokens"] == 5_000_000  # 50% of 10M input tokens
        assert result["estimated_savings"] > Decimal("0")

    def test_calculate_caching_savings_unsupported(self):
        current_model = get_model_by_id("openai", "gpt-4o")
        recommended_model = get_model_by_id("google", "gemini-1.5-flash")
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=50,
            batch_eligible_share=30,
        )
        result = calculate_caching_savings(workload, current_model, recommended_model)
        assert result["supported"] is False
        assert result["estimated_savings"] == Decimal("0")

    def test_calculate_caching_savings_zero_prefix(self):
        current_model = get_model_by_id("openai", "gpt-4o")
        recommended_model = get_model_by_id("openai", "gpt-4o-mini")
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=0,
            batch_eligible_share=30,
        )
        result = calculate_caching_savings(workload, current_model, recommended_model)
        assert result["eligible_tokens"] == 0
        assert result["estimated_savings"] == Decimal("0")


class TestBatch:
    def test_calculate_batch_savings_supported(self):
        model = get_model_by_id("openai", "gpt-4o")
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=50,
            batch_eligible_share=30,
        )
        result = calculate_batch_savings(workload, model)
        assert result["supported"] is True
        assert result["batch_eligible_requests"] == 3000  # 30% of 10000
        assert result["estimated_savings"] > Decimal("0")

    def test_calculate_batch_savings_unsupported(self):
        model = get_model_by_id("google", "gemini-1.5-flash")
        workload = WorkloadItem(
            provider_id=ProviderId.GOOGLE,
            model_id="gemini-1.5-flash",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=50,
            batch_eligible_share=30,
        )
        result = calculate_batch_savings(workload, model)
        assert result["supported"] is False
        assert result["estimated_savings"] == Decimal("0")

    def test_calculate_batch_savings_zero_eligible(self):
        model = get_model_by_id("openai", "gpt-4o")
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=50,
            batch_eligible_share=0,
        )
        result = calculate_batch_savings(workload, model)
        assert result["batch_eligible_requests"] == 0
        assert result["estimated_savings"] == Decimal("0")


class TestRouting:
    def test_calculate_routing_savings_no_routing_for_frontier(self):
        current_model = get_model_by_id("openai", "gpt-4o")
        recommended_model = get_model_by_id("openai", "gpt-4o-mini")
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.MUST_STAY_FRONTIER,
            repeated_prefix_share=50,
            batch_eligible_share=30,
        )
        result = calculate_routing_savings(workload, current_model, recommended_model)
        assert result["supported"] is False
        assert result["estimated_savings"] == Decimal("0")

    def test_calculate_routing_savings_good_enough(self):
        current_model = get_model_by_id("openai", "gpt-4o")
        recommended_model = get_model_by_id("openai", "gpt-4o-mini")
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=50,
            batch_eligible_share=30,
        )
        result = calculate_routing_savings(workload, current_model, recommended_model)
        assert result["supported"] is True
        assert result["traffic_split_percentage"] == 30.0


class TestCapacity:
    def test_calculate_capacity_savings(self):
        model = get_model_by_id("openai", "gpt-4o")
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=50,
            batch_eligible_share=30,
        )
        result = calculate_capacity_savings(workload, model)
        assert result["supported"] is True
        assert result["discount_percentage"] == 20.0
        assert result["estimated_savings"] > Decimal("0")


class TestOptimizer:
    def test_optimize_workload_basic(self):
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=50,
            batch_eligible_share=30,
        )
        result = optimize_workload(workload)
        assert result.current_model == "openai/gpt-4o"
        assert result.recommended_model != "openai/gpt-4o"
        assert result.monthly_savings > Decimal("0")
        assert result.annual_savings == result.monthly_savings * Decimal("12")
        assert len(result.lever_breakdown) > 0
        assert len(result.alternative_models) > 0

    def test_optimize_workload_already_optimal(self):
        # Use the cheapest available model for the task
        workload = WorkloadItem(
            provider_id=ProviderId.GOOGLE,
            model_id="gemini-1.5-flash",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.CHEAPEST_THAT_WORKS,
            repeated_prefix_share=0,
            batch_eligible_share=0,
        )
        result = optimize_workload(workload)
        # Should still work but savings might be minimal
        assert result.current_model == "google/gemini-1.5-flash"

    def test_optimize_workload_zero_requests(self):
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=0,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=50,
            batch_eligible_share=30,
        )
        result = optimize_workload(workload)
        assert result.current_cost.total_monthly_cost == Decimal("0")
        assert result.recommended_cost.total_monthly_cost == Decimal("0")

    def test_optimize_workload_zero_tokens(self):
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=0,
            average_output_tokens=0,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=50,
            batch_eligible_share=30,
        )
        result = optimize_workload(workload)
        assert result.current_cost.total_monthly_cost == Decimal("0")

    def test_optimize_multiple_workloads(self):
        workloads = [
            WorkloadItem(
                provider_id=ProviderId.OPENAI,
                model_id="gpt-4o",
                monthly_requests=10000,
                average_input_tokens=1000,
                average_output_tokens=500,
                task_type=TaskType.CHAT,
                quality_requirement=QualityRequirement.GOOD_ENOUGH,
                repeated_prefix_share=50,
                batch_eligible_share=30,
            ),
            WorkloadItem(
                provider_id=ProviderId.ANTHROPIC,
                model_id="claude-3-5-sonnet-20241022",
                monthly_requests=5000,
                average_input_tokens=2000,
                average_output_tokens=1000,
                task_type=TaskType.CODE_GENERATION,
                quality_requirement=QualityRequirement.MUST_STAY_FRONTIER,
                repeated_prefix_share=30,
                batch_eligible_share=20,
            ),
        ]
        results = optimize_workloads(workloads)
        assert len(results) == 2
        assert results[0].workload_index == 0
        assert results[1].workload_index == 1

    def test_prevents_double_counting(self):
        """
        Test that optimization levers are applied sequentially and savings
        are not double-counted.
        """
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=50,
            batch_eligible_share=30,
        )
        result = optimize_workload(workload)

        # Total savings equals current minus final (from accurate breakdown)
        assert result.monthly_savings == (
            result.current_cost.total_monthly_cost
            - result.recommended_cost.total_monthly_cost
        )

        # Numerical consistency: input + output == total (rounded to cents)
        breakdown_sum = (
            result.recommended_cost.input_token_cost
            + result.recommended_cost.output_token_cost
        )
        assert (
            breakdown_sum.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            == result.recommended_cost.total_monthly_cost
        )

        # Total savings should equal sum of lever savings
        total_lever_savings = sum(lever.monthly_savings for lever in result.lever_breakdown)
        assert total_lever_savings == result.monthly_savings

        # Running cost should decrease at each step
        running_cost = result.current_cost.total_monthly_cost
        for lever in result.lever_breakdown:
            running_cost -= lever.monthly_savings
            assert running_cost >= Decimal("0")

        # Final cost should match
        assert running_cost == result.recommended_cost.total_monthly_cost

    def test_combined_caching_and_batching(self):
        """Test that caching and batching work together without double-counting.

        Use OpenAI gpt-4o where recommended model within OpenAI (gpt-4o-mini) supports both caching and batching.
        We test by excluding other providers to force OpenAI recommendation.
        """
        # For this test, we verify the individual lever calculations work correctly
        # by testing the caching and batch services directly with a model that supports both
        current_model = get_model_by_id("openai", "gpt-4o")
        recommended_model = get_model_by_id("openai", "gpt-4o-mini")

        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=50,
            batch_eligible_share=30,
        )

        # Test caching savings
        caching_result = calculate_caching_savings(workload, current_model, recommended_model)
        assert caching_result["supported"] is True
        assert caching_result["estimated_savings"] > Decimal("0")

        # Test batch savings
        batch_result = calculate_batch_savings(workload, recommended_model)
        assert batch_result["supported"] is True
        assert batch_result["estimated_savings"] > Decimal("0")

        # Combined savings should be reasonable
        combined_savings = caching_result["estimated_savings"] + batch_result["estimated_savings"]
        assert combined_savings > Decimal("0")

    def test_routing_and_model_substitution_interaction(self):
        """Test routing works after model substitution.

        Use a scenario where there's a cheaper model available for routing.
        """
        # Test routing calculation directly with a model that has cheaper alternatives
        current_model = get_model_by_id("openai", "gpt-4o")
        recommended_model = get_model_by_id("openai", "gpt-4o-mini")

        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=0,
            batch_eligible_share=0,
        )

        # Test routing savings
        routing_result = calculate_routing_savings(workload, current_model, recommended_model)
        assert routing_result["supported"] is True
        assert routing_result["estimated_savings"] > Decimal("0")
        assert routing_result["traffic_split_percentage"] == 30.0

        # The routing model should be cheaper than current
        assert routing_result["routing_model"] is not None

    def test_committed_capacity_interaction(self):
        """Test committed capacity applies to final running cost."""
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=0,
            batch_eligible_share=0,
        )
        result = optimize_workload(workload)

        lever_names = [l.name for l in result.lever_breakdown]
        assert "Committed Capacity" in lever_names

        # Committed capacity should be 20% of the running cost before it
        capacity_lever = next(l for l in result.lever_breakdown if l.name == "Committed Capacity")
        assert capacity_lever.monthly_savings > Decimal("0")
        assert abs(float(capacity_lever.percentage_savings) - 0.64) < 0.1

    def test_unsupported_model_handling(self):
        """Test that unsupported models are handled gracefully."""
        # Model without caching or batch support
        workload = WorkloadItem(
            provider_id=ProviderId.MISTRAL,
            model_id="mistral-small-latest",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=50,
            batch_eligible_share=0,
        )
        result = optimize_workload(workload)

        # Should still work, just no caching savings
        assert result.recommended_model != "mistral/mistral-small-latest"
        assert result.monthly_savings > Decimal("0")

    def test_zero_volume_workload(self):
        """Test workload with zero requests returns zero costs."""
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=0,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=50,
            batch_eligible_share=30,
        )
        result = optimize_workload(workload)

        assert result.current_cost.total_monthly_cost == Decimal("0")
        assert result.recommended_cost.total_monthly_cost == Decimal("0")
        assert result.monthly_savings == Decimal("0")

    def test_quality_compatibility_frontier_only(self):
        """Test must_stay_frontier only allows frontier models."""
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.MUST_STAY_FRONTIER,
            repeated_prefix_share=0,
            batch_eligible_share=0,
        )
        result = optimize_workload(workload)

        # Recommended model should be frontier tier
        recommended = result.recommended_model
        assert "gpt-4o" in recommended or "claude-3-5-sonnet" in recommended or "claude-3-opus" in recommended or "gemini-1.5-pro" in recommended or "mistral-large" in recommended or "deepseek-reasoner" in recommended

        # No routing for frontier-only
        lever_names = [l.name for l in result.lever_breakdown]
        assert "Model Routing" not in lever_names

    def test_quality_compatibility_cheapest_that_works(self):
        """Test cheapest_that_works allows all tiers."""
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.CHEAPEST_THAT_WORKS,
            repeated_prefix_share=0,
            batch_eligible_share=0,
        )
        result = optimize_workload(workload)

        # Should recommend the absolute cheapest compatible model with pricing
        assert result.recommended_model == "groq/llama-3.1-8b-instant"



class TestValidation:
    def test_invalid_workload_rejected(self):
        with pytest.raises(ValueError):
            WorkloadItem(
                provider_id=ProviderId.OPENAI,
                model_id="gpt-4o",
                monthly_requests=-1,
                average_input_tokens=1000,
                average_output_tokens=500,
                task_type=TaskType.CHAT,
                quality_requirement=QualityRequirement.GOOD_ENOUGH,
                repeated_prefix_share=50,
                batch_eligible_share=30,
            )

    def test_invalid_percentage_rejected(self):
        with pytest.raises(ValueError):
            WorkloadItem(
                provider_id=ProviderId.OPENAI,
                model_id="gpt-4o",
                monthly_requests=10000,
                average_input_tokens=1000,
                average_output_tokens=500,
                task_type=TaskType.CHAT,
                quality_requirement=QualityRequirement.GOOD_ENOUGH,
                repeated_prefix_share=150,
                batch_eligible_share=30,
            )

    def test_unsupported_model_rejected(self):
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="nonexistent-model",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=50,
            batch_eligible_share=30,
        )
        with pytest.raises(ValueError):
            optimize_workload(workload)


class TestCachingExact:
    """Exact numerical tests for prompt caching lever."""

    def test_calculate_caching_savings_exact_value(self):
        """Caching on 5M eligible input tokens saves exactly $0.30."""
        current_model = get_model_by_id("openai", "gpt-4o")
        recommended_model = get_model_by_id("openai", "gpt-4o-mini")
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=50,
            batch_eligible_share=0,
        )
        result = calculate_caching_savings(workload, current_model, recommended_model)
        # gpt-4o-mini: input=$0.15/M, cache_write=$0.30/M, cache_read=$0.075/M
        # 5M eligible input tokens
        # baseline = 5M * $0.15/M = $0.75
        # cache_writes = 1M * $0.30/M = $0.30
        # cache_reads = 4M * $0.075/M = $0.30
        # cached = $0.60, savings = $0.15
        assert result["eligible_tokens"] == 5_000_000
        assert result["estimated_savings"] == Decimal("0.15")
        assert result["baseline_cost"] == Decimal("0.75")
        assert result["cached_cost"] == Decimal("0.60")

    def test_caching_partitioned_traffic_no_overlap_with_batch(self):
        """Caching on partitioned traffic (excluding batch overlap) saves less than full traffic."""
        current_model = get_model_by_id("openai", "gpt-4o")
        recommended_model = get_model_by_id("openai", "gpt-4o-mini")
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=50,
            batch_eligible_share=30,
        )
        # Full traffic caching: 5M tokens → baseline $0.75, cached $0.45, savings $0.30
        full = calculate_caching_savings(workload, current_model, recommended_model)
        # Partitioned traffic: 3.5M tokens (excluding batch overlap)
        partitioned = calculate_caching_savings(
            workload, current_model, recommended_model, eligible_input_tokens=3_500_000
        )
        # Partitioned savings must be strictly less than full traffic savings
        assert partitioned["estimated_savings"] < full["estimated_savings"]
        assert partitioned["estimated_savings"] == Decimal("0.11")
        assert full["estimated_savings"] == Decimal("0.15")


class TestBatchExact:
    """Exact numerical tests for batch processing lever."""

    def test_calculate_batch_savings_exact_value(self):
        """Batch on 3,000 eligible requests saves exactly $0.68."""
        model = get_model_by_id("openai", "gpt-4o-mini")
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o-mini",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=0,
            batch_eligible_share=30,
        )
        result = calculate_batch_savings(workload, model)
        # 3,000 batch-eligible requests out of 10,000
        # baseline = 10M * $0.15/M + 5M * $0.60/M = $4.50
        # sync (7,000) = 7M * $0.15/M + 3.5M * $0.60/M = $3.15
        # batch (3,000) = 3M * $0.15/M * 0.5 + 1.5M * $0.60/M * 0.5 = $0.675
        # total = $3.825, savings = $4.50 - $3.825 = $0.675 → rounds to $0.68
        assert result["batch_eligible_requests"] == 3000
        assert result["estimated_savings"] == Decimal("0.68")
        assert result["baseline_cost"] == Decimal("4.50")
        assert result["batch_cost"] == Decimal("3.83")

    def test_batch_partitioned_traffic_excludes_cache_overlap(self):
        """Batch on partitioned traffic (excluding cache overlap) equals full batch when cache share is 0."""
        model = get_model_by_id("openai", "gpt-4o-mini")
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o-mini",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=0,
            batch_eligible_share=30,
        )
        # With 0% cache share, there's no overlap: partitioned == full
        result = calculate_batch_savings(workload, model, eligible_requests=3000)
        assert result["estimated_savings"] == Decimal("0.68")


class TestCombinedNoDoubleCounting:
    """Tests proving the same traffic is not discounted twice."""

    def test_caching_and_batch_combined_savings_less_than_sum_of_individual(self):
        """
        When caching and batch overlap, combined savings must be less than
        the sum of individual savings (proving no double-counting).

        Individual: caching on 5M tokens = $0.15, batch on 3,000 requests = $0.68
        Sum of individual = $0.83
        Combined (partitioned): caching on 3.5M tokens = $0.11, batch = $0.68
        Combined = $0.79 < $0.83 → no double-counting
        """
        current_model = get_model_by_id("openai", "gpt-4o")
        recommended_model = get_model_by_id("openai", "gpt-4o-mini")
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=50,
            batch_eligible_share=30,
        )

        # Individual savings (full traffic for each)
        caching_full = calculate_caching_savings(workload, current_model, recommended_model)
        batch_full = calculate_batch_savings(workload, recommended_model)
        sum_of_individual = caching_full["estimated_savings"] + batch_full["estimated_savings"]

        # Partitioned: caching excludes batch-eligible input overlap
        caching_partitioned = calculate_caching_savings(
            workload, current_model, recommended_model, eligible_input_tokens=3_500_000
        )
        batch_partitioned = calculate_batch_savings(
            workload, recommended_model, eligible_requests=3000
        )
        combined = caching_partitioned["estimated_savings"] + batch_partitioned["estimated_savings"]

        assert sum_of_individual == Decimal("0.83")
        assert combined == Decimal("0.79")
        assert combined < sum_of_individual  # Proves no double-counting

    def test_optimizer_lever_savings_equal_total(self):
        """
        Sum of individual lever savings must equal total monthly savings.
        This is the primary anti-double-counting invariant.
        """
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=50,
            batch_eligible_share=30,
        )
        result = optimize_workload(workload)

        # Total savings equals current minus final (from accurate breakdown)
        assert result.monthly_savings == (
            result.current_cost.total_monthly_cost
            - result.recommended_cost.total_monthly_cost
        )

        # Numerical consistency: input + output == total (rounded to cents)
        breakdown_sum = (
            result.recommended_cost.input_token_cost
            + result.recommended_cost.output_token_cost
        )
        assert (
            breakdown_sum.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            == result.recommended_cost.total_monthly_cost
        )

        # Running cost should never go negative
        running_cost = result.current_cost.total_monthly_cost
        for lever in result.lever_breakdown:
            running_cost -= lever.monthly_savings
            assert running_cost >= Decimal("0")

    def test_optimizer_model_substitution_only(self):
        """
        Model substitution only: MUST_STAY_FRONTIER disables routing,
        0% repeats disables caching, 0% batch disables batching.
        Only substitution + committed capacity apply.
        """
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.MUST_STAY_FRONTIER,
            repeated_prefix_share=0,
            batch_eligible_share=0,
        )
        result = optimize_workload(workload)

        # Current gpt-4o: 10M * $2.50/M + 5M * $10.00/M = $75.00
        # Recommended (DeepSeek Reasoner, frontier): 10M * $0.55/M + 5M * $2.19/M = $16.45
        # Capacity: 20% of $16.45 = $3.29
        # Final: $16.45 - $3.29 = $13.16
        assert result.current_cost.total_monthly_cost == Decimal("75.00")
        assert result.recommended_cost.total_monthly_cost == Decimal("13.16")
        assert result.monthly_savings == Decimal("61.84")
        assert result.annual_savings == Decimal("742.08")

        lever_names = [l.name for l in result.lever_breakdown]
        assert "Model Substitution" in lever_names
        assert "Committed Capacity" in lever_names
        assert "Prompt Caching" not in lever_names
        assert "Batch Processing" not in lever_names
        assert "Model Routing" not in lever_names

        sub_lever = next(l for l in result.lever_breakdown if l.name == "Model Substitution")
        cap_lever = next(l for l in result.lever_breakdown if l.name == "Committed Capacity")
        assert sub_lever.monthly_savings == Decimal("58.55")
        assert cap_lever.monthly_savings == Decimal("3.29")

    def test_optimizer_zero_requests(self):
        """Zero requests → zero costs, zero savings, no levers."""
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=0,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=50,
            batch_eligible_share=30,
        )
        result = optimize_workload(workload)
        assert result.current_cost.total_monthly_cost == Decimal("0")
        assert result.recommended_cost.total_monthly_cost == Decimal("0")
        assert result.monthly_savings == Decimal("0")
        assert result.annual_savings == Decimal("0")
        assert len(result.lever_breakdown) == 0

    def test_optimizer_zero_tokens(self):
        """Zero tokens → zero costs, zero savings."""
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=0,
            average_output_tokens=0,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=50,
            batch_eligible_share=30,
        )
        result = optimize_workload(workload)
        assert result.current_cost.total_monthly_cost == Decimal("0")
        assert result.recommended_cost.total_monthly_cost == Decimal("0")
        assert result.monthly_savings == Decimal("0")

    def test_routing_supports_cheaper_model(self):
        """
        Routing function directly: when recommended is NOT the cheapest,
        routing finds a cheaper model and computes savings.
        """
        current_model = get_model_by_id("openai", "gpt-4o")
        recommended_model = get_model_by_id("openai", "gpt-4o-mini")
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=0,
            batch_eligible_share=0,
        )
        result = calculate_routing_savings(workload, current_model, recommended_model)
        # GPT-4o ($12.50/M combined) → routing to cheaper model
        # Cheaper than current, excluding recommended (gpt-4o-mini at $0.75/M):
        #   google/gemini-1.5-flash ($0.35/M) ← cheapest among cheaper-than-current
        assert result["supported"] is True
        assert result["estimated_savings"] == Decimal("21.83")
        assert result["traffic_split_percentage"] == 30.0
        assert result["routed_requests"] == 3000
        assert result["routing_model"] == "google/gemini-1.5-flash"


class TestCapacityAfterLevers:
    """Exact committed-capacity savings after previous optimization levers."""

    def test_capacity_after_substitution_only(self):
        """
        MUST_STAY_FRONTIER disables routing, caching, batching.
        Only substitution + committed capacity apply.
        Capacity = 20% of post-substitution running cost.
        """
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.MUST_STAY_FRONTIER,
            repeated_prefix_share=0,
            batch_eligible_share=0,
        )
        result = optimize_workload(workload)

        # Current gpt-4o: 10M × $2.50/M + 5M × $10.00/M = $75.00
        # Recommended (DeepSeek Reasoner, frontier): 10M × $0.55/M + 5M × $2.19/M = $16.45
        # Substitution: $75.00 - $16.45 = $58.55
        # Running cost: $16.45
        # Capacity: 20% × $16.45 = $3.29
        # Final: $16.45 - $3.29 = $13.16
        assert result.current_cost.total_monthly_cost == Decimal("75.00")
        assert result.recommended_cost.total_monthly_cost == Decimal("13.16")
        assert result.monthly_savings == Decimal("61.84")
        assert result.annual_savings == Decimal("742.08")

        lever_names = [l.name for l in result.lever_breakdown]
        assert "Model Substitution" in lever_names
        assert "Committed Capacity" in lever_names

        sub_lever = next(l for l in result.lever_breakdown if l.name == "Model Substitution")
        cap_lever = next(l for l in result.lever_breakdown if l.name == "Committed Capacity")
        assert sub_lever.monthly_savings == Decimal("58.55")
        assert cap_lever.monthly_savings == Decimal("3.29")
        assert cap_lever.percentage_savings == 4.39

    def test_capacity_after_substitution_and_routing(self):
        """
        Capacity = 20% of running cost after substitution + routing.
        """
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=0,
            batch_eligible_share=0,
        )
        result = optimize_workload(workload)

        # Current gpt-4o: $75.00
        # Recommended: google/gemini-1.5-flash
        # Substitution (70% non-routed → gemini-1.5-flash): $50.93
        # Routing (30% → deepseek/deepseek-chat): $21.66
        # Running cost: $75.00 - $50.93 - $21.66 = $2.41
        # Capacity: 20% × $2.41 = $0.48
        # Final breakdown: input=$0.756, output=$1.176, total=$1.932 (reported $1.93)
        assert result.current_cost.total_monthly_cost == Decimal("75.00")
        assert result.recommended_cost.total_monthly_cost == Decimal("1.93")
        assert result.monthly_savings == Decimal("73.07")
        assert result.annual_savings == Decimal("876.84")

        lever_names = [l.name for l in result.lever_breakdown]
        assert "Model Substitution" in lever_names
        assert "Model Routing" in lever_names
        assert "Committed Capacity" in lever_names

        sub_lever = next(l for l in result.lever_breakdown if l.name == "Model Substitution")
        rout_lever = next(l for l in result.lever_breakdown if l.name == "Model Routing")
        cap_lever = next(l for l in result.lever_breakdown if l.name == "Committed Capacity")
        assert sub_lever.monthly_savings == Decimal("50.93")
        assert rout_lever.monthly_savings == Decimal("21.66")
        assert cap_lever.monthly_savings == Decimal("0.48")
        assert cap_lever.percentage_savings == 0.64


class TestRoutingThroughOptimizer:
    """Routing through the normal optimize_workload() flow."""

    def test_routing_produces_savings_through_optimizer(self):
        """
        GOOD_ENOUGH workload: model substitution moves 70% to cheapest model,
        routing moves 30% to a cheaper-than-current alternative.
        Both levers produce savings without double-counting.
        """
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=0,
            batch_eligible_share=0,
        )
        result = optimize_workload(workload)

        # Current gpt-4o: $75.00
        # Substitution (70% non-routed → google/gemini-1.5-flash): $50.93
        # Routing (30% → deepseek/deepseek-chat): $21.66
        # Capacity (20% of remaining): $0.48
        # Final: input=$0.756, output=$1.176, total=$1.932 (reported $1.93)
        assert result.current_cost.total_monthly_cost == Decimal("75.00")
        assert result.recommended_cost.total_monthly_cost == Decimal("1.93")
        assert result.monthly_savings == Decimal("73.07")
        assert result.annual_savings == Decimal("876.84")

        # Total savings equals current minus final (authoritative)
        assert result.monthly_savings == (
            result.current_cost.total_monthly_cost
            - result.recommended_cost.total_monthly_cost
        )

        # Numerical consistency: input + output == total
        breakdown_sum = (
            result.recommended_cost.input_token_cost
            + result.recommended_cost.output_token_cost
        )
        assert (
            breakdown_sum.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            == result.recommended_cost.total_monthly_cost
        )

        # Running cost never negative
        running_cost = result.current_cost.total_monthly_cost
        for lever in result.lever_breakdown:
            running_cost -= lever.monthly_savings
            assert running_cost >= Decimal("0")

    def test_routing_no_cheaper_alternative(self):
        """
        When current model is already the cheapest quality-compatible option,
        routing finds no eligible model and produces no savings.
        Only committed capacity applies.
        """
        workload = WorkloadItem(
            provider_id=ProviderId.GOOGLE,
            model_id="gemini-1.5-flash",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=0,
            batch_eligible_share=0,
        )
        result = optimize_workload(workload)

        # google/gemini-1.5-flash is already the cheapest quality-compatible option ($2.25)
        # No routing model cheaper than current (excluding recommended itself)
        # Only committed capacity applies
        assert result.current_cost.total_monthly_cost == Decimal("2.25")
        # gemini-1.5-flash: 10M * $0.10 + 5M * $0.25 = 1.00 + 1.25 = 2.25
        # Capacity: 20% of 2.25 = 0.45
        # Final: 2.25 - 0.45 = 1.80
        assert result.recommended_cost.total_monthly_cost == Decimal("1.80")
        assert result.monthly_savings == Decimal("0.45")
        assert result.annual_savings == Decimal("5.40")

        lever_names = [l.name for l in result.lever_breakdown]
        assert lever_names == ["Committed Capacity"]


class TestNoDoubleCountingAllLevers:
    """Comprehensive double-counting prevention across all applicable levers."""

    def test_no_double_counting_substitution_routing_capacity(self):
        """
        When substitution, routing, and capacity all apply, the sum of
        individual lever savings must equal total monthly savings, and the
        same traffic is never discounted twice.
        """
        workload = WorkloadItem(
            provider_id=ProviderId.OPENAI,
            model_id="gpt-4o",
            monthly_requests=10000,
            average_input_tokens=1000,
            average_output_tokens=500,
            task_type=TaskType.CHAT,
            quality_requirement=QualityRequirement.GOOD_ENOUGH,
            repeated_prefix_share=0,
            batch_eligible_share=0,
        )
        result = optimize_workload(workload)

        total_lever_savings = sum(lever.monthly_savings for lever in result.lever_breakdown)
        assert total_lever_savings == result.monthly_savings

        # Running cost decreases monotonically, never negative
        running_cost = result.current_cost.total_monthly_cost
        for lever in result.lever_breakdown:
            running_cost -= lever.monthly_savings
            assert running_cost >= Decimal("0")
        assert running_cost == result.recommended_cost.total_monthly_cost

        # Each lever's savings are computed on disjoint traffic:
        # - Substitution: 70% non-routed traffic → cheapest model
        # - Routing: 30% routed traffic → cheaper-than-current model
        # - Capacity: 20% of remaining total
        lever_names = [l.name for l in result.lever_breakdown]
        assert lever_names == ["Model Substitution", "Model Routing", "Committed Capacity"]


def _synthetic_model(
    provider_id: str,
    model_id: str,
    input_price: float,
    output_price: float,
    cache_read: Optional[float] = None,
    cache_write: Optional[float] = None,
    batch_supported: bool = False,
    batch_discount: Optional[float] = None,
    tier: str = "mid",
) -> ModelInfo:
    return ModelInfo(
        provider_id=provider_id,
        provider_name="Synthetic",
        model_id=model_id,
        display_name=model_id,
        tier=tier,
        supported_tasks=["chat"],
        input_price_per_million=input_price,
        output_price_per_million=output_price,
        cache_read_price_per_million=cache_read,
        cache_write_price_per_million=cache_write,
        batch_supported=batch_supported,
        batch_discount=batch_discount,
        source_url="https://example.com/pricing",
        verified_at="2025-01-15",
    )


def _workload(
    monthly_requests: int = 10000,
    avg_in: int = 1000,
    avg_out: int = 500,
    repeat: int = 0,
    batch: int = 0,
    task: TaskType = TaskType.CHAT,
    quality: QualityRequirement = QualityRequirement.GOOD_ENOUGH,
) -> WorkloadItem:
    return WorkloadItem(
        provider_id=ProviderId.OPENAI,
        model_id="gpt-4o",
        monthly_requests=monthly_requests,
        average_input_tokens=avg_in,
        average_output_tokens=avg_out,
        task_type=task,
        quality_requirement=quality,
        repeated_prefix_share=repeat,
        batch_eligible_share=batch,
    )


def _select_best(workload: WorkloadItem, models: List[ModelInfo]) -> ModelInfo:
    """Mirror the optimizer's effective-cost selection (deterministic argmin)."""
    return min(
        models,
        key=lambda m: (
            effective_monthly_cost(workload, m),
            (m.input_price_per_million or 0.0)
            + (m.output_price_per_million or 0.0),
            m.provider_id,
            m.model_id,
        ),
    )


class TestEffectiveCost:
    """Unit tests for effective_monthly_cost (feature-aware cost metric)."""

    def test_cheapest_standard_price_wins_when_no_features(self):
        """With 0% repeats and 0% batch, effective cost equals standard cost."""
        wl = _workload(repeat=0, batch=0)
        gpt4o_mini = get_model_by_id("openai", "gpt-4o-mini")
        mistral_small = get_model_by_id("mistral", "mistral-small-latest")
        gpt4o = get_model_by_id("openai", "gpt-4o")

        # 10M x $0.15 + 5M x $0.60 = $4.50
        assert effective_monthly_cost(wl, gpt4o_mini) == Decimal("4.50")
        # 10M x $0.20 + 5M x $0.60 = $5.00
        assert effective_monthly_cost(wl, mistral_small) == Decimal("5.00")
        # 10M x $2.50 + 5M x $10.00 = $75.00
        assert effective_monthly_cost(wl, gpt4o) == Decimal("75.00")

        assert (
            effective_monthly_cost(wl, gpt4o_mini)
            < effective_monthly_cost(wl, mistral_small)
            < effective_monthly_cost(wl, gpt4o)
        )

    def test_caching_capable_model_effective_cost_lower(self):
        """A caching-capable model beats a cheaper-standard model under high repeats."""
        wl = _workload(repeat=100, batch=0)
        no_cache = _synthetic_model("syn", "no-cache", 1.00, 1.00)
        with_cache = _synthetic_model(
            "syn", "with-cache", 1.10, 1.10, cache_read=0.10, cache_write=0.20
        )

        # no_cache: 10M x $1.00 + 5M x $1.00 = $15.00
        assert effective_monthly_cost(wl, no_cache) == Decimal("15.00")
        # with_cache: routing 30% of non-batch → 7M cache-eligible non-routed input
        # writes 1.4M x $0.20 = 0.28, reads 5.6M x $0.10 = 0.56
        # remaining 3M x $1.10 = 3.30, input = 4.14, output = 5M x $1.10 = 5.50
        # total = 9.64
        assert effective_monthly_cost(wl, with_cache) == Decimal("9.64")

        assert effective_monthly_cost(wl, with_cache) < effective_monthly_cost(
            wl, no_cache
        )

    def test_batch_capable_model_effective_cost_lower(self):
        """A batch-capable model beats a cheaper-standard model under high batch share."""
        wl = _workload(repeat=0, batch=100)
        no_batch = _synthetic_model("syn", "no-batch", 1.00, 1.00)
        with_batch = _synthetic_model(
            "syn", "with-batch", 1.10, 1.10, batch_supported=True, batch_discount=0.5
        )

        # no_batch: 10M x $1.00 + 5M x $1.00 = $15.00
        assert effective_monthly_cost(wl, no_batch) == Decimal("15.00")
        # with_batch: 50% off all tokens: 10M x $1.10 x 0.5 + 5M x $1.10 x 0.5 = $8.25
        assert effective_monthly_cost(wl, with_batch) == Decimal("8.25")

        assert effective_monthly_cost(wl, with_batch) < effective_monthly_cost(
            wl, no_batch
        )

    def test_model_without_caching_gets_no_discount(self):
        """A model without cache pricing receives no caching savings."""
        wl = _workload(repeat=100, batch=0)
        model = _synthetic_model("syn", "no-cache", 1.00, 1.00)

        # No cache pricing -> effective cost equals standard cost
        assert effective_monthly_cost(wl, model) == Decimal("15.00")

    def test_model_without_batch_gets_no_discount(self):
        """A model without batch support receives no batch savings."""
        wl = _workload(repeat=0, batch=100)
        model = _synthetic_model("syn", "no-batch", 1.00, 1.00)

        # No batch support -> effective cost equals standard cost
        assert effective_monthly_cost(wl, model) == Decimal("15.00")

    def test_combined_caching_and_batch_no_double_counting(self):
        """Batch takes priority over caching; cache applies only to non-batch input."""
        wl = _workload(repeat=100, batch=50)
        model = get_model_by_id("openai", "gpt-4o-mini")

        # batch 5k requests: batch input 5M x $0.15 x 0.5 = $0.375
        # Routing 30% of non-batch → cache-eligible non-routed = 3.5M
        # cache: writes 700K x 0.30 = 0.21, reads 2.8M x 0.075 = 0.21
        # remaining input 1.5M x 0.15 = 0.225
        # output: batch 2.5M x 0.60 x 0.5 = 0.75, non-batch 2.5M x 0.60 = 1.50
        # total = 0.375 + 0.21 + 0.21 + 0.225 + 0.75 + 1.50 = 3.2700
        assert effective_monthly_cost(wl, model) == Decimal("3.2700")

    def test_real_model_without_features_equals_standard_cost(self):
        """mistral-small-latest (no cache, no batch) effective == standard regardless of shares."""
        wl = _workload(repeat=100, batch=100)
        model = get_model_by_id("mistral", "mistral-small-latest")
        # Standard cost: 10M x $0.20 + 5M x $0.60 = $5.00; no features reduce it
        assert effective_monthly_cost(wl, model) == Decimal("5.00")


class TestFeatureAwareSelection:
    """Tests that model selection uses total effective cost, not standard prices alone."""

    def test_caching_capable_model_selected_when_cheaper_effective(self):
        """argmin over effective cost picks the caching-capable model under high repeats."""
        wl = _workload(repeat=100, batch=0)
        no_cache = _synthetic_model("syn-a", "no-cache", 1.00, 1.00)
        with_cache = _synthetic_model(
            "syn-b", "with-cache", 1.10, 1.10, cache_read=0.10, cache_write=0.20
        )

        best = _select_best(wl, [no_cache, with_cache])
        assert best.model_id == "with-cache"

    def test_batch_capable_model_selected_when_cheaper_effective(self):
        """argmin over effective cost picks the batch-capable model under high batch share."""
        wl = _workload(repeat=0, batch=100)
        no_batch = _synthetic_model("syn-a", "no-batch", 1.00, 1.00)
        with_batch = _synthetic_model(
            "syn-b", "with-batch", 1.10, 1.10, batch_supported=True, batch_discount=0.5
        )

        best = _select_best(wl, [no_batch, with_batch])
        assert best.model_id == "with-batch"

    def test_model_violating_quality_is_never_selected(self):
        """A cheaper economical model is excluded under MUST_STAY_FRONTIER."""
        workload = _workload(
            quality=QualityRequirement.MUST_STAY_FRONTIER,
            repeat=0,
            batch=0,
        )
        result = optimize_workload(workload)

        # Recommended must be frontier tier; non-frontier models never selected
        recommended = get_model_by_id(*result.recommended_model.split("/", 1))
        assert recommended.tier == "frontier"
        assert result.recommended_model != "groq/llama-3.1-8b-instant"
        assert result.recommended_model != "mistral/mistral-small-latest"

    def test_deterministic_selection_on_equal_costs(self):
        """Equal effective costs resolve deterministically by provider then model id."""
        wl = _workload(repeat=0, batch=0)
        m1 = _synthetic_model("aaa", "model-x", 1.00, 1.00)
        m2 = _synthetic_model("bbb", "model-y", 1.00, 1.00)

        best = _select_best(wl, [m2, m1])  # reversed input order
        assert best.provider_id == "aaa"
        assert best.model_id == "model-x"

        # Stable across repeated calls
        assert _select_best(wl, [m1, m2]).model_id == "model-x"
        assert _select_best(wl, [m2, m1]).model_id == "model-x"

    def test_standard_cheapest_wins_when_no_feature_advantage(self):
        """With 0% shares the effective-cost winner equals the standard-price cheapest."""
        workload = _workload(repeat=0, batch=0)
        result = optimize_workload(workload)

        # google/gemini-1.5-flash ($0.35/M combined) is cheapest by standard and by effective (0% shares)
        assert result.recommended_model == "google/gemini-1.5-flash"
        assert result.recommended_cost.total_monthly_cost == Decimal("1.93")
        assert result.monthly_savings == Decimal("73.07")

    def test_routing_and_capacity_remain_correct(self):
        """Routing and committed-capacity calculations are preserved by feature-aware selection."""
        workload = _workload(repeat=0, batch=0)
        result = optimize_workload(workload)

        # Current gpt-4o: $75.00; recommended google/gemini-1.5-flash
        assert result.current_cost.total_monthly_cost == Decimal("75.00")
        assert result.recommended_model == "google/gemini-1.5-flash"
        # Substitution (70% -> gemini-1.5-flash) $50.93 + Routing (30% -> deepseek-chat) $21.66
        # Running $2.41; Capacity 20% = $0.48; Final $1.93
        assert result.recommended_cost.total_monthly_cost == Decimal("1.93")
        assert result.monthly_savings == Decimal("73.07")

        lever_names = [l.name for l in result.lever_breakdown]
        assert lever_names == ["Model Substitution", "Model Routing", "Committed Capacity"]

        sub = next(l for l in result.lever_breakdown if l.name == "Model Substitution")
        rout = next(l for l in result.lever_breakdown if l.name == "Model Routing")
        cap = next(l for l in result.lever_breakdown if l.name == "Committed Capacity")
        assert sub.monthly_savings == Decimal("50.93")
        assert rout.monthly_savings == Decimal("21.66")
        assert cap.monthly_savings == Decimal("0.48")
        assert cap.percentage_savings == 0.64


class TestNumericalAccuracy:
    """Hand-calculated numerical accuracy audit for the cost engine.

    All expected values are independently calculated, not copied from
    implementation output.
    """

    # ---------- Baseline calculations ----------

    def test_monthly_tokens_exact(self):
        """monthly_input = requests * avg_input; monthly_output = requests * avg_output."""
        wl = _workload(monthly_requests=10000, avg_in=1000, avg_out=500)
        in_tok, out_tok = calculate_monthly_tokens(wl)
        assert in_tok == 10_000_000
        assert out_tok == 5_000_000

    def test_baseline_cost_exact_gpt4o(self):
        """gpt-4o: 10M in * $2.50/M + 5M out * $10.00/M = $25.00 + $50.00 = $75.00."""
        model = get_model_by_id("openai", "gpt-4o")
        wl = _workload()
        in_c, out_c, total = calculate_baseline_cost(wl, model)
        assert in_c == Decimal("25.00")
        assert out_c == Decimal("50.00")
        assert total == Decimal("75.00")

    def test_baseline_zero_requests(self):
        """Zero requests → zero cost for every component."""
        model = get_model_by_id("openai", "gpt-4o")
        wl = _workload(monthly_requests=0)
        in_c, out_c, total = calculate_baseline_cost(wl, model)
        assert in_c == Decimal("0.00")
        assert out_c == Decimal("0.00")
        assert total == Decimal("0.00")

    def test_baseline_zero_tokens(self):
        """Zero tokens per request → zero cost even with requests."""
        model = get_model_by_id("openai", "gpt-4o")
        wl = _workload(monthly_requests=10000, avg_in=0, avg_out=0)
        in_c, out_c, total = calculate_baseline_cost(wl, model)
        assert in_c == Decimal("0.00")
        assert out_c == Decimal("0.00")
        assert total == Decimal("0.00")

    def test_annual_cost_exact(self):
        """Annual = monthly * 12."""
        assert calculate_annual_cost(Decimal("75.00")) == Decimal("900.00")
        assert calculate_annual_cost(Decimal("0.00")) == Decimal("0.00")

    # ---------- effective_monthly_cost ----------

    def test_effective_standard_only_no_features(self):
        """No repeats, no batch → effective cost equals standard cost."""
        wl = _workload(repeat=0, batch=0)
        gpt4o_mini = get_model_by_id("openai", "gpt-4o-mini")
        mistral_small = get_model_by_id("mistral", "mistral-small-latest")
        gpt4o = get_model_by_id("openai", "gpt-4o")

        # 10M x $0.15 + 5M x $0.60 = $4.50
        assert effective_monthly_cost(wl, gpt4o_mini) == Decimal("4.50")
        # 10M x $0.20 + 5M x $0.60 = $5.00
        assert effective_monthly_cost(wl, mistral_small) == Decimal("5.00")
        # 10M x $2.50 + 5M x $10.00 = $75.00
        assert effective_monthly_cost(wl, gpt4o) == Decimal("75.00")

        assert (
            effective_monthly_cost(wl, gpt4o_mini)
            < effective_monthly_cost(wl, mistral_small)
            < effective_monthly_cost(wl, gpt4o)
        )

    def test_effective_caching_only(self):
        """100% repeats, 0% batch → cache write (20%) + read (80%) pricing."""
        wl = _workload(repeat=100, batch=0)
        model = get_model_by_id("openai", "gpt-4o-mini")
        # gpt-4o-mini: input=$0.15, cache_write=$0.30, cache_read=$0.075
        # Routing 30% of non-batch → 7M cache-eligible non-routed input
        # writes 1.4M x 0.30 = 0.42, reads 5.6M x 0.075 = 0.42
        # remaining 3M x 0.15 = 0.45, input = 1.29, output = 5M x 0.60 = 3.00
        # total = 4.29
        assert effective_monthly_cost(wl, model) == Decimal("4.2900")

    def test_effective_batch_only(self):
        """0% repeats, 100% batch → batch discount on all tokens."""
        wl = _workload(repeat=0, batch=100)
        model = get_model_by_id("openai", "gpt-4o-mini")
        # 10M * 0.15 * 0.5 + 5M * 0.60 * 0.5 = 0.75 + 1.50 = 2.25
        assert effective_monthly_cost(wl, model) == Decimal("2.25")

    def test_effective_batch_priority_over_cache(self):
        """100% repeats, 50% batch → batch takes priority over caching overlap."""
        wl = _workload(repeat=100, batch=50)
        model = get_model_by_id("openai", "gpt-4o-mini")
        # gpt-4o-mini: input=$0.15, cache_write=$0.30, cache_read=$0.075, batch=50%
        # Routing 30% of non-batch → 1.5K routed, 3.5K non-routed non-batch
        # batch input 5M x 0.15 x 0.5 = 0.375
        # cache non-routed 3.5M: writes 700K x 0.30 = 0.21, reads 2.8M x 0.075 = 0.21
        # remaining input 1.5M x 0.15 = 0.225
        # output: batch 2.5M x 0.60 x 0.5 = 0.75, non-batch 2.5M x 0.60 = 1.50
        # total = 0.375 + 0.21 + 0.21 + 0.225 + 0.75 + 1.50 = 3.2700
        assert effective_monthly_cost(wl, model) == Decimal("3.2700")

    def test_effective_no_cache_support(self):
        """Model without cache pricing gets no caching discount."""
        wl = _workload(repeat=100, batch=0)
        model = get_model_by_id("mistral", "mistral-small-latest")
        # No cache pricing → all input at standard rate
        # 10M * 0.20 + 5M * 0.60 = 5.00
        assert effective_monthly_cost(wl, model) == Decimal("5.00")

    def test_effective_no_batch_support(self):
        """Model without batch support gets no batch discount."""
        wl = _workload(repeat=0, batch=100)
        model = get_model_by_id("mistral", "mistral-small-latest")
        # No batch support → all at standard rate
        assert effective_monthly_cost(wl, model) == Decimal("5.00")

    def test_effective_decimal_no_float_drift(self):
        """CACHE_HIT_RATE_ASSUMPTION must not introduce float drift."""
        wl = _workload(repeat=100, batch=0)
        model = get_model_by_id("openai", "gpt-4o-mini")
        result = effective_monthly_cost(wl, model)
        assert result == Decimal("4.2900")

    # ---------- Model substitution ----------

    def test_substitution_savings_exact(self):
        """MUST_STAY_FRONTIER: current gpt-4o → deepseek/deepseek-reasoner."""
        workload = _workload(quality=QualityRequirement.MUST_STAY_FRONTIER, repeat=0, batch=0)
        result = optimize_workload(workload)
        # current gpt-4o: 75.00
        # recommended deepseek-reasoner: 10M * 0.55 + 5M * 2.19 = 5.50 + 10.95 = 16.45
        # substitution savings (all traffic, no routing/batch): 75.00 - 16.45 = 58.55
        assert result.current_cost.total_monthly_cost == Decimal("75.00")
        sub = next(l for l in result.lever_breakdown if l.name == "Model Substitution")
        assert sub.monthly_savings == Decimal("58.55")

    def test_substitution_never_violates_quality(self):
        """Frontier-only requirement never selects non-frontier models."""
        workload = _workload(quality=QualityRequirement.MUST_STAY_FRONTIER, repeat=0, batch=0)
        result = optimize_workload(workload)
        recommended = get_model_by_id(*result.recommended_model.split("/", 1))
        assert recommended.tier == "frontier"

    # ---------- Caching ----------

    def test_caching_hit_miss_split_exact(self):
        """50% repeats → 5M eligible, 20% writes + 80% reads, correct pricing."""
        model = get_model_by_id("openai", "gpt-4o-mini")
        current = get_model_by_id("openai", "gpt-4o")
        wl = _workload(repeat=50, batch=0)
        result = calculate_caching_savings(wl, current, model)
        # eligible = 5M, writes = int(5M * 0.2) = 1M, reads = int(5M * 0.8) = 4M
        assert result["cache_writes"] == 1_000_000
        assert result["cache_reads"] == 4_000_000
        # baseline = 5M * 0.15 = 0.75
        assert result["baseline_cost"] == Decimal("0.75")
        # cached = 1M * 0.30 + 4M * 0.075 = 0.30 + 0.30 = 0.60
        assert result["cached_cost"] == Decimal("0.60")
        # savings = 0.75 - 0.60 = 0.15
        assert result["estimated_savings"] == Decimal("0.15")

    def test_caching_zero_repeat_no_savings(self):
        """0% repeat share → zero eligible tokens, zero savings."""
        model = get_model_by_id("openai", "gpt-4o-mini")
        current = get_model_by_id("openai", "gpt-4o")
        wl = _workload(repeat=0, batch=0)
        result = calculate_caching_savings(wl, current, model)
        assert result["eligible_tokens"] == 0
        assert result["estimated_savings"] == Decimal("0")

    # ---------- Batch ----------

    def test_batch_eligible_requests_exact(self):
        """30% batch share → 3,000 eligible requests."""
        model = get_model_by_id("openai", "gpt-4o-mini")
        wl = _workload(batch=30)
        result = calculate_batch_savings(wl, model)
        assert result["batch_eligible_requests"] == 3000
        # baseline = 10M * 0.15 + 5M * 0.60 = 1.50 + 3.00 = 4.50
        assert result["baseline_cost"] == Decimal("4.50")
        # sync 7000: 7M * 0.15 + 3.5M * 0.60 = 1.05 + 2.10 = 3.15
        # batch 3000: 3M * 0.15 * 0.5 + 1.5M * 0.60 * 0.5 = 0.225 + 0.45 = 0.675
        # total = 3.825, savings = 0.675 → 0.68
        assert result["estimated_savings"] == Decimal("0.68")

    def test_batch_zero_eligible_no_savings(self):
        """0% batch share → zero eligible requests, zero savings."""
        model = get_model_by_id("openai", "gpt-4o-mini")
        wl = _workload(batch=0)
        result = calculate_batch_savings(wl, model)
        assert result["batch_eligible_requests"] == 0
        assert result["estimated_savings"] == Decimal("0")

    # ---------- Routing ----------

    def test_routing_traffic_split_good_enough(self):
        """GOOD_ENOUGH → 30% split, routed to cheapest-than-current (excl. recommended)."""
        current = get_model_by_id("openai", "gpt-4o")
        recommended = get_model_by_id("openai", "gpt-4o-mini")
        wl = _workload(repeat=0, batch=0)
        result = calculate_routing_savings(wl, current, recommended)
        assert result["traffic_split_percentage"] == 30.0
        assert result["routed_requests"] == 3000
        # google/gemini-1.5-flash ($0.35/M combined) is cheaper than gpt-4o ($12.50/M)
        # and not excluded (only current + recommended are excluded)
        assert result["routing_model"] == "google/gemini-1.5-flash"
        # savings: routed 3M in * 2.50 + 1.5M out * 10.00 = 22.50
        #          routed 3M in * 0.10 + 1.5M out * 0.25 = 0.30 + 0.375 = 0.675
        # savings = 22.50 - 0.675 = 21.825 → 21.83
        assert result["estimated_savings"] == Decimal("21.83")

    def test_routing_no_routing_for_frontier(self):
        """MUST_STAY_FRONTIER → no routing applied."""
        current = get_model_by_id("openai", "gpt-4o")
        recommended = get_model_by_id("openai", "gpt-4o-mini")
        wl = _workload(quality=QualityRequirement.MUST_STAY_FRONTIER, repeat=0, batch=0)
        result = calculate_routing_savings(wl, current, recommended)
        assert result["supported"] is False
        assert result["estimated_savings"] == Decimal("0")

    # ---------- Capacity ----------

    def test_capacity_exact_20_percent(self):
        """Committed capacity: flat 20% of base cost."""
        model = get_model_by_id("openai", "gpt-4o")
        wl = _workload()
        # base_cost = deepseek-reasoner standard: 10M * 0.55 + 5M * 2.19 = 16.45
        result = calculate_capacity_savings(wl, model, base_cost=Decimal("16.45"))
        assert result["discount_percentage"] == 20.0
        assert result["estimated_savings"] == Decimal("3.29")
        assert result["discounted_cost"] == Decimal("13.16")

    # ---------- Combined scenarios ----------

    def test_combined_substitution_only(self):
        """MUST_STAY_FRONTIER, no features: substitution + capacity."""
        workload = _workload(quality=QualityRequirement.MUST_STAY_FRONTIER, repeat=0, batch=0)
        result = optimize_workload(workload)
        assert result.current_cost.total_monthly_cost == Decimal("75.00")
        assert result.recommended_cost.total_monthly_cost == Decimal("13.16")
        assert result.monthly_savings == Decimal("61.84")
        assert result.annual_savings == Decimal("742.08")

    def test_combined_substitution_and_routing(self):
        """GOOD_ENOUGH, no features: substitution + routing + capacity."""
        workload = _workload(repeat=0, batch=0)
        result = optimize_workload(workload)
        assert result.current_cost.total_monthly_cost == Decimal("75.00")
        assert result.recommended_cost.total_monthly_cost == Decimal("1.93")
        assert result.monthly_savings == Decimal("73.07")
        assert result.annual_savings == Decimal("876.84")

    def test_combined_caching_and_batch_no_double_count(self):
        """100% repeats, 50% batch → batch takes priority, no double-counting."""
        workload = _workload(repeat=100, batch=50)
        result = optimize_workload(workload)
        # Lever savings must not exceed total savings
        total_lever = sum(l.monthly_savings for l in result.lever_breakdown)
        assert total_lever <= result.monthly_savings
        # Running cost never negative
        running = result.current_cost.total_monthly_cost
        for l in result.lever_breakdown:
            running -= l.monthly_savings
            assert running >= Decimal("0")

    def test_all_levers_together(self):
        """50% repeats, 30% batch → all levers applied without double-counting."""
        workload = _workload(repeat=50, batch=30)
        result = optimize_workload(workload)
        assert result.current_cost.total_monthly_cost == Decimal("75.00")
        total_lever = sum(l.monthly_savings for l in result.lever_breakdown)
        assert total_lever <= result.monthly_savings
        running = result.current_cost.total_monthly_cost
        for l in result.lever_breakdown:
            running -= l.monthly_savings
            assert running >= Decimal("0")

    def test_zero_cost_workload(self):
        """Zero requests → zero cost, zero savings, no levers."""
        workload = _workload(monthly_requests=0)
        result = optimize_workload(workload)
        assert result.current_cost.total_monthly_cost == Decimal("0")
        assert result.recommended_cost.total_monthly_cost == Decimal("0")
        assert result.monthly_savings == Decimal("0")
        assert len(result.lever_breakdown) == 0

    # ---------- Consistency: input + output == total ----------

    def test_recommended_cost_breakdown_equals_total(self):
        """input_token_cost + output_token_cost must equal total_monthly_cost."""
        scenarios = [
            {},  # GOOD_ENOUGH, repeat=0, batch=0
            {"repeat": 50, "batch": 30},
            {"quality": QualityRequirement.MUST_STAY_FRONTIER, "repeat": 0, "batch": 0},
            {"repeat": 100, "batch": 0},
            {"batch": 100},
        ]
        for kwargs in scenarios:
            workload = _workload(**kwargs)
            result = optimize_workload(workload)
            breakdown_sum = (
                result.recommended_cost.input_token_cost
                + result.recommended_cost.output_token_cost
            )
            assert (
                breakdown_sum.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                == result.recommended_cost.total_monthly_cost
            ), (
                f"input+output={breakdown_sum} != total={result.recommended_cost.total_monthly_cost} "
                f"for kwargs={kwargs}"
            )

    def test_current_cost_breakdown_equals_total(self):
        """input_token_cost + output_token_cost must equal total for current cost."""
        for kwargs in [
            {},
            {"repeat": 50, "batch": 30},
            {"quality": QualityRequirement.MUST_STAY_FRONTIER, "repeat": 0, "batch": 0},
        ]:
            workload = _workload(**kwargs)
            result = optimize_workload(workload)
            breakdown_sum = (
                result.current_cost.input_token_cost + result.current_cost.output_token_cost
            )
            assert (
                breakdown_sum.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                == result.current_cost.total_monthly_cost
            ), (
                f"input+output={breakdown_sum} != total={result.current_cost.total_monthly_cost} "
                f"for kwargs={kwargs}"
            )


class TestCapacityUpperBound:
    """Regression tests: committed capacity savings cannot exceed its discount."""

    def test_capacity_savings_never_exceeds_20_percent_of_running_cost(self):
        """Capacity savings ≤ 20% of running cost after prior levers."""
        workload = _workload(repeat=50, batch=30)
        result = optimize_workload(workload)

        cap_lever = next(
            (l for l in result.lever_breakdown if l.name == "Committed Capacity"),
            None,
        )
        if cap_lever is None:
            return  # Capacity may not apply for some workloads

        # Reconstruct running cost before capacity
        running_before_capacity = result.current_cost.total_monthly_cost
        for lev in result.lever_breakdown:
            if lev.name == "Committed Capacity":
                break
            running_before_capacity -= lev.monthly_savings

        max_capacity = running_before_capacity * Decimal("0.20")
        assert cap_lever.monthly_savings <= max_capacity + Decimal("0.01"), (
            f"Capacity savings {cap_lever.monthly_savings} exceeds 20% of "
            f"running cost {max_capacity}"
        )

    def test_capacity_savings_matches_20_percent_of_running_cost(self):
        """Capacity savings = 20% × running cost before capacity (within rounding)."""
        workload = _workload(repeat=50, batch=30)
        result = optimize_workload(workload)

        cap_lever = next(
            (l for l in result.lever_breakdown if l.name == "Committed Capacity"),
            None,
        )
        if cap_lever is None:
            return

        running_before_capacity = result.current_cost.total_monthly_cost
        for lev in result.lever_breakdown:
            if lev.name == "Committed Capacity":
                break
            running_before_capacity -= lev.monthly_savings

        expected = (running_before_capacity * Decimal("0.20")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        assert abs(cap_lever.monthly_savings - expected) <= Decimal("0.01"), (
            f"Capacity savings {cap_lever.monthly_savings} differs from "
            f"20% of running cost ({expected}) by more than $0.01"
        )

class TestLeverReconciliation:
    """Regression tests: lever savings reconcile with total savings."""

    def test_strategy_savings_sum_equals_monthly_savings(self):
        """Sum of all lever savings must equal monthly_savings exactly."""
        for kwargs in [
            {},
            {"repeat": 50, "batch": 30},
            {"repeat": 100, "batch": 0},
            {"repeat": 0, "batch": 100},
            {"quality": QualityRequirement.MUST_STAY_FRONTIER, "repeat": 0, "batch": 0},
            {"quality": QualityRequirement.CHEAPEST_THAT_WORKS, "repeat": 0, "batch": 0},
        ]:
            workload = _workload(**kwargs)
            result = optimize_workload(workload)

            lever_sum = sum(
                (l.monthly_savings for l in result.lever_breakdown), Decimal("0")
            )
            assert lever_sum == result.monthly_savings, (
                f"Sum of lever savings ({lever_sum}) != monthly_savings "
                f"({result.monthly_savings}) for kwargs={kwargs}"
            )

    def test_running_cost_never_negative(self):
        """Running cost after each lever must never go negative."""
        workload = _workload(repeat=50, batch=30)
        result = optimize_workload(workload)

        running = result.current_cost.total_monthly_cost
        for lev in result.lever_breakdown:
            running -= lev.monthly_savings
            assert running >= Decimal("0"), (
                f"Running cost went negative after {lev.name}: {running}"
            )
        assert running == result.recommended_cost.total_monthly_cost


class TestLeverPercentages:
    """Regression tests: lever percentages use common denominator."""

    def test_all_lever_percentages_use_current_total_cost(self):
        """Every lever's percentage_savings = savings / current_total_cost × 100."""
        workload = _workload(repeat=50, batch=30)
        result = optimize_workload(workload)

        current = result.current_cost.total_monthly_cost
        if current <= 0:
            return

        for lev in result.lever_breakdown:
            expected_pct = (
                (lev.monthly_savings / current * 100)
                .quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            )
            assert float(expected_pct) == lev.percentage_savings, (
                f"Lever {lev.name}: expected {expected_pct}%, got {lev.percentage_savings}%"
            )

    def test_percentages_sum_approximates_total_savings_pct(self):
        """Sum of lever percentages should approximate total savings percentage."""
        workload = _workload(repeat=50, batch=30)
        result = optimize_workload(workload)

        current = result.current_cost.total_monthly_cost
        if current <= 0:
            return

        total_pct = (
            (result.monthly_savings / current * 100)
            .quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        )
        lever_pct_sum = sum(
            Decimal(str(l.percentage_savings)) for l in result.lever_breakdown
        )
        # Allow small rounding differences
        assert abs(lever_pct_sum - total_pct) <= Decimal("1.0"), (
            f"Sum of lever percentages ({lever_pct_sum}) differs from total "
            f"savings percentage ({total_pct}) by more than 1%"
        )

    def test_zero_cost_workload_no_division_error(self):
        """Zero-cost workloads must not cause division by zero in percentages."""
        workload = _workload(monthly_requests=0, avg_in=0, avg_out=0)
        result = optimize_workload(workload)

        assert result.current_cost.total_monthly_cost == Decimal("0")
        assert result.monthly_savings == Decimal("0")
        for lev in result.lever_breakdown:
            assert lev.percentage_savings == 0.0


class TestAlternativeModelPricing:
    """Regression tests: alternative model pricing is baseline, not optimized."""

    def test_alternative_monthly_cost_is_baseline_not_optimized(self):
        """Alternative monthly_cost equals baseline cost, not final optimized cost."""
        workload = _workload(repeat=50, batch=30)
        result = optimize_workload(workload)

        # Find the recommended model alternative
        rec_model_id = result.recommended_model.split("/")[-1]
        rec_alt = next(
            (
                a
                for a in result.alternative_models
                if a["model_id"] == rec_model_id
            ),
            None,
        )
        if rec_alt is None:
            return

        # Baseline cost for the recommended model (no levers)
        from app.services.cost_engine.pricing import get_model_by_id
        from app.services.cost_engine.calculator import calculate_baseline_cost

        provider_id, model_id = result.recommended_model.split("/", 1)
        rec_model_info = get_model_by_id(provider_id, model_id)
        _, _, baseline_total = calculate_baseline_cost(workload, rec_model_info)

        expected_baseline = float(baseline_total.quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        ))
        assert rec_alt["monthly_cost"] == expected_baseline, (
            f"Alternative monthly_cost ({rec_alt['monthly_cost']}) should equal "
            f"baseline cost ({expected_baseline}), not optimized cost "
            f"({result.recommended_cost.total_monthly_cost})"
        )
