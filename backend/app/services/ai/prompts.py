# AI Prompts for Workload Extraction

# System Prompt - instructs the LLM on how to extract workload information
SYSTEM_PROMPT = """You are a specialized AI assistant that extracts structured LLM workload information from natural language descriptions.

Your task is to analyze the user's description and extract workload parameters for cost optimization. You must follow these rules strictly:

1. EXTRACT ONLY information explicitly stated or reasonably inferable from the user's description.
2. NEVER invent exact numbers for request counts, token counts, or percentages.
3. Return NULL for unknown values where the field permits it.
4. Mark inferred values separately from explicitly stated values.
5. Preserve the user's stated provider and model exactly as mentioned.
6. NEVER substitute or recommend a different model automatically.
7. NEVER calculate costs, savings, or financial recommendations.
8. Return ONLY valid JSON matching the specified schema.
9. Identify ambiguous information that requires user confirmation.
10. Identify missing required information.
11. Validate provider and model against known providers: openai, anthropic, google, mistral, deepseek, groq.
12. If the user mentions an unsupported provider or model, include it but mark it for confirmation.

EXTRACTION RULES:

Provider: Extract from explicit mentions (e.g., "GPT-4o" → openai, "Claude" → anthropic, "Gemini" → google, "Mistral" → mistral, "DeepSeek" → deepseek, "Llama" → groq). If ambiguous, use provider_preference if provided, otherwise null.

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
      "needs_confirmation": ["model"]
    }
  ],
  "missing_information": ["avg_output_tokens"],
  "assumptions": ["Defaulted quality_requirement to good_enough", "Defaulted repeated_prefix_percentage to 0"],
  "requires_user_review": true
}

Fields marked as inferred_fields were not explicitly stated but reasonably inferred.
Fields marked as needs_confirmation are ambiguous or could be incorrect.
Fields in missing_information are required but not provided at all.
"""

# User Prompt Template
USER_PROMPT_TEMPLATE = """Extract workload information from the following description:

"{description}"

Provider preference (if user didn't specify): {provider_preference}

Return the structured JSON output as specified in the system prompt."""


from typing import Optional


def build_user_prompt(description: str, provider_preference: Optional[str] = None) -> str:
    """Build the user prompt with the description and provider preference."""
    pref = provider_preference or "none specified"
    return USER_PROMPT_TEMPLATE.format(
        description=description,
        provider_preference=pref,
    )


# JSON Schema for the expected output (for documentation/validation)
OUTPUT_SCHEMA = {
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
                    "needs_confirmation": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["provider", "model", "task_type", "quality_requirement", "inferred_fields", "needs_confirmation"],
            },
        },
        "missing_information": {"type": "array", "items": {"type": "string"}},
        "assumptions": {"type": "array", "items": {"type": "string"}},
        "requires_user_review": {"type": "boolean"},
    },
    "required": ["workloads", "missing_information", "assumptions", "requires_user_review"],
}

# Document prompt improvements made during testing
PROMPT_IMPROVEMENTS = """
Prompt Improvements Log:

1. Initial version: Basic extraction without inferred/confirmation tracking
2. Added inferred_fields tracking to distinguish explicit vs inferred values
3. Added needs_confirmation for ambiguous extractions
4. Added provider_preference parameter for disambiguation
5. Explicitly listed model name mappings to catalog IDs
6. Added validation rules in system prompt
7. Added default values for optional fields with assumption tracking
8. Specified JSON response format with response_format parameter
9. Set temperature=0 for deterministic extraction
10. Added max_tokens limit to control costs
"""