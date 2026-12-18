# AI Intake Service
import logging
from typing import Optional
from app.services.ai.client import get_groq_client
from app.services.ai.prompts import SYSTEM_PROMPT, build_user_prompt
from app.services.ai.parser import parse_workload_extraction, convert_to_workload_items
from app.services.ai.exceptions import (
    AIServiceError,
    AIConfigurationError,
    AIProviderError,
    AITimeoutError,
    AIRateLimitError,
    AIInvalidResponseError,
    AIValidationError,
)

logger = logging.getLogger(__name__)


class IntakeService:
    """Service for processing natural language workload descriptions."""

    # Limits
    MAX_DESCRIPTION_LENGTH = 5000
    MIN_DESCRIPTION_LENGTH = 10
    MAX_WORKLOADS_PER_REQUEST = 10

    def __init__(self):
        self.client = get_groq_client()

    def _validate_description(self, description: str) -> None:
        """Validate the user's description."""
        if not description or not description.strip():
            raise AIValidationError("Description cannot be empty")

        if len(description) < self.MIN_DESCRIPTION_LENGTH:
            raise AIValidationError(f"Description too short (minimum {self.MIN_DESCRIPTION_LENGTH} characters)")

        if len(description) > self.MAX_DESCRIPTION_LENGTH:
            raise AIValidationError(f"Description too long (maximum {self.MAX_DESCRIPTION_LENGTH} characters)")

    async def extract_workloads(
        self,
        description: str,
        provider_preference: Optional[str] = None,
    ) -> dict:
        """
        Extract structured workloads from natural language description.

        Args:
            description: User's natural language description
            provider_preference: Optional provider hint for disambiguation

        Returns:
            Validated extraction result with workloads, missing info, assumptions

        Raises:
            AIValidationError: If description is invalid
            AIConfigurationError: If AI service not configured
            AIProviderError: If AI provider returns error
            AITimeoutError: If request times out
            AIRateLimitError: If rate limited
            AIInvalidResponseError: If AI response is malformed
            AIValidationError: If extracted data fails validation
        """
        self._validate_description(description)

        # Build prompts
        user_prompt = build_user_prompt(description, provider_preference)

        # Call AI
        try:
            raw_response = await self.client.complete(
                system_prompt=SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.0,  # Deterministic
                max_tokens=2048,
            )
        except AIServiceError:
            raise
        except Exception as e:
            logger.error(f"Unexpected error calling AI: {e}")
            raise AIProviderError(f"AI service error: {str(e)}")

        # Parse and validate
        try:
            extraction = parse_workload_extraction(raw_response)
        except (AIInvalidResponseError, AIValidationError):
            raise
        except Exception as e:
            logger.error(f"Unexpected error parsing AI response: {e}")
            raise AIInvalidResponseError(f"Failed to parse AI response: {str(e)}")

        # Validate workload count
        if len(extraction["workloads"]) > self.MAX_WORKLOADS_PER_REQUEST:
            raise AIValidationError(
                f"Too many workloads extracted ({len(extraction['workloads'])}). Maximum is {self.MAX_WORKLOADS_PER_REQUEST}."
            )

        return extraction

    async def extract_and_prepare_optimization(
        self,
        description: str,
        provider_preference: Optional[str] = None,
    ) -> dict:
        """
        Extract workloads and convert to optimization-ready format.

        Returns:
            Dictionary with:
            - extraction: Full validated extraction (for review UI)
            - workload_items: List of WorkloadItem dicts ready for optimization
            - complete_workloads: Count of workloads with all required fields
            - incomplete_workloads: Count of workloads missing required fields
        """
        extraction = await self.extract_workloads(description, provider_preference)

        # Convert to workload items for optimization
        workload_items = convert_to_workload_items(extraction)

        complete = len(workload_items)
        incomplete = len(extraction["workloads"]) - complete

        return {
            "extraction": extraction,
            "workload_items": workload_items,
            "complete_workloads": complete,
            "incomplete_workloads": incomplete,
        }


# Singleton instance
_intake_service: Optional[IntakeService] = None


def get_intake_service() -> IntakeService:
    """Get or create the singleton intake service."""
    global _intake_service
    if _intake_service is None:
        _intake_service = IntakeService()
    return _intake_service