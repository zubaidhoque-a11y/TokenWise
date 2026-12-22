# Tests for Phase 6 Part 1: Public Report Sharing
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.models import OptimizationReport
from app.schemas import (
    PublicReportResponse,
    PublicShareCreate,
    PublicShareResponse,
)


# ── Schema tests ──────────────────────────────────────────────────────

def test_public_share_create_valid():
    """Valid public share create schema should pass."""
    data = {"report_id": str(uuid4())}
    share = PublicShareCreate(**data)
    assert share.report_id is not None


def test_public_share_response_valid():
    """Valid public share response schema should pass."""
    data = {
        "share_token": "abc123",
        "public_url": "/api/v1/reports/public/abc123",
        "is_public": True,
    }
    share = PublicShareResponse(**data)
    assert share.share_token == "abc123"
    assert share.is_public is True


def test_public_report_response_valid():
    """Valid public report response schema should pass."""
    data = {
        "title": "Test Report",
        "current_monthly_cost": 100.0,
        "optimized_monthly_cost": 80.0,
        "monthly_savings": 20.0,
        "annual_savings": 240.0,
        "savings_percentage": 20.0,
        "optimization_results": {"current_monthly_total": 100.0},
        "created_at": "2026-12-19T00:00:00Z",
    }
    report = PublicReportResponse(**data)
    assert report.title == "Test Report"
    assert report.current_monthly_cost == 100.0
    assert report.savings_percentage == 20.0


def test_public_report_response_excludes_internal_id():
    """Public report response should not include internal database ID."""
    data = {
        "title": "Test Report",
        "current_monthly_cost": 100.0,
        "optimized_monthly_cost": 80.0,
        "monthly_savings": 20.0,
        "annual_savings": 240.0,
        "optimization_results": {},
        "created_at": "2026-12-19T00:00:00Z",
    }
    report = PublicReportResponse(**data)
    assert not hasattr(report, "id")


# ── Service tests (mocked session) ────────────────────────────────────

@pytest.mark.asyncio
async def test_generate_share_link_creates_token():
    """generate_share_link should set a token and mark report as public."""
    from app.services.reports import generate_share_link

    mock_session = AsyncMock()
    mock_report = MagicMock(spec=OptimizationReport)
    mock_report.id = uuid4()
    mock_report.public_share_token = None
    mock_report.is_public = False

    with patch("app.services.reports.get_report", return_value=mock_report):
        result = await generate_share_link(session=mock_session, report_id=mock_report.id)

    assert result is mock_report
    mock_report.generate_share_token.assert_called_once()
    mock_session.commit.assert_called_once()
    mock_session.refresh.assert_called_once()


@pytest.mark.asyncio
async def test_generate_share_link_report_not_found():
    """generate_share_link should return None when report does not exist."""
    from app.services.reports import generate_share_link

    mock_session = AsyncMock()
    with patch("app.services.reports.get_report", return_value=None):
        result = await generate_share_link(session=mock_session, report_id=uuid4())

    assert result is None


@pytest.mark.asyncio
async def test_get_report_by_public_token_returns_public_report():
    """get_report_by_public_token should return report when token matches and is_public."""
    from app.services.reports import get_report_by_public_token

    mock_session = AsyncMock()
    mock_result = MagicMock()
    mock_report = MagicMock(spec=OptimizationReport)
    mock_report.public_share_token = "valid-token"
    mock_report.is_public = True
    mock_result.scalar_one_or_none.return_value = mock_report
    mock_session.execute = AsyncMock(return_value=mock_result)

    result = await get_report_by_public_token(session=mock_session, token="valid-token")

    assert result is mock_report


@pytest.mark.asyncio
async def test_get_report_by_public_token_invalid_token():
    """get_report_by_public_token should return None for invalid token."""
    from app.services.reports import get_report_by_public_token

    mock_session = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_session.execute = AsyncMock(return_value=mock_result)

    result = await get_report_by_public_token(session=mock_session, token="invalid-token")

    assert result is None


@pytest.mark.asyncio
async def test_get_report_by_public_token_private_report():
    """get_report_by_public_token should return None for non-public report even with matching token."""
    from app.services.reports import get_report_by_public_token

    mock_session = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_session.execute = AsyncMock(return_value=mock_result)

    result = await get_report_by_public_token(session=mock_session, token="some-token")

    assert result is None


@pytest.mark.asyncio
async def test_disable_public_sharing_clears_token():
    """disable_public_sharing should clear token and mark as not public."""
    from app.services.reports import disable_public_sharing

    mock_session = AsyncMock()
    mock_report = MagicMock(spec=OptimizationReport)
    mock_report.id = uuid4()
    mock_report.public_share_token = "existing-token"
    mock_report.is_public = True

    with patch("app.services.reports.get_report", return_value=mock_report):
        result = await disable_public_sharing(session=mock_session, report_id=mock_report.id)

    assert result is mock_report
    mock_report.disable_public_sharing.assert_called_once()
    mock_session.commit.assert_called_once()
    mock_session.refresh.assert_called_once()


@pytest.mark.asyncio
async def test_disable_public_sharing_report_not_found():
    """disable_public_sharing should return None when report does not exist."""
    from app.services.reports import disable_public_sharing

    mock_session = AsyncMock()
    with patch("app.services.reports.get_report", return_value=None):
        result = await disable_public_sharing(session=mock_session, report_id=uuid4())

    assert result is None


@pytest.mark.asyncio
async def test_check_public_access_returns_true():
    """check_public_access should return True when token is valid and report is public."""
    from app.services.reports import check_public_access

    mock_session = AsyncMock()
    mock_report = MagicMock(spec=OptimizationReport)
    mock_report.public_share_token = "valid-token"
    mock_report.is_public = True

    with patch(
        "app.services.reports.get_report_by_public_token", return_value=mock_report
    ):
        result = await check_public_access(session=mock_session, token="valid-token")

    assert result is True


@pytest.mark.asyncio
async def test_check_public_access_returns_false():
    """check_public_access should return False when token is invalid."""
    from app.services.reports import check_public_access

    mock_session = AsyncMock()

    with patch(
        "app.services.reports.get_report_by_public_token", return_value=None
    ):
        result = await check_public_access(session=mock_session, token="invalid-token")

    assert result is False


# ── Model method tests ────────────────────────────────────────────────

def test_generate_share_token_sets_fields():
    """generate_share_token should set a non-empty token and is_public=True."""
    report = OptimizationReport(
        id=uuid4(),
        title="Test",
        workload_input={},
        optimization_results={},
        current_monthly_cost=100.0,
        optimized_monthly_cost=80.0,
        monthly_savings=20.0,
        annual_savings=240.0,
        is_public=False,
    )
    assert report.public_share_token is None
    assert report.is_public is False

    token = report.generate_share_token()

    assert token is not None
    assert len(token) > 0
    assert report.public_share_token == token
    assert report.is_public is True


def test_generate_share_token_is_unpredictable():
    """generate_share_token should produce different tokens on different calls."""
    report1 = OptimizationReport(
        id=uuid4(),
        title="Test",
        workload_input={},
        optimization_results={},
        current_monthly_cost=100.0,
        optimized_monthly_cost=80.0,
        monthly_savings=20.0,
        annual_savings=240.0,
        is_public=False,
    )
    report2 = OptimizationReport(
        id=uuid4(),
        title="Test",
        workload_input={},
        optimization_results={},
        current_monthly_cost=100.0,
        optimized_monthly_cost=80.0,
        monthly_savings=20.0,
        annual_savings=240.0,
        is_public=False,
    )

    token1 = report1.generate_share_token()
    token2 = report2.generate_share_token()

    assert token1 != token2


def test_disable_public_sharing_clears_fields():
    """disable_public_sharing should clear token and set is_public=False."""
    report = OptimizationReport(
        id=uuid4(),
        title="Test",
        workload_input={},
        optimization_results={},
        current_monthly_cost=100.0,
        optimized_monthly_cost=80.0,
        monthly_savings=20.0,
        annual_savings=240.0,
        is_public=True,
    )
    report.public_share_token = "existing-token"
    assert report.is_public is True
    assert report.public_share_token is not None

    report.disable_public_sharing()

    assert report.is_public is False
    assert report.public_share_token is None


# ── API endpoint tests (AsyncClient with mocked service) ──────────────

@pytest.mark.asyncio
async def test_api_generate_share_link_report_not_found():
    """POST /reports/{id}/share should return 404 for non-existent report."""
    from app.services import reports as report_service

    with patch.object(report_service, "generate_share_link", return_value=None):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            report_id = str(uuid4())
            response = await ac.post(
                f"/api/v1/reports/{report_id}/share",
                json={"report_id": report_id},
            )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_api_generate_share_link_mismatched_id():
    """POST /reports/{id}/share should return 400 when body report_id doesn't match path."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        path_id = str(uuid4())
        body_id = str(uuid4())
        response = await ac.post(
            f"/api/v1/reports/{path_id}/share",
            json={"report_id": body_id},
        )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_api_get_public_report_invalid_token():
    """GET /reports/public/{token} should return 404 for invalid token."""
    from app.services import reports as report_service

    with patch.object(report_service, "get_report_by_public_token", return_value=None):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/api/v1/reports/public/invalid-token-12345")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_api_get_public_report_private_report():
    """GET /reports/public/{token} should return 404 for non-public reports."""
    from app.services import reports as report_service

    with patch.object(report_service, "get_report_by_public_token", return_value=None):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/api/v1/reports/public/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_api_get_public_report_valid_token():
    """GET /reports/public/{token} should return 200 with public fields only."""
    from app.services import reports as report_service

    report = MagicMock()
    report.title = "Public Report"
    report.current_monthly_cost = 100.0
    report.optimized_monthly_cost = 80.0
    report.monthly_savings = 20.0
    report.annual_savings = 240.0
    report.savings_percentage = 20.0
    report.optimization_results = {"current_monthly_total": 100.0}
    report.created_at = "2026-12-19T00:00:00Z"
    report.public_share_token = "valid-token"

    with patch.object(report_service, "get_report_by_public_token", return_value=report):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/api/v1/reports/public/valid-token")

    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "Public Report"
    assert body["current_monthly_cost"] == 100.0
    assert body["optimized_monthly_cost"] == 80.0
    assert body["monthly_savings"] == 20.0
    assert body["annual_savings"] == 240.0
    assert body["savings_percentage"] == 20.0
    # Internal fields must not be present in the public response
    assert "id" not in body
    assert "workload_input" not in body
    assert "public_share_token" not in body


@pytest.mark.asyncio
async def test_api_disable_share_link_report_not_found():
    """DELETE /reports/{id}/share should return 404 for non-existent report."""
    from app.services import reports as report_service

    with patch.object(report_service, "disable_public_sharing", return_value=None):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.delete(f"/api/v1/reports/{uuid4()}/share")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_api_get_share_status_report_not_found():
    """GET /reports/{id}/share/status should return 404 for non-existent report."""
    from app.services import reports as report_service

    with patch.object(report_service, "get_report", return_value=None):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get(f"/api/v1/reports/{uuid4()}/share/status")
    assert response.status_code == 404


def test_api_public_report_response_excludes_internal_fields():
    """Public report endpoint should not expose internal database ID or workload_input."""
    from app.schemas import PublicReportResponse

    assert "id" not in PublicReportResponse.model_fields
    assert "workload_input" not in PublicReportResponse.model_fields
    assert "title" in PublicReportResponse.model_fields
    assert "current_monthly_cost" in PublicReportResponse.model_fields
    assert "optimized_monthly_cost" in PublicReportResponse.model_fields
    assert "monthly_savings" in PublicReportResponse.model_fields
    assert "annual_savings" in PublicReportResponse.model_fields
    assert "optimization_results" in PublicReportResponse.model_fields
    assert "created_at" in PublicReportResponse.model_fields
