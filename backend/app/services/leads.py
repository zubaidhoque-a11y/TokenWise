# Lead repository
import logging
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models import Lead, OptimizationReport
from app.services.email import EmailSendError, EmailService
from typing import Optional

logger = logging.getLogger(__name__)


def _extract_email_content(
    optimization_results: Optional[dict],
) -> tuple[list[dict], list[dict], Optional[str]]:
    """Derive email strategies, alternative models, and recommended model from a report's results."""
    strategies: list[dict] = []
    seen_strategy_names = set()
    alternatives: list[dict] = []
    seen_alternatives = set()
    recommended_model: Optional[str] = None

    workload_results = (optimization_results or {}).get("workload_results") or []
    for workload in workload_results:
        if recommended_model is None:
            recommended_model = workload.get("recommended_model")
        for lever in workload.get("lever_breakdown") or []:
            name = lever.get("name")
            if name and name not in seen_strategy_names:
                seen_strategy_names.add(name)
                strategies.append(
                    {
                        "name": name,
                        "monthly_savings": float(lever.get("monthly_savings") or 0),
                    }
                )
        for alt in workload.get("alternative_models") or []:
            key = (alt.get("provider_id"), alt.get("model_id"))
            if key in seen_alternatives:
                continue
            seen_alternatives.add(key)
            alternatives.append(
                {
                    "provider_id": alt.get("provider_id", ""),
                    "model_id": alt.get("model_id", ""),
                    "monthly_cost": float(alt.get("monthly_cost") or 0),
                    "tier": alt.get("tier", ""),
                }
            )
    return strategies, alternatives, recommended_model


def _build_report_url(report: OptimizationReport) -> Optional[str]:
    """Build a public report link when the report is shared, else None."""
    token = getattr(report, "public_share_token", None)
    if getattr(report, "is_public", False) and token:
        return f"{settings.PUBLIC_BASE_URL}/shared/{token}"
    return None


async def create_lead_and_notify(
    session: AsyncSession,
    email: str,
    report_id: UUID,
    email_service: EmailService,
    report: OptimizationReport,
) -> Lead:
    """Create a lead and attempt to email the report.

    The lead is always persisted. On a successful Brevo response the lead is
    marked email_sent=True with the current UTC timestamp; on failure the lead
    remains email_sent=False/None and the reason is logged without secrets.
    """
    lead = await create_lead(session=session, email=email, report_id=report_id)
    # Ensure the in-memory lead reflects the persisted (not-yet-sent) state.
    lead.email_sent = False
    lead.email_sent_at = None

    try:
        strategies, alternatives, recommended_model = _extract_email_content(
            report.optimization_results
        )
        report_url = _build_report_url(report)
        sent = await email_service.send_report_email(
            to_email=lead.email,
            report_title=report.title,
            report_id=report.id,
            current_monthly_cost=report.current_monthly_cost,
            optimized_monthly_cost=report.optimized_monthly_cost,
            monthly_savings=report.monthly_savings,
            annual_savings=report.annual_savings,
            savings_percentage=report.savings_percentage,
            strategies=strategies,
            alternatives=alternatives,
            created_at=report.created_at.isoformat() if report.created_at else "",
            recommended_model=recommended_model,
            report_url=report_url,
        )
        if sent:
            lead.email_sent = True
            lead.email_sent_at = datetime.now(timezone.utc)
            await session.commit()
            await session.refresh(lead)
    except EmailSendError as e:
        logger.error(
            "Email delivery failed for lead (report_id=%s, email=%s): %s",
            report_id,
            email,
            str(e),
        )
    return lead


async def create_lead(
    session: AsyncSession,
    email: str,
    report_id: UUID,
) -> Lead:
    """Create and persist a new lead."""
    lead = Lead(
        email=email,
        report_id=report_id,
    )
    session.add(lead)
    await session.commit()
    await session.refresh(lead)
    return lead


async def get_lead_by_email_and_report(
    session: AsyncSession,
    email: str,
    report_id: UUID,
) -> Optional[Lead]:
    """Check if a lead already exists for this email and report."""
    result = await session.execute(
        select(Lead).where(
            and_(Lead.email == email, Lead.report_id == report_id)
        )
    )
    return result.scalar_one_or_none()


async def get_leads_by_report(session: AsyncSession, report_id: UUID) -> list[Lead]:
    """Get all leads associated with a report."""
    result = await session.execute(
        select(Lead).where(Lead.report_id == report_id)
    )
    return list(result.scalars().all())
