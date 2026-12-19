# Lead capture API endpoints
import logging
from uuid import UUID
from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas import LeadCreate, LeadResponse, ErrorResponse
from app.services import leads as lead_service, reports as report_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/leads",
    response_model=LeadResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid request data"},
        404: {"model": ErrorResponse, "description": "Report not found"},
        409: {"model": ErrorResponse, "description": "Duplicate lead"},
        500: {"model": ErrorResponse, "description": "Database error"},
    },
)
async def create_lead(
    lead_in: LeadCreate,
    session: AsyncSession = Depends(get_db),
) -> LeadResponse:
    """Capture a lead (email) associated with an optimization report."""
    # Verify the report exists
    report = await report_service.get_report(session=session, report_id=lead_in.report_id)
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found",
        )

    # Check for duplicate lead
    existing = await lead_service.get_lead_by_email_and_report(
        session=session,
        email=lead_in.email,
        report_id=lead_in.report_id,
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A lead with this email already exists for this report",
        )

    try:
        lead = await lead_service.create_lead(
            session=session,
            email=lead_in.email,
            report_id=lead_in.report_id,
        )
        return LeadResponse.model_validate(lead)
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to create lead: %s", str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to capture lead",
        )
