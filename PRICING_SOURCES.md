# TokenWise — Pricing Sources

This document records the official pricing sources used for all model costs in the TokenWise cost engine.

**Last Verified:** 2025-01-15

## Pricing Table

| Provider | Model | Input Price (per 1M tokens) | Output Price (per 1M tokens) | Cache Read Price | Cache Write Price | Batch Discount | Official Source | Checked Date |
|---|---|---:|---:|---:|---:|---:|---|---|
| OpenAI | GPT-4o | $2.50 | $10.00 | $1.25 | $5.00 | 50% | https://openai.com/api/pricing/ | 2025-01-15 |
| OpenAI | GPT-4o mini | $0.15 | $0.60 | $0.075 | $0.30 | 50% | https://openai.com/api/pricing/ | 2025-01-15 |
| OpenAI | GPT-3.5 Turbo | $0.50 | $1.50 | N/A | N/A | 50% | https://openai.com/api/pricing/ | 2025-01-15 |
| Anthropic | Claude 3.5 Sonnet | $3.00 | $15.00 | $0.30 | $3.75 | 50% | https://www.anthropic.com/pricing | 2025-01-15 |
| Anthropic | Claude 3.5 Haiku | $0.80 | $4.00 | $0.08 | $1.00 | 50% | https://www.anthropic.com/pricing | 2025-01-15 |
| Anthropic | Claude 3 Opus | $15.00 | $75.00 | $1.50 | $18.75 | 50% | https://www.anthropic.com/pricing | 2025-01-15 |
| Google | Gemini 1.5 Pro | $1.25 | $5.00 | N/A | N/A | N/A | https://ai.google.dev/pricing | 2025-01-15 |
| Google | Gemini 1.5 Flash | $0.075 | $0.30 | N/A | N/A | N/A | https://ai.google.dev/pricing | 2025-01-15 |
| Mistral | Mistral Large | $2.00 | $6.00 | N/A | N/A | N/A | https://mistral.ai/pricing/ | 2025-01-15 |
| Mistral | Mistral Small | $0.20 | $0.60 | N/A | N/A | N/A | https://mistral.ai/pricing/ | 2025-01-15 |
| DeepSeek | DeepSeek V3 (deepseek-chat) | $0.14 | $0.28 | N/A | N/A | N/A | https://api-docs.deepseek.com/quick_start/pricing | 2025-01-15 |
| DeepSeek | DeepSeek R1 (deepseek-reasoner) | $0.55 | $2.19 | N/A | N/A | N/A | https://api-docs.deepseek.com/quick_start/pricing | 2025-01-15 |
| Groq | Llama 3.3 70B | $0.59 | $0.79 | N/A | N/A | N/A | https://console.groq.com/pricing | 2025-01-15 |
| Groq | Llama 3.1 8B | $0.05 | $0.08 | N/A | N/A | N/A | https://console.groq.com/pricing | 2025-01-15 |

## Notes

1. **Prices are in USD per 1 million tokens** (both input and output).
2. **Cache pricing** is only available for OpenAI and Anthropic models as of verification date.
3. **Batch processing** discounts are only available for OpenAI and Anthropic models (50% off).
4. Google, Mistral, DeepSeek, and Groq do not publicly offer prompt caching or batch processing discounts as of the verification date.
5. All prices are for standard pay-as-you-go usage. Enterprise/committed capacity pricing is not included (the 20% committed capacity assumption in the cost engine is an assignment assumption, not a real provider discount).
6. Prices may have changed since verification. The cost engine uses these verified prices as a baseline.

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
