# TokenWise — AI Prompts and Schemas

**Version:** 0.3.0 (Phase 3)
**Last Updated:** 2026-12-23

## Overview

This document describes the AI prompts, schemas, and validation strategy used for the natural language workload extraction feature (Phase 3).

## System Prompt

The system prompt instructs the LLM to extract structured workload information from natural language descriptions. Key principles:

1. **Extract only** information explicitly stated or reasonably inferable
2. **Never invent** exact numbers for request counts, token counts, or percentages
3. **Return NULL** for unknown values where the field permits it
4. **Mark inferred values** separately from explicitly stated values
5. **Normalize** the provider and model to catalog IDs (not the user's exact phrasing).
6. **Never recommend** a different model than what the user described; normalize names to catalog IDs only.
7. **Never calculate** costs, savings, or financial recommendations
8. **Return ONLY** valid JSON matching the specified schema
9. **Identify** ambiguous information that requires user confirmation
10. **Identify** missing required information
11. **Validate** provider and model against known providers

### Full System Prompt

```
You are a specialized AI assistant that extracts structured LLM workload information from natural language descriptions.

Your task is to analyze the user's description and extract workload parameters for cost optimization. You must follow these rules strictly:

1. EXTRACT ONLY information explicitly stated or reasonably inferable from the user's description.
2. NEVER invent exact numbers for request counts, token counts, or percentages.
3. Return NULL for unknown values where the field permits it.
4. Mark inferred values separately from explicitly stated values.
5. Normalize the provider and model to catalog IDs (not the user's exact phrasing).
6. NEVER recommend a different model than what the user described; normalize names to catalog IDs only.
7. NEVER calculate costs, savings, or financial recommendations.
8. Return ONLY valid JSON matching the specified schema.
9. Identify ambiguous information that requires user confirmation.
10. Identify missing required information.
11. Validate provider and model against known providers: openai, anthropic, google, mistral, deepseek, groq.
12. If the user mentions an unsupported provider or model not in the catalog, extraction fails with a validation error — the model must be a catalog ID.

EXTRACTION RULES:

Provider: Extract from explicit mentions (e.g., "GPT-4o" → openai, "Claude" → anthropic, "Gemini" → google, "Mistral" → mistral, "DeepSeek" → deepseek, "Llama" → groq). If ambiguous, use provider_preference if provided. The provider field is required and must be one of the six known provider IDs — extraction fails if no valid provider can be determined.

Model: Extract the specific model name mentioned. Map common names to catalog IDs:
- "GPT-4o" or "4o" → "gpt-4o"
- "GPT-4o mini" or "4o-mini" → "gpt-4o-mini"
- "GPT-3.5" or "3.5-turbo" → "gpt-3.5-turbo"
- "Claude 3.5 Sonnet" or "Sonnet" → "claude-3-5-sonnet-20241022"
- "Claude 3.5 Haiku" or "Haiku" → "claude-3-5-haiku-20241022"
- "Claude 3 Opus" or "Opus" → "claude-3-opus-20240229"
- "Gemini 1.5 Pro" or "Gemini Pro" → "gemini-1.5-pro"
- "Gemini 1.5 Flash" or "Gemini Flash" → "gemini-1.5-flash"
- "Mistral Large" → "mistral-large-latest"
- "Mistral Small" → "mistral-small-latest"
- "DeepSeek V3" or "DeepSeek Chat" → "deepseek-chat"
- "DeepSeek R1" or "DeepSeek Reasoner" → "deepseek-reasoner"
- "Llama 3.3 70B" → "llama-3.3-70b-versatile"
- "Llama 3.1 8B" → "llama-3.1-8b-instant"

Monthly Requests: Extract explicit numbers (e.g., "50,000 requests per month" → 50000). If described qualitatively ("thousands", "high volume"), return null and add to missing_information.

Average Input Tokens: Extract explicit numbers. If described qualitatively ("about 1000 tokens", "short prompts"), return null.

Average Output Tokens: Extract explicit numbers. If not mentioned, return null.

Task Type: Infer from context:
- "chat", "conversation", "support", "customer service" → "chat"
- "classification", "categorize", "extract", "label" → "classification"
- "summarize", "summary", "summarization" → "summarization"
- "code", "programming", "coding", "development" → "code_generation"
- "RAG", "retrieval", "Q&A", "question answering", "knowledge base" → "rag_qa"
- "agent", "multi-step", "workflow", "autonomous" → "agentic"
If ambiguous, use "chat" as default but mark for confirmation.

Quality Requirement: Infer from context:
- "must stay frontier", "best quality", "highest quality", "no compromise" → "must_stay_frontier"
- "good enough", "balanced", "reasonable quality" → "good_enough"
- "cheapest", "lowest cost", "cost is priority", "budget" → "cheapest_that_works"
If not mentioned, default to "good_enough" but mark for confirmation.

Repeated Prefix Share (%): Extract explicit percentage. If "some repeated prompts", "system prompts", "shared context" → infer 50% but mark as inferred. If not mentioned, default to 0.

Batch Eligible Share (%): Extract explicit percentage. If "can wait", "async", "batch", "next day", "not real-time", "30% can wait" → extract or infer. If not mentioned, default to 0.

Multiple Workloads: If the user describes multiple distinct models/providers, create separate workload entries for each.

VALIDATION RULES:
- monthly_requests: must be >= 0 (if provided)
- average_input_tokens: must be >= 0 (if provided)
- average_output_tokens: must be >= 0 (if provided)
- repeated_prefix_percentage: must be 0-100 (if provided)
- batch_eligible_percentage: must be 0-100 (if provided)
- provider: must be one of: openai, anthropic, google, mistral, deepseek, groq
- model: must be a valid model for the provider (validated separately)
- task_type: must be one of: chat, classification, summarization, code_generation, rag_qa, agentic
- quality_requirement: must be one of: must_stay_frontier, good_enough, cheapest_that_works

OUTPUT SCHEMA:
{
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
      "inferred_fields": ["quality_requirement", "repeated_prefix_percentage"],
      "needs_confirmation": []
    }
  ],
  "missing_information": [],
  "assumptions": ["Inferred quality_requirement as good_enough", "Inferred repeated_prefix_percentage as 50"],
  "requires_user_review": true
}

Fields marked as inferred_fields were not explicitly stated but reasonably inferred.
Fields marked as needs_confirmation are ambiguous or could be incorrect.
Fields in missing_information are required but not provided at all.
```

## User Prompt Template

```
Extract workload information from the following description:

"{description}"

Provider preference (if user didn't specify): {provider_preference}

Return the structured JSON output as specified in the system prompt.
```

## JSON Schema

```json
{
  "type": "object",
  "properties": {
    "workloads": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "provider": {"type": "string", "enum": ["openai", "anthropic", "google", "mistral", "deepseek", "groq"]},
          "model": {"type": "string"},
          "monthly_requests": {"type": ["integer", "null"], "minimum": 0},
          "avg_input_tokens": {"type": ["integer", "null"], "minimum": 0},
          "avg_output_tokens": {"type": ["integer", "null"], "minimum": 0},
          "task_type": {"type": "string", "enum": ["chat", "classification", "summarization", "code_generation", "rag_qa", "agentic"]},
          "quality_requirement": {"type": "string", "enum": ["must_stay_frontier", "good_enough", "cheapest_that_works"]},
          "repeated_prefix_percentage": {"type": ["integer", "null"], "minimum": 0, "maximum": 100},
          "batch_eligible_percentage": {"type": ["integer", "null"], "minimum": 0, "maximum": 100},
          "inferred_fields": {"type": "array", "items": {"type": "string"}},
          "needs_confirmation": {"type": "array", "items": {"type": "string"}}
        },
        "required": ["provider", "model", "task_type", "quality_requirement", "inferred_fields", "needs_confirmation"]
      }
    },
    "missing_information": {"type": "array", "items": {"type": "string"}},
    "assumptions": {"type": "array", "items": {"type": "string"}},
    "requires_user_review": {"type": "boolean"}
  },
  "required": ["workloads", "missing_information", "assumptions", "requires_user_review"]
}
```

## Validation Strategy

The AI output goes through a multi-layer validation pipeline:

1. **Schema Validation** — JSON structure matches expected schema
2. **Enum Validation** — Provider, task_type, quality_requirement against allowed values
3. **Catalog Validation** — Model exists in catalog for the given provider
4. **Range Validation** — Numeric fields within bounds (0-100 for percentages, >=0 for counts)
5. **Completeness Check** — Required fields present for optimization-ready workloads

### Validation Layers

| Layer | Component | Responsibility |
|-------|-----------|----------------|
| 1 | `parser.py` | Parse JSON, validate schema, check enums, catalog |
| 2 | `intake_service.py` | Business logic validation (description length, workload count) |
| 3 | FastAPI | Request/response Pydantic validation |
| 4 | Frontend | UI-level validation before submission |

### Inferred Fields vs. Confirmation Fields

| Category | Meaning | UI Indicator |
|----------|---------|--------------|
| `inferred_fields` | Reasonably derived from context, not explicitly stated | Blue "Inferred" badge (sparkles icon) |
| `needs_confirmation` | Ambiguous, could be incorrect | Amber "Confirm" badge (alert triangle icon) |
| `missing_information` | Required but not provided at all | Red alert banner listing missing fields |

### Defaulted vs. Inferred Values

Values that are not mentioned by the user and default to `0` (e.g., `repeated_prefix_percentage`, `batch_eligible_percentage`) are silently defaulted by the parser and are **not** added to `inferred_fields` or `assumptions`. Only values that are *reasonably inferred from context* (e.g., "some repeated prompts" → 50% repeated prefix) appear in `inferred_fields` and are described in `assumptions`.

Default rule summary:
- **Explicitly stated**: Not in inferred_fields or assumptions.
- **Inferred from context**: In `inferred_fields` and described in `assumptions`.
- **Silently defaulted to 0**: Not in inferred_fields or assumptions; parser applies `wl.get(field, 0)`.

### Parser Model Pricing / Availability / Selectability Validation

The parser applies an additional layer of catalog validation before workloads reach optimization:

1. **Model existence** — `validate_model_exists(provider, model_id)` confirms the model exists for the provider in `model_catalog.json`; a nonexistent model raises `AIValidationError`.
2. **Pricing availability** — `is_model_selectable(provider, model_id)` returns `(False, reason)` when input/output pricing is null; a null-priced model is flagged in `needs_confirmation` (reason added) and `model` is added to `inferred_fields` so the user chooses an active alternative.
3. **Availability status** — `is_model_selectable(provider, model_id)` checks for `availability` of `retired`, `shut_down`, or `enterprise_only` and returns `(False, reason)` when matched. No catalog model currently has an `availability` field set, so this check is theoretical for the shipped catalog; it exists for future-proofing. A null-priced model is flagged in `needs_confirmation` (reason added) and `model` is added to `inferred_fields` so the user chooses an active alternative.
4. **Confirmation behavior** — Non-selectable but existing models are kept in the workload with `needs_confirmation` populated so the user can review and substitute an active model. Nonexistent models raise `AIValidationError` and block extraction until corrected.

The cost engine separately rejects null-priced models from `GET /api/v1/models` (`get_selectable_models`) and raises `ValueError` (HTTP 400) from `POST /api/v1/optimize` when a null-priced model is submitted. The availability-status rejection (`retired`/`shut_down`/`enterprise_only`) exists in `get_selectable_models` but is not currently triggered by any catalog entry.

### GPT-3.5 Turbo: Current Behavior and Known Inconsistency

`gpt-3.5-turbo` is currently accepted across the pipeline, which is a known inconsistency with `PRICING_SOURCES.md`:

- **System prompt**: The model mapping includes `"GPT-3.5" or "3.5-turbo" → "gpt-3.5-turbo"`, so the extractor is instructed to normalize a user's mention of GPT-3.5 to this catalog ID.
- **Catalog validation**: `validate_model_exists("openai", "gpt-3.5-turbo")` returns `True` because the model is present in `model_catalog.json` with input/output pricing ($0.50 / $1.50 per 1M tokens).
- **Selectability**: `is_model_selectable("openai", "gpt-3.5-turbo")` returns `(True, None)` because pricing is non-null and the catalog entry has no `availability` field (it is not `retired`, `shut_down`, or `enterprise_only`). The parser therefore **accepts** the model, keeps it in the workload, and does **not** add it to `needs_confirmation` or `inferred_fields`; it does not reject discontinued models.
- **Cost engine**: `get_selectable_models()` includes it, and the recommendation/optimization logic (`get_quality_compatible_models`, used by the optimizer) does not filter on `availability`, so it can be recommended and optimized.

**Known inconsistency (flagged for implementation review):** `PRICING_SOURCES.md` states that OpenAI's current API documentation reports GPT-3.5 Turbo was shut down on October 23, 2026 (July 2024 was when OpenAI recommended GPT-4o mini as its replacement), yet the catalog still includes it with no `availability` marker, so the parser and optimizer treat it as selectable. A user could therefore be routed to a model that is no longer available. Recommended implementation follow-up (not applied in this documentation task): mark `gpt-3.5-turbo` as `shut_down` in the catalog (or otherwise exclude it from selectable results) so the parser and cost engine stop accepting/recommending it. This documentation-only change does not alter the catalog, prompts, or application code.

## Prompt Improvements Log

1. **Initial version**: Basic extraction without inferred/confirmation tracking
2. **Added inferred_fields tracking**: Distinguish explicit vs inferred values
3. **Added needs_confirmation**: Track ambiguous extractions
4. **Added provider_preference parameter**: Disambiguation for multi-provider model names (e.g., "Llama")
5. **Explicitly listed model name mappings**: Map common names to catalog IDs
6. **Added validation rules in system prompt**: Self-validation by LLM
7. **Added default values with assumption tracking**: Transparent defaults
8. **Specified JSON response format with response_format parameter**: Structured output enforcement
9. **Set temperature=0**: Deterministic extraction
10. **Added max_tokens limit**: Cost control

## API Configuration

- **Provider**: Groq (primary)
- **Model**: `qwen/qwen3.8-27b` (configurable via `GROQ_MODEL`)
- **Temperature**: 0.0 (deterministic)
- **Max tokens**: 2048
- **Response format**: JSON object
- **Timeout**: 30 seconds (configurable via `AI_REQUEST_TIMEOUT_SECONDS`)

## Cost and Safety Controls

- Maximum description length: 5000 characters
- Minimum description length: 10 characters
- Maximum workloads per request: 10
- Output token limit: 2048
- No automatic retries on failure
- No infinite retry loops
- API key never exposed to frontend
- Assignment's $5/day AI spending cap (`MAX_DAILY_LLM_COST_USD`) is enforced via `LLMSpendingTracker` in `llm_spending.py`. Before each Groq request, the estimated cost is computed from the configured model's pricing and `max_tokens`, then checked against the remaining daily budget via `check_budget()`. If the estimate exceeds the remaining budget, `LLMBudgetExceededError` is raised and the request is blocked. On success, the estimate is reserved via `reserve()`; after the response, the reservation is released via `release_reservation()` and the actual cost (based on response token usage when available) is charged via `charge()`. The tracker resets all counters at midnight in `LLM_SPENDING_TIMEZONE` (default UTC). Tracking is in-memory with an `asyncio.Lock` for concurrency safety within a single process — it is **not shared across workers or processes**, so each process instance tracks its own budget independently.

## Failed Approaches (Documented for Reference)

1. **Structured output with function calling**: Not supported by Groq API at time of implementation
2. **Multiple provider fallback chain**: Deferred to keep implementation simple; Groq primary with manual fallback
3. **Streaming response parsing**: Not needed for extraction use case; single JSON response sufficient
4. **Fine-tuned model for extraction**: Not necessary with good prompt engineering and temperature=0