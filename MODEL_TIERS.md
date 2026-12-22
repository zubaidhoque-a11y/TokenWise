# TokenWise — Model Quality Tiers

This document defines the quality tier assignments for all models in the TokenWise catalog.

**Last Updated:** 2026-12-22

## Tier Definitions
### Frontier

Models representing the highest-capability tier within the TokenWise catalog. Suitable for the most demanding tasks requiring strong reasoning, coding, and creative abilities within the available models.

**Characteristics:**
- Top performance on major benchmarks (MMLU, HumanEval, GPQA, etc.)
- Strong reasoning and multi-step problem solving
- Best-in-class instruction following
- Generally higher per-token pricing than Mid and Economical tiers
### Mid-tier

Models offering strong capabilities at lower cost than Frontier-tier models. Suitable for most production workloads where Frontier-tier quality is not strictly required.

**Characteristics:**
- Strong performance on common benchmarks
- Good reasoning and coding abilities
- Reliable instruction following
- Lower per-token pricing than Frontier-tier models
### Economical

Models optimized for cost-efficiency. Suitable for high-volume, simple tasks where quality requirements are minimal.

**Characteristics:**
- Adequate for classification, simple extraction, basic chat
- Limited reasoning and multi-step capabilities
- Fast inference speeds
- Lowest per-token pricing available in the catalog for eligible task types

## Model Tier Assignments

| Model | Provider | Tier | Applicable Task Types | Supporting Evidence | Limitations |
|---|---|---|---|---|---|
| GPT-4o | OpenAI | Frontier | chat, summarization, code_generation, rag_qa, agentic | MMLU: 88.7%, HumanEval: 90.2% (OpenAI GPT-4o System Card) | Higher per-token pricing; provider supports prompt caching and batch processing |
| GPT-4o mini | OpenAI | Mid | chat, summarization, code_generation, rag_qa | MMLU: 82.0%, HumanEval: 87.2% (OpenAI GPT-4o mini blog) | Provider supports prompt caching and batch processing |
| GPT-3.5 Turbo | OpenAI | Economical | chat, classification, summarization | Legacy model; no benchmark score independently verified | Prompt caching not supported; batch supported |
| Claude 3.5 Sonnet | Anthropic | Frontier | chat, summarization, code_generation, rag_qa, agentic | MMLU: 88.3%, HumanEval: 92.0% (Anthropic 3.5 Sonnet blog) | Higher per-token pricing; provider supports prompt caching and batch processing |
| Claude 3.5 Haiku | Anthropic | Mid | chat, classification, summarization, code_generation, rag_qa | Provider supports prompt caching and batch processing | Newer model |
| Claude 3 Opus | Anthropic | Frontier | chat, summarization, code_generation, rag_qa, agentic | MMLU: 86.8%, previous flagship (Anthropic Claude 3 blog) | Higher per-token pricing; provider supports prompt caching and batch processing |
| Gemini 1.5 Pro | Google | Frontier | chat, summarization, code_generation, rag_qa, agentic | MMLU: 85.9%, 1M context (Google Gemini 1.5 blog) | Catalog: no cache pricing; batch not supported |
| Gemini 1.5 Flash | Google | Mid | chat, classification, summarization, code_generation, rag_qa | Optimized for speed/cost (Google Gemini 1.5 blog) | Catalog: no cache pricing; batch not supported |
| Mistral Large | Mistral | Frontier | chat, summarization, code_generation, rag_qa, agentic | MMLU: 81.2% (Mistral Large blog) | Catalog: no cache pricing; batch not supported |
| Mistral Small | Mistral | Mid | chat, classification, summarization, code_generation, rag_qa | Cost-performance oriented (Mistral Small blog) | Catalog: no cache pricing; batch not supported |
| DeepSeek V3 | DeepSeek | Mid | chat, classification, summarization, code_generation, rag_qa | MMLU: 88.5% (DeepSeek V3 paper) | Catalog: no cache pricing; batch not supported |
| DeepSeek R1 | DeepSeek | Frontier | chat, code_generation, agentic | Reasoning model (DeepSeek R1 paper) | Catalog: no cache pricing; batch not supported |
| Llama 3.3 70B | Groq | Mid | chat, classification, summarization, code_generation, rag_qa | Strong open-weight model (Meta Llama 3.3 blog) | Catalog: no cache pricing; batch not supported |
| Llama 3.1 8B | Groq | Economical | chat, classification, summarization | Fast, low-cost model (Meta Llama 3.1 blog) | Catalog: no cache pricing; batch not supported |

## Quality-Complementary Recommendation Rules

The cost engine uses the following rules to recommend cheaper alternatives, verified against `backend/app/services/cost_engine/pricing.py`:

| User Quality Requirement | Allowed Model Tiers |
|---|---|
| `must_stay_frontier` | Frontier only |
| `good_enough` | Frontier + Mid |
| `cheapest_that_works` | Frontier + Mid + Economical |

Additionally, models must support the declared `task_type` to be considered compatible.

**Catalog synchronization:** Recommendations and tier assignments must remain synchronized with the 14-model catalog in `backend/app/data/model_catalog.json`. The catalog is authoritative for model IDs, tiers, supported tasks, and selectability; any change to tiers or model list here must be reflected in the catalog and vice versa.

## Task Type Compatibility

Each model declares which task types it supports based on its capabilities:

- **chat**: General conversation, Q&A
- **classification**: Text classification, sentiment, entity extraction
- **summarization**: Document/article summarization
- **code_generation**: Code writing, debugging, refactoring
- **rag_qa**: Retrieval-augmented generation, document Q&A
- **agentic**: Multi-step reasoning, tool use, planning

## Limitations & Caveats

1. **Tier assignments are engineering judgments** based on public benchmarks and documentation, not exhaustive evaluations.
2. **Benchmarks don't equal real-world performance** — always test with your specific workload.
3. **Benchmark figures are provider-reported** and cited from the sources listed below; TokenWise has not independently verified them, and scores from different benchmarks or evaluation conditions may not be directly comparable.
4. **Newer models may outperform older catalog models** — tier assignments are updated periodically.
5. **Provider capabilities vary** — some providers advertise prompt caching and batch processing discounts; others do not. TokenWise's cost engine implements caching and batch calculation logic and applies them only when the provider's catalog entry includes the corresponding pricing fields (`cache_read_price_per_million`, `cache_write_price_per_million`, `batch_supported`).
6. **Tier cost is relative** — Frontier-tier models generally have higher per-token pricing, but individual model pricing varies; Economical-tier models are not always cheaper than every Mid-tier model.

## Updating Tier Assignments

When updating tier assignments:
1. Document the benchmark/evidence supporting the change
2. Update `backend/app/data/model_catalog.json` tier field
3. Update this document with new evidence
4. Re-run cost engine tests
5. Commit with descriptive message

## Sources

- OpenAI GPT-4o System Card: https://openai.com/index/gpt-4o-system-card/
- OpenAI GPT-4o mini Blog: https://openai.com/index/gpt-4o-mini-advancing-cost-efficient-intelligence/
- Anthropic Claude 3.5 Sonnet: https://www.anthropic.com/news/claude-3-5-sonnet
- Anthropic Claude 3.5 Haiku: https://www.anthropic.com/news/claude-3-5-haiku
- Anthropic Claude 3: https://www.anthropic.com/news/claude-3-family
- Google Gemini 1.5: https://blog.google/technology/ai/google-gemini-next-generation-model-february-2024/
- Mistral Large: https://mistral.ai/news/mistral-large/
- DeepSeek V3: https://arxiv.org/abs/2412.19437
- DeepSeek R1: https://arxiv.org/abs/2501.12948
- Meta Llama 3.3: https://ai.meta.com/blog/meta-llama-3-3/
- Meta Llama 3.1: https://ai.meta.com/blog/meta-llama-3-1/
