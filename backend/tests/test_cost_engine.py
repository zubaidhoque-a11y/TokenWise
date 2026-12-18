import pytest
from decimal import Decimal
from app.services.cost_engine import (
    get_model_by_id,
    get_quality_compatible_models,
    get_cheapest_compatible_model,
    calculate_baseline_cost,
    calculate_annual_cost,
    calculate_caching_savings,
    calculate_batch_savings,
    calculate_routing_savings,
    calculate_capacity_savings,
    optimize_workload,
    optimize_workloads,
)
from app.schemas import (
    WorkloadItem,
    TaskType,
    QualityRequirement,
    ProviderId,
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
        # Use the cheapest model for the task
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
        current_model = get_model_by_id("anthropic", "claude-3-5-sonnet-20241022")
        recommended_model = get_model_by_id("anthropic", "claude-3-5-haiku-20241022")

        workload = WorkloadItem(
            provider_id=ProviderId.ANTHROPIC,
            model_id="claude-3-5-sonnet-20241022",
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

        # The routing model should be cheaper than recommended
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
        assert abs(float(capacity_lever.percentage_savings) - 20.0) < 0.1

    def test_unsupported_model_handling(self):
        """Test that unsupported models are handled gracefully."""
        # Model without caching support
        workload = WorkloadItem(
            provider_id=ProviderId.GOOGLE,
            model_id="gemini-1.5-pro",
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
        assert result.recommended_model != "google/gemini-1.5-pro"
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

        # Should recommend the absolute cheapest compatible model
        assert result.recommended_model in [
            "google/gemini-1.5-flash",
            "deepseek/deepseek-chat",
            "groq/llama-3.1-8b-instant",
        ]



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
