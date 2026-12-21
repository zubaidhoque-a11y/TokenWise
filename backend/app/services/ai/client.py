# Groq AI Client
import httpx
import json
import logging
import time
from typing import Optional
from app.core.config import settings
from app.services.ai.exceptions import (
    AIProviderError,
    AITimeoutError,
    AIRateLimitError,
    AIInvalidResponseError,
    AIConfigurationError,
    LLMBudgetExceededError,
)
from app.services.llm_spending import get_spending_tracker
from app.services.cost_engine.pricing import get_model_by_id

logger = logging.getLogger(__name__)


class GroqClient:
    """Client for interacting with the Groq API."""

    def __init__(self):
        self.api_key = settings.GROQ_API_KEY
        self.model = settings.GROQ_MODEL
        self.timeout = float(settings.AI_REQUEST_TIMEOUT_SECONDS)
        self._spending_tracker = get_spending_tracker()

    def _validate_config(self) -> None:
        if not self.api_key:
            raise AIConfigurationError("GROQ_API_KEY is not configured")

    def _estimate_request_cost(
        self,
        input_text: str,
        max_output_tokens: int,
    ) -> float:
        """
        Estimate the USD cost of an LLM request.

        Uses catalog pricing when available; falls back to a conservative
        per-1M-token estimate when the model is not in the catalog.
        Returns 0.0 if spending protection is disabled (max_daily_cost <= 0).
        """
        if self._spending_tracker.max_daily_cost_usd <= 0:
            return 0.0

        model_info = get_model_by_id("groq", self.model)
        if model_info:
            in_price = model_info.input_price_per_million or 0.0
            out_price = model_info.output_price_per_million or 0.0
        else:
            # Conservative fallback estimate for an unlisted model
            in_price = 1.0
            out_price = 2.0
            logger.warning(
                "Model %s not found in catalog for spending estimation; "
                "using fallback prices ($%.2f/M input, $%.2f/M output)",
                self.model,
                in_price,
                out_price,
            )

        # Rough token estimate: ~4 characters per token for input
        input_tokens = max(1, len(input_text) // 4)
        output_tokens = max_output_tokens

        cost = (
            (input_tokens / 1_000_000.0) * in_price
            + (output_tokens / 1_000_000.0) * out_price
        )
        return round(cost, 6)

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
            LLMBudgetExceededError: If daily LLM budget would be exceeded
        """
        self._validate_config()

        # Estimate and check budget before making the request
        combined_input = system_prompt + "\n" + user_prompt
        estimated_cost = self._estimate_request_cost(combined_input, max_tokens)

        if estimated_cost > 0:
            try:
                await self._spending_tracker.check_budget(estimated_cost)
                await self._spending_tracker.reserve(estimated_cost)
            except LLMBudgetExceededError:
                raise

        try:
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

            start_time = time.time()
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers=headers,
                    json=payload,
                )

                if response.status_code == 429:
                    await self._spending_tracker.release_reservation(estimated_cost)
                    raise AIRateLimitError("Groq API rate limit exceeded")

                if response.status_code == 401:
                    await self._spending_tracker.release_reservation(estimated_cost)
                    raise AIProviderError("Invalid Groq API key", status_code=401)

                if response.status_code == 400:
                    await self._spending_tracker.release_reservation(estimated_cost)
                    raise AIProviderError(f"Groq API bad request: {response.text}", status_code=400)

                if response.status_code == 404:
                    await self._spending_tracker.release_reservation(estimated_cost)
                    raise AIProviderError("Groq API model not found or not accessible", status_code=404)

                if response.status_code >= 500:
                    await self._spending_tracker.release_reservation(estimated_cost)
                    raise AIProviderError(f"Groq API server error: {response.status_code}", status_code=response.status_code)

                if response.status_code >= 400:
                    await self._spending_tracker.release_reservation(estimated_cost)
                    raise AIProviderError(f"Groq API client error: {response.status_code}", status_code=response.status_code)

                response.raise_for_status()
                data = response.json()

        except httpx.TimeoutException:
            await self._spending_tracker.release_reservation(estimated_cost)
            raise AITimeoutError(f"Groq API request timed out after {self.timeout}s")
        except httpx.RequestError as e:
            await self._spending_tracker.release_reservation(estimated_cost)
            raise AIProviderError(f"Groq API request failed: {str(e)}")
        except LLMBudgetExceededError:
            raise

        # Charge the actual estimated cost based on response usage if available
        actual_cost = estimated_cost
        try:
            usage = data.get("usage", {})
            if usage:
                prompt_tokens = usage.get("prompt_tokens", 0)
                completion_tokens = usage.get("completion_tokens", 0)
                model_info = get_model_by_id("groq", self.model)
                if model_info:
                    in_price = model_info.input_price_per_million or 0.0
                    out_price = model_info.output_price_per_million or 0.0
                else:
                    in_price = 1.0
                    out_price = 2.0
                actual_cost = round(
                    (prompt_tokens / 1_000_000.0) * in_price
                    + (completion_tokens / 1_000_000.0) * out_price,
                    6,
                )
        except (KeyError, TypeError, AttributeError):
            # Fall back to pre-reserved estimate
            pass

        # Release reservation and charge actual cost
        if estimated_cost > 0:
            await self._spending_tracker.release_reservation(estimated_cost)
            await self._spending_tracker.charge(actual_cost)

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