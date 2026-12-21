# TokenWise — System Architecture

**Status:** Phase 6 complete — public report sharing, Open Graph metadata, PNG previews, and per-IP rate limiting
**Last Updated:** 2026-12-21

## Overview

TokenWise is a full-stack web application for LLM cost optimization. This document describes the system architecture, data flows, and key design decisions.

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (React + Vite)                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │  Landing     │  │  Analyze     │  │  Results             │  │
│  │  Page        │  │  Page        │  │  Dashboard           │  │
│  └──────┬───────┘  └──────┬───────┘  └──────────┬────────────┘  │
│         │                 │                      │              │
│         └─────────────────┼──────────────────────┘              │
│                           ▼                                     │
│                  ┌────────────────┐                            │
│                  │  API Service   │                            │
│                  │  (TanStack     │                            │
│                  │   Query)       │                            │
│                  └────────┬───────┘                            │
└───────────────────────────┼────────────────────────────────────┘
                            │ HTTPS/REST
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                        Backend (FastAPI)                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │  API Routes  │  │  Cost Engine │  │  Model Catalog       │  │
│  │  /models     │──▶│  Services    │──▶│  (JSON file)         │  │
│  │  /optimize   │  │              │  │                      │  │
│  │  /intake/    │  └──────┬───────┘  └──────────────────────┘  │
│  │    parse     │         │                                     │
│  └──────┬───────┘         │              ┌────────────────┐     │
│         │                 └─────────────▶│  AI Services   │     │
│         │                                │  (Groq LLM)    │     │
│         │                                └────────────────┘     │
│         │                                                     │
│  ┌──────▼───────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │  AI Intake   │  │  Pricing     │  │  Caching             │  │
│  │  Service     │  │  Service     │  │  Service             │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
│                                                                 │
│              ┌────────────┐ ┌──────────┐ ┌──────────┐          │
│              ▼            ▼            ▼            ▼          │
│        ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐     │
│        │ Batch    │ │ Routing  │ │ Capacity │ │ Optimizer │     │
│        │ Service  │ │ Service  │ │ Service  │ │          │     │
│        └──────────┘ └──────────┘ └──────────┘ └──────────┘     │
└─────────────────────────────────────────────────────────────────┘
```

## Frontend Architecture

### Technology Stack
- **React 19** with TypeScript (strict mode)
- **Vite 8** for build and dev server
- **Tailwind CSS 3** with shadcn/ui component library
- **React Router 7** for client-side routing
- **TanStack Query 5** for server state management
- **React Hook Form + Zod** for form validation
- **Recharts** for data visualization

### Key Components

#### Pages and Routes
- `/` — Landing page (marketing)
- `/analyze` — Workload input and manual/AI intake
- `/results` — Results dashboard (Overview, Workload Summary, Comparison, Alternatives, Breakdown, Explanations, Email Report)
- `/shared/:token` — Public report page loaded from `GET /api/v1/reports/public/{token}`
- `/how-it-works`, `/features`, `/pricing`, `/faq` — Redirect to `/`
- Unknown routes (`*`) — Redirect to `/`; there are no dedicated `/privacy` or `/terms` pages

There is no authentication, login, signup, or user-account system. Public reports are accessed by token, not by a user account.

#### State Management
- **Local state:** React `useState`/`useReducer` for UI state
- **Form state:** React Hook Form with Zod resolvers
- **Persistence:** `localStorage` for the workload form/draft (versioned schema); `sessionStorage` for analyze/results payloads until the tab closes
- **Server state:** TanStack Query for API caching (configured but not fully utilized yet)

#### Component Structure
```
src/components/
├── ui/              # shadcn/ui primitives (Button, Card, Select, etc.)
├── landing/         # Landing page sections (Hero, Features, FAQ, etc.)
├── analyze/         # Workload form components
│   ├── WorkloadForm.tsx
│   └── OptimizationResults.tsx
├── results/         # Results dashboard components
│   ├── ResultsHeader.tsx
│   ├── ResultsOverview.tsx
│   ├── ResultsStatCard.tsx
│   ├── ResultsSectionNavigation.tsx
│   ├── ResultsEmptyState.tsx
│   ├── WorkloadSummary.tsx
│   ├── WorkloadComparison.tsx
│   ├── AlternativeModelRecommendations.tsx
│   ├── OptimizationBreakdown.tsx
│   ├── CostComparisonChart.tsx
│   ├── OptimizationExplanations.tsx
│   └── LeadCapture.tsx
└── ...
```

### Data Flow (Frontend)
1. User loads `/analyze` → fetches model catalog from `GET /api/v1/models`
2. User adds/edits workload lines → form state managed by React Hook Form
3. Form changes persisted to `localStorage` (debounced via useEffect)
4. User submits → `POST /api/v1/optimize` with validated payload
5. Response returned with `OptimizeResponse` (current/recommended totals, savings, workload results with `lever_breakdown` and `alternative_models`)
6. Frontend navigates to `/results` with response + workloads via route state + sessionStorage fallback
7. Results dashboard renders sections: Overview (savings metrics + cost comparison chart), Workload Summary, Workload Comparison (expandable rows), Alternative Model Recommendations (up to 3 per workload), Optimization Breakdown (strategy contributions + bar chart), Explanations (plain-English), Email Report (lead capture + report persistence)
8. User can save report → `POST /api/v1/reports` → returns report ID
9. User can enter email → `POST /api/v1/leads` → associates email with report → sends email via Brevo
10. User can enable public sharing → backend stores a token and returns `/api/v1/reports/public/{token}` JSON; `GET /share/{token}` serves crawler-readable HTML with OG/Twitter tags, and `GET /share/{token}/image` serves a 1200×630 PNG
11. Frontend `PublicReportPage` at `/shared/:token` fetches the public JSON and renders loading/not-found/error states with progressive document/title/meta enhancement
12. User can navigate back to `/analyze` to modify workloads

## Backend Architecture

### Technology Stack
- **Python 3.12** with FastAPI
- **Pydantic v2** for validation and settings
- **SQLAlchemy 2.x** (async) with Alembic for migrations
- **PostgreSQL** (Supabase for production)
- **httpx** for external API calls

### Module Structure
```
backend/app/
├── api/v1/              # API routes
│   ├── health.py        # GET /health
│   ├── models.py        # GET /models
│   ├── optimize.py      # POST /optimize
│   ├── intake.py        # POST /intake/parse
│   ├── reports.py       # POST /reports, GET /reports/{report_id}, public share endpoints
│   ├── leads.py         # POST /leads
│   ├── share.py         # GET /share/{token} HTML and GET /share/{token}/image PNG
│   └── __init__.py      # Router composition
├── core/                # Configuration & database
│   ├── config.py        # Pydantic Settings
│   └── database.py      # SQLAlchemy engine/session
├── middleware/          # HTTP middleware
│   └── rate_limit.py    # Per-IP sliding window rate limiting
├── schemas/             # Pydantic models (request/response)
├── services/            # Business logic
│   ├── cost_engine/     # Cost calculation modules
│   │   ├── pricing.py   # Model catalog & pricing lookup
│   │   ├── calculator.py # Baseline cost math
│   │   ├── caching.py   # Prompt caching optimization
│   │   ├── batch.py     # Batch processing optimization
│   │   ├── routing.py   # Model routing optimization
│   │   ├── capacity.py  # Committed capacity optimization
│   │   ├── optimizer.py # Orchestrates all levers
│   │   └── __init__.py  # Public API
│   ├── ai/              # AI integration layer (Phase 3)
│   │   ├── client.py          # Groq API client
│     │   ├── intake_service.py  # Business logic for workload extraction
│     │   ├── parser.py          # Response parsing & validation
│     │   ├── prompts.py         # System prompt, user prompt template, schema
│     │   ├── exceptions.py      # AI-specific exception hierarchy
│     │   └── __init__.py        # Public API exports
│   ├── reports.py       # Report repository (CRUD)
│   ├── leads.py         # Lead repository (CRUD)
│   └── email.py         # Brevo email service (httpx)
├── models/              # SQLAlchemy ORM models
│   ├── __init__.py      # Model exports
│   ├── optimization_report.py   # OptimizationReport model
│   └── lead.py          # Lead model
└── main.py              # FastAPI app factory (includes share router)
```

### AI Services Module Structure (Phase 3)

```
backend/app/services/ai/           # AI integration layer
├── client.py          # Groq API client with error handling
├── intake_service.py  # Business logic for workload extraction
├── parser.py          # Response parsing & validation
├── prompts.py         # System prompt, user prompt template, schema
├── exceptions.py      # AI-specific exception hierarchy
└── __init__.py        # Public API exports
```

### Data Flow (Backend)

#### `GET /api/v1/models`
1. Load `model_catalog.json` (cached in memory)
2. Convert to `ModelInfo` Pydantic models
3. Return `ModelsResponse`

#### `POST /api/v1/optimize`
1. Validate request with `OptimizeRequest` schema
2. For each workload:
   a. Look up current model pricing
   b. Calculate baseline cost
   c. Find cheapest quality-compatible alternative
   d. Apply optimization levers **sequentially**:
      1. Model substitution
      2. Prompt caching
      3. Batch processing
      4. Model routing
      5. Committed capacity
   g. Track incremental savings at each step
   h. Return up to 3 quality-compatible alternative models per workload via `get_alternative_models()`
3. Aggregate totals across workloads
4. Return `OptimizeResponse` with full breakdown:
   - `current_monthly_total`, `recommended_monthly_total`, `monthly_savings`, `annual_savings`
   - `workload_results[]` — each with `current_cost`, `recommended_cost`, `monthly_savings`, `annual_savings`, `alternative_models[]`, `lever_breakdown[]`, `recommendation_reason`
   - `assumptions[]`, `pricing_sources[]`

#### `POST /api/v1/intake/parse` (Phase 3)
1. Validate request with `IntakeParseRequest` schema (description length 10-5000 chars)
2. Call `IntakeService.extract_workloads()`:
   a. Build system + user prompts with description
   b. Call Groq API via `GroqClient.complete()`
   c. Parse JSON response via `parser.parse_workload_extraction()`
   d. Validate against the model catalog: the model must exist, have input/output pricing, and not be retired, shut down, or enterprise-only. A non-selectable model is flagged in `needs_confirmation` and marked in `inferred_fields` so the user can choose an active alternative; a nonexistent model raises a validation error
   e. Validate numeric ranges and enums
   f. Mark inferred/confirmation/missing fields
3. Return `IntakeParseResponse` with workloads, missing_info, assumptions
4. **No cost calculations** — AI only extracts structure

### Natural Language Intake Flow (Phase 3)

```
┌─────────────┐     ┌──────────────┐     ┌──────────────────┐
│  User       │────▶│  Frontend    │────▶│  POST /api/v1/   │
│  describes  │     │  (AIWorkload │     │  intake/parse    │
│  workload   │     │   Intake)    │     │                  │
└─────────────┘     └──────────────┘     └────────┬─────────┘
                                                  │
                    ┌─────────────────────────────┘
                    ▼
           ┌──────────────────┐
           │  IntakeService   │
           │  .extract_       │
           │  workloads()     │
           └────────┬─────────┘
                    │
        ┌───────────┼───────────┐
        ▼           ▼           ▼
   ┌────────┐ ┌──────────┐ ┌──────────┐
   │ Prompt │ │  Groq    │ │ Parser   │
   │ Builder│ │  Client  │ │ Validator│
   └────────┘ └──────────┘ └────────┘
        │           │           │
        └───────────┼───────────┘
                    ▼
           ┌──────────────────┐
           │  Validate against│
           │  model catalog   │
           │  (pricing.py)    │
           └────────┬─────────┘
                    │
                    ▼
           ┌──────────────────┐
           │  Return          │
           │  IntakeParse     │
           │  Response        │
           └──────────────────┘
                    │
                    ▼
           ┌──────────────────┐
           │  Frontend Review │
           │  (Extracted      │
           │   Workload       │
           │   Review)        │
           └────────┬─────────┘
                    │
          ┌─────────┴─────────┐
          ▼                   ▼
    User edits           User confirms
    fields               workloads
          │                   │
          └─────────┬─────────┘
                    ▼
           ┌──────────────────┐
           │  POST /api/v1/   │
           │  optimize        │
           │  (deterministic  │
           │   cost engine)   │
           └──────────────────┘
```

### AI vs Deterministic Responsibilities

| Responsibility | Component | Reason |
|----------------|-----------|--------|
| Extract provider/model names | AI (Groq) | Natural language understanding |
| Extract request volumes | AI (Groq) | Natural language understanding |
| Extract token counts | AI (Groq) | Natural language understanding |
| Infer task type | AI (Groq) | Context understanding |
| Infer quality requirement | AI (Groq) | Context understanding |
| Validate model exists in catalog | Python (parser) | Deterministic, authoritative |
| Validate numeric ranges | Python (parser) | Deterministic, authoritative |
| Calculate baseline cost | Python (calculator) | Verified pricing, no LLM math |
| Apply optimization levers | Python (optimizer) | Sequential, no double-counting |
| Calculate savings | Python (optimizer) | Decimal precision, auditable |

### AI Safety Controls

- **Timeout**: 30 seconds (configurable via `AI_REQUEST_TIMEOUT_SECONDS`)
- **Max description length**: 5000 characters
- **Min description length**: 10 characters
- **Max workloads per request**: 10
- **Output token limit**: 2048
- **Temperature**: 0.0 (deterministic extraction)
- **Response format**: JSON object (enforced via API parameter)
- **No retries** on AI failure — fail fast, show error, allow manual fallback
- **API key**: Server-side only (`GROQ_API_KEY` in backend `.env`)
- **Spending cap:** `MAX_DAILY_LLM_COST_USD` is defined in configuration but is not read, enforced, or monitored; there is no $5/day spending cap

### Error Handling & Fallback

| Error Type | HTTP Status | Frontend Behavior |
|------------|-------------|-------------------|
| Invalid description | 400 | Show error, allow retry |
| AI not configured | 503 | Show config message, allow manual entry |
| AI timeout | 408 | Show timeout, allow retry |
| Rate limited | 429 | Show wait message, allow retry |
| Provider unavailable | 503 | Show unavailable, allow manual entry |
| Invalid AI response | 500 | Show error, allow manual entry |

**Manual entry always works** — does not depend on AI provider.

## Cost Engine Design

### Core Principles
1. **Deterministic** — No LLM involvement in calculations
2. **Verified Pricing** — All prices from official sources (see `PRICING_SOURCES.md`)
3. **Decimal Arithmetic** — All monetary calculations use Python `Decimal`
4. **Sequential Levers** — Each optimization applied to previous result to prevent double-counting
5. **Transparent Assumptions** — Every lever documents its assumptions in output

### Optimization Lever Order
```
Baseline Cost (current model)
    │
    ▼
1. Model Substitution → Cheapest quality-compatible model
    │
    ▼
2. Prompt Caching → Only on repeated prefixes (80% hit rate)
    │
    ▼
3. Batch Processing → Only on batch-eligible requests
    │
    ▼
4. Model Routing → Split traffic to cheaper model
    │
    ▼
5. Committed Capacity → 20% discount (assignment assumption)
    │
    ▼
Final Optimized Cost
```

### Double-Counting Prevention
Each lever receives the **running cost** from the previous step, not the original baseline. Savings are calculated as:
```
lever_savings = running_cost_before - running_cost_after
running_cost = running_cost_before - lever_savings
```
This ensures each token is only discounted once.

### Quality Tier Compatibility
| User Requirement | Allowed Tiers |
|---|---|
| `must_stay_frontier` | frontier |
| `good_enough` | frontier, mid |
| `cheapest_that_works` | frontier, mid, economical |

Models must also support the declared `task_type`.

## Data Models

### Workload Item (Request)
```json
{
  "provider_id": "openai",
  "model_id": "gpt-4o",
  "monthly_requests": 10000,
  "average_input_tokens": 1000,
  "average_output_tokens": 500,
  "task_type": "chat",
  "quality_requirement": "good_enough",
  "repeated_prefix_share": 50,
  "batch_eligible_share": 30
}
```

### Model Catalog Entry
```json
{
  "provider_id": "openai",
  "provider_name": "OpenAI",
  "model_id": "gpt-4o",
  "display_name": "GPT-4o",
  "tier": "frontier",
  "supported_tasks": ["chat", "summarization", "code_generation", "rag_qa", "agentic"],
  "input_price_per_million": 2.50,
  "output_price_per_million": 10.00,
  "cache_read_price_per_million": 1.25,
  "cache_write_price_per_million": 5.00,
  "batch_supported": true,
  "batch_discount": 0.5,
  "source_url": "https://openai.com/api/pricing/",
  "verified_at": "2025-01-15"
}
```

The shipped catalog contains 14 priced models across six providers (OpenAI, Anthropic, Google, Mistral, DeepSeek, and Groq). All 14 have input/output pricing and are selectable; cache/batch fields may be null where the provider does not advertise them. See `PRICING_SOURCES.md` and `MODEL_TIERS.md`.

## Security Considerations

1. **No secrets in frontend** — All API keys server-side only
2. **Input validation** — Pydantic on backend, Zod on frontend
3. **Rate limiting** — Per-IP sliding window middleware (`RateLimitMiddleware`) enforced via `RATE_LIMIT_REQUESTS` and `RATE_LIMIT_WINDOW_SECONDS` settings. Returns HTTP 429 with `Retry-After` header when exceeded.
4. **LLM spending cap** — `MAX_DAILY_LLM_COST_USD` is defined but not read, enforced, or monitored. There is no $5/day hard or monitored cap.
5. **CORS** — Configured for development, restrict in production
6. **Environment variables** — All secrets via `.env` (not committed)
7. **Authentication and tenancy** — None. There are no accounts, per-user data, or row-level security; public reports are protected by unguessable tokens and `is_public`

## Deployment Architecture

**Status:** Not deployed. There is no CI workflow, deployment configuration, or verified production environment/URL. Local development runs the Vite dev server and Uvicorn against a local or Supabase-backed PostgreSQL instance.

### Local Development
- Frontend: `npm run dev` (Vite)
- Backend: `python -m uvicorn app.main:app --reload` from `backend`
- Database: PostgreSQL via `DATABASE_URL`; Supabase is an optional hosted option, not a configured deployment
- Migrations: Alembic

### Production Requirements (not configured)
- Serve the built frontend and API on a reachable origin; route `/share/*` to the backend for crawler HTML/PNG or use the same origin.
- Set `PUBLIC_BASE_URL` to the public frontend/API origin.
- Configure secrets and Groq/Brevo keys in the environment.
- Add CI, hosting, database provisioning, and monitoring before claiming deployment.

There is no verified production deployment, no `.github` CI workflow, and no deployment configuration in the repository.

## Future Considerations

1. **Authentication** — Add user accounts for saved reports (not implemented)
2. **Completed — Report sharing** — Unique public URLs, OG metadata, and generated preview images (Phase 6)
3. **Monitoring** — Structured logging, metrics, and error tracking (not implemented)
4. **Caching** — Redis for model catalog and frequent queries (not implemented)

## Diagrams

### Request Flow: Optimize Workload
```
User → Frontend Form → POST /api/v1/optimize
                                    │
                                    ▼
                            Validate Request
                                    │
                                    ▼
                            For each workload:
                            ├─▶ Get current model pricing
                            ├─▶ Calculate baseline cost
                            ├─▶ Find recommended model
                            ├─▶ Apply lever 1: Model Sub
                            ├─▶ Apply lever 2: Caching
                            ├─▶ Apply lever 3: Batch
                            ├─▶ Apply lever 4: Routing
                            ├─▶ Apply lever 5: Capacity
                            └─▶ Aggregate results
                                    │
                                    ▼
                            Return OptimizeResponse
```

### Cost Calculation Formula
```
Monthly Input Tokens = monthly_requests × average_input_tokens
Monthly Output Tokens = monthly_requests × average_output_tokens

Baseline Cost = (Input Tokens / 1,000,000 × input_price)
              + (Output Tokens / 1,000,000 × output_price)
```

All calculations use `Decimal` with `ROUND_HALF_UP` to 2 decimal places.
