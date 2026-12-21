# AI Service Exceptions
from typing import Optional


class AIServiceError(Exception):
    """Base exception for AI service errors."""
    pass


class AIProviderError(AIServiceError):
    """Raised when the AI provider returns an error."""
    def __init__(self, message: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.status_code = status_code


class AITimeoutError(AIServiceError):
    """Raised when the AI request times out."""
    pass


class AIRateLimitError(AIServiceError):
    """Raised when the AI provider rate limits the request."""
    pass


class AIInvalidResponseError(AIServiceError):
    """Raised when the AI response is invalid or malformed."""
    pass


class AIValidationError(AIServiceError):
    """Raised when the extracted workload fails validation."""
    pass


class AIConfigurationError(AIServiceError):
    """Raised when AI service is not properly configured."""
    pass


class LLMBudgetExceededError(AIServiceError):
    """Raised when a request would exceed the daily LLM spending budget."""
    pass