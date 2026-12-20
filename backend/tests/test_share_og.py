# Tests for Phase 6 Part 3: Open Graph preview pages and images
from io import BytesIO
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from PIL import Image
from httpx import ASGITransport, AsyncClient

from app.main import app


def _mock_report(title: str = "Monthly AI Cost Optimization", monthly_savings: float = 100.0) -> MagicMock:
    report = MagicMock()
    report.title = title
    report.monthly_savings = monthly_savings
    report.public_share_token = "valid-token-123"
    report.is_public = True
    return report


@pytest.mark.asyncio
async def test_share_page_returns_html_with_og_metadata():
    """GET /share/{token} should return HTML with Open Graph meta tags."""
    report = _mock_report()

    with patch(
        "app.services.reports.get_report_by_public_token", return_value=report
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/share/valid-token-123")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    html = response.text

    # Open Graph tags
    assert 'property="og:type"' in html
    assert 'property="og:url"' in html
    assert 'property="og:title"' in html
    assert 'property="og:description"' in html
    assert 'property="og:image"' in html

    # Twitter tags
    assert 'name="twitter:card"' in html
    assert 'name="twitter:title"' in html
    assert 'name="twitter:description"' in html
    assert 'name="twitter:image"' in html

    # Report title appears in og:title
    assert report.title in html


@pytest.mark.asyncio
async def test_share_page_canonical_url():
    """og:url should point to the canonical /shared/:token frontend route."""
    report = _mock_report()

    with patch(
        "app.services.reports.get_report_by_public_token", return_value=report
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/share/valid-token-123")

    assert response.status_code == 200
    html = response.text
    assert 'og:url" content="http://localhost:5173/shared/valid-token-123"' in html


@pytest.mark.asyncio
async def test_share_page_twitter_card_large_image():
    """Twitter card should be summary_large_image."""
    report = _mock_report()

    with patch(
        "app.services.reports.get_report_by_public_token", return_value=report
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/share/valid-token-123")

    assert response.status_code == 200
    html = response.text
    assert 'twitter:card" content="summary_large_image"' in html


@pytest.mark.asyncio
async def test_share_page_invalid_token_returns_404():
    """GET /share/{token} should return 404 for invalid token."""
    with patch(
        "app.services.reports.get_report_by_public_token", return_value=None
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/share/invalid-token-12345")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_share_page_private_report_returns_404():
    """GET /share/{token} should return 404 for non-public reports."""
    with patch(
        "app.services.reports.get_report_by_public_token", return_value=None
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/share/00000000-0000-0000-0000-000000000000")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_share_page_excludes_private_fields():
    """Share page HTML should not expose internal IDs or workload_input."""
    report = _mock_report()
    report.id = "internal-db-id-123"
    report.workload_input = {"secret_prompt": "should-not-leak"}
    report.optimization_results = {"secret": "data"}

    with patch(
        "app.services.reports.get_report_by_public_token", return_value=report
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/share/valid-token-123")

    assert response.status_code == 200
    html = response.text

    # No internal database ID or private workload data
    assert "internal-db-id-123" not in html
    assert "should-not-leak" not in html
    assert "workload_input" not in html
    assert "optimization_results" not in html


@pytest.mark.asyncio
async def test_share_image_returns_png():
    """GET /share/{token}/image should return PNG with image/png content type."""
    report = _mock_report()

    with patch(
        "app.services.reports.get_report_by_public_token", return_value=report
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/share/valid-token-123/image")

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"

    # Verify valid PNG bytes and dimensions
    img = Image.open(BytesIO(response.content))
    assert img.format == "PNG"
    assert img.size == (1200, 630)
    assert img.mode == "RGB"


@pytest.mark.asyncio
async def test_share_image_invalid_token_returns_404():
    """GET /share/{token}/image should return 404 for invalid token."""
    with patch(
        "app.services.reports.get_report_by_public_token", return_value=None
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/share/invalid-token-12345/image")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_share_image_long_title():
    """Preview image should handle long report titles without error."""
    report = _mock_report(title="A" * 200)

    with patch(
        "app.services.reports.get_report_by_public_token", return_value=report
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/share/valid-token-123/image")

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"

    img = Image.open(BytesIO(response.content))
    assert img.format == "PNG"
    assert img.size == (1200, 630)


@pytest.mark.asyncio
async def test_share_page_image_url_points_to_image_endpoint():
    """og:image should point to the /share/{token}/image endpoint."""
    report = _mock_report()

    with patch(
        "app.services.reports.get_report_by_public_token", return_value=report
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/share/valid-token-123")

    assert response.status_code == 200
    html = response.text
    assert 'og:image" content="http://localhost:5173/share/valid-token-123/image"' in html
