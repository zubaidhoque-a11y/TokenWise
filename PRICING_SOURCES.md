# TokenWise — Pricing Sources

This document records the official pricing sources used for all model costs in the TokenWise cost engine.

**Last Updated:** 2026-12-23
**Last Verified:** 2025-01-15

## Catalog Source of Truth

The authoritative model catalog is `backend/app/data/model_catalog.json`. It contains 14 models across 6 providers (OpenAI, Anthropic, Google, Mistral, DeepSeek, Groq). Every catalog model has input and output pricing and is selectable for optimization; `cache_read_price_per_million`, `cache_write_price_per_million`, `batch_supported`, and `batch_discount` may be null where the provider does not advertise them.

## Exact Model IDs and Provider Mapping

| Provider ID | Provider | Catalog Model ID | Tier | Supported Tasks |
|---|---|---|---|---|
| openai | OpenAI | gpt-4o | frontier | chat, summarization, code_generation, rag_qa, agentic |
| openai | OpenAI | gpt-4o-mini | mid | chat, summarization, code_generation, rag_qa |
| openai | OpenAI | gpt-3.5-turbo | economical | chat, classification, summarization |
| anthropic | Anthropic | claude-3-5-sonnet-20241022 | frontier | chat, summarization, code_generation, rag_qa, agentic |
| anthropic | Anthropic | claude-3-5-haiku-20241022 | mid | chat, classification, summarization, code_generation, rag_qa |
| anthropic | Anthropic | claude-3-opus-20240229 | frontier | chat, summarization, code_generation, rag_qa, agentic |
| google | Google Gemini | gemini-1.5-pro | frontier | chat, summarization, code_generation, rag_qa, agentic |
| google | Google Gemini | gemini-1.5-flash | mid | chat, classification, summarization, code_generation, rag_qa |
| mistral | Mistral AI | mistral-large-latest | frontier | chat, summarization, code_generation, rag_qa, agentic |
| mistral | Mistral AI | mistral-small-latest | mid | chat, classification, summarization, code_generation, rag_qa |
| deepseek | DeepSeek | deepseek-chat | mid | chat, classification, summarization, code_generation, rag_qa |
| deepseek | DeepSeek | deepseek-reasoner | frontier | chat, code_generation, agentic |
| groq | Groq (Llama) | llama-3.3-70b-versatile | mid | chat, classification, summarization, code_generation, rag_qa |
| groq | Groq (Llama) | llama-3.1-8b-instant | economical | chat, classification, summarization |

All 14 catalog models have non-null input and output pricing and no `availability` exclusions in the shipped `model_catalog.json`. The cost engine's `_is_selectable()` function considers a model selectable when it has valid pricing and its `availability` field is not `retired`, `shut_down`, or `enterprise_only`. Since no catalog entry currently sets an `availability` field, all 14 models pass the selectability check.

**Important discrepancy:** OpenAI's current API documentation states that GPT-3.5 Turbo (gpt-3.5-turbo) was shut down on October 23, 2026. (July 2024 was when OpenAI recommended GPT-4o mini as its replacement, not the shutdown date.) The TokenWise catalog still lists gpt-3.5-turbo with historical pricing recorded on 2025-01-15 ($0.50 input / $1.50 output per 1M tokens) and no availability exclusion, so the cost engine treats it as selectable. This catalog entry reflects historical pricing, not current availability. This is a separate catalog/cost-engine issue: the optimizer should not recommend a model that is no longer available, but the shipped catalog does not yet exclude it. The catalog is the internal source of truth for TokenWise calculations but may not match real-world provider availability.

## Pricing Table

| Provider | Model | Model ID | Input Price (per 1M tokens) | Output Price (per 1M tokens) | Cache Read Price | Cache Write Price | Batch Discount | Official Source | Checked Date |
|---|---|---|---:|---:|---:|---:|---|---|---|
| OpenAI | GPT-4o | gpt-4o | $2.50 | $10.00 | $1.25 | $5.00 | 50% | https://openai.com/api/pricing/ | 2025-01-15 |
| OpenAI | GPT-4o mini | gpt-4o-mini | $0.15 | $0.60 | $0.075 | $0.30 | 50% | https://openai.com/api/pricing/ | 2025-01-15 |
| OpenAI | GPT-3.5 Turbo | gpt-3.5-turbo | $0.50 | $1.50 | N/A | N/A | 50% | https://openai.com/api/pricing/ | 2025-01-15 |
| Anthropic | Claude 3.5 Sonnet | claude-3-5-sonnet-20241022 | $3.00 | $15.00 | $0.30 | $3.75 | 50% | https://www.anthropic.com/pricing | 2025-01-15 |
| Anthropic | Claude 3.5 Haiku | claude-3-5-haiku-20241022 | $0.80 | $4.00 | $0.08 | $1.00 | 50% | https://www.anthropic.com/pricing | 2025-01-15 |
| Anthropic | Claude 3 Opus | claude-3-opus-20240229 | $15.00 | $75.00 | $1.50 | $18.75 | 50% | https://www.anthropic.com/pricing | 2025-01-15 |
| Google | Gemini 1.5 Pro | gemini-1.5-pro | $1.25 | $5.00 | N/A | N/A | N/A | https://ai.google.dev/pricing | 2025-01-15 |
| Google | Gemini 1.5 Flash | gemini-1.5-flash | $0.075 | $0.30 | N/A | N/A | N/A | https://ai.google.dev/pricing | 2025-01-15 |
| Mistral | Mistral Large | mistral-large-latest | $2.00 | $6.00 | N/A | N/A | N/A | https://mistral.ai/pricing/ | 2025-01-15 |
| Mistral | Mistral Small | mistral-small-latest | $0.20 | $0.60 | N/A | N/A | N/A | https://mistral.ai/pricing/ | 2025-01-15 |
| DeepSeek | DeepSeek V3 | deepseek-chat | $0.14 | $0.28 | N/A | N/A | N/A | https://api-docs.deepseek.com/quick_start/pricing | 2025-01-15 |
| DeepSeek | DeepSeek R1 | deepseek-reasoner | $0.55 | $2.19 | N/A | N/A | N/A | https://api-docs.deepseek.com/quick_start/pricing | 2025-01-15 |
| Groq | Llama 3.3 70B | llama-3.3-70b-versatile | $0.59 | $0.79 | N/A | N/A | N/A | https://console.groq.com/pricing | 2025-01-15 |
| Groq | Llama 3.1 8B | llama-3.1-8b-instant | $0.05 | $0.08 | N/A | N/A | N/A | https://console.groq.com/pricing | 2025-01-15 |

## Notes

1. **Prices are in USD per 1 million tokens** (both input and output).
2. **Cache pricing** is only present for OpenAI and Anthropic models in the catalog.
3. **Batch processing** discounts are only present for OpenAI and Anthropic models in the catalog (50% off).
4. Google, Mistral, DeepSeek, and Groq entries have null cache pricing and `batch_supported: false` in the catalog.
5. All prices are for standard pay-as-you-go usage. Enterprise/committed capacity pricing is not included (the 20% committed capacity assumption in `capacity.py` is an assignment assumption, not an actual provider discount).
6. **Historical vs current pricing:** The prices listed above were verified on 2025-01-15 and are used by the TokenWise cost engine as recorded in `model_catalog.json`. Provider prices may have changed since that date. TokenWise does not perform live price re-verification; the catalog values are historical snapshots, not current provider rates.
7. **OpenAI GPT-3.5 Turbo:** OpenAI's current API documentation states that gpt-3.5-turbo was shut down on October 23, 2026 (July 2024 was when OpenAI recommended GPT-4o mini as its replacement). The TokenWise catalog still lists it with historical pricing (verified 2025-01-15) and treats it as selectable. This catalog entry reflects historical pricing, not current availability, and is a separate catalog/cost-engine issue: the optimizer should not recommend a model that is no longer available, but the catalog does not yet exclude it.

## Verification Methodology

Each model's pricing was verified by:
1. Visiting the official provider pricing page
2. Locating the specific model pricing
3. Recording input, output, cache (if available), and batch (if available) prices
4. Recording the source URL and verification date

Historical pricing verification and current model availability are separate checks. A model may have a documented historical price while no longer being available from its provider. Such models may remain in the TokenWise catalog for historical cost calculations, but must be clearly identified as unavailable or discontinued where applicable.

## Future Updates

When updating pricing:
1. Update `backend/app/data/model_catalog.json` with new prices
2. Update `verified_at` date for each model
3. Update this document with new verification dates
4. Re-run cost engine tests to ensure calculations still pass
5. Commit changes with a descriptive message (e.g., "feat: update model pricing to 2025-06-15 rates")
