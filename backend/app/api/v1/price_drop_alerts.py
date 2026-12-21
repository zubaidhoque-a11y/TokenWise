# Price Drop Alert API endpoints
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas import (
    ErrorResponse,
    PriceDropAlertCreate,
    PriceDropAlertResponse,
)
from app.services import price_drop_alerts as alert_service
from app.services import reports as report_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/price-drop-alerts",
    response_model=PriceDropAlertResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid request data"},
        404: {"model": ErrorResponse, "description": "Report not found"},
        500: {"model": ErrorResponse, "description": "Database error"},
    },
)
async def create_price_drop_alert(
    alert_in: PriceDropAlertCreate,
    session: AsyncSession = Depends(get_db),
) -> PriceDropAlertResponse:
    """Sign up for price-drop alerts associated with an optimization report."""
    # Verify the report exists when a report_id is provided
    if alert_in.report_id is not None:
        report = await report_service.get_report(session=session, report_id=alert_in.report_id)
        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Report not found",
            )

    try:
        alert = await alert_service.create_price_drop_alert(
            session=session,
            email=alert_in.email,
            report_id=alert_in.report_id,
            monthly_savings=alert_in.monthly_savings,
        )
        return PriceDropAlertResponse.model_validate(alert)
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to create price-drop alert: %s", type(e).__name__)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create price-drop alert",
        )
