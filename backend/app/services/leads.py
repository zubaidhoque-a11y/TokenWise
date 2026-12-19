# Lead repository
import logging
from typing import Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from app.models import Lead

logger = logging.getLogger(__name__)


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
