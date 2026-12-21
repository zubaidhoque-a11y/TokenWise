# Price Drop Alert repository
import logging
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import PriceDropAlert

logger = logging.getLogger(__name__)


async def create_price_drop_alert(
    session: AsyncSession,
    email: str,
    report_id: UUID,
    monthly_savings: float,
) -> PriceDropAlert:
    """Create and persist a new price-drop alert signup."""
    alert = PriceDropAlert(
        email=email,
        report_id=report_id,
        monthly_savings=monthly_savings,
    )
    session.add(alert)
    await session.commit()
    await session.refresh(alert)
    return alert


async def get_price_drop_alert_by_email_and_report(
    session: AsyncSession,
    email: str,
    report_id: UUID,
) -> Optional[PriceDropAlert]:
    """Check if a price-drop alert already exists for this email and report."""
    result = await session.execute(
        select(PriceDropAlert).where(
            and_(PriceDropAlert.email == email, PriceDropAlert.report_id == report_id)
        )
    )
    return result.scalar_one_or_none()


async def get_price_drop_alerts_by_report(
    session: AsyncSession, report_id: UUID
) -> list[PriceDropAlert]:
    """Get all price-drop alerts associated with a report."""
    result = await session.execute(
        select(PriceDropAlert).where(PriceDropAlert.report_id == report_id)
    )
    return list(result.scalars().all())
