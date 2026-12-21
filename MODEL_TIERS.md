# TokenWise — Model Quality Tiers

This document defines the quality tier assignments for all models in the TokenWise catalog.

**Last Updated:** 2026-12-21

## Tier Definitions

### Frontier
Models representing the current state-of-the-art for general capabilities. Suitable for the most demanding tasks requiring highest reasoning, coding, and creative abilities.

**Characteristics:**
- Top performance on major benchmarks (MMLU, HumanEval, GPQA, etc.)
- Strong reasoning and multi-step problem solving
- Best-in-class instruction following
- Typically highest cost

### Mid-tier
Models offering strong capabilities at significantly lower cost. Suitable for most production workloads where "frontier" quality is not strictly required.

**Characteristics:**
- Strong performance on common benchmarks (80-90% of frontier)
- Good reasoning and coding abilities
- Reliable instruction following
- 5-10x cheaper than frontier models

### Economical
Models optimized for cost-efficiency. Suitable for high-volume, simple tasks where quality requirements are minimal.

**Characteristics:**
- Adequate for classification, simple extraction, basic chat
- Limited reasoning and multi-step capabilities
- Fastest inference speeds
- Lowest cost (often 50-100x cheaper than frontier)

## Model Tier Assignments

| Model | Provider | Tier | Applicable Task Types | Supporting Evidence | Limitations |
|---|---|---|---|---|---|
| GPT-4o | OpenAI | Frontier | chat, summarization, code_generation, rag_qa, agentic | MMLU: 88.7%, HumanEval: 90.2% (OpenAI GPT-4o System Card) | High cost |
| GPT-4o mini | OpenAI | Mid | chat, summarization, code_generation, rag_qa | MMLU: 82.0%, HumanEval: 87.2% (OpenAI GPT-4o mini blog) | Weaker on complex reasoning |
| GPT-3.5 Turbo | OpenAI | Economical | chat, classification, summarization | MMLU: 70% (estimated), legacy model | No caching, weaker reasoning |
| Claude 3.5 Sonnet | Anthropic | Frontier | chat, summarization, code_generation, rag_qa, agentic | MMLU: 88.3%, HumanEval: 92.0% (Anthropic 3.5 Sonnet blog) | High cost |
| Claude 3.5 Haiku | Anthropic | Mid | chat, classification, summarization, code_generation, rag_qa | Faster than Sonnet, near-Sonnet quality on many tasks (Anthropic 3.5 Haiku blog) | Newer model, less battle-tested |
| Claude 3 Opus | Anthropic | Frontier | chat, summarization, code_generation, rag_qa, agentic | MMLU: 86.8%, previous flagship (Anthropic Claude 3 blog) | Expensive, older than 3.5 |
| Gemini 1.5 Pro | Google | Frontier | chat, summarization, code_generation, rag_qa, agentic | MMLU: 85.9%, 1M context (Google Gemini 1.5 blog) | No caching/batch |
| Gemini 1.5 Flash | Google | Mid | chat, classification, summarization, code_generation, rag_qa | Optimized for speed/cost, strong on benchmarks (Google Gemini 1.5 blog) | No caching/batch |
| Mistral Large | Mistral | Frontier | chat, summarization, code_generation, rag_qa, agentic | MMLU: 81.2% (Mistral Large blog) | No caching/batch, weaker than GPT-4o/Claude 3.5 |
| Mistral Small | Mistral | Mid | chat, classification, summarization, code_generation, rag_qa | Good cost/performance (Mistral Small blog) | No caching/batch |
| DeepSeek V3 | DeepSeek | Mid | chat, classification, summarization, code_generation, rag_qa | MMLU: 88.5%, strong coding (DeepSeek V3 paper) | No caching/batch, newer provider |
| DeepSeek R1 | DeepSeek | Frontier | chat, code_generation, agentic | Reasoning model, strong on math/code (DeepSeek R1 paper) | Higher latency, no caching/batch |
| Llama 3.3 70B | Groq | Mid | chat, classification, summarization, code_generation, rag_qa | Strong open-weight model (Meta Llama 3.3 blog) | Hosted on Groq only, no caching/batch |
| Llama 3.1 8B | Groq | Economical | chat, classification, summarization | Fast, cheap, adequate for simple tasks (Meta Llama 3.1 blog) | Limited reasoning, no caching/batch |

## Quality-Complementary Recommendation Rules

The cost engine uses the following rules to recommend cheaper alternatives:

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
3. **Newer models may outperform older "frontier" models** — tier assignments are updated periodically.
4. **Provider-specific strengths** — e.g., Claude excels at long-context, GPT-4o at multimodal, DeepSeek at reasoning.
5. **No caching/batch for some providers** — this significantly affects real-world cost optimization.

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
