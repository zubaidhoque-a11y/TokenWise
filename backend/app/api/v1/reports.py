# Report API endpoints
import logging
from typing import Any
from uuid import UUID
from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas import ReportCreate, ReportResponse, ErrorResponse
from app.services import reports as report_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/reports",
    response_model=ReportResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid request data"},
        500: {"model": ErrorResponse, "description": "Database error"},
    },
)
async def create_report(
    report_in: ReportCreate,
    session: AsyncSession = Depends(get_db),
) -> ReportResponse:
    """Save an optimization report to the database."""
    try:
        report = await report_service.create_report(
            session=session,
            title=report_in.title,
            workload_input=report_in.workload_input,
            optimization_results=report_in.optimization_results,
            current_monthly_cost=report_in.current_monthly_cost,
            optimized_monthly_cost=report_in.optimized_monthly_cost,
            monthly_savings=report_in.monthly_savings,
            annual_savings=report_in.annual_savings,
            savings_percentage=report_in.savings_percentage,
        )
        return ReportResponse.model_validate(report)
    except Exception as e:
        logger.error("Failed to create report: %s", str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save optimization report",
        )


@router.get(
    "/reports/{report_id}",
    response_model=ReportResponse,
    responses={
        404: {"model": ErrorResponse, "description": "Report not found"},
        500: {"model": ErrorResponse, "description": "Database error"},
    },
)
async def get_report(
    report_id: UUID,
    session: AsyncSession = Depends(get_db),
) -> ReportResponse:
    """Retrieve a saved optimization report by ID."""
    try:
        report = await report_service.get_report(session=session, report_id=report_id)
        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Report not found",
            )
        return ReportResponse.model_validate(report)
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to retrieve report %s: %s", report_id, str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve optimization report",
        )
