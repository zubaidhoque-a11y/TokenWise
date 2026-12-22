# TokenWise — LLM Cost Optimizer

**Know your AI costs. Optimize every token.**

**Last updated:** 2026-12-23

TokenWise helps developers, startups, and engineering teams understand their monthly LLM API expenditure and discover ways to reduce their AI infrastructure costs.

## Features

- **Multi-provider workload input** — OpenAI, Anthropic, Google Gemini, Mistral, DeepSeek, and hosted open-weight models
- **Natural-language intake** — Describe your workload in plain English; AI extracts structured data with validation
- **Deterministic cost engine** — Backend-calculated costs using documented catalog pricing (no LLM math)
- **Optimization levers** — Prompt caching, batch processing, model routing, and committed-capacity discounts
- **Quality-filtered alternatives** — Alternative model recommendations filtered by your selected quality tier and task type; these are cost-based suggestions, not independently benchmarked or guaranteed quality matches.
- **Results dashboard** — Cost and savings overview, workload comparison, alternative model recommendations, optimization strategy breakdown, savings contribution charts, and plain-English explanations

## Tech Stack

**Frontend**
- React 19 + TypeScript (strict mode)
- Vite 8
- Tailwind CSS 3 + shadcn/ui
- React Router 7
- TanStack Query 5
- React Hook Form + Zod
- Recharts + Lucide React

**Backend**
- Python 3.12 + FastAPI
- Pydantic v2 + SQLAlchemy 2
- Alembic + PostgreSQL (Supabase)
- httpx + pytest

**Integrations**
- Groq API for workload extraction
- Brevo API for transactional email reports

**Deployment**
- Deployment completed — see the [Deployment](#deployment) section for live URLs and details

## Getting Started

### Prerequisites

- Node.js 20.19+ or 22.12+ (required by Vite 8)
- Python 3.12+
- PostgreSQL (or Supabase)

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Backend

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your configuration
python -m uvicorn app.main:app --reload
```

API docs available at `http://localhost:8000/docs`

## Environment Variables

Backend configuration is in `backend/.env.example`. Copy it to `backend/.env` and fill in values:

| Variable | Description | Example |
|---|---|---|
| `APP_NAME` | Application name | `TokenWise` |
| `APP_ENV` | Environment (`development` or `production`) | `development` |
| `DEBUG` | Enable debug mode | `true` |
| `API_V1_PREFIX` | API route prefix | `/api/v1` |
| `DATABASE_URL` | PostgreSQL connection string | `postgresql+asyncpg://postgres:postgres@localhost:5432/tokenwise` |
| `SUPABASE_URL` | Supabase project URL (production) | `https://your-project.supabase.co` |
| `SUPABASE_SERVICE_KEY` | Supabase service role key | `your-service-key` |
| `GROQ_API_KEY` | Groq API key for AI workload extraction | `your-groq-api-key` |
| `GROQ_MODEL` | Groq model for extraction | `qwen/qwen3.8-27b` |
| `AI_REQUEST_TIMEOUT_SECONDS` | AI request timeout | `30` |
| `BREVO_API_KEY` | Brevo API key for transactional emails | `your-brevo-api-key` |
| `EMAIL_FROM` / `EMAIL_FROM_NAME` | Sender email address and display name | `onboarding@tokenwise.example` / `TokenWise` |
| `SECRET_KEY` | Reserved application secret (not used for authentication) | `your-secret-key-change-in-production` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Reserved JWT expiry setting (not used; no authentication or accounts) | `30` |
| `RATE_LIMIT_REQUESTS` | Rate limit request count | `100` |
| `RATE_LIMIT_WINDOW_SECONDS` | Rate limit window in seconds | `60` |
| `MAX_DAILY_LLM_COST_USD` | Maximum daily AI spending budget enforced through LLMSpendingTracker | `5.0` |

Never commit real secrets to version control.

## Project Structure

```
TokenWise/
├── frontend/           # React + Vite + TypeScript
│   ├── src/
│   │   ├── components/ # UI components (shadcn/ui + custom)
│   │   ├── pages/      # Page components
│   │   ├── hooks/      # Custom React hooks
│   │   ├── services/   # API services
│   │   ├── types/      # TypeScript types
│   │   └── lib/        # Utilities
│   └── ...
├── backend/            # FastAPI
│   ├── app/
│   │   ├── api/        # API routes
│   │   ├── core/       # Config, database
│   │   ├── models/     # SQLAlchemy models
│   │   └── schemas/    # Pydantic schemas
│   ├── alembic/        # Database migrations
│   ├── tests/          # Pytest tests
│   └── ...
```

## Documentation

Documentation files are stored at the repository root (not in a `docs/` directory). The following Markdown files are required by the assignment:

1. `README.md` — This file
2. `ARCHITECTURE.md` — System architecture
3. `BUILD_LOG.md` — Daily build entries
4. `RETRO.md` — Retrospective
5. `TESTS.md` — Test documentation
6. `PRICING_SOURCES.md` — Model pricing sources
7. `MODEL_TIERS.md` — Quality tier definitions
8. `PROMPTS.md` — AI prompts and schemas
9. `GTM.md` — Go-to-market strategy
10. `UNIT_ECONOMICS.md` — Unit economics analysis
11. `CUSTOMER_CONVERSATIONS.md` — Customer interviews
12. `LANDING_COPY.md` — Landing page copy
13. `METRICS.md` — Success metrics

All 13 required documentation files exist.

## Verification Status

- Backend: 274/274 tests passing (`pytest -q`).
- Frontend: 49/49 Vitest tests passing across 7 test files.

Counts above reflect the current suite; older phase counts below are historical snapshots.

## Authentication and Data Storage

**Authentication:** There is no authentication, login, signup, or user-account system. API requests are not authenticated, and collected email addresses are used only for report delivery or lead capture, not as an identity. JWT/session-related settings in the example environment are reserved and unused.

**Storage:** Unsaved workload data and results live in browser storage and route state: `localStorage` persists the workload form/draft until cleared, while `sessionStorage` holds analyze/results payloads until the tab is closed. PostgreSQL stores `optimization_reports`, `leads`, and `price_drop_alerts` only when a user explicitly saves a report, submits a lead, or submits a price-drop alert signup. There is no automatic persistence of analyses and no per-user data because there are no accounts.

## Engineering Trade-offs

Five key technical decisions and their trade-offs:

1. **AI extracts structure, backend calculates costs** — The Groq LLM extracts structured workload information from natural language, but all financial calculations are performed by the deterministic Python backend. The AI never computes costs, savings, or recommendations.
   - *Reasoning:* LLM math is unreliable for financial figures; documented catalog pricing and Decimal arithmetic ensure auditability.
   - *Disadvantage:* AI extraction can still misclassify providers/models or miss fields, requiring user review and manual correction.

2. **Backend-owned cost calculations** — All cost and savings values originate from the backend cost engine; the frontend only displays values returned by the API.
   - *Reasoning:* Prevents frontend/client-side financial miscalculations and ensures a single source of truth.
   - *Disadvantage:* Frontend cannot independently estimate or preview savings without an API round-trip.

3. **Sequential optimization levers** — The five optimization strategies (Model Substitution, Prompt Caching, Batch Processing, Model Routing, Committed Capacity) are applied sequentially, with each lever's savings calculated on the running cost after the previous lever.
   - *Reasoning:* Prevents double-counting savings where multiple levers could apply to the same tokens.
   - *Disadvantage:* The order of lever application affects individual contribution amounts; the total savings is correct but the breakdown depends on sequence.

4. **Quality-filtered alternatives instead of cheapest unconditionally** — Alternative model recommendations are filtered to meet the workload's declared quality requirement and task type, rather than always suggesting the absolute cheapest model.
   - *Reasoning:* Prevents recommending models that cannot meet the user's quality needs.
   - *Disadvantage:* May not show the maximum possible savings if a lower-tier model would technically work but doesn't meet the stated quality bar.

5. **Browser-first results, with optional database persistence for saved reports** — Unsaved optimization results are stored in browser sessionStorage and route state; PostgreSQL stores reports and leads only when a user explicitly saves or submits one.
   - *Reasoning:* Avoids the complexity of authentication, per-user storage, and migrations for core validation while still supporting saved reports and lead capture.
   - *Disadvantage:* Unsaved results are lost on browser data clear or when accessing from a different device; saved reports are not tied to a user account, and there is no per-user report history.

## Phase 2 Implementation Status

### Completed
- ✅ Workload input form at `/analyze` with multi-line support
- ✅ Provider selection (6 providers: OpenAI, Anthropic, Google, Mistral, DeepSeek, Groq)
- ✅ Model selection with dynamic filtering by provider
- ✅ All required workload fields (requests, tokens, task type, quality, optimization settings)
- ✅ Form validation with React Hook Form + Zod
- ✅ localStorage persistence across reloads
- ✅ Add/duplicate/remove/clear workload lines
- ✅ Model catalog with 14 catalog entries
- ✅ Official pricing sources documented in `PRICING_SOURCES.md`
- ✅ Model quality tiers documented in `MODEL_TIERS.md`
- ✅ Deterministic cost engine with all optimization levers:
  - Baseline cost calculation
  - Model substitution (quality-compatible)
  - Prompt caching (80% hit rate assumption)
  - Batch processing (provider-specific discounts)
  - Model routing (traffic split by quality requirement)
  - Committed capacity (20% assignment assumption)
- ✅ Double-counting prevention via sequential lever application
- ✅ API endpoints:
  - `GET /api/v1/models` — Full model catalog
  - `POST /api/v1/optimize` — Cost optimization
- ✅ Results view with summary cards, charts (Recharts), comparison tables
- ✅ All 89 backend tests passing at that time (historical snapshot; current suite: 274/274)
- ✅ Frontend TypeScript strict mode, lint (1 warning), and production build passing

## Phase 3 Implementation Status

### Completed
- ✅ AI natural-language workload intake at `/analyze` (AI tab)
- ✅ Groq API integration for structured extraction (`qwen/qwen3.8-27b`)
- ✅ System prompt + user prompt template with JSON schema in `PROMPTS.md`
- ✅ Backend AI services: GroqClient, IntakeService, Parser, Prompts, Exceptions
- ✅ API endpoint: `POST /api/v1/intake/parse` with validation & error mapping
- ✅ Frontend: AIWorkloadIntake (description input + examples), ExtractedWorkloadReview (editable table with inferred/missing indicators)
- ✅ Tab-based UI switching between AI Intake and Manual Entry
- ✅ 46 automated backend AI intake tests (8 GroqClient + 21 IntakeService + 10 Parser + 7 IntakeAPI)
- ✅ All 89 backend tests passing at that time (historical snapshot: 43 Phase 1/2 + 46 Phase 3; current suite: 274/274)
- ✅ Frontend TypeScript strict mode, lint (1 warning), and production build passing
- ✅ Deterministic cost engine remains unchanged — AI only extracts structure, never calculates costs

## Phase 4: Results Dashboard and Optimization Enhancements

### Completed
- ✅ Cost and savings overview — current/optimized monthly cost, monthly savings, annual savings, savings percentage using actual backend values
- ✅ Workload comparison — per-workload cost and savings table with expandable row details
- ✅ Alternative model recommendations — up to three quality-filtered alternatives per workload (filtered by selected quality tier and task type) with pricing, savings, tiers, and trade-offs
- ✅ Optimization strategy breakdown — Model Substitution, Prompt Caching, Batch Processing, Model Routing, and Committed Capacity with Recharts visualizations
- ✅ Plain-English explanations — overall results, strategy explanations, recommendation explanations, workload-specific insights
- ✅ Responsive dashboard layouts, accessibility improvements, loading/empty/error states
- ✅ All results dashboard sections integrated with navigation
- ✅ Backend: All 89 backend tests passing at that time (historical snapshot; current suite: 274/274)
- ✅ Frontend TypeScript strict mode, lint (1 warning), and production build passing

## Phase 5: Database, Lead Capture & Email Reports

### Completed
- ✅ Database models — OptimizationReport (JSONB snapshots) and Lead (email + report FK)
- ✅ Alembic migration — 1d083ba153a4 for optimization_reports and leads tables
- ✅ Pydantic schemas — ReportCreate, ReportResponse, LeadCreate, LeadResponse
- ✅ Repository layer — report and lead CRUD using existing async_session_maker
- ✅ Brevo email service — httpx-based client with mocked fallback when credentials unavailable
- ✅ API endpoints:
  - `POST /api/v1/reports` — Save an optimization report
  - `GET /api/v1/reports/{report_id}` — Retrieve a saved report
  - `POST /api/v1/leads` — Capture an email lead for a report
- ✅ Frontend types — Report, ReportCreate, Lead, LeadCreate
- ✅ API service functions — saveReport, getReport, submitLead
- ✅ LeadCapture component — React Hook Form + Zod validation, loading/success/error states
- ✅ ResultsPage integration — "Email Report" tab
- ✅ All 102 backend tests passing at Phase 5 completion (historical snapshot: 89 original + 13 Phase 5; current suite: 274/274)
- ✅ Frontend TypeScript strict mode, lint (1 warning), and production build passing

## Phase 6: Public Report Sharing, OG Metadata & Preview Images

### Completed
- ✅ Public sharing via unique tokens — `public_share_token` (unique, indexed, nullable) and `is_public` (default False) on `OptimizationReport`
- ✅ Secure token generation (`secrets.token_urlsafe(32)`) and validation requiring token match AND `is_public=True`
- ✅ `GET /api/v1/reports/public/{token}` returns only public fields (no internal ID, workload_input, or share token)
- ✅ Crawler-readable HTML at `GET /share/{token}` with Open Graph (`og:type/url/title/description/image`) and Twitter (`twitter:card/title/description/image`) meta tags; real users are redirected to the SPA at `/shared/:token`
- ✅ Branded PNG preview at `GET /share/{token}/image` (1200×630, Pillow, public data only: title + savings)
- ✅ Frontend `PublicReportPage` at `/shared/:token` with loading/not-found/error states and progressive `document.title`/meta enhancement
- ✅ Per-IP rate-limiting middleware (`RateLimitMiddleware`, 429 + `Retry-After`)
- ✅ Automated tests at that time: 149 backend + frontend (Vitest) (historical snapshot; current totals: 274/274 backend and 49/49 frontend) — see `TESTS.md`
- ✅ `PUBLIC_BASE_URL` setting (default `http://localhost:5173`) for canonical OG/image URLs

### Deployment requirement
- Set `PUBLIC_BASE_URL` to the public frontend origin (e.g. `https://app.example.com`) in production.
- Ensure `/share/*` is routed to the backend (reverse proxy) or served from the same origin as the frontend so crawler URLs resolve. The frontend dev proxy (`/share` → backend) covers local development.


## Deployment

TokenWise is deployed as a demo and is live. The frontend is hosted on Vercel and communicates with the FastAPI backend hosted on Render. PostgreSQL is provided by Supabase, with Alembic managing schema migrations through a GitHub Actions workflow.

**Status:** Deployed demo only, not production-ready; main features are tested on the live demo. Deployment completion does not establish production readiness.

### Live URLs

- **Frontend:** https://token-wise-pied.vercel.app/
- **Backend:** https://tokenwise-pu53.onrender.com/
- **API Documentation:** https://tokenwise-pu53.onrender.com/docs

### Deployment Architecture

| Component | Platform / Service |
|---|---|
| Frontend | Vercel |
| Backend | Render |
| Database | Supabase (PostgreSQL) |
| AI Integration | Groq API |
| Email Delivery | Brevo |
| Database Migrations | Alembic |
| Migration Workflow | GitHub Actions |

### Deployment Details

- React and TypeScript frontend hosted on Vercel.
- FastAPI backend deployed on Render.
- Supabase PostgreSQL used to store optimization reports, leads, and price-drop alert signups.
- Groq API used for AI-powered workload parsing.
- Brevo integrated for email report delivery.
- Alembic used to manage database schema changes.
- GitHub Actions workflow configured to run database migrations.

### Demo Video

The demo video is linked in the [Screenshots and Demo](#screenshots-and-demo) section.

## Screenshots and Demo

### Landing Page

![TokenWise Landing Page](screenshots/landing-page.png)

Home page with value proposition and feature overview.

### Workload Input

![TokenWise Workload Input](screenshots/workload-input.png)

AI intake tab for natural-language workload extraction and manual workload entry form at `/analyze`.

### Results Dashboard

![TokenWise Results Dashboard](screenshots/results-dashboard.png)

Cost overview, savings analysis, alternative model recommendations, and optimization strategy breakdown at `/results`.


### Demo Video

[Watch TokenWise Demo](https://drive.google.com/file/d/1gY42hOIxs7ET0v3m0egwKih_pSOmOJAm/view?usp=sharing)

## License

No license has been specified, and this repository does not include a `LICENSE` file.
