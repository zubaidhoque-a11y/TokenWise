# Tests for price-drop alert signup
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.schemas import PriceDropAlertCreate, PriceDropAlertResponse


# ── Schema tests ──────────────────────────────────────────────────────

def test_price_drop_alert_create_without_report_id():
    """report_id is optional; omitting it should pass schema validation."""
    data = {
        "email": "user@example.com",
        "monthly_savings": 15.0,
    }
    alert = PriceDropAlertCreate(**data)
    assert alert.email == "user@example.com"
    assert alert.report_id is None
    assert alert.monthly_savings == 15.0


def test_price_drop_alert_create_null_report_id():
    """Explicit null report_id should pass schema validation."""
    data = {
        "email": "user@example.com",
        "report_id": None,
        "monthly_savings": 15.0,
    }
    alert = PriceDropAlertCreate(**data)
    assert alert.report_id is None


def test_price_drop_alert_create_invalid_email():
    """Invalid email should fail schema validation."""
    data = {
        "email": "not-an-email",
        "report_id": str(uuid4()),
        "monthly_savings": 15.0,
    }
    with pytest.raises(Exception):
        PriceDropAlertCreate(**data)


def test_price_drop_alert_create_negative_savings():
    """Negative monthly_savings should fail schema validation."""
    data = {
        "email": "user@example.com",
        "report_id": str(uuid4()),
        "monthly_savings": -5.0,
    }
    with pytest.raises(Exception):
        PriceDropAlertCreate(**data)


def test_price_drop_alert_response_valid():
    """Valid price drop alert response schema should pass."""
    data = {
        "id": str(uuid4()),
        "email": "user@example.com",
        "report_id": str(uuid4()),
        "monthly_savings": 15.0,
        "created_at": "2026-12-21T00:00:00Z",
    }
    alert = PriceDropAlertResponse(**data)
    assert alert.email == "user@example.com"
    assert alert.monthly_savings == 15.0


# ── Service tests (mocked session) ────────────────────────────────────

@pytest.mark.asyncio
async def test_create_price_drop_alert_persists():
    """create_price_drop_alert should add, commit, and refresh."""
    from app.services.price_drop_alerts import create_price_drop_alert

    mock_session = MagicMock()
    mock_session.commit = AsyncMock()
    mock_session.refresh = AsyncMock()

    result = await create_price_drop_alert(
        session=mock_session,
        email="user@example.com",
        report_id=uuid4(),
        monthly_savings=15.0,
    )

    mock_session.add.assert_called_once()
    mock_session.commit.assert_called_once()
    mock_session.refresh.assert_called_once()
    assert result.email == "user@example.com"
    assert result.monthly_savings == 15.0
    assert result.report_id is not None


@pytest.mark.asyncio
async def test_get_price_drop_alert_by_email_and_report_found():
    """get_price_drop_alert_by_email_and_report should return the alert when found."""
    from app.services.price_drop_alerts import get_price_drop_alert_by_email_and_report

    mock_session = MagicMock()
    mock_session.execute = AsyncMock()
    mock_result = MagicMock()
    mock_alert = MagicMock()
    mock_result.scalar_one_or_none.return_value = mock_alert
    mock_session.execute.return_value = mock_result

    result = await get_price_drop_alert_by_email_and_report(
        session=mock_session, email="user@example.com", report_id=uuid4()
    )

    assert result is mock_alert


@pytest.mark.asyncio
async def test_get_price_drop_alert_by_email_and_report_not_found():
    """get_price_drop_alert_by_email_and_report should return None when not found."""
    from app.services.price_drop_alerts import get_price_drop_alert_by_email_and_report

    mock_session = MagicMock()
    mock_session.execute = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_session.execute.return_value = mock_result

    result = await get_price_drop_alert_by_email_and_report(
        session=mock_session, email="user@example.com", report_id=uuid4()
    )

    assert result is None


# ── API endpoint tests (AsyncClient with mocked service) ──────────────

@pytest.mark.asyncio
async def test_api_create_price_drop_alert_report_not_found():
    """POST /price-drop-alerts should return 404 for non-existent report."""
    from app.services import reports as report_service

    with patch.object(report_service, "get_report", return_value=None):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.post(
                "/api/v1/price-drop-alerts",
                json={
                    "email": "user@example.com",
                    "report_id": str(uuid4()),
                    "monthly_savings": 15.0,
                },
            )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_api_create_price_drop_alert_valid():
    """POST /price-drop-alerts should return 201 with alert data."""
    from app.services import reports as report_service
    from app.services import price_drop_alerts as alert_service

    mock_report = MagicMock()
    mock_report.id = uuid4()

    mock_alert = MagicMock()
    mock_alert.id = uuid4()
    mock_alert.email = "user@example.com"
    mock_alert.report_id = mock_report.id
    mock_alert.monthly_savings = 15.0
    mock_alert.created_at = "2026-12-21T00:00:00Z"

    with patch.object(report_service, "get_report", return_value=mock_report), patch.object(
        alert_service, "create_price_drop_alert", return_value=mock_alert
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.post(
                "/api/v1/price-drop-alerts",
                json={
                    "email": "user@example.com",
                    "report_id": str(mock_report.id),
                    "monthly_savings": 15.0,
                },
            )

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "user@example.com"
    assert body["monthly_savings"] == 15.0
    assert "id" in body


@pytest.mark.asyncio
async def test_api_create_price_drop_alert_invalid_email():
    """POST /price-drop-alerts should return 422 for invalid email."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post(
            "/api/v1/price-drop-alerts",
            json={
                "email": "not-an-email",
                "report_id": str(uuid4()),
                "monthly_savings": 15.0,
            },
        )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_api_create_price_drop_alert_without_report_id():
    """POST /price-drop-alerts should return 201 when report_id is omitted (no report check)."""
    from app.services import price_drop_alerts as alert_service

    mock_alert = MagicMock()
    mock_alert.id = uuid4()
    mock_alert.email = "user@example.com"
    mock_alert.report_id = None
    mock_alert.monthly_savings = 15.0
    mock_alert.created_at = "2026-12-21T00:00:00Z"

    with patch.object(alert_service, "create_price_drop_alert", return_value=mock_alert):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.post(
                "/api/v1/price-drop-alerts",
                json={
                    "email": "user@example.com",
                    "monthly_savings": 15.0,
                },
            )

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "user@example.com"
    assert body["monthly_savings"] == 15.0
    assert body["report_id"] is None
    assert "id" in body
