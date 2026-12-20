# Tests for per-IP rate limiting middleware
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.middleware.rate_limit import RateLimitMiddleware


def _make_app(requests_per_window: int = 3, window_seconds: int = 60) -> FastAPI:
    app = FastAPI()
    app.add_middleware(RateLimitMiddleware, requests_per_window=requests_per_window, window_seconds=window_seconds)

    @app.get("/test")
    async def test_endpoint():
        return {"message": "ok"}

    return app


def test_rate_limit_allows_requests_under_limit():
    """Requests below the per-IP limit should return 200."""
    app = _make_app(requests_per_window=3, window_seconds=60)
    client = TestClient(app)

    for _ in range(3):
        response = client.get("/test")
        assert response.status_code == 200
        assert response.json() == {"message": "ok"}


def test_rate_limit_rejects_requests_over_limit():
    """Requests exceeding the per-IP limit should return 429."""
    app = _make_app(requests_per_window=3, window_seconds=60)
    client = TestClient(app)

    for _ in range(3):
        assert client.get("/test").status_code == 200

    response = client.get("/test")
    assert response.status_code == 429
    assert response.json()["detail"] == "Rate limit exceeded. Please try again later."


def test_rate_limit_includes_retry_after_header():
    """429 responses should include a Retry-After header."""
    app = _make_app(requests_per_window=3, window_seconds=60)
    client = TestClient(app)

    for _ in range(3):
        client.get("/test")

    response = client.get("/test")
    assert response.status_code == 429
    assert "retry-after" in response.headers
    retry_after = int(response.headers["retry-after"])
    assert retry_after >= 1


def test_rate_limit_tracks_ips_separately():
    """Different client IPs should have independent rate limits."""
    app = _make_app(requests_per_window=2, window_seconds=60)
    client = TestClient(app)

    # IP A uses up its limit
    assert client.get("/test", headers={"x-forwarded-for": "1.2.3.4"}).status_code == 200
    assert client.get("/test", headers={"x-forwarded-for": "1.2.3.4"}).status_code == 200
    assert client.get("/test", headers={"x-forwarded-for": "1.2.3.4"}).status_code == 429

    # IP B should still be allowed (different IP)
    assert client.get("/test", headers={"x-forwarded-for": "5.6.7.8"}).status_code == 200


def test_rate_limit_uses_x_forwarded_for():
    """X-Forwarded-For header should be used for IP extraction."""
    app = _make_app(requests_per_window=1, window_seconds=60)
    client = TestClient(app)

    assert client.get("/test", headers={"x-forwarded-for": "10.0.0.1"}).status_code == 200
    assert client.get("/test", headers={"x-forwarded-for": "10.0.0.1"}).status_code == 429


def test_rate_limit_does_not_affect_health_endpoint_middleware_registered():
    """Middleware should be registered on the app without breaking startup."""
    from app.main import app
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["message"] == "TokenWise API"
