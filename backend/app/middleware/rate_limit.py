# Per-IP sliding window rate limiting middleware
import time
from collections import defaultdict
from typing import Callable, Optional

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import JSONResponse

from app.core.config import settings


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Middleware that enforces a per-IP sliding-window request rate limit.

    Tracks request timestamps per client IP address. When the number of
    requests within the configured window exceeds `RATE_LIMIT_REQUESTS`,
    returns HTTP 429 with a `Retry-After` header.
    """

    def __init__(
        self,
        app: Callable,
        requests_per_window: Optional[int] = None,
        window_seconds: Optional[int] = None,
    ) -> None:
        super().__init__(app)
        self.requests_per_window = (
            requests_per_window if requests_per_window is not None
            else settings.RATE_LIMIT_REQUESTS
        )
        self.window_seconds = (
            window_seconds if window_seconds is not None
            else settings.RATE_LIMIT_WINDOW_SECONDS
        )
        self._requests: dict[str, list[float]] = defaultdict(list)

    def _get_client_ip(self, request: Request) -> str:
        """Extract the client IP, preferring X-Forwarded-For when present."""
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
        client = request.client
        return client.host if client else "unknown"

    def _clean_old_entries(self, ip: str, now: float) -> None:
        """Remove timestamps older than the current window for the given IP."""
        cutoff = now - self.window_seconds
        self._requests[ip] = [t for t in self._requests[ip] if t > cutoff]

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        ip = self._get_client_ip(request)
        now = time.time()

        self._clean_old_entries(ip, now)

        if len(self._requests[ip]) >= self.requests_per_window:
            oldest = self._requests[ip][0] if self._requests[ip] else now
            retry_after = max(1, int(oldest + self.window_seconds - now))
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Please try again later."},
                headers={"Retry-After": str(retry_after)},
            )

        self._requests[ip].append(now)
        return await call_next(request)
