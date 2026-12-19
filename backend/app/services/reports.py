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
