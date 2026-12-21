# LLM Daily Spending Protection Tests
import asyncio
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from unittest.mock import patch

import pytest

from app.services.llm_spending import LLMSpendingTracker, LLMBudgetExceededError


def _make_tracker(max_daily: float = 5.0) -> LLMSpendingTracker:
    tracker = LLMSpendingTracker()
    tracker.max_daily_cost_usd = max_daily
    # _last_reset is already set to next midnight in the future,
    # so _maybe_reset_daily() won't trigger on property access
    return tracker


def _set_spent(tracker: LLMSpendingTracker, amount: float) -> None:
    """Directly set spent amount for testing (bypasses property reset)."""
    tracker._daily_spent_usd = amount


@pytest.mark.asyncio
async def test_normal_spending_within_budget():
    """Normal spending under the daily budget should succeed."""
    tracker = _make_tracker(max_daily=5.0)
    estimated = tracker.estimate_cost_usd(1000, 500, 2.50, 10.00)
    assert estimated > 0
    await tracker.check_budget(estimated)
    await tracker.reserve(estimated)
    await tracker.release_reservation(estimated)
    await tracker.charge(estimated)
    status = await tracker.get_status()
    assert status["spent_today_usd"] == estimated
    assert status["remaining_budget_usd"] == 5.0 - estimated
    assert not status["is_budget_exhausted"]


@pytest.mark.asyncio
async def test_budget_exhaustion_blocks_requests():
    """Requests that would exceed the remaining budget should be blocked."""
    tracker = _make_tracker(max_daily=5.0)
    # Spend almost the entire budget directly
    _set_spent(tracker, 4.99)
    remaining = tracker.remaining_budget_usd  # ~0.01

    # A request costing more than remaining should be blocked
    expensive = 1.0
    with pytest.raises(LLMBudgetExceededError) as exc_info:
        await tracker.check_budget(expensive)
    assert "Daily LLM budget exhausted" in str(exc_info.value)
    assert tracker._blocked_count == 1


@pytest.mark.asyncio
async def test_request_exceeding_full_daily_limit():
    """A single request costing more than the full daily limit should be blocked."""
    tracker = _make_tracker(max_daily=5.0)
    with pytest.raises(LLMBudgetExceededError):
        await tracker.check_budget(10.0)  # More than the $5 daily limit


@pytest.mark.asyncio
async def test_zero_cost_request_always_allowed():
    """Zero-cost requests should always be allowed even when budget is exhausted."""
    tracker = _make_tracker(max_daily=5.0)
    _set_spent(tracker, 5.0)  # Budget fully spent
    # Zero cost should not raise
    await tracker.check_budget(0.0)
    assert tracker._blocked_count == 0


@pytest.mark.asyncio
async def test_concurrent_requests_serialize_budget():
    """Concurrent requests should not double-reserve the same budget."""
    tracker = _make_tracker(max_daily=5.0)
    cost_each = 2.0  # Each request costs $2

    # Reserve $2 for first request
    await tracker.check_budget(cost_each)
    await tracker.reserve(cost_each)

    # Second concurrent request should see $3 remaining ($5 - $2 reserved)
    # A $2 request should still fit
    await tracker.check_budget(cost_each)
    await tracker.reserve(cost_each)

    # Third request should be blocked ($1 remaining, needs $2)
    with pytest.raises(LLMBudgetExceededError):
        await tracker.check_budget(cost_each)

    # Release both reservations
    await tracker.release_reservation(cost_each)
    await tracker.release_reservation(cost_each)

    # Now a $2 request should fit again
    await tracker.check_budget(cost_each)


@pytest.mark.asyncio
async def test_daily_reset():
    """Spending should reset at the start of a new day."""
    tracker = _make_tracker(max_daily=5.0)
    _set_spent(tracker, 3.0)
    tracker._request_count = 5
    assert tracker.spent_today_usd == 3.0

    # Simulate a new day by moving last_reset to yesterday
    yesterday = datetime.now(timezone.utc) - timedelta(days=1)
    tracker._last_reset = yesterday

    # Access a property to trigger reset
    _ = tracker.remaining_budget_usd

    # Should be fully reset
    assert tracker.spent_today_usd == 0.0
    assert tracker._request_count == 0
    assert tracker.remaining_budget_usd == 5.0


@pytest.mark.asyncio
async def test_failed_request_releases_reservation():
    """A failed request should release its budget reservation."""
    tracker = _make_tracker(max_daily=5.0)
    cost = 1.0

    await tracker.check_budget(cost)
    await tracker.reserve(cost)
    assert tracker.reserved_today_usd == 1.0

    # Simulate failure - release reservation without charging
    await tracker.release_reservation(cost)
    assert tracker.reserved_today_usd == 0.0
    assert tracker.spent_today_usd == 0.0  # Nothing charged


@pytest.mark.asyncio
async def test_remaining_budget_after_spending():
    """Remaining budget should decrease as spending occurs."""
    tracker = _make_tracker(max_daily=5.0)
    assert tracker.remaining_budget_usd == 5.0

    await tracker.check_budget(1.5)
    await tracker.reserve(1.5)
    await tracker.release_reservation(1.5)
    await tracker.charge(1.5)

    assert tracker.spent_today_usd == 1.5
    assert tracker.remaining_budget_usd == 3.5


@pytest.mark.asyncio
async def test_estimate_cost_calculation():
    """Cost estimation should use correct per-million-token pricing."""
    tracker = _make_tracker()
    # 1M input tokens at $2.50/M + 500K output at $10.00/M
    cost = tracker.estimate_cost_usd(1_000_000, 500_000, 2.50, 10.00)
    assert cost == 2.50 + 5.00  # $7.50

    # Zero tokens = zero cost
    cost = tracker.estimate_cost_usd(0, 0, 2.50, 10.00)
    assert cost == 0.0

    # None pricing = treated as 0
    cost = tracker.estimate_cost_usd(1_000_000, 500_000, None, None)
    assert cost == 0.0


@pytest.mark.asyncio
async def test_budget_exhausted_property():
    """is_budget_exhausted should be True when remaining is zero."""
    tracker = _make_tracker(max_daily=5.0)
    _set_spent(tracker, 5.0)
    assert tracker.is_budget_exhausted

    _set_spent(tracker, 4.99)
    assert not tracker.is_budget_exhausted


@pytest.mark.asyncio
async def test_get_status_returns_expected_fields():
    """get_status should return all expected monitoring fields."""
    tracker = _make_tracker(max_daily=5.0)
    await tracker.check_budget(1.0)
    await tracker.reserve(1.0)
    status = await tracker.get_status()

    assert "max_daily_cost_usd" in status
    assert "spent_today_usd" in status
    assert "reserved_today_usd" in status
    assert "remaining_budget_usd" in status
    assert "is_budget_exhausted" in status
    assert "request_count_today" in status
    assert "blocked_count_today" in status
    assert "reset_timezone" in status
    assert "tracking_method" in status
    assert status["tracking_method"] == "estimated"
    assert status["max_daily_cost_usd"] == 5.0
    assert status["reserved_today_usd"] == 1.0
