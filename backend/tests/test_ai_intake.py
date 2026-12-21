# AI Intake Tests
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import json
import httpx
from app.services.ai.intake_service import IntakeService
from app.services.ai.client import GroqClient
from app.services.ai.parser import parse_workload_extraction, convert_to_workload_items
from app.services.ai.exceptions import (
    AIConfigurationError,
    AIProviderError,
    AITimeoutError,
    AIRateLimitError,
    AIInvalidResponseError,
    AIValidationError,
)

# Sample valid AI response
VALID_AI_RESPONSE = {
    "workloads": [
        {
            "provider": "openai",
            "model": "gpt-4o",
            "monthly_requests": 50000,
            "avg_input_tokens": 1000,
            "avg_output_tokens": 500,
            "task_type": "chat",
            "quality_requirement": "good_enough",
            "repeated_prefix_percentage": 50,
            "batch_eligible_percentage": 30,
            "inferred_fields": [],
            "needs_confirmation": []
        }
    ],
    "missing_information": [],
    "assumptions": [],
    "requires_user_review": False
}

# Sample AI response with inferred fields
AI_RESPONSE_WITH_INFERRED = {
    "workloads": [
        {
            "provider": "anthropic",
            "model": "claude-3-5-sonnet-20241022",
            "monthly_requests": 20000,
            "avg_input_tokens": 2000,
            "avg_output_tokens": 1000,
            "task_type": "code_generation",
            "quality_requirement": "must_stay_frontier",
            "repeated_prefix_percentage": 30,
            "batch_eligible_percentage": 20,
            "inferred_fields": ["quality_requirement"],
            "needs_confirmation": ["model"]
        }
    ],
    "missing_information": [],
    "assumptions": ["Defaulted quality_requirement to must_stay_frontier based on context"],
    "requires_user_review": True
}


class TestGroqClient:
    """Tests for the GroqClient."""

    @pytest.mark.asyncio
    async def test_complete_success(self):
        """Test successful completion."""
        client = GroqClient()
        client.api_key = "test-key"
        
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{"message": {"content": json.dumps(VALID_AI_RESPONSE)}}]
        }
        mock_response.raise_for_status = MagicMock()
        
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            result = await client.complete("system prompt", "user prompt")
            assert result == VALID_AI_RESPONSE

    @pytest.mark.asyncio
    async def test_complete_missing_api_key(self):
        """Test error when API key is missing."""
        client = GroqClient()
        client.api_key = None
        
        with pytest.raises(AIConfigurationError):
            await client.complete("system prompt", "user prompt")

    @pytest.mark.asyncio
    async def test_complete_timeout(self):
        """Test timeout error."""
        client = GroqClient()
        client.api_key = "test-key"
        
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.side_effect = httpx.TimeoutException("timeout")
            with pytest.raises(AITimeoutError):
                await client.complete("system prompt", "user prompt")

    @pytest.mark.asyncio
    async def test_complete_rate_limit(self):
        """Test rate limit error."""
        client = GroqClient()
        client.api_key = "test-key"
        
        mock_response = MagicMock()
        mock_response.status_code = 429
        
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            with pytest.raises(AIRateLimitError):
                await client.complete("system prompt", "user prompt")

    @pytest.mark.asyncio
    async def test_complete_invalid_key(self):
        """Test invalid API key error."""
        client = GroqClient()
        client.api_key = "test-key"
        
        mock_response = MagicMock()
        mock_response.status_code = 401
        
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            with pytest.raises(AIProviderError) as exc_info:
                await client.complete("system prompt", "user prompt")
            assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    async def test_complete_server_error(self):
        """Test server error."""
        client = GroqClient()
        client.api_key = "test-key"
        
        mock_response = MagicMock()
        mock_response.status_code = 500
        
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            with pytest.raises(AIProviderError) as exc_info:
                await client.complete("system prompt", "user prompt")
            assert exc_info.value.status_code == 500

    @pytest.mark.asyncio
    async def test_complete_invalid_json(self):
        """Test invalid JSON response."""
        client = GroqClient()
        client.api_key = "test-key"
        
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "not valid json"}}]
        }
        mock_response.raise_for_status = MagicMock()
        
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            with pytest.raises(AIInvalidResponseError):
                await client.complete("system prompt", "user prompt")

    @pytest.mark.asyncio
    async def test_complete_malformed_response(self):
        """Test malformed response structure."""
        client = GroqClient()
        client.api_key = "test-key"
        
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"choices": []}
        mock_response.raise_for_status = MagicMock()
        
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            with pytest.raises(AIInvalidResponseError):
                await client.complete("system prompt", "user prompt")


class TestIntakeService:
    """Tests for the IntakeService."""

    @pytest.mark.asyncio
    async def test_extract_workloads_success(self):
        """Test successful workload extraction."""
        service = IntakeService()
        
        with patch.object(service.client, "complete", return_value=VALID_AI_RESPONSE):
            result = await service.extract_workloads("I use GPT-4o for 50,000 requests per month with 1000 input and 500 output tokens.")
            
            assert "workloads" in result
            assert len(result["workloads"]) == 1
            assert result["workloads"][0]["provider"] == "openai"
            assert result["workloads"][0]["model"] == "gpt-4o"

    @pytest.mark.asyncio
    async def test_extract_workloads_multiple(self):
        """Test extraction of multiple workloads."""
        multi_response = {
            "workloads": [
                {
                    "provider": "openai",
                    "model": "gpt-4o",
                    "monthly_requests": 10000,
                    "avg_input_tokens": 1000,
                    "avg_output_tokens": 500,
                    "task_type": "chat",
                    "quality_requirement": "good_enough",
                    "repeated_prefix_percentage": 50,
                    "batch_eligible_percentage": 30,
                    "inferred_fields": [],
                    "needs_confirmation": []
                },
                {
                    "provider": "anthropic",
                    "model": "claude-3-5-sonnet-20241022",
                    "monthly_requests": 5000,
                    "avg_input_tokens": 2000,
                    "avg_output_tokens": 1000,
                    "task_type": "code_generation",
                    "quality_requirement": "must_stay_frontier",
                    "repeated_prefix_percentage": 30,
                    "batch_eligible_percentage": 20,
                    "inferred_fields": [],
                    "needs_confirmation": []
                }
            ],
            "missing_information": [],
            "assumptions": [],
            "requires_user_review": False
        }
        
        service = IntakeService()
        
        with patch.object(service.client, "complete", return_value=multi_response):
            result = await service.extract_workloads("We use GPT-4o for chat and Claude Sonnet for code generation.")
            
            assert len(result["workloads"]) == 2
            assert result["workloads"][0]["provider"] == "openai"
            assert result["workloads"][1]["provider"] == "anthropic"

    @pytest.mark.asyncio
    async def test_extract_workloads_missing_provider(self):
        """Test extraction with missing provider info."""
        response_missing_provider = {
            "workloads": [
                {
                    "provider": "openai",
                    "model": "gpt-4o",
                    "monthly_requests": 50000,
                    "avg_input_tokens": 1000,
                    "avg_output_tokens": 500,
                    "task_type": "chat",
                    "quality_requirement": "good_enough",
                    "repeated_prefix_percentage": 50,
                    "batch_eligible_percentage": 30,
                    "inferred_fields": ["provider"],
                    "needs_confirmation": []
                }
            ],
            "missing_information": ["Workload 1: Confirm provider"],
            "assumptions": ["Inferred provider from model name"],
            "requires_user_review": True
        }
        
        service = IntakeService()
        
        with patch.object(service.client, "complete", return_value=response_missing_provider):
            result = await service.extract_workloads("I use GPT-4o for 50,000 requests.")
            
            assert result["requires_user_review"] is True
            assert len(result["missing_information"]) > 0

    @pytest.mark.asyncio
    async def test_extract_workloads_missing_model(self):
        """Test extraction with missing model info."""
        response_missing_model = {
            "workloads": [
                {
                    "provider": "openai",
                    "model": "gpt-4o",
                    "monthly_requests": 50000,
                    "avg_input_tokens": 1000,
                    "avg_output_tokens": 500,
                    "task_type": "chat",
                    "quality_requirement": "good_enough",
                    "repeated_prefix_percentage": 50,
                    "batch_eligible_percentage": 30,
                    "inferred_fields": [],
                    "needs_confirmation": ["model"]
                }
            ],
            "missing_information": ["Workload 1: Confirm model"],
            "assumptions": [],
            "requires_user_review": True
        }
        
        service = IntakeService()
        
        with patch.object(service.client, "complete", return_value=response_missing_model):
            result = await service.extract_workloads("I use OpenAI for 50,000 requests.")
            
            assert result["requires_user_review"] is True

    @pytest.mark.asyncio
    async def test_extract_workloads_missing_requests(self):
        """Test extraction with missing request volume."""
        response_missing_requests = {
            "workloads": [
                {
                    "provider": "openai",
                    "model": "gpt-4o",
                    "monthly_requests": None,
                    "avg_input_tokens": 1000,
                    "avg_output_tokens": 500,
                    "task_type": "chat",
                    "quality_requirement": "good_enough",
                    "repeated_prefix_percentage": 50,
                    "batch_eligible_percentage": 30,
                    "inferred_fields": [],
                    "needs_confirmation": []
                }
            ],
            "missing_information": ["monthly_requests"],
            "assumptions": [],
            "requires_user_review": True
        }
        
        service = IntakeService()
        
        with patch.object(service.client, "complete", return_value=response_missing_requests):
            result = await service.extract_workloads("I use GPT-4o with 1000 input tokens.")
            
            assert result["requires_user_review"] is True

    @pytest.mark.asyncio
    async def test_extract_workloads_missing_tokens(self):
        """Test extraction with missing token counts."""
        response_missing_tokens = {
            "workloads": [
                {
                    "provider": "openai",
                    "model": "gpt-4o",
                    "monthly_requests": 50000,
                    "avg_input_tokens": None,
                    "avg_output_tokens": None,
                    "task_type": "chat",
                    "quality_requirement": "good_enough",
                    "repeated_prefix_percentage": 50,
                    "batch_eligible_percentage": 30,
                    "inferred_fields": [],
                    "needs_confirmation": []
                }
            ],
            "missing_information": ["avg_input_tokens", "avg_output_tokens"],
            "assumptions": [],
            "requires_user_review": True
        }
        
        service = IntakeService()
        
        with patch.object(service.client, "complete", return_value=response_missing_tokens):
            result = await service.extract_workloads("I use GPT-4o for 50,000 requests.")
            
            assert result["requires_user_review"] is True

    @pytest.mark.asyncio
    async def test_extract_workloads_inferred_values(self):
        """Test that inferred values are marked correctly."""
        service = IntakeService()
        
        with patch.object(service.client, "complete", return_value=AI_RESPONSE_WITH_INFERRED):
            result = await service.extract_workloads("We use Claude Sonnet for code generation.")
            
            workload = result["workloads"][0]
            assert "quality_requirement" in workload["inferred_fields"]
            assert "model" in workload["needs_confirmation"]
            assert result["requires_user_review"] is True

    @pytest.mark.asyncio
    async def test_extract_workloads_ambiguous_values(self):
        """Test that ambiguous values require confirmation."""
        response_ambiguous = {
            "workloads": [
                {
                    "provider": "openai",
                    "model": "gpt-4o",
                    "monthly_requests": 50000,
                    "avg_input_tokens": 1000,
                    "avg_output_tokens": 500,
                    "task_type": "chat",
                    "quality_requirement": "good_enough",
                    "repeated_prefix_percentage": 50,
                    "batch_eligible_percentage": 30,
                    "inferred_fields": [],
                    "needs_confirmation": ["quality_requirement", "repeated_prefix_percentage"]
                }
            ],
            "missing_information": [],
            "assumptions": ["Ambiguous quality requirement defaulted to good_enough"],
            "requires_user_review": True
        }
        
        service = IntakeService()
        
        with patch.object(service.client, "complete", return_value=response_ambiguous):
            result = await service.extract_workloads("I use GPT-4o for customer support.")
            
            assert "quality_requirement" in result["workloads"][0]["needs_confirmation"]
            assert "repeated_prefix_percentage" in result["workloads"][0]["needs_confirmation"]

    @pytest.mark.asyncio
    async def test_extract_workloads_invalid_provider(self):
        """Test extraction with invalid provider."""
        response_invalid_provider = {
            "workloads": [
                {
                    "provider": "invalid_provider",
                    "model": "some-model",
                    "monthly_requests": 50000,
                    "avg_input_tokens": 1000,
                    "avg_output_tokens": 500,
                    "task_type": "chat",
                    "quality_requirement": "good_enough",
                    "repeated_prefix_percentage": 50,
                    "batch_eligible_percentage": 30,
                    "inferred_fields": [],
                    "needs_confirmation": []
                }
            ],
            "missing_information": [],
            "assumptions": [],
            "requires_user_review": False
        }
        
        service = IntakeService()
        
        with patch.object(service.client, "complete", return_value=response_invalid_provider):
            with pytest.raises(AIValidationError) as exc_info:
                await service.extract_workloads("I use invalid provider.")
            assert "Invalid provider" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_extract_workloads_invalid_json(self):
        """Test handling of invalid JSON from AI."""
        service = IntakeService()
        
        with patch.object(service.client, "complete", side_effect=AIInvalidResponseError("Invalid JSON")):
            with pytest.raises(AIInvalidResponseError):
                await service.extract_workloads("Some description.")

    @pytest.mark.asyncio
    async def test_extract_workloads_invalid_model(self):
        """Test extraction with invalid model for provider."""
        response_invalid_model = {
            "workloads": [
                {
                    "provider": "openai",
                    "model": "nonexistent-model",
                    "monthly_requests": 50000,
                    "avg_input_tokens": 1000,
                    "avg_output_tokens": 500,
                    "task_type": "chat",
                    "quality_requirement": "good_enough",
                    "repeated_prefix_percentage": 50,
                    "batch_eligible_percentage": 30,
                    "inferred_fields": [],
                    "needs_confirmation": []
                }
            ],
            "missing_information": [],
            "assumptions": [],
            "requires_user_review": False
        }
        
        service = IntakeService()
        
        with patch.object(service.client, "complete", return_value=response_invalid_model):
            with pytest.raises(AIValidationError) as exc_info:
                await service.extract_workloads("I use nonexistent model.")
            assert "not found for provider" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_extract_workloads_negative_values(self):
        """Test extraction with negative numeric values."""
        response_negative = {
            "workloads": [
                {
                    "provider": "openai",
                    "model": "gpt-4o",
                    "monthly_requests": -100,
                    "avg_input_tokens": 1000,
                    "avg_output_tokens": 500,
                    "task_type": "chat",
                    "quality_requirement": "good_enough",
                    "repeated_prefix_percentage": 50,
                    "batch_eligible_percentage": 30,
                    "inferred_fields": [],
                    "needs_confirmation": []
                }
            ],
            "missing_information": [],
            "assumptions": [],
            "requires_user_review": False
        }
        
        service = IntakeService()
        
        with patch.object(service.client, "complete", return_value=response_negative):
            with pytest.raises(AIValidationError) as exc_info:
                await service.extract_workloads("I use GPT-4o for -100 requests.")
            assert "non-negative" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_extract_workloads_invalid_percentage(self):
        """Test extraction with invalid percentage values."""
        response_invalid_pct = {
            "workloads": [
                {
                    "provider": "openai",
                    "model": "gpt-4o",
                    "monthly_requests": 50000,
                    "avg_input_tokens": 1000,
                    "avg_output_tokens": 500,
                    "task_type": "chat",
                    "quality_requirement": "good_enough",
                    "repeated_prefix_percentage": 150,
                    "batch_eligible_percentage": 30,
                    "inferred_fields": [],
                    "needs_confirmation": []
                }
            ],
            "missing_information": [],
            "assumptions": [],
            "requires_user_review": False
        }
        
        service = IntakeService()
        
        with patch.object(service.client, "complete", return_value=response_invalid_pct):
            with pytest.raises(AIValidationError) as exc_info:
                await service.extract_workloads("I use GPT-4o with 150% prefix share.")
            assert "0-100" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_extract_workloads_empty_description(self):
        """Test extraction with empty description."""
        service = IntakeService()
        
        with pytest.raises(AIValidationError) as exc_info:
            await service.extract_workloads("")
        assert "empty" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_extract_workloads_short_description(self):
        """Test extraction with too short description."""
        service = IntakeService()
        
        with pytest.raises(AIValidationError) as exc_info:
            await service.extract_workloads("Short")
        assert "too short" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_extract_workloads_long_description(self):
        """Test extraction with too long description."""
        service = IntakeService()
        long_desc = "x" * 6000
        
        with pytest.raises(AIValidationError) as exc_info:
            await service.extract_workloads(long_desc)
        assert "too long" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_extract_workloads_missing_api_key(self):
        """Test extraction when API key is not configured."""
        service = IntakeService()
        service.client.api_key = None
        
        with pytest.raises(AIConfigurationError):
            await service.extract_workloads("I use GPT-4o for 50,000 requests.")

    @pytest.mark.asyncio
    async def test_extract_workloads_provider_timeout(self):
        """Test extraction when provider times out."""
        service = IntakeService()
        
        with patch.object(service.client, "complete", side_effect=AITimeoutError("Timeout")):
            with pytest.raises(AITimeoutError):
                await service.extract_workloads("I use GPT-4o for 50,000 requests.")

    @pytest.mark.asyncio
    async def test_extract_workloads_provider_rate_limit(self):
        """Test extraction when provider rate limits."""
        service = IntakeService()
        
        with patch.object(service.client, "complete", side_effect=AIRateLimitError("Rate limited")):
            with pytest.raises(AIRateLimitError):
                await service.extract_workloads("I use GPT-4o for 50,000 requests.")

    @pytest.mark.asyncio
    async def test_extract_workloads_provider_unavailable(self):
        """Test extraction when provider is unavailable."""
        service = IntakeService()
        
        with patch.object(service.client, "complete", side_effect=AIProviderError("Unavailable")):
            with pytest.raises(AIProviderError):
                await service.extract_workloads("I use GPT-4o for 50,000 requests.")

    @pytest.mark.asyncio
    async def test_extract_and_prepare_optimization(self):
        """Test extraction and conversion to optimization format."""
        service = IntakeService()
        
        with patch.object(service.client, "complete", return_value=VALID_AI_RESPONSE):
            result = await service.extract_and_prepare_optimization("I use GPT-4o for 50,000 requests.")
            
            assert "extraction" in result
            assert "workload_items" in result
            assert result["complete_workloads"] == 1
            assert result["incomplete_workloads"] == 0
            assert len(result["workload_items"]) == 1
            assert result["workload_items"][0]["provider_id"] == "openai"
            assert result["workload_items"][0]["model_id"] == "gpt-4o"


class TestParser:
    """Tests for the parser module."""

    def test_parse_workload_extraction_valid(self):
        """Test parsing valid extraction."""
        result = parse_workload_extraction(VALID_AI_RESPONSE)
        
        assert "workloads" in result
        assert len(result["workloads"]) == 1
        assert result["workloads"][0]["provider"] == "openai"
        assert result["requires_user_review"] is False

    def test_parse_workload_extraction_missing_keys(self):
        """Test parsing with missing top-level keys."""
        invalid = {"workloads": []}
        
        with pytest.raises(AIInvalidResponseError):
            parse_workload_extraction(invalid)

    def test_parse_workload_extraction_empty_workloads(self):
        """Test parsing with empty workloads array."""
        invalid = {
            "workloads": [],
            "missing_information": [],
            "assumptions": [],
            "requires_user_review": True
        }
        
        with pytest.raises(AIValidationError):
            parse_workload_extraction(invalid)

    def test_parse_workload_extraction_invalid_provider(self):
        """Test parsing with invalid provider."""
        invalid = {
            "workloads": [{
                "provider": "invalid",
                "model": "gpt-4o",
                "task_type": "chat",
                "quality_requirement": "good_enough",
                "inferred_fields": [],
                "needs_confirmation": []
            }],
            "missing_information": [],
            "assumptions": [],
            "requires_user_review": True
        }
        
        with pytest.raises(AIValidationError):
            parse_workload_extraction(invalid)

    def test_parse_workload_extraction_invalid_model(self):
        """Test parsing with invalid model."""
        invalid = {
            "workloads": [{
                "provider": "openai",
                "model": "nonexistent",
                "task_type": "chat",
                "quality_requirement": "good_enough",
                "inferred_fields": [],
                "needs_confirmation": []
            }],
            "missing_information": [],
            "assumptions": [],
            "requires_user_review": True
        }
        
        with pytest.raises(AIValidationError):
            parse_workload_extraction(invalid)

    def test_parse_workload_extraction_negative_values(self):
        """Test parsing with negative values."""
        invalid = {
            "workloads": [{
                "provider": "openai",
                "model": "gpt-4o",
                "monthly_requests": -1,
                "avg_input_tokens": 1000,
                "avg_output_tokens": 500,
                "task_type": "chat",
                "quality_requirement": "good_enough",
                "repeated_prefix_percentage": 50,
                "batch_eligible_percentage": 30,
                "inferred_fields": [],
                "needs_confirmation": []
            }],
            "missing_information": [],
            "assumptions": [],
            "requires_user_review": True
        }
        
        with pytest.raises(AIValidationError):
            parse_workload_extraction(invalid)

    def test_parse_workload_extraction_invalid_percentage(self):
        """Test parsing with invalid percentage."""
        invalid = {
            "workloads": [{
                "provider": "openai",
                "model": "gpt-4o",
                "monthly_requests": 50000,
                "avg_input_tokens": 1000,
                "avg_output_tokens": 500,
                "task_type": "chat",
                "quality_requirement": "good_enough",
                "repeated_prefix_percentage": 150,
                "batch_eligible_percentage": 30,
                "inferred_fields": [],
                "needs_confirmation": []
            }],
            "missing_information": [],
            "assumptions": [],
            "requires_user_review": True
        }
        
        with pytest.raises(AIValidationError):
            parse_workload_extraction(invalid)

    def test_convert_to_workload_items_complete(self):
        """Test conversion of complete workloads."""
        extraction = {
            "workloads": [{
                "provider": "openai",
                "model": "gpt-4o",
                "monthly_requests": 50000,
                "avg_input_tokens": 1000,
                "avg_output_tokens": 500,
                "task_type": "chat",
                "quality_requirement": "good_enough",
                "repeated_prefix_percentage": 50,
                "batch_eligible_percentage": 30,
                "inferred_fields": [],
                "needs_confirmation": []
            }],
            "missing_information": [],
            "assumptions": [],
            "requires_user_review": False
        }
        
        items = convert_to_workload_items(extraction)
        
        assert len(items) == 1
        assert items[0]["provider_id"] == "openai"
        assert items[0]["model_id"] == "gpt-4o"
        assert items[0]["monthly_requests"] == 50000

    def test_convert_to_workload_items_incomplete(self):
        """Test that incomplete workloads are skipped."""
        extraction = {
            "workloads": [{
                "provider": "openai",
                "model": "gpt-4o",
                "monthly_requests": None,
                "avg_input_tokens": 1000,
                "avg_output_tokens": 500,
                "task_type": "chat",
                "quality_requirement": "good_enough",
                "repeated_prefix_percentage": 50,
                "batch_eligible_percentage": 30,
                "inferred_fields": [],
                "needs_confirmation": []
            }],
            "missing_information": [],
            "assumptions": [],
            "requires_user_review": True
        }
        
        items = convert_to_workload_items(extraction)
        
        assert len(items) == 0

    def test_convert_to_workload_items_mixed(self):
        """Test conversion with mix of complete and incomplete."""
        extraction = {
            "workloads": [
                {
                    "provider": "openai",
                    "model": "gpt-4o",
                    "monthly_requests": 50000,
                    "avg_input_tokens": 1000,
                    "avg_output_tokens": 500,
                    "task_type": "chat",
                    "quality_requirement": "good_enough",
                    "repeated_prefix_percentage": 50,
                    "batch_eligible_percentage": 30,
                    "inferred_fields": [],
                    "needs_confirmation": []
                },
                {
                    "provider": "anthropic",
                    "model": "claude-3-5-sonnet-20241022",
                    "monthly_requests": None,
                    "avg_input_tokens": 2000,
                    "avg_output_tokens": 1000,
                    "task_type": "code_generation",
                    "quality_requirement": "must_stay_frontier",
                    "repeated_prefix_percentage": 30,
                    "batch_eligible_percentage": 20,
                    "inferred_fields": [],
                    "needs_confirmation": []
                }
            ],
            "missing_information": [],
            "assumptions": [],
            "requires_user_review": True
        }
        
        items = convert_to_workload_items(extraction)
        
        assert len(items) == 1
        assert items[0]["provider_id"] == "openai"


class TestIntakeAPI:
    """Integration tests for the intake API endpoint."""

    @pytest.mark.asyncio
    async def test_parse_endpoint_success(self):
        """Test successful intake parse via API."""
        from httpx import ASGITransport, AsyncClient
        from app.main import app
        
        mock_service = AsyncMock()
        mock_service.extract_workloads.return_value = VALID_AI_RESPONSE
        
        with patch("app.api.v1.intake.get_intake_service", return_value=mock_service):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as ac:
                response = await ac.post("/api/v1/intake/parse", json={
                    "description": "I use GPT-4o for 50,000 requests per month with 1000 input and 500 output tokens.",
                    "provider_preference": "openai"
                })
            
            assert response.status_code == 200
            data = response.json()
            assert "workloads" in data
            assert len(data["workloads"]) == 1

    @pytest.mark.asyncio
    async def test_parse_endpoint_validation_error(self):
        """Test intake parse with validation error (business logic, not Pydantic)."""
        from httpx import ASGITransport, AsyncClient
        from app.main import app
        
        mock_service = AsyncMock()
        mock_service.extract_workloads.side_effect = AIValidationError("Description too short")
        
        with patch("app.api.v1.intake.get_intake_service", return_value=mock_service):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as ac:
                response = await ac.post("/api/v1/intake/parse", json={
                    "description": "I use GPT-4o for 50 requests per month with 1000 input tokens.",  # valid length but invalid content
                    "provider_preference": "openai"
                })
            
            assert response.status_code == 400
            data = response.json()
            assert "detail" in data

    @pytest.mark.asyncio
    async def test_parse_endpoint_missing_api_key(self):
        """Test intake parse when AI not configured."""
        from httpx import ASGITransport, AsyncClient
        from app.main import app
        
        mock_service = AsyncMock()
        mock_service.extract_workloads.side_effect = AIConfigurationError("Not configured")
        
        with patch("app.api.v1.intake.get_intake_service", return_value=mock_service):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as ac:
                response = await ac.post("/api/v1/intake/parse", json={
                    "description": "I use GPT-4o for 50,000 requests.",
                    "provider_preference": "openai"
                })
            
            assert response.status_code == 503

    @pytest.mark.asyncio
    async def test_parse_endpoint_timeout(self):
        """Test intake parse timeout."""
        from httpx import ASGITransport, AsyncClient
        from app.main import app
        
        mock_service = AsyncMock()
        mock_service.extract_workloads.side_effect = AITimeoutError("Timeout")
        
        with patch("app.api.v1.intake.get_intake_service", return_value=mock_service):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as ac:
                response = await ac.post("/api/v1/intake/parse", json={
                    "description": "I use GPT-4o for 50,000 requests.",
                    "provider_preference": "openai"
                })
            
            assert response.status_code == 408

    @pytest.mark.asyncio
    async def test_parse_endpoint_rate_limit(self):
        """Test intake parse rate limit."""
        from httpx import ASGITransport, AsyncClient
        from app.main import app
        
        mock_service = AsyncMock()
        mock_service.extract_workloads.side_effect = AIRateLimitError("Rate limited")
        
        with patch("app.api.v1.intake.get_intake_service", return_value=mock_service):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as ac:
                response = await ac.post("/api/v1/intake/parse", json={
                    "description": "I use GPT-4o for 50,000 requests.",
                    "provider_preference": "openai"
                })
            
            assert response.status_code == 429

    @pytest.mark.asyncio
    async def test_parse_endpoint_invalid_response(self):
        """Test intake parse invalid AI response."""
        from httpx import ASGITransport, AsyncClient
        from app.main import app
        
        mock_service = AsyncMock()
        mock_service.extract_workloads.side_effect = AIInvalidResponseError("Invalid response")
        
        with patch("app.api.v1.intake.get_intake_service", return_value=mock_service):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as ac:
                response = await ac.post("/api/v1/intake/parse", json={
                    "description": "I use GPT-4o for 50,000 requests.",
                    "provider_preference": "openai"
                })
            
            assert response.status_code == 500

    @pytest.mark.asyncio
    async def test_parse_endpoint_provider_unavailable(self):
        """Test intake parse provider unavailable."""
        from httpx import ASGITransport, AsyncClient
        from app.main import app
        
        mock_service = AsyncMock()
        mock_service.extract_workloads.side_effect = AIProviderError("Unavailable")
        
        with patch("app.api.v1.intake.get_intake_service", return_value=mock_service):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as ac:
                response = await ac.post("/api/v1/intake/parse", json={
                    "description": "I use GPT-4o for 50,000 requests.",
                    "provider_preference": "openai"
                })
            
            assert response.status_code == 503


def _synthetic_catalog_model(
    provider_id,
    model_id,
    availability,
    input_price=None,
    output_price=None,
):
    """Build a catalog entry for models that do not exist in the verified catalog."""
    return {
        "provider_id": provider_id,
        "provider_name": provider_id.title(),
        "model_id": model_id,
        "display_name": model_id,
        "tier": "mid",
        "supported_tasks": ["chat"],
        "input_price_per_million": input_price,
        "output_price_per_million": output_price,
        "cache_read_price_per_million": None,
        "cache_write_price_per_million": None,
        "batch_supported": True,
        "batch_discount": 0.5,
        "source_url": "https://example.com/pricing",
        "verified_at": "2025-01-15",
        "availability": availability,
        "availability_note": f"Synthetic {availability} model for tests",
    }


class TestParserModelPricingValidation:
    """Test that parser validates model pricing and availability."""

    def test_is_model_selectable_retired_model(self, monkeypatch):
        """Retired models should not be selectable."""
        from app.services.cost_engine import pricing
        from app.services.ai.parser import is_model_selectable
        from app.schemas import ProviderId

        catalog = [dict(m) for m in pricing.load_catalog()]
        catalog.append(_synthetic_catalog_model("anthropic", "retired-model-x", "retired"))
        monkeypatch.setattr(pricing, "_catalog_cache", catalog)

        selectable, reason = is_model_selectable(
            ProviderId.ANTHROPIC, "retired-model-x"
        )
        assert selectable is False
        assert "retired" in reason.lower()

    def test_is_model_selectable_shut_down_model(self, monkeypatch):
        """Shut-down models should not be selectable."""
        from app.services.cost_engine import pricing
        from app.services.ai.parser import is_model_selectable
        from app.schemas import ProviderId

        catalog = [dict(m) for m in pricing.load_catalog()]
        catalog.append(_synthetic_catalog_model("openai", "shut-down-model-x", "shut_down"))
        monkeypatch.setattr(pricing, "_catalog_cache", catalog)

        selectable, reason = is_model_selectable(
            ProviderId.OPENAI, "shut-down-model-x"
        )
        assert selectable is False
        assert "shut_down" in reason.lower()

    def test_is_model_selectable_enterprise_only_model(self, monkeypatch):
        """Enterprise-only models should not be selectable."""
        from app.services.cost_engine import pricing
        from app.services.ai.parser import is_model_selectable
        from app.schemas import ProviderId

        catalog = [dict(m) for m in pricing.load_catalog()]
        catalog.append(
            _synthetic_catalog_model("groq", "enterprise-model-x", "enterprise_only")
        )
        monkeypatch.setattr(pricing, "_catalog_cache", catalog)

        selectable, reason = is_model_selectable(
            ProviderId.GROQ, "enterprise-model-x"
        )
        assert selectable is False
        assert "enterprise_only" in reason.lower()

    def test_is_model_selectable_active_model(self):
        """Active models with valid pricing should be selectable."""
        from app.services.ai.parser import is_model_selectable
        from app.schemas import ProviderId

        # gpt-4o-mini is priced and selectable
        selectable, reason = is_model_selectable(
            ProviderId.OPENAI, "gpt-4o-mini"
        )
        assert selectable is True
        assert reason is None

        # mistral-small-latest is priced and selectable
        selectable, reason = is_model_selectable(
            ProviderId.MISTRAL, "mistral-small-latest"
        )
        assert selectable is True
        assert reason is None

    def test_validate_single_workload_retired_model_adds_confirmation(self, monkeypatch):
        """Retired model in extraction should be added to needs_confirmation, not raise error."""
        from app.services.cost_engine import pricing
        from app.services.ai.parser import parse_workload_extraction

        catalog = [dict(m) for m in pricing.load_catalog()]
        catalog.append(_synthetic_catalog_model("anthropic", "retired-model-x", "retired"))
        monkeypatch.setattr(pricing, "_catalog_cache", catalog)

        raw = {
            "workloads": [
                {
                    "provider": "anthropic",
                    "model": "retired-model-x",
                    "monthly_requests": 10000,
                    "avg_input_tokens": 1000,
                    "avg_output_tokens": 500,
                    "task_type": "chat",
                    "quality_requirement": "must_stay_frontier",
                    "repeated_prefix_percentage": 50,
                    "batch_eligible_percentage": 30,
                    "inferred_fields": [],
                    "needs_confirmation": [],
                }
            ],
            "missing_information": [],
            "assumptions": [],
            "requires_user_review": True,
        }
        result = parse_workload_extraction(raw)
        # Model should be kept but marked for confirmation
        assert len(result["workloads"]) == 1
        assert result["workloads"][0]["model"] == "retired-model-x"
        assert len(result["workloads"][0]["needs_confirmation"]) > 0
        assert "retired" in result["workloads"][0]["needs_confirmation"][0].lower()
        assert len(result["missing_information"]) > 0

    def test_validate_single_workload_active_model_no_confirmation(self):
        """Active model in extraction should not be marked for confirmation."""
        raw = {
            "workloads": [
                {
                    "provider": "openai",
                    "model": "gpt-4o-mini",
                    "monthly_requests": 10000,
                    "avg_input_tokens": 1000,
                    "avg_output_tokens": 500,
                    "task_type": "chat",
                    "quality_requirement": "good_enough",
                    "repeated_prefix_percentage": 50,
                    "batch_eligible_percentage": 30,
                    "inferred_fields": [],
                    "needs_confirmation": [],
                }
            ],
            "missing_information": [],
            "assumptions": [],
            "requires_user_review": False,
        }
        result = parse_workload_extraction(raw)
        assert len(result["workloads"]) == 1
        assert result["workloads"][0]["needs_confirmation"] == []

    def test_get_selectable_models_for_provider_openai(self, monkeypatch):
        """OpenAI should have selectable priced models, excluding unavailable ones."""
        from app.services.cost_engine import pricing
        from app.services.ai.parser import get_selectable_models_for_provider
        from app.schemas import ProviderId

        catalog = [dict(m) for m in pricing.load_catalog()]
        catalog.append(_synthetic_catalog_model("openai", "shut-down-model-x", "shut_down"))
        monkeypatch.setattr(pricing, "_catalog_cache", catalog)

        models = get_selectable_models_for_provider(ProviderId.OPENAI)
        assert "gpt-4o" in models
        assert "gpt-4o-mini" in models
        # gpt-3.5-turbo is priced in the verified catalog, so it is selectable
        assert "gpt-3.5-turbo" in models
        # Synthetic shut-down model must be excluded
        assert "shut-down-model-x" not in models

    def test_get_selectable_models_for_provider_anthropic(self):
        """Anthropic should have its priced catalog models selectable."""
        from app.services.ai.parser import get_selectable_models_for_provider
        from app.schemas import ProviderId

        models = get_selectable_models_for_provider(ProviderId.ANTHROPIC)
        assert len(models) == 3
        assert "claude-3-5-sonnet-20241022" in models
        assert "claude-3-5-haiku-20241022" in models
        assert "claude-3-opus-20240229" in models

    def test_get_selectable_models_for_provider_mistral(self):
        """Mistral should have selectable models (priced but unverified)."""
        from app.services.ai.parser import get_selectable_models_for_provider
        from app.schemas import ProviderId

        models = get_selectable_models_for_provider(ProviderId.MISTRAL)
        assert "mistral-large-latest" in models
        assert "mistral-small-latest" in models
