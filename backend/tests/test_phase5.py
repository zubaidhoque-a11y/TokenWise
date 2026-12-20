# Tests for Phase 5: Reports, Leads, and Email
import pytest
from pydantic import ValidationError
from uuid import uuid4
from datetime import datetime
from unittest.mock import AsyncMock, patch, MagicMock

from app.schemas import ReportCreate, ReportResponse, LeadCreate, LeadResponse


# ── Report schema tests ──────────────────────────────────────────────

def test_report_create_valid():
    """Valid report creation schema should pass."""
    data = {
        "title": "Test Report",
        "workload_input": {"workloads": []},
        "optimization_results": {"current_monthly_total": 100.0},
        "current_monthly_cost": 100.0,
        "optimized_monthly_cost": 80.0,
        "monthly_savings": 20.0,
        "annual_savings": 240.0,
        "savings_percentage": 20.0,
    }
    report = ReportCreate(**data)
    assert report.title == "Test Report"
    assert report.current_monthly_cost == 100.0


def test_report_create_missing_title():
    """Missing title should raise validation error."""
    with pytest.raises(ValidationError):
        ReportCreate(
            workload_input={},
            optimization_results={},
            current_monthly_cost=100.0,
            optimized_monthly_cost=80.0,
            monthly_savings=20.0,
            annual_savings=240.0,
        )


def test_report_create_negative_cost():
    """Negative cost should raise validation error."""
    with pytest.raises(ValidationError):
        ReportCreate(
            title="Test",
            workload_input={},
            optimization_results={},
            current_monthly_cost=-10.0,
            optimized_monthly_cost=80.0,
            monthly_savings=20.0,
            annual_savings=240.0,
        )


def test_report_create_savings_percentage_out_of_range():
    """Savings percentage > 100 should raise validation error."""
    with pytest.raises(ValidationError):
        ReportCreate(
            title="Test",
            workload_input={},
            optimization_results={},
            current_monthly_cost=100.0,
            optimized_monthly_cost=80.0,
            monthly_savings=20.0,
            annual_savings=240.0,
            savings_percentage=150.0,
        )


def test_report_create_savings_percentage_optional():
    """Savings percentage is optional."""
    data = {
        "title": "Test Report",
        "workload_input": {},
        "optimization_results": {},
        "current_monthly_cost": 100.0,
        "optimized_monthly_cost": 80.0,
        "monthly_savings": 20.0,
        "annual_savings": 240.0,
    }
    report = ReportCreate(**data)
    assert report.savings_percentage is None


# ── Lead schema tests ────────────────────────────────────────────────

def test_lead_create_valid():
    """Valid lead creation schema should pass."""
    data = {
        "email": "user@example.com",
        "report_id": str(uuid4()),
    }
    lead = LeadCreate(**data)
    assert lead.email == "user@example.com"


def test_lead_create_invalid_email():
    """Invalid email should raise validation error."""
    with pytest.raises(ValidationError):
        LeadCreate(
            email="not-an-email",
            report_id=str(uuid4()),
        )


def test_lead_create_missing_email():
    """Missing email should raise validation error."""
    with pytest.raises(ValidationError):
        LeadCreate(report_id=str(uuid4()))


def test_lead_create_missing_report_id():
    """Missing report_id should raise validation error."""
    with pytest.raises(ValidationError):
        LeadCreate(email="user@example.com")


# ── Email service tests (mocked) ─────────────────────────────────────

@pytest.mark.asyncio
async def test_email_service_not_configured():
    """Email service without API key should report not configured."""
    from app.services.email import EmailService

    service = EmailService()
    service.api_key = None
    service.from_email = None

    assert service.is_configured() is False


@pytest.mark.asyncio
async def test_email_service_send_failure():
    """Email send failure should raise EmailSendError."""
    from app.services.email import EmailService, EmailSendError

    service = EmailService()
    service.api_key = "test-key"
    service.from_email = "test@example.com"

    with patch("httpx.AsyncClient") as mock_client:
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_client.return_value.__aenter__.return_value.post.return_value = mock_response

        with pytest.raises(EmailSendError):
            await service.send_report_email(
                to_email="user@example.com",
                report_title="Test Report",
                report_id=uuid4(),
                current_monthly_cost=100.0,
                optimized_monthly_cost=80.0,
                monthly_savings=20.0,
                annual_savings=240.0,
                savings_percentage=20.0,
                strategies=["Model Substitution"],
                alternatives=[],
                created_at="2026-12-19T00:00:00Z",
            )


# ── Repository tests (mocked session) ────────────────────────────────

@pytest.mark.asyncio
async def test_create_report_repository():
    """Report repository create should add and commit."""
    from app.services.reports import create_report

    mock_session = AsyncMock()
    mock_session.add = MagicMock()
    mock_session.commit = AsyncMock()
    mock_session.refresh = AsyncMock()

    report = await create_report(
        session=mock_session,
        title="Test",
        workload_input={},
        optimization_results={},
        current_monthly_cost=100.0,
        optimized_monthly_cost=80.0,
        monthly_savings=20.0,
        annual_savings=240.0,
    )

    mock_session.add.assert_called_once()
    mock_session.commit.assert_called_once()
    mock_session.refresh.assert_called_once()
    assert report.title == "Test"
    assert report.current_monthly_cost == 100.0


@pytest.mark.asyncio
async def test_create_lead_duplicate_prevention():
    """Duplicate lead should be detected."""
    from app.services.leads import create_lead, get_lead_by_email_and_report

    mock_session = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = MagicMock()  # existing lead
    mock_session.execute = AsyncMock(return_value=mock_result)

    existing = await get_lead_by_email_and_report(
        session=mock_session,
        email="user@example.com",
        report_id=uuid4(),
    )

    assert existing is not None


# ── Report response schema tests ─────────────────────────────────────

def test_report_response_valid():
    """Valid report response schema should pass with all fields."""
    data = {
        "id": str(uuid4()),
        "title": "Test Report",
        "workload_input": {"workloads": []},
        "optimization_results": {"current_monthly_total": 100.0},
        "current_monthly_cost": 100.0,
        "optimized_monthly_cost": 80.0,
        "monthly_savings": 20.0,
        "annual_savings": 240.0,
        "savings_percentage": 20.0,
        "created_at": "2026-12-19T00:00:00Z",
        "updated_at": "2026-12-19T00:00:00Z",
    }
    report = ReportResponse(**data)
    assert report.title == "Test Report"
    assert report.current_monthly_cost == 100.0
    assert report.savings_percentage == 20.0


def test_report_response_savings_percentage_none():
    """Report response should allow savings_percentage to be None."""
    data = {
        "id": str(uuid4()),
        "title": "Test Report",
        "workload_input": {},
        "optimization_results": {},
        "current_monthly_cost": 100.0,
        "optimized_monthly_cost": 80.0,
        "monthly_savings": 20.0,
        "annual_savings": 240.0,
        "savings_percentage": None,
        "created_at": "2026-12-19T00:00:00Z",
        "updated_at": "2026-12-19T00:00:00Z",
    }
    report = ReportResponse(**data)
    assert report.title == "Test Report"
    assert report.current_monthly_cost == 100.0
    assert report.savings_percentage is None


# ── Lead response schema tests ───────────────────────────────────────

def test_lead_response_valid():
    """Valid lead response schema should pass."""
    data = {
        "id": str(uuid4()),
        "email": "user@example.com",
        "report_id": str(uuid4()),
        "email_sent": True,
        "email_sent_at": None,
        "created_at": "2026-12-19T00:00:00Z",
    }
    lead = LeadResponse(**data)
    assert lead.email == "user@example.com"
    assert lead.email_sent is True
    assert lead.email_sent_at is None


def test_lead_response_invalid_email():
    """Invalid email in lead response should raise validation error."""
    with pytest.raises(ValidationError):
        LeadResponse(
            id=str(uuid4()),
            email="not-an-email",
            report_id=str(uuid4()),
            created_at="2026-12-19T00:00:00Z",
        )


# ── Email service tests (mocked) ─────────────────────────────────────

@pytest.mark.asyncio
async def test_email_service_send_success():
    """Successful email send should return True."""
    from app.services.email import EmailService

    service = EmailService()
    service.api_key = "test-key"
    service.from_email = "test@example.com"

    with patch("httpx.AsyncClient") as mock_client:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = '{"id":"email_123"}'
        mock_client.return_value.__aenter__.return_value.post.return_value = mock_response

        result = await service.send_report_email(
            to_email="user@example.com",
            report_title="Test Report",
            report_id=uuid4(),
            current_monthly_cost=100.0,
            optimized_monthly_cost=80.0,
            monthly_savings=20.0,
            annual_savings=240.0,
            savings_percentage=20.0,
            strategies=["Model Substitution"],
            alternatives=[],
            created_at="2026-12-19T00:00:00Z",
        )

        assert result is True


@pytest.mark.asyncio
async def test_email_service_send_timeout():
    """Email send timeout should raise EmailSendError."""
    from app.services.email import EmailService, EmailSendError
    import httpx

    service = EmailService()
    service.api_key = "test-key"
    service.from_email = "test@example.com"

    with patch("httpx.AsyncClient") as mock_client:
        mock_client.return_value.__aenter__.return_value.post.side_effect = httpx.TimeoutException("timeout")

        with pytest.raises(EmailSendError, match="timed out"):
            await service.send_report_email(
                to_email="user@example.com",
                report_title="Test Report",
                report_id=uuid4(),
                current_monthly_cost=100.0,
                optimized_monthly_cost=80.0,
                monthly_savings=20.0,
                annual_savings=240.0,
                savings_percentage=20.0,
                strategies=[],
                alternatives=[],
                created_at="2026-12-19T00:00:00Z",
            )


# ── Repository tests (mocked session) ────────────────────────────────

@pytest.mark.asyncio
async def test_get_report_repository_returns_none_when_not_found():
    """Repository get_report should return None when no report matches."""
    from app.services.reports import get_report

    mock_session = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_session.execute = AsyncMock(return_value=mock_result)

    report = await get_report(session=mock_session, report_id=uuid4())

    assert report is None

