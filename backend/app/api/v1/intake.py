# Intake API endpoint
from fastapi import APIRouter, HTTPException, status
from app.schemas import IntakeParseRequest, IntakeParseResponse, ErrorResponse
from app.services.ai import get_intake_service
from app.services.ai.exceptions import (
    AIConfigurationError,
    AIProviderError,
    AITimeoutError,
    AIRateLimitError,
    AIInvalidResponseError,
    AIValidationError,
    LLMBudgetExceededError,
)

router = APIRouter()


@router.post(
    "/intake/parse",
    response_model=IntakeParseResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid request or validation error"},
        408: {"model": ErrorResponse, "description": "Request timeout"},
        429: {"model": ErrorResponse, "description": "Rate limited"},
        500: {"model": ErrorResponse, "description": "AI service error"},
        503: {"model": ErrorResponse, "description": "AI provider unavailable"},
    },
)
async def parse_intake(request: IntakeParseRequest):
    """
    Parse a natural language workload description into structured workload data.

    This endpoint uses an AI provider (Groq) to extract workload information
    from a user's plain English description. The extracted data is validated
    against the model catalog and returned for user review before optimization.

    The user must explicitly confirm the extracted workloads before they
    can be sent to the optimization engine.
    """
    service = get_intake_service()

    try:
        result = await service.extract_workloads(
            description=request.description,
            provider_preference=request.provider_preference,
        )
        return result

    except AIValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))

    except AIConfigurationError as e:
        raise HTTPException(
            status_code=503,
            detail="AI service not configured. Please set GROQ_API_KEY in environment variables.",
        )

    except AITimeoutError:
        raise HTTPException(
            status_code=408,
            detail="AI request timed out. Please try again.",
        )

    except AIRateLimitError:
        raise HTTPException(
            status_code=429,
            detail="AI provider rate limit exceeded. Please wait and try again.",
        )

    except AIProviderError as e:
        # Sanitize error message - don't expose internal details
        if e.status_code == 401:
            raise HTTPException(
                status_code=503,
                detail="AI provider authentication failed. Please check API key configuration.",
            )
        if e.status_code == 404:
            raise HTTPException(
                status_code=503,
                detail="The configured AI model is not available. Please check GROQ_MODEL configuration.",
            )
        raise HTTPException(
            status_code=503,
            detail="AI provider temporarily unavailable. Please try again later.",
        )

    except AIInvalidResponseError as e:
        raise HTTPException(
            status_code=500,
            detail="AI returned an invalid response. Please try again or use manual entry.",
        )

    except LLMBudgetExceededError as e:
        raise HTTPException(
            status_code=429,
            detail=str(e),
        )

    except Exception as e:
        # Catch-all for unexpected errors
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred during workload extraction.",
        )