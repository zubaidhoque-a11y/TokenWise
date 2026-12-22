# Landing Copy

**Last Updated:** 2026-12-23

**Note:** All copy below reflects the implemented application state. Unsupported branding, links, and route claims are marked with **[NEEDS USER INPUT]**.

## 1. Navbar

**Brand name:** TokenWise

**Navigation links:**
- Features (#features)
- How It Works (#how-it-works)

**Primary navigation CTA:**
- Get Started → /analyze

**Mobile menu:** A menu toggle button opens a drawer containing the same navigation links and Get Started CTA.

---

## 2. Hero Section

**Badge text:** TokenWise - Intelligent AI Cost Optimization.

**Main headline:** Know your AI costs. Optimize every token.

**Subheadline:** Understand your LLM spending, discover smarter model alternatives, and reduce your AI infrastructure costs with deterministic calculations based on the documented model catalog and its pricing sources.

**Primary CTA:** Analyze My AI Costs → /analyze

**Secondary CTA:** How it works → scrolls to the #how-it-works section on the same page (navigates to / first if on another route)

**Dashboard preview (illustrative):** A mock dashboard visualization displaying model provider labels (openai, anthropic, google, mistral, deepseek) and a bar chart graphic. These figures are illustrative examples, not actual customer results.

---

## 3. How It Works

**Section heading:** How it works

**Section description:** From workload input to a shareable optimization report in minutes.

**Steps:**

1. **Enter your workload** — Add your LLM usage by provider, model, request volume, and token counts — or describe it in plain English.

2. **AI extracts your usage** — Groq converts your description into structured workload data, validated and ready for you to review and edit.

3. **See your savings** — A deterministic cost engine compares your current spend against cheaper alternatives, caching, batching, routing, and committed capacity.

4. **Save and share** — Generate a unique public report URL with dynamic Open Graph images — no email or company details exposed.

---

## 4. Features Section

**Section heading:** Built for engineering teams

**Section description:** Everything you need to understand and cut your LLM spend.

**Features:**

1. **Multi-provider workload input** — OpenAI, Anthropic, Google Gemini, Mistral, DeepSeek, and hosted open-weight models — all in one form.

2. **Natural-language intake** — Describe your workload in plain English. Groq extracts structured data with Pydantic validation and a manual fallback.

3. **Deterministic cost engine** — Backend-calculated costs using verified provider pricing. No LLM involvement in math, no double-counting.

4. **Optimization levers** — Prompt caching, batch processing, model routing, and committed-capacity discounts with full savings breakdown.

5. **Cost-based model alternatives** — Cheapest model recommendations filtered by your required quality tier, with trade-offs explained.

6. **Shareable public reports** — Unique public URLs with dynamic Open Graph images. Sensitive contact details stay private.

---

## 5. Example Savings

**Section heading:** Example savings

**Section description:** Hypothetical, illustrative estimates based on calculations from the documented model catalog and its pricing sources. These are not actual customer results; the specific dollar figures and monthly volumes are not independently validated against reproducible workloads and are marked for user confirmation or removal before public use.

**Assumptions:** Each example assumes a fixed monthly volume for a single model/pattern; actual savings vary by usage pattern, task type, quality requirement, and current provider pricing. Volumes are not stated and should be treated as placeholders.

**Example 1:**
- Model: GPT-4o
- Current monthly spend: $2,400
- Alternative: GPT-4o-mini + routing
- Optimized monthly spend: $720
- Savings: $1,680/mo

**Example 2:**
- Model: Claude 3 Opus
- Current monthly spend: $3,100
- Alternative: Claude 3 Haiku + caching
- Optimized monthly spend: $930
- Savings: $2,170/mo

*Note: These are illustrative example calculations based on the documented model catalog and its pricing sources. The specific dollar figures and monthly volumes have not been independently validated against a reproducible workload, are not guaranteed savings, and should be confirmed or removed before public use.*

---

## 6. FAQ

**Section heading:** Frequently asked questions

**Section description:** Everything you need to know about TokenWise.

**Questions and answers:**

1. **Is TokenWise free?**
   - The cost analyzer is free to use. No account, login, or signup is required to analyze workloads, save reports, or generate public report links. Saving a report stores it in PostgreSQL but does not tie it to a user account.
   - Usage is subject to a per-IP rate limit (sliding window). AI extraction is also subject to an in-memory daily spending cap: `MAX_DAILY_LLM_COST_USD` (default `$5/day`) is enforced by a per-process `LLMSpendingTracker` using an `asyncio.Lock`, reserving estimated cost before each Groq request and charging the actual cost after completion. Counters reset at midnight UTC. This is a best-effort, per-process limit, not a distributed cap across multiple backend instances (each instance tracks its own budget), and it resets on restart.

2. **Which providers are supported?**
   - OpenAI, Anthropic, Google Gemini, Mistral, DeepSeek, and hosted open-weight models such as Llama via Groq.

3. **Is my data stored?**
   - Unsaved workload inputs are stored in browser `localStorage` (key: `tokenwise_workload`) until you clear them. Analysis results are temporarily held in `sessionStorage` (key: `tokenwise:results`) for page-refresh resilience.
   - Reports are saved to PostgreSQL only when you explicitly click "Save Report." Lead information (email) is saved to PostgreSQL only when you explicitly submit the email form.
   - Public report responses include only: title, costs, savings, optimization results, and creation date. They do not expose internal report IDs, workload inputs, email addresses, or other contact details.
   - No absolute privacy or security guarantees are made.

4. **How are costs calculated?**
   - All calculations run on the backend using verified provider pricing. AI is only used to extract structured workload data from natural language.

5. **Is there a spending cap on AI extraction?**
   - There is a best-effort, per-process cap, not a distributed hard limit. A `$5/day` figure (`MAX_DAILY_LLM_COST_USD`, default) is enforced by an in-memory `LLMSpendingTracker` with an `asyncio.Lock`: it reserves estimated cost before each Groq request, releases it after completion, and charges the actual estimated cost. Counters reset at midnight UTC. Because state is in-memory and per-process, it is not a distributed spending limit across multiple backend instances (each instance tracks its own budget) and resets on restart; it is not a production-safe hard cap.

---

## 7. Footer

**Brand name:** TokenWise

**Brand description:** Know your AI costs. Optimize every token.

**Footer links:**

- **Product:** How it works, Features
- **Company:** FAQ

**[NEEDS USER INPUT]:** The footer previously linked to `/pricing`, `/privacy`, and `/terms`, but no dedicated routes exist for those pages (`/pricing` and `/faq` redirect to `/`; `/privacy` and `/terms` fall through to home). Confirm whether to add these pages or remove the links.

**Copyright text:** TokenWise. All rights reserved.

**Other footer content:**
- Social links: GitHub, X (Twitter), Email (hello@tokenwise.example) — **[NEEDS USER INPUT]:** These are placeholder links; confirm actual social/contact destinations before publishing.

---
