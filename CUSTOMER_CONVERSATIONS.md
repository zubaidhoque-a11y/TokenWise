# Customer Conversations

## Interview 1 — Individual Developer

**Name / Initials:** Not provided (pending)

**Role:** Individual Developer

**Company Stage:** Individual Usage

**AI Providers Used:** OpenAI, Gemini, Claude

**Approximate Monthly LLM Spend:** Approximately $20 monthly (personal spending)

**Conversation Summary:**

The developer uses AI tools regularly for debugging, code explanations, and generating small code snippets. They mainly prefer free access and try to avoid paid subscriptions. They use multiple providers including OpenAI, Gemini, and Claude depending on availability and task type.

**Key Feedback:**

- Limited access to advanced models through free plans.
- Difficulty understanding which model offers the best value for coding tasks.
- No clear overview of API usage costs across providers.

**Most Surprising Finding:**

Not explicitly provided by the interviewee.

**Impact on TokenWise:**

Improve the simplicity of model comparisons and make cost-saving alternatives easy to understand. Help individual developers identify which model is sufficient for their coding tasks without spending unnecessarily.

**Direct Quotes:**

1. "I currently monitor expenses through individual provider dashboards rather than a unified platform."
2. "Repeated API calls and high token usage have sometimes resulted in unexpected costs."
3. "Balancing affordability with output quality is one of the biggest challenges when choosing models."

---

## Interview 2 — Full Stack Developer

**Name / Initials:** Not provided (pending)

**Role:** Full Stack Developer

**Company Stage:** Individual and Internship

**AI Providers Used:** Gemini, OpenAI, GitHub Models

**Approximate Monthly LLM Spend:** Mostly under $20–$50 monthly (personal spending)

**Conversation Summary:**

The developer uses AI tools for coding assistance, debugging, understanding existing code, and improving development productivity. Model selection depends on task complexity and output quality. They work across individual projects and an internship, using Gemini, OpenAI, and GitHub Models.

**Key Feedback:**

- Premium models can become expensive with frequent usage.
- Different tasks require different model capabilities.
- Comparing performance and pricing across providers can be difficult.

**Most Surprising Finding:**

Not explicitly provided by the interviewee.

**Impact on TokenWise:**

Strengthen quality-aware model recommendations and explain the trade-off between savings and model suitability. Help developers avoid using the most expensive model for every development task.

**Direct Quotes:**

1. "Right now mostly manually by checking each provider's billing dashboard or hitting rate/quota limits, which is messy when using multiple tools."
2. "A few times automated loops or heavy prompts burned through tokens/quotas much faster than expected."
3. "It's hard to see which exact script or prompt is eating the most tokens, and switching models across providers takes manual trial and error."

---

## Interview 3 — AI Full Stack Engineer

**Name / Initials:** Not provided (pending)

**Role:** AI Full Stack Engineer

**Company Stage:** Working in a B2B Company

**AI Providers Used:** Claude, OpenAI, Gemini

**Approximate Monthly LLM Spend:** Personally around $30–$80 monthly; work-related usage is higher and not separately itemized.

**Conversation Summary:**

The engineer uses AI tools for complex coding tasks, architecture discussions, debugging, and implementation support. Reliability and output quality are important when working on product features in a B2B company environment. They use Claude, OpenAI, and Gemini depending on the task.

**Key Feedback:**

- Premium model usage can increase development expenses.
- Not every task requires the same level of intelligence.
- Switching models requires confidence that output quality will remain acceptable.

**Most Surprising Finding:**

Not explicitly provided by the interviewee.

**Impact on TokenWise:**

Emphasize quality-compatible alternatives and workload-based optimization. Help engineers reduce AI costs without sacrificing development quality by suggesting cheaper models for simpler workloads.

**Direct Quotes:**

1. "There's no single view across providers, and I rarely know which feature or experiment caused a spike."
2. "An agent loop retried more than it should have, or a long context kept getting resent on every call."
3. "A cheaper model that needs two retries isn't actually cheaper."

---

## Common Findings Across the Interviews

- **Fragmented cost tracking:** Interviewed developers lack a clear overview of API usage costs across multiple AI providers.
- **Unexpected token consumption:** Premium model usage can become expensive with frequent usage, and developers are often unsure where their token budget is going.
- **Manual model comparison:** Comparing performance and pricing across providers is time-consuming and done manually.
- **Lack of workload-level visibility:** Developers do not have insight into which workloads or tasks consume the most tokens or cost the most.
- **Cost versus output quality:** Developers struggle to balance model quality against usage costs and are unsure whether cheaper models are sufficient for their tasks.

---

## Product Decisions Influenced by These Conversations

The interview findings support the following TokenWise feature priorities:

- **Model comparison and cost transparency:** TokenWise should provide clear, side-by-side model pricing and savings calculations so developers can compare alternatives without manual research. These are estimated calculations, not real-time provider billing integration.
- **Quality-aware model recommendations:** TokenWise should recommend cheaper models for simpler workloads while preserving output quality for complex tasks, avoiding the assumption that the most expensive model is always necessary.
- **Workload-level cost visibility:** TokenWise should break down costs by workload so developers can see where their token budget is going, rather than only showing aggregate spend.
- **Savings without quality sacrifice:** TokenWise should emphasize quality-compatible alternatives, ensuring cost optimization does not reduce the quality of final output.
- **Multi-provider support:** TokenWise should support OpenAI, Gemini, Claude, GitHub Models, and other providers used by the interviewed developers.

These features are product directions informed by the interviews; they should not be described as already implemented unless confirmed in the codebase.
