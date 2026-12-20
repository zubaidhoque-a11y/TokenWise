# Report repository
import logging
from typing import Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models import OptimizationReport

logger = logging.getLogger(__name__)


async def create_report(
    session: AsyncSession,
    title: str,
    workload_input: dict,
    optimization_results: dict,
    current_monthly_cost: float,
    optimized_monthly_cost: float,
    monthly_savings: float,
    annual_savings: float,
    savings_percentage: Optional[float] = None,
) -> OptimizationReport:
    """Create and persist a new optimization report."""
    report = OptimizationReport(
        title=title,
        workload_input=workload_input,
        optimization_results=optimization_results,
        current_monthly_cost=current_monthly_cost,
        optimized_monthly_cost=optimized_monthly_cost,
        monthly_savings=monthly_savings,
        annual_savings=annual_savings,
        savings_percentage=savings_percentage,
    )
    session.add(report)
    await session.commit()
    await session.refresh(report)
    return report


async def get_report(session: AsyncSession, report_id: UUID) -> Optional[OptimizationReport]:
    """Retrieve a report by ID."""
    result = await session.execute(
        select(OptimizationReport).where(OptimizationReport.id == report_id)
    )
    return result.scalar_one_or_none()


async def generate_share_link(
    session: AsyncSession, report_id: UUID
) -> Optional[OptimizationReport]:
    """Generate a public share link for an existing report.

    Sets a cryptographically secure share token and marks the report as public.
    Returns None if the report does not exist.
    """
    report = await get_report(session=session, report_id=report_id)
    if not report:
        return None
    report.generate_share_token()
    await session.commit()
    await session.refresh(report)
    return report


async def get_report_by_public_token(
    session: AsyncSession, token: str
) -> Optional[OptimizationReport]:
    """Retrieve a publicly accessible report by its share token.

    Returns None if the token is invalid or the report is not public.
    This prevents leaking the existence of private reports.
    """
    result = await session.execute(
        select(OptimizationReport).where(
            OptimizationReport.public_share_token == token,
            OptimizationReport.is_public.is_(True),
        )
    )
    return result.scalar_one_or_none()


async def disable_public_sharing(
    session: AsyncSession, report_id: UUID
) -> Optional[OptimizationReport]:
    """Disable public sharing for a report.

    Clears the share token and marks the report as not public.
    Returns None if the report does not exist.
    """
    report = await get_report(session=session, report_id=report_id)
    if not report:
        return None
    report.disable_public_sharing()
    await session.commit()
    await session.refresh(report)
    return report


async def check_public_access(
    session: AsyncSession, token: str
) -> bool:
    """Check whether a report is publicly accessible via the given token.

    Returns True if the token is valid and the report is public.
    """
    report = await get_report_by_public_token(session=session, token=token)
    return report is not None
