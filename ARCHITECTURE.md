# TokenWise — System Architecture

**Status:** All core features implemented — cost optimization engine, AI intake, report persistence, lead capture, Brevo transactional email integration, public report sharing, Open Graph metadata, PNG previews, per-IP rate limiting, LLM daily spending protection, price-drop alert signup and persistence, and Meterline high-savings consultation offer. Deployed as a demo application (Vercel frontend, Render backend, Supabase PostgreSQL); not production-ready.
**Last Updated:** 2026-12-22

## Overview

TokenWise is a full-stack web application for LLM cost optimization. Users submit workload configurations (provider, model, request volumes, token counts, task type, quality requirement) and receive deterministic cost-optimization recommendations. The system consists of a React/Vite frontend, a FastAPI/PostgreSQL backend, Alembic database migrations, Brevo transactional email, Groq AI for natural-language workload parsing, and per-IP rate limiting.

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              Frontend (React + Vite)                        │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────────────┐   │
│  │   Landing   │ │   Analyze   │ │   Results   │ │   Public Report     │   │
│  │   Page      │ │   Page      │ │   Page      │ │   (/shared/:token)  │   │
│  └──────┬──────┘ └──────┬──────┘ └──────┬──────┘ └──────────┬──────────┘   │
│         │               │               │                     │             │
│         └───────────────┴───────────────┴─────────────────────┘             │
│                           │                                                 │
│                  ┌────────▼────────┐                                        │
│                  │  API Service    │                                        │
│                  │ (TanStack Query)│                                        │
│                  └────────┬────────┘                                        │
└───────────────────────────┼─────────────────────────────────────────────────┘
                            │ HTTPS/REST
                            ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           Backend (FastAPI)                                 │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────────┐ ┌──────────┐      │
│  │  API Routes  │ │ Cost Engine  │ │ Report Service   │ │ Lead     │      │
│  │  /models     │ │  Services    │ │                  │ │ Service  │      │
│  │  /optimize   │ │              │ │ (PostgreSQL      │ │          │      │
│  │  /intake/    │ │              │ │  persistence)    │ └────┬─────┘      │
│  │    parse     │ └──────┬───────┘ │                  │     │             │
│  └──────┬───────┘         │         │                  │     ▼             │
│         │                 │         └──────┬───────────┘  Brevo Email     │
│         │                 │                │        Service (httpx)       │
│         │                 │                ▼                              │
│         │                 │          ┌────────────┐                      │
│         │                 │          │ PostgreSQL │                      │
│         │                 │          │ (Alembic   │                      │
│         │                 │          │ migrations)│                      │
│         │                 │          └────────────┘                      │
│         │                 │                                              │
│         │                 │                                              │
│         │                 │         ┌──────────┐                       │
│         │                 │         │ Model Cat│                       │
│         │                 │         │ (pricing)│                       │
│         │                 │         └──────────┘                       │
│         │                                                               │
│         │   ┌─────────────────┐   ┌──────────────────────┐              │
│         │   │ Groq AI Client  │   │ LLM Spend Tracker    │              │
│         │   │ (AI Intake)     │   │ (budget guard)       │              │
│         │   └────────┬────────┘   └──────────────────────┘              │
│         │            │ calls tracker                                      │
│         │            ▼                                                     │
│         │   ┌─────────────────┐   ┌──────────────────────┐              │
│         │   │ tracker methods │   │ tracker state:       │              │
│         │   │ (check/reserve) │   │ spent, reserved,     │              │
│         │   └────────┬────────┘   │ budget limit         │              │
│         │            │           └──────────────────────┘              │
│         │            ▼                                                     │
│         │   ┌──────────┐                                                     │
│         │   │ Groq API │                                                     │
│         │   │(external)│                                                     │
│         │   └──────────┘                                                     │
│         │            ▲                                                      │
│         │            │ GroqClient HTTP POST                                 │
│         │            └──────────────────────────────────────────────────────┘
│         │                                                               │
│         │   ┌──────────┐ ┌────────────┐ ┌──────────┐                   │
│         │   │Meterline│ │Price-Drop │ │ Public   │                   │
│         │   │Consult. │ │Alert      │ │ Share    │                   │
│         │   │Offer    │ │Signup     │ │ HTML+PNG │                   │
│         │   │(FE)     │ │(BE)       │ │(rootpath)│                   │
│         │   └──────────┘ └──────────┘ └──────────┘                   │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Frontend Architecture

### Technology Stack
- **React 19** with TypeScript (strict mode)
- **Vite 8** for build and dev server (alias `@` → `frontend/src` via `import.meta.dirname`)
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
- `/shared/:token` — Public report page (loads `GET /api/v1/reports/public/{token}`)
- `/how-it-works`, `/features`, `/pricing`, `/faq` — Redirect to `/`
- Unknown routes (`*`) — Redirect to `/`; there are no dedicated `/privacy` or `/terms` pages

There is no authentication, login, signup, or user-account system. Public reports are accessed by token, not by a user account.

#### State Management
- **Local state:** React `useState`/`useReducer` for UI state
- **Form state:** React Hook Form with Zod resolvers
- **Persistence:** `localStorage` for the workload form/draft (versioned schema); `sessionStorage` for analyze/results payloads until the tab closes
- **Server state:** TanStack Query for API caching

#### Component Structure
```
src/components/
├── ui/                  # shadcn/ui primitives (Button, Card, Select, etc.)
├── landing/             # Landing page sections (Hero, Features, FAQ, etc.)
├── analyze/             # Workload form components
│   ├── WorkloadForm.tsx
│   ├── OptimizationResults.tsx
│   ├── ExtractedWorkloadReview.tsx
│   ├── AIWorkloadIntake.tsx
│   └── blankScreen.test.tsx
├── results/             # Results dashboard components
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
│   ├── LeadCapture.tsx
│   ├── PriceDropAlertSignup.tsx   # email signup when savings < $50 or cost-efficient
│   ├── MeterlineConsultationOffer.tsx  # shown when savings > $1,000/month
└── ...
```

#### Conditional Offer Components (Results Page)
The results page renders two conditional offer cards based on savings:
- **MeterlineConsultationOffer** — displays when estimated monthly savings exceed $1,000. Links to an external consultation booking URL configured via `VITE_METERLINE_CONSULTATION_URL` environment variable; the fallback `https://tokenwise.example/consultation` is a placeholder, not a real booking URL. Returns `null` when savings are $1,000/month or less.
- **PriceDropAlertSignup** — displays when estimated monthly savings are under $50 or already cost-efficient (<= $0). Collects an email via React Hook Form + Zod validation and submits it to `POST /api/v1/price-drop-alerts` with `report_id=null`. Signup and database persistence are implemented (stores email + monthly_savings in `price_drop_alerts` table). There is no automatic provider price monitoring or notification delivery — those are not implemented. Returns `null` when savings are $50/month or more.

### Data Flow (Frontend)
1. User loads `/analyze` → fetches model catalog from `GET /api/v1/models`
2. User adds/edits workload lines → form state managed by React Hook Form
3. Form changes persisted to `localStorage` (debounced via useEffect)
4. User submits → `POST /api/v1/optimize` with validated payload
5. Response returned with `OptimizeResponse` (current/recommended totals, savings, workload results with `lever_breakdown` and `alternative_models`)
6. Frontend navigates to `/results` with response + workloads via route state + sessionStorage fallback
7. Results dashboard renders sections; conditional offers (Meterline / Price-Drop Alert) render based on savings amount
8. User can save report → `POST /api/v1/reports` → returns report ID
9. User can enter email → `POST /api/v1/leads` → associates email with report → sends email via Brevo
10. User can enable public sharing → backend stores a token; `GET /api/v1/reports/public/{token}` returns public JSON; `GET /share/{token}` serves crawler-readable HTML with OG/Twitter tags; `GET /share/{token}/image` serves a 1200×630 PNG. The `/share/*` routes are mounted at root path (outside the `/api/v1` prefix) so crawlers can fetch them without an API version segment.
11. Frontend `PublicReportPage` at `/shared/:token` fetches the public JSON and renders loading/not-found/error states
12. User can navigate back to `/analyze` to modify workloads

## Backend Architecture

### Technology Stack
- **Python 3.12** with FastAPI
- **Pydantic v2** for validation and settings
- **SQLAlchemy 2.x** (async) with Alembic for migrations
- **PostgreSQL** (local or Supabase-hosted)
- **httpx** for external API calls (Brevo email, Groq AI)

### Module Structure
```
backend/app/
├── main.py                      # FastAPI app factory (CORS, rate limit, routers)
├── core/
│   ├── config.py                # Pydantic Settings (all env vars)
│   └── database.py              # SQLAlchemy async engine/session + Base
├── api/v1/                      # API route modules
│   ├── __init__.py              # Router composition (all v1 routers)
│   ├── health.py                # GET /health
│   ├── models.py                # GET /models
│   ├── optimize.py              # POST /optimize
│   ├── intake.py                # POST /intake/parse
│   ├── reports.py               # POST /reports, GET /reports/{id}, share CRUD, public report
│   ├── leads.py                 # POST /leads (email capture + Brevo send)
│   ├── price_drop_alerts.py     # POST /price-drop-alerts (email signup)
│   └── share.py                 # GET /share/{token} HTML + GET /share/{token}/image PNG
├── middleware/
│   └── rate_limit.py            # Per-IP sliding window rate limiting (in-memory)
├── schemas/                     # Pydantic request/response models (__init__.py)
├── services/                    # Business logic
│   ├── __init__.py
│   ├── reports.py               # Report CRUD + public share token generation
│   ├── leads.py                 # Lead CRUD + email notification
│   ├── price_drop_alerts.py     # Price-drop alert CRUD
│   ├── email.py                 # Brevo email service (httpx, HTML builder)
│   ├── llm_spending.py          # In-memory daily LLM spend tracker (singleton)
│   ├── cost_engine/             # Deterministic cost calculation modules
│   │   ├── __init__.py
│   │   ├── pricing.py           # Model catalog + pricing lookup
│   │   ├── calculator.py        # Baseline cost math
│   │   ├── caching.py           # Prompt caching optimization
│   │   ├── batch.py             # Batch processing optimization
│   │   ├── routing.py           # Model routing optimization
│   │   ├── capacity.py          # Committed capacity optimization
│   │   └── optimizer.py         # Orchestrates all levers sequentially
│   └── ai/                      # AI integration layer (Phase 3)
│       ├── __init__.py
│       ├── client.py            # Groq API client + singleton
│       ├── intake_service.py    # Workload extraction business logic
│       ├── parser.py            # Response parsing & catalog validation
│       ├── prompts.py           # System/user prompts + output schema
│       └── exceptions.py        # AI exception hierarchy
├── models/                      # SQLAlchemy ORM models
│   ├── __init__.py
│   ├── optimization_report.py   # OptimizationReport (leads + price_drop_alerts relationships)
│   ├── lead.py                  # Lead (email + report FK)
│   └── price_drop_alert.py      # PriceDropAlert (email + optional report FK + monthly_savings)
└── alembic/                     # Database migrations
    ├── env.py
    └── versions/
        ├── 1d083ba153a4_create_optimization_reports_and_leads_.py
        ├── 324aeca698ee_add_public_share_token_and_is_public_to_.py
        └── 4a7f2c9e1b3d_create_price_drop_alerts.py
```

### Data Models

**OptimizationReport** (`optimization_reports` table): id, title, workload_input (JSONB), optimization_results (JSONB), current_monthly_cost, optimized_monthly_cost, monthly_savings, annual_savings, savings_percentage, created_at, public_share_token (unique, nullable), is_public. Relationships: `leads` (cascade delete), `price_drop_alerts` (cascade delete).

**Lead** (`leads` table): id, email (indexed), report_id (FK → optimization_reports.id, cascade), email_sent, email_sent_at, created_at.

**PriceDropAlert** (`price_drop_alerts` table): id, email (indexed), report_id (FK → optimization_reports.id, cascade, nullable), monthly_savings, created_at.

### API Routes

Routes prefixed with `/api/v1` (mounted via `api_router` with `prefix=/api/v1`):

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| GET | `/models` | List priced, selectable models |
| POST | `/optimize` | Deterministic cost optimization |
| POST | `/intake/parse` | AI natural-language workload parsing (Groq) |
| POST | `/reports` | Save optimization report |
| GET | `/reports/{report_id}` | Retrieve saved report |
| POST | `/reports/{id}/share` | Generate public share token |
| GET | `/reports/public/{token}` | Get public report (404 if private/missing) |
| DELETE | `/reports/{id}/share` | Disable public sharing |
| GET | `/reports/{id}/share/status` | Check sharing status |
| POST | `/leads` | Capture email lead (associates with report) |
| POST | `/price-drop-alerts` | Sign up for price-drop alerts (report_id optional) |

Routes mounted at root path (outside `/api/v1` prefix, served directly by `share.router`):

| Method | Path | Description |
|--------|------|-------------|
| GET | `/share/{token}` | Crawler-readable HTML with OG/Twitter tags |
| GET | `/share/{token}/image` | 1200×630 PNG preview image |

### AI Services Module Structure (Phase 3)

```
backend/app/services/ai/
├── __init__.py          # Public API exports
├── client.py            # Groq API client + singleton (get_groq_client)
├── intake_service.py    # Workload extraction business logic (IntakeService)
├── parser.py            # Response parsing & catalog validation
├── prompts.py           # System prompt, user prompt template, output schema
└── exceptions.py        # AI exception hierarchy (AIServiceError, AIProviderError, AITimeoutError, AIRateLimitError, AIInvalidResponseError, AIValidationError, AIConfigurationError, LLMBudgetExceededError)
```

### Data Flow (Backend)

#### `POST /api/v1/optimize`
1. Validate request with `OptimizeRequest` schema (min 1 workload)
2. For each workload: look up current model pricing, calculate baseline cost, find cheapest quality-compatible alternative, apply optimization levers **sequentially** (model substitution → prompt caching → batch processing → model routing → committed capacity), track incremental savings at each step
3. Return up to 3 quality-compatible alternative models per workload
4. Aggregate totals across workloads
5. Return `OptimizeResponse` with full breakdown

#### `POST /api/v1/intake/parse` (Phase 3)
1. Validate description (10–5000 chars)
2. Call Groq API via `GroqClient.complete()` to extract workload fields
3. Parse JSON response; validate model exists in catalog, has pricing, and is not retired/shut_down/enterprise_only
4. Flag non-selectable models in `needs_confirmation`; nonexistent models raise validation errors
5. Return `IntakeParseResponse` with workloads, missing_information, assumptions, requires_user_review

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
- **Timeout**: 30 seconds (`AI_REQUEST_TIMEOUT_SECONDS`)
- **Max description length**: 5,000 characters
- **Min description length**: 10 characters
- **Temperature**: 0.0 (deterministic extraction)
- **Response format**: JSON object
- **No retries** on AI failure — fail fast, show error, allow manual fallback
- **API key**: Server-side only (`GROQ_API_KEY` in backend `.env`)
- **Manual entry always works** — does not depend on AI provider

## Cost Engine Design

### Core Principles
1. **Deterministic** — No LLM involvement in calculations
2. **Verified Pricing** — All prices from official sources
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
2. Prompt Caching → Only on repeated prefixes (80% hit rate assumption)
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

### Quality Tier Compatibility
| User Requirement | Allowed Tiers |
|---|---|
| `must_stay_frontier` | frontier |
| `good_enough` | frontier, mid |
| `cheapest_that_works` | frontier, mid, economical |

Models must also support the declared `task_type`.

## Data Models (Request/Response Examples)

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

### Model Catalog Entry (Illustrative)
The catalog is loaded from `backend/app/services/cost_engine/pricing.py` and contains 14 priced models across six providers (OpenAI, Anthropic, Google, Mistral, DeepSeek, Groq). All have input/output pricing and are selectable; cache/batch fields may be null where the provider does not advertise them. Verification dates vary per model entry and are not all current — see `PRICING_SOURCES.md` and `MODEL_TIERS.md` for source details.

Example entry structure (fields, not live values):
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
  "verified_at": "varies by model — see PRICING_SOURCES.md",
  "availability": "active",
  "availability_note": null
}
```
Do not treat any specific `verified_at` date in this document as current; consult the catalog file and pricing sources directly.

## Security Considerations

1. **No secrets in frontend** — All API keys server-side only
2. **Input validation** — Pydantic on backend, Zod on frontend
3. **Rate limiting** — Per-IP sliding window middleware (`RateLimitMiddleware`) enforced via `RATE_LIMIT_REQUESTS` (default 100) and `RATE_LIMIT_WINDOW_SECONDS` (default 60). Returns HTTP 429 with `Retry-After` header when exceeded. Tracking is in-memory (Python dict) and resets on service restart — not globally reliable across multiple workers or instances.
4. **LLM spending cap** — `MAX_DAILY_LLM_COST_USD` (default $5.00) is implemented in `backend/app/services/llm_spending.py` as an in-memory singleton (`LLMSpendingTracker`) with an `asyncio.Lock` for concurrency safety within a single process. It reserves estimated cost before each Groq request, releases after completion, and charges the actual estimated cost. Counters reset at midnight in `LLM_SPENDING_TIMEZONE` (default UTC).
   - **Limitations:** State is in-memory only and resets on service restart. With multiple workers or instances (e.g., behind a load balancer), each process tracks its own budget independently, so the $5/day cap is **not globally enforceable** across a distributed deployment. Provider billing may also differ from estimates. This is a best-effort protection, not a production-safe hard cap.
5. **CORS** — Configured via `CORS_ORIGINS` / `CORS_ALLOW_CREDENTIALS`; production validates that wildcard origins are not combined with credentials
6. **Environment variables** — All secrets via `.env` (not committed)
7. **Authentication and tenancy** — None. There are no accounts, per-user data, or row-level security; public reports are protected by unguessable tokens (`secrets.token_urlsafe(32)`) and the `is_public` flag

## Deployment Architecture

**Status:** Deployed demo application (not production-ready). Frontend is hosted on Vercel, the backend on Render, and PostgreSQL on Supabase. CI runs on GitHub Actions; database migrations are executed through a GitHub Actions workflow. The application is a deployed demo — it is not claimed to be production-hardened.

### Live URLs
- Frontend: https://token-wise-pied.vercel.app/
- Backend: https://tokenwise-pu53.onrender.com/
- API Documentation: https://tokenwise-pu53.onrender.com/docs

### Hosting
- **Frontend:** Vercel (React + Vite build)
- **Backend:** Render (FastAPI / Uvicorn)
- **Database:** Supabase PostgreSQL (connection via `DATABASE_URL`)
- **AI:** Groq API
- **Email:** Brevo transactional email

### CI (GitHub Actions)
`.github/workflows/ci.yml` defines two jobs:

**Backend** (`ubuntu-latest`, Python 3.12):
1. Checkout repository
2. Set up Python
3. Install dependencies: `pip install -r requirements.txt` (includes `sqlalchemy[asyncio]`)
4. Run backend tests: `python -m pytest tests/ -q`

**Frontend** (`ubuntu-latest`, Node.js 22):
1. Checkout repository
2. Set up Node.js
3. Install dependencies: `npm ci` (from existing lockfile)
4. Run frontend tests: `npm test` (vitest)
5. TypeScript check: `npx tsc --noEmit`
6. Lint: `npm run lint` (oxlint)
7. Production build: `npm run build` (vite build)

Both jobs have passed on the current `main` branch.

### Database Migrations
Alembic manages schema changes. Three migrations exist in `backend/alembic/versions/`:
1. `1d083ba153a4` — create `optimization_reports` and `leads`
2. `324aeca698ee` — add `public_share_token` and `is_public` to `optimization_reports`
3. `4a7f2c9e1b3d` — create `price_drop_alerts`

All three migrations were applied to the Supabase database through a GitHub Actions migration workflow. Verified tables after migration: `alembic_version`, `optimization_reports`, `leads`, `price_drop_alerts`.

### Local Development
- Frontend: `npm run dev` (Vite dev server)
- Backend: `python -m uvicorn app.main:app --reload` from `backend`
- Database: PostgreSQL via `DATABASE_URL`; Supabase is the configured hosted database for the deployed demo. Alembic migrations run against `DATABASE_URL`.
- Migrations: `alembic upgrade head` (run against a reachable PostgreSQL instance via `DATABASE_URL`)

### Production Hardening (remaining work)
Hosting and database provisioning are configured. The following are genuine remaining hardening items, not yet implemented:
- **Distributed rate-limit state** — `RateLimitMiddleware` is in-memory (Python `dict` per process); not shared across workers/instances. Replace with Redis-backed sliding window for multi-instance deployments.
- **Distributed LLM spending protection** — `LLMSpendingTracker` is an in-memory singleton per process; the $5/day cap is not globally enforceable across multiple workers/instances. Move to shared state (e.g., Redis) for distributed enforcement.
- **Monitoring and operational improvements** — basic Python stdlib logging only (unstructured, to stderr via the default handler); no centralized monitoring, metrics, or error tracking. Add structured logging, request latency/error-rate metrics, and spend alerts for production operation.
- **Additional security and scalability** — CORS/secret management review, connection-pool tuning, and caching as volume grows (see "Scaling to 10,000 Reports per Day").

TokenWise is a deployed demo application, not a production-ready system.

## Scaling to 10,000 Reports per Day (Future Work)

The following are **proposed improvements, not implemented features**. No performance guarantees are made.

1. **Database connection pooling:** SQLAlchemy `create_async_engine` currently uses default pool settings. For 10k reports/day (~7/minute sustained, higher peaks), configure `pool_size`, `max_overflow`, and `pool_timeout` tuned to expected concurrency, and consider PgBouncer for connection multiplexing.
2. **Indexing:** Existing indexes are defined on the SQLAlchemy models: `optimization_reports.created_at`, `optimization_reports.monthly_savings`, `optimization_reports.public_share_token`, `leads.email`, `leads.report_id`, `price_drop_alerts.email`, and `price_drop_alerts.report_id`. Additional indexes may be needed on query patterns (e.g., reports by date range, leads by email) as volume grows.
3. **API instances:** FastAPI is stateless except for the in-memory rate limiter and LLM spending tracker. Multiple instances behind a load balancer require shared state (Redis) for rate limiting and spend tracking; otherwise each instance enforces limits independently.
4. **Background email jobs:** Brevo email sending currently happens inline in the request/response cycle (`create_lead_and_notify`). For high volume, move to an asynchronous background job queue so lead capture returns immediately.
5. **Caching:** The backend model catalog is cached in memory after first load (module-level `_catalog_cache` in `backend/app/services/cost_engine/pricing.py`, process lifetime); the frontend fetches it on each page load with no client-side cache. Add Redis or similar for shared catalog caching and frequent query results across instances.
6. **Rate limiting:** `RateLimitMiddleware` uses an in-memory `dict` keyed by IP. Not shared across instances — replace with Redis-backed sliding window for multi-instance deployments.
7. **Monitoring:** Basic logging uses Python's standard library (`logging`, unstructured, to stderr via the default handler); structured/JSON logging, metrics, and error tracking are not implemented. Add request latency, error rates, and spend alerts before high-volume operation.

## Future Considerations

1. **Authentication** — Add user accounts for saved reports (not implemented)
2. **Monitoring** — Structured/JSON logging, metrics, and error tracking beyond basic stdlib logging (not implemented)
3. **Caching** — Redis for model catalog and frequent queries (not implemented)
4. **Distributed spend tracking** — Shared-state LLM budget enforcement across instances (not implemented)

## Diagrams

### Request Flow: Optimize Workflow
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

### Public Report Sharing Flow
```
User saves report → POST /api/v1/reports → report_id
                                    │
                                    ▼
User enables sharing → POST /reports/{id}/share → share_token
                                    │
                                    ▼
GET /api/v1/reports/public/{token} → public JSON (404 if private)
                                    │
                                    ▼
GET /share/{token} → crawler HTML (OG/Twitter tags) + client redirect to /shared/:token
GET /share/{token}/image → 1200×630 PNG preview
                                    │
                                    ▼
Frontend /shared/:token fetches public JSON → renders report
```

### Cost Calculation Formula
```
Monthly Input Tokens  = monthly_requests × average_input_tokens
Monthly Output Tokens = monthly_requests × average_output_tokens

Baseline Cost = (Input Tokens / 1,000,000 × input_price)
              + (Output Tokens / 1,000,000 × output_price)
```

All calculations use `Decimal` with `ROUND_HALF_UP` to 2 decimal places.
