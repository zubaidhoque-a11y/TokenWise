# Tests for Phase 5: Reports, Leads, and Email
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError

from app.main import app
from app.models import Lead
from app.schemas import LeadCreate, LeadResponse, ReportCreate, ReportResponse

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
    from app.services.email import EmailSendError, EmailService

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
    mock_session.add = MagicMock()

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
    from app.services.leads import get_lead_by_email_and_report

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
        mock_response.status_code = 201
        mock_response.text = '{"messageId": "brevo-msg-123"}'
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


def _email_send_kwargs(**overrides):
    kwargs = {
        "to_email": "user@example.com",
        "report_title": "Test Report",
        "report_id": uuid4(),
        "current_monthly_cost": 100.0,
        "optimized_monthly_cost": 80.0,
        "monthly_savings": 20.0,
        "annual_savings": 240.0,
        "savings_percentage": 20.0,
        "strategies": [
            {"name": "Model Substitution", "monthly_savings": 15.0},
            {"name": "Prompt Caching", "monthly_savings": 5.0},
        ],
        "alternatives": [],
        "created_at": "2026-12-19T00:00:00Z",
    }
    kwargs.update(overrides)
    return kwargs


@pytest.mark.asyncio
async def test_email_service_brevo_request_shape():
    """Brevo request should use the v3 endpoint, api-key header, and correct payload/link."""
    import json

    from app.services.email import BREVO_API_URL, EmailService

    service = EmailService()
    service.api_key = "test-key"
    service.from_email = "sender@example.com"
    service.from_name = "Test Sender"

    with patch("httpx.AsyncClient") as mock_client:
        mock_response = MagicMock()
        mock_response.status_code = 201
        mock_response.text = '{"messageId": "msg-1"}'
        post = mock_client.return_value.__aenter__.return_value.post
        post.return_value = mock_response

        result = await service.send_report_email(
            **_email_send_kwargs(
                report_url="https://app.example.com/shared/abc",
            )
        )

        post.assert_called_once()

    assert result is True
    args, kwargs = post.call_args
    assert args[0] == BREVO_API_URL
    assert kwargs["headers"]["api-key"] == "test-key"
    assert kwargs["headers"]["Content-Type"] == "application/json"
    payload = kwargs["json"]
    assert payload["sender"] == {"name": "Test Sender", "email": "sender@example.com"}
    assert payload["to"] == [{"email": "user@example.com"}]
    assert payload["subject"].startswith(
        "Your TokenWise AI Cost Optimization Report"
    )
    assert "https://app.example.com/shared/abc" in payload["htmlContent"]
    # The API key must never appear in the request body.
    assert "test-key" not in json.dumps(payload)


@pytest.mark.asyncio
async def test_email_service_send_auth_failure():
    """Brevo 401 should raise EmailSendError and log without the API key."""
    from app.services.email import EmailSendError, EmailService

    service = EmailService()
    service.api_key = "test-key"
    service.from_email = "test@example.com"

    with patch("httpx.AsyncClient") as mock_client:
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_response.text = '{"code":"unauthorized","message":"Invalid API key"}'
        mock_client.return_value.__aenter__.return_value.post.return_value = mock_response

        with pytest.raises(EmailSendError, match="401"):
            await service.send_report_email(**_email_send_kwargs())


@pytest.mark.asyncio
async def test_email_service_send_invalid_sender():
    """Brevo 400 for an invalid sender should raise EmailSendError."""
    from app.services.email import EmailSendError, EmailService

    service = EmailService()
    service.api_key = "test-key"
    service.from_email = "test@example.com"

    with patch("httpx.AsyncClient") as mock_client:
        mock_response = MagicMock()
        mock_response.status_code = 400
        mock_response.text = '{"code":"invalid_parameter","message":"sender not verified"}'
        mock_client.return_value.__aenter__.return_value.post.return_value = mock_response

        with pytest.raises(EmailSendError, match="400"):
            await service.send_report_email(**_email_send_kwargs())


@pytest.mark.asyncio
async def test_email_service_send_timeout():
    """Email send timeout should raise EmailSendError."""
    import httpx

    from app.services.email import EmailSendError, EmailService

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


# ── Email HTML savings display ──────────────────────────────────────────


def test_email_html_positive_savings_no_negative_sign():
    """Positive savings should display without a leading negative sign."""
    from app.services.email import EmailService

    service = EmailService()
    html = service._build_email_html(
        report_title="Test Report",
        report_id="rep-123",
        current_monthly_cost=75.0,
        optimized_monthly_cost=1.89,
        monthly_savings=73.11,
        annual_savings=877.32,
        savings_percentage=97.5,
        strategies=[
            {"name": "Model Substitution", "monthly_savings": 57.47},
            {"name": "Model Routing", "monthly_savings": 15.16},
            {"name": "Committed Capacity", "monthly_savings": 0.48},
        ],
        alternatives=[],
        created_at="2026-12-21T00:00:00Z",
    )

    # Positive savings should NOT have a leading minus sign
    assert "$57.47" in html
    assert "$15.16" in html
    assert "$0.48" in html
    assert "$73.11" in html
    # The literal string "-$" should not appear for positive values
    assert "-$57.47" not in html
    assert "-$15.16" not in html
    assert "-$0.48" not in html
    assert "-$73.11" not in html


def test_email_html_negative_savings_shows_minus_sign():
    """Genuine cost increases (negative savings) should display with a minus sign."""
    from app.services.email import EmailService

    service = EmailService()
    html = service._build_email_html(
        report_title="Test Report",
        report_id="rep-456",
        current_monthly_cost=100.0,
        optimized_monthly_cost=120.0,
        monthly_savings=-20.0,
        annual_savings=-240.0,
        savings_percentage=-20.0,
        strategies=[
            {"name": "Model Substitution", "monthly_savings": -15.0},
            {"name": "Prompt Caching", "monthly_savings": -5.0},
        ],
        alternatives=[],
        created_at="2026-12-21T00:00:00Z",
    )

    # Negative savings (cost increase) should have a leading minus sign
    assert "-$15.00" in html
    assert "-$5.00" in html
    assert "-$20.00" in html


# ── Brevo config loading ──────────────────────────────────────────────

def test_email_service_reads_brevo_config(monkeypatch):
    """EmailService should load BREVO_API_KEY, EMAIL_FROM, and EMAIL_FROM_NAME."""
    from app.core.config import settings
    from app.services.email import EmailService

    monkeypatch.setattr(settings, "BREVO_API_KEY", "test-brevo-key")
    monkeypatch.setattr(settings, "EMAIL_FROM", "sender@example.com")
    monkeypatch.setattr(settings, "EMAIL_FROM_NAME", "Test Sender")

    service = EmailService()
    assert service.api_key == "test-brevo-key"
    assert service.from_email == "sender@example.com"
    assert service.from_name == "Test Sender"


@pytest.mark.asyncio
async def test_email_service_send_not_configured_raises():
    """Sending without credentials should raise EmailSendError before any HTTP call."""
    from app.services.email import EmailSendError, EmailService

    service = EmailService()
    service.api_key = None
    service.from_email = None

    with pytest.raises(EmailSendError, match="not configured"):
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


# ── Lead + email orchestration (mocked session/email service) ─────────

def _make_report_mock():
    report = MagicMock()
    report.id = uuid4()
    report.title = "Test Report"
    report.current_monthly_cost = 100.0
    report.optimized_monthly_cost = 80.0
    report.monthly_savings = 20.0
    report.annual_savings = 240.0
    report.savings_percentage = 20.0
    report.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    report.optimization_results = {
        "workload_results": [
            {
                "lever_breakdown": [{"name": "Model Substitution"}],
                "alternative_models": [
                    {
                        "provider_id": "openai",
                        "model_id": "gpt-4o-mini",
                        "monthly_cost": 10.0,
                        "tier": "good",
                    }
                ],
            }
        ]
    }
    report.is_public = False
    report.public_share_token = None
    return report


@pytest.mark.asyncio
async def test_create_lead_and_notify_marks_sent_on_success():
    """Successful Brevo response should mark the lead email_sent=True with a timestamp."""
    from app.services.email import EmailService
    from app.services.leads import create_lead_and_notify

    report = _make_report_mock()
    mock_session = AsyncMock()
    mock_session.commit = AsyncMock()
    mock_session.refresh = AsyncMock()
    mock_session.add = MagicMock()

    email_service = MagicMock(spec=EmailService)
    email_service.send_report_email = AsyncMock(return_value=True)

    lead = await create_lead_and_notify(
        session=mock_session,
        email="user@example.com",
        report_id=report.id,
        email_service=email_service,
        report=report,
    )

    assert lead.email_sent is True
    assert lead.email_sent_at is not None
    email_service.send_report_email.assert_awaited_once()
    # create_lead commits once; notify commits again on success
    assert mock_session.commit.await_count == 2


@pytest.mark.asyncio
async def test_create_lead_and_notify_preserves_false_on_email_failure():
    """Brevo failure should leave the lead email_sent=False/None and not raise."""
    from app.services.email import EmailSendError, EmailService
    from app.services.leads import create_lead_and_notify

    report = _make_report_mock()
    mock_session = AsyncMock()
    mock_session.commit = AsyncMock()
    mock_session.refresh = AsyncMock()
    mock_session.add = MagicMock()

    email_service = MagicMock(spec=EmailService)
    email_service.send_report_email = AsyncMock(
        side_effect=EmailSendError("Email delivery failed with status 401")
    )

    lead = await create_lead_and_notify(
        session=mock_session,
        email="user@example.com",
        report_id=report.id,
        email_service=email_service,
        report=report,
    )

    assert lead.email_sent is False
    assert lead.email_sent_at is None
    # only the initial create_lead commit; no update commit on failure
    assert mock_session.commit.await_count == 1


# ── Lead endpoint wiring (mocked services) ────────────────────────────

@pytest.mark.asyncio
async def test_api_create_lead_calls_email_service_and_marks_sent():
    """POST /leads should notify via the email service and return email_sent=True."""
    from app.services import leads as lead_service
    from app.services import reports as report_service

    report_id = uuid4()
    report = MagicMock()
    report.id = report_id

    lead = Lead(
        id=uuid4(),
        email="user@example.com",
        report_id=report_id,
        email_sent=True,
        email_sent_at=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
    )
    sentinel_email_service = MagicMock()

    with patch.object(report_service, "get_report", return_value=report), patch.object(
        lead_service, "get_lead_by_email_and_report", return_value=None
    ), patch.object(
        lead_service, "create_lead_and_notify", new=AsyncMock(return_value=lead)
    ) as notify, patch(
        "app.api.v1.leads.get_email_service", return_value=sentinel_email_service
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.post(
                "/api/v1/leads",
                json={"email": "user@example.com", "report_id": str(report_id)},
            )

    assert response.status_code == 201
    assert response.json()["email_sent"] is True
    notify.assert_awaited_once()
    assert notify.await_args.kwargs["email_service"] is sentinel_email_service
    assert notify.await_args.kwargs["email"] == "user@example.com"


@pytest.mark.asyncio
async def test_api_create_lead_returns_false_when_notification_fails():
    """POST /leads should still return 201 with email_sent=False when Brevo fails."""
    from app.services import leads as lead_service
    from app.services import reports as report_service

    report_id = uuid4()
    report = MagicMock()
    report.id = report_id
    lead = Lead(
        id=uuid4(),
        email="user@example.com",
        report_id=report_id,
        email_sent=False,
        email_sent_at=None,
        created_at=datetime.now(timezone.utc),
    )

    with patch.object(report_service, "get_report", return_value=report), patch.object(
        lead_service, "get_lead_by_email_and_report", return_value=None
    ), patch.object(
        lead_service, "create_lead_and_notify", new=AsyncMock(return_value=lead)
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.post(
                "/api/v1/leads",
                json={"email": "user@example.com", "report_id": str(report_id)},
            )

    assert response.status_code == 201
    assert response.json()["email_sent"] is False
    assert response.json()["email_sent_at"] is None


@pytest.mark.asyncio
async def test_api_create_lead_duplicate_returns_409():
    """POST /leads should return 409 when a lead already exists for the report."""
    from app.services import leads as lead_service, reports as report_service

    report_id = uuid4()
    report = MagicMock()
    report.id = report_id

    with patch.object(report_service, "get_report", return_value=report), patch.object(
        lead_service, "get_lead_by_email_and_report", return_value=MagicMock()
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.post(
                "/api/v1/leads",
                json={"email": "user@example.com", "report_id": str(report_id)},
            )

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "A lead with this email already exists for this report"
    )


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


@pytest.mark.asyncio
async def test_create_lead_and_notify_real_service_success_updates_sent():
    """Real Brevo client returning 201 should mark the lead email_sent=True."""
    from app.services.email import BREVO_API_URL, EmailService
    from app.services.leads import create_lead_and_notify

    report = _make_report_mock()
    mock_session = AsyncMock()
    mock_session.add = MagicMock()
    mock_session.commit = AsyncMock()
    mock_session.refresh = AsyncMock()

    email_service = EmailService()
    email_service.api_key = "test-key"
    email_service.from_email = "sender@example.com"
    email_service.from_name = "Test Sender"

    with patch("httpx.AsyncClient") as mock_client:
        mock_response = MagicMock()
        mock_response.status_code = 201
        mock_response.text = '{"messageId": "msg-1"}'
        mock_client.return_value.__aenter__.return_value.post.return_value = mock_response

        lead = await create_lead_and_notify(
            session=mock_session,
            email="user@example.com",
            report_id=report.id,
            email_service=email_service,
            report=report,
        )

    assert lead.email_sent is True
    assert lead.email_sent_at is not None
    post = mock_client.return_value.__aenter__.return_value.post
    post.assert_called_once()
    args, kwargs = post.call_args
    assert args[0] == BREVO_API_URL
    assert kwargs["headers"]["api-key"] == "test-key"
    assert mock_session.commit.await_count == 2


@pytest.mark.asyncio
async def test_create_lead_and_notify_real_service_401_preserves_false():
    """Brevo 401 should leave the lead email_sent=False/None and not raise."""
    from app.services.email import EmailService
    from app.services.leads import create_lead_and_notify

    report = _make_report_mock()
    mock_session = AsyncMock()
    mock_session.add = MagicMock()
    mock_session.commit = AsyncMock()
    mock_session.refresh = AsyncMock()

    email_service = EmailService()
    email_service.api_key = "test-key"
    email_service.from_email = "sender@example.com"
    email_service.from_name = "Test Sender"

    with patch("httpx.AsyncClient") as mock_client:
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_response.text = '{"code":"unauthorized","message":"Invalid API key"}'
        mock_client.return_value.__aenter__.return_value.post.return_value = mock_response

        lead = await create_lead_and_notify(
            session=mock_session,
            email="user@example.com",
            report_id=report.id,
            email_service=email_service,
            report=report,
        )

    assert lead.email_sent is False
    assert lead.email_sent_at is None
    assert mock_session.commit.await_count == 1

