# LLM Daily Spending Protection
#
# Tracks estimated LLM API spending against a daily budget to prevent
# unexpected cost overruns during AI workload extraction.
#
# Tracking method: ESTIMATED costs. Before each LLM request, the estimated
# cost is computed from the configured model's pricing (input + output tokens
# based on the max_tokens limit) and reserved against the daily budget. After
# the request completes, the reservation is released and the actual estimated
# cost (based on tokens returned in the response) is charged. If the response
# does not include token usage, the pre-reserved estimate is charged in full.
#
# This is a best-effort protection mechanism. It does NOT guarantee an absolute
# spending cap because:
#   - Provider billing may differ from estimates (different pricing, rounding,
#     tokenization differences).
#   - Retries and delayed usage reporting can cause temporary overspend.
#   - Tracking is in-memory and resets on service restart.
#
# Daily reset: Midnight UTC. The spending tracker resets all counters at the
# start of each UTC day.
#
# Concurrency: An asyncio lock serializes budget checks and reservations so
# concurrent requests cannot simultaneously reserve the same budget.

import asyncio
import logging
import time
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any

try:
    from zoneinfo import ZoneInfo
except ImportError:
    from backports.zoneinfo import ZoneInfo  # type: ignore

from app.core.config import settings

logger = logging.getLogger(__name__)


class LLMBudgetExceededError(Exception):
    """Raised when a request would exceed the remaining daily LLM budget."""


class LLMSpendingTracker:
    """
    Tracks daily LLM API spending against a configured budget.

    Uses estimated costs (not provider-reported costs) because provider
    usage reporting may be delayed. Estimates are computed from the model's
    per-million-token pricing and the request's max_tokens setting.
    """

    def __init__(self) -> None:
        self.max_daily_cost_usd: float = settings.MAX_DAILY_LLM_COST_USD
        self._daily_spent_usd: float = 0.0
        self._reserved_usd: float = 0.0
        self._last_reset: datetime = self._next_midnight_local()
        self._lock = asyncio.Lock()
        self._request_count: int = 0
        self._blocked_count: int = 0

    def _next_midnight_local(self) -> datetime:
        """Return the next midnight in the configured timezone."""
        tz = ZoneInfo(settings.LLM_SPENDING_TIMEZONE)
        now = datetime.now(tz)
        tomorrow = (now + timedelta(days=1)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        return tomorrow

    def _maybe_reset_daily(self) -> None:
        """Reset spending counters if a new day has begun in the configured timezone."""
        tz = ZoneInfo(settings.LLM_SPENDING_TIMEZONE)
        now = datetime.now(tz)
        if now >= self._last_reset:
            logger.info(
                "Resetting daily LLM spending tracker (%s). "
                "Previous day spent: $%.4f, requests: %d, blocked: %d",
                settings.LLM_SPENDING_TIMEZONE,
                self._daily_spent_usd,
                self._request_count,
                self._blocked_count,
            )
            self._daily_spent_usd = 0.0
            self._reserved_usd = 0.0
            self._request_count = 0
            self._blocked_count = 0
            self._last_reset = self._next_midnight_local()

    @property
    def remaining_budget_usd(self) -> float:
        """Return the remaining budget for the current day."""
        self._maybe_reset_daily()
        return max(0.0, self.max_daily_cost_usd - self._daily_spent_usd - self._reserved_usd)

    @property
    def spent_today_usd(self) -> float:
        """Return the amount spent today (UTC)."""
        self._maybe_reset_daily()
        return self._daily_spent_usd

    @property
    def reserved_today_usd(self) -> float:
        """Return the amount currently reserved (in-flight requests)."""
        self._maybe_reset_daily()
        return self._reserved_usd

    @property
    def is_budget_exhausted(self) -> bool:
        """Return True if the remaining budget is zero or negative."""
        return self.remaining_budget_usd <= 0.0

    def estimate_cost_usd(
        self,
        input_tokens: int,
        output_tokens: int,
        input_price_per_million: Optional[float],
        output_price_per_million: Optional[float],
    ) -> float:
        """Estimate the USD cost for a given token count and pricing."""
        in_price = input_price_per_million or 0.0
        out_price = output_price_per_million or 0.0
        cost = (input_tokens / 1_000_000.0) * in_price + (output_tokens / 1_000_000.0) * out_price
        return round(cost, 6)

    async def check_budget(
        self,
        estimated_cost_usd: float,
    ) -> None:
        """
        Check whether a request with the given estimated cost can proceed.

        Raises LLMBudgetExceededError if the estimated cost would exceed the
        remaining daily budget (after accounting for current reservations).
        """
        async with self._lock:
            self._maybe_reset_daily()
            if estimated_cost_usd <= 0:
                return
            available = self.remaining_budget_usd
            if available <= 0 or estimated_cost_usd > available:
                self._blocked_count += 1
                raise LLMBudgetExceededError(
                    f"Daily LLM budget exhausted. "
                    f"Remaining: ${self.remaining_budget_usd:.4f}, "
                    f"requested: ${estimated_cost_usd:.4f}, "
                    f"daily limit: ${self.max_daily_cost_usd:.2f}. "
                    f"Budget resets at midnight UTC."
                )

    async def reserve(self, estimated_cost_usd: float) -> None:
        """
        Reserve budget for an in-flight request.

        Must be called after check_budget passes. Adds the estimated cost to
        the reserved counter so concurrent requests see the reduced budget.
        """
        async with self._lock:
            self._maybe_reset_daily()
            self._reserved_usd += estimated_cost_usd

    async def release_reservation(self, estimated_cost_usd: float) -> None:
        """Release a previously reserved amount (e.g., on request failure)."""
        async with self._lock:
            self._maybe_reset_daily()
            self._reserved_usd = max(0.0, self._reserved_usd - estimated_cost_usd)

    async def charge(self, actual_cost_usd: float) -> None:
        """
        Charge the actual cost of a completed request.

        Releases any remaining reservation and adds the actual cost to spent.
        """
        async with self._lock:
            self._maybe_reset_daily()
            self._request_count += 1
            self._daily_spent_usd += actual_cost_usd
            # The reservation already accounts for the estimate; we replace
            # it with the actual charge. The difference between reserved and
            # actual is implicitly released by zeroing the reservation below.
            # Since reserved already includes the estimate, we subtract the
            # estimate and add the actual cost net.
            # Simpler: just add actual to spent and reset reserved for this
            # request's portion (handled by release_reservation separately).
            # Here we only add actual cost; release_reservation handles the
            # estimate removal.
            self._daily_spent_usd = round(self._daily_spent_usd, 6)

    async def get_status(self) -> Dict[str, Any]:
        """Return current spending status for monitoring/debugging."""
        async with self._lock:
            self._maybe_reset_daily()
            return {
                "max_daily_cost_usd": self.max_daily_cost_usd,
                "spent_today_usd": round(self._daily_spent_usd, 4),
                "reserved_today_usd": round(self._reserved_usd, 4),
                "remaining_budget_usd": round(self.remaining_budget_usd, 4),
                "is_budget_exhausted": self.is_budget_exhausted,
                "request_count_today": self._request_count,
                "blocked_count_today": self._blocked_count,
                "reset_time_utc": self._last_reset.isoformat(),
                "tracking_method": "estimated",
                "reset_timezone": settings.LLM_SPENDING_TIMEZONE,
            }


# Singleton instance
_spending_tracker: Optional[LLMSpendingTracker] = None


def get_spending_tracker() -> LLMSpendingTracker:
    """Get or create the singleton spending tracker."""
    global _spending_tracker
    if _spending_tracker is None:
        _spending_tracker = LLMSpendingTracker()
    return _spending_tracker
