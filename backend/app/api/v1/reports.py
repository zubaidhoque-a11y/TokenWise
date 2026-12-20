# Report API endpoints
import logging
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas import (
    ReportCreate,
    ReportResponse,
    ErrorResponse,
    PublicShareCreate,
    PublicShareResponse,
    PublicReportResponse,
)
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


@router.post(
    "/reports/{report_id}/share",
    response_model=PublicShareResponse,
    responses={
        404: {"model": ErrorResponse, "description": "Report not found"},
        500: {"model": ErrorResponse, "description": "Database error"},
    },
)
async def generate_share_link(
    report_id: UUID,
    share_in: PublicShareCreate,
    session: AsyncSession = Depends(get_db),
) -> PublicShareResponse:
    """Generate a public share link for an existing report.

    Validates that the report exists and that the requested report_id matches
    the body. Returns a cryptographically secure share token and public URL.
    """
    if share_in.report_id != report_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Report ID in body does not match URL path",
        )

    try:
        report = await report_service.generate_share_link(
            session=session, report_id=report_id
        )
        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Report not found",
            )
        public_url = f"/api/v1/reports/public/{report.public_share_token}"
        assert report.public_share_token is not None
        return PublicShareResponse(
            share_token=report.public_share_token,
            public_url=public_url,
            is_public=report.is_public,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to generate share link for report %s: %s", report_id, str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate public share link",
        )


@router.get(
    "/reports/public/{token}",
    response_model=PublicReportResponse,
    responses={
        404: {"model": ErrorResponse, "description": "Report not found or not public"},
        500: {"model": ErrorResponse, "description": "Database error"},
    },
)
async def get_public_report(
    token: str,
    session: AsyncSession = Depends(get_db),
) -> PublicReportResponse:
    """Retrieve a publicly accessible report by its share token.

    Returns only explicitly approved fields. Private reports are not accessible
    through this endpoint (returns 404 to avoid leaking existence).
    """
    try:
        report = await report_service.get_report_by_public_token(
            session=session, token=token
        )
        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Report not found or not publicly accessible",
            )
        return PublicReportResponse(
            title=report.title,
            current_monthly_cost=report.current_monthly_cost,
            optimized_monthly_cost=report.optimized_monthly_cost,
            monthly_savings=report.monthly_savings,
            annual_savings=report.annual_savings,
            savings_percentage=report.savings_percentage,
            optimization_results=report.optimization_results,
            created_at=report.created_at,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to retrieve public report %s: %s", token, str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve public report",
        )


@router.delete(
    "/reports/{report_id}/share",
    response_model=PublicShareResponse,
    responses={
        404: {"model": ErrorResponse, "description": "Report not found"},
        500: {"model": ErrorResponse, "description": "Database error"},
    },
)
async def disable_share_link(
    report_id: UUID,
    session: AsyncSession = Depends(get_db),
) -> PublicShareResponse:
    """Disable public sharing for a report.

    Clears the share token and marks the report as not public.
    Validates that the report exists before disabling.
    """
    try:
        report = await report_service.disable_public_sharing(
            session=session, report_id=report_id
        )
        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Report not found",
            )
        return PublicShareResponse(
            share_token="",
            public_url="",
            is_public=report.is_public,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to disable sharing for report %s: %s", report_id, str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to disable public sharing",
        )


@router.get(
    "/reports/{report_id}/share/status",
    response_model=PublicShareResponse,
    responses={
        404: {"model": ErrorResponse, "description": "Report not found"},
        500: {"model": ErrorResponse, "description": "Database error"},
    },
)
async def get_share_status(
    report_id: UUID,
    session: AsyncSession = Depends(get_db),
) -> PublicShareResponse:
    """Check whether a report is publicly accessible.

    Returns the current public sharing status and share token (if public).
    """
    try:
        report = await report_service.get_report(session=session, report_id=report_id)
        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Report not found",
            )
        public_url = (
            f"/api/v1/reports/public/{report.public_share_token}"
            if report.public_share_token
            else ""
        )
        return PublicShareResponse(
            share_token=report.public_share_token or "",
            public_url=public_url,
            is_public=report.is_public,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get share status for report %s: %s", report_id, str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get sharing status",
        )
