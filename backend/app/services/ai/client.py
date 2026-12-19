# Groq AI Client
import httpx
import json
import logging
from typing import Optional
from app.core.config import settings
from app.services.ai.exceptions import (
    AIProviderError,
    AITimeoutError,
    AIRateLimitError,
    AIInvalidResponseError,
    AIConfigurationError,
)

logger = logging.getLogger(__name__)


class GroqClient:
    """Client for interacting with the Groq API."""

    def __init__(self):
        self.api_key = settings.GROQ_API_KEY
        self.model = settings.GROQ_MODEL
        self.timeout = float(settings.AI_REQUEST_TIMEOUT_SECONDS)

    def _validate_config(self) -> None:
        if not self.api_key:
            raise AIConfigurationError("GROQ_API_KEY is not configured")

    async def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 2048,
    ) -> dict:
        """
        Send a completion request to Groq API.

        Args:
            system_prompt: The system prompt
            user_prompt: The user prompt
            temperature: Sampling temperature (0.0 for deterministic)
            max_tokens: Maximum tokens in response

        Returns:
            Parsed JSON response from the model

        Raises:
            AIConfigurationError: If API key is not set
            AITimeoutError: If request times out
            AIRateLimitError: If rate limited
            AIProviderError: For other provider errors
            AIInvalidResponseError: If response is not valid JSON
        """
        self._validate_config()

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "response_format": {"type": "json_object"},
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers=headers,
                    json=payload,
                )

                if response.status_code == 429:
                    raise AIRateLimitError("Groq API rate limit exceeded")

                if response.status_code == 401:
                    raise AIProviderError("Invalid Groq API key", status_code=401)

                if response.status_code == 400:
                    raise AIProviderError(f"Groq API bad request: {response.text}", status_code=400)

                if response.status_code == 404:
                    raise AIProviderError("Groq API model not found or not accessible", status_code=404)

                if response.status_code >= 500:
                    raise AIProviderError(f"Groq API server error: {response.status_code}", status_code=response.status_code)

                if response.status_code >= 400:
                    raise AIProviderError(f"Groq API client error: {response.status_code}", status_code=response.status_code)

                response.raise_for_status()
                data = response.json()

        except httpx.TimeoutException:
            raise AITimeoutError(f"Groq API request timed out after {self.timeout}s")
        except httpx.RequestError as e:
            raise AIProviderError(f"Groq API request failed: {str(e)}")

        # Extract content from response
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError):
            raise AIInvalidResponseError("Unexpected response structure from Groq API")

        # Parse JSON content
        try:
            return json.loads(content)
        except json.JSONDecodeError as e:
            raise AIInvalidResponseError(f"Failed to parse JSON from AI response: {str(e)}")


# Singleton instance
_groq_client: Optional[GroqClient] = None


def get_groq_client() -> GroqClient:
    """Get or create the singleton Groq client."""
    global _groq_client
    if _groq_client is None:
        _groq_client = GroqClient()
    return _groq_client