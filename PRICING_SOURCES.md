# TokenWise — Pricing Sources

This document records the official pricing sources used for all model costs in the TokenWise cost engine.

**Last Updated:** 2026-12-21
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

All 14 catalog models are priced (input_price_per_million and output_price_per_million are non-null) and selectable. There are no `availability` exclusions (retired, shut_down, enterprise_only) in the shipped catalog.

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
2. **Cache pricing** is only available for OpenAI and Anthropic models as of verification date.
3. **Batch processing** discounts are only available for OpenAI and Anthropic models (50% off).
4. Google, Mistral, DeepSeek, and Groq do not publicly offer prompt caching or batch processing discounts as of the verification date.
5. All prices are for standard pay-as-you-go usage. Enterprise/committed capacity pricing is not included (the 20% committed capacity assumption in the cost engine is an assignment assumption, not a real provider discount).
6. Prices may have changed since verification. The cost engine uses these verified prices as a baseline.
7. A newer 17-model catalog (e.g. `claude-haiku-5-5`, `gemini-helium`, `deepseek-flash`, `openai/gpt-oss-20b`) is not recoverable from git history; the 14-entry catalog in `model_catalog.json` is authoritative.

## Verification Methodology

Each model's pricing was verified by:
1. Visiting the official provider pricing page
2. Locating the specific model pricing
3. Recording input, output, cache (if available), and batch (if available) prices
4. Recording the source URL and verification date

Models without verifiable pricing for all required fields are marked as unavailable for cost calculations until pricing is verified.

## Future Updates

When updating pricing:
1. Update `backend/app/data/model_catalog.json` with new prices
2. Update `verified_at` date for each model
3. Update this document with new verification dates
4. Re-run cost engine tests to ensure calculations still pass
5. Commit changes with a descriptive message (e.g., "feat: update model pricing to 2025-06-15 rates")
