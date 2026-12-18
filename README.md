# TokenWise — LLM Cost Optimizer

**Know your AI costs. Optimize every token.**

TokenWise helps developers, startups, and engineering teams understand their monthly LLM API expenditure and discover ways to reduce their AI infrastructure costs.

## Features

- **Multi-provider workload input** — OpenAI, Anthropic, Google Gemini, Mistral, DeepSeek, and hosted open-weight models
- **Natural-language intake** — Describe your workload in plain English; AI extracts structured data with validation
- **Deterministic cost engine** — Backend-calculated costs using verified provider pricing (no LLM math)
- **Optimization levers** — Prompt caching, batch processing, model routing, and committed-capacity discounts
- **Quality-compatible alternatives** — Cheapest model recommendations meeting your required quality tier
- **Shareable reports** — Unique public URLs with dynamic Open Graph images; sensitive data stays private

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
- Supabase PostgreSQL
- Resend for emails

**Deployment**
- Vercel (frontend)
- Render (backend)
- GitHub Actions CI/CD

## Getting Started

### Prerequisites

- Node.js 20+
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
├── .github/workflows/  # CI/CD
└── docs/               # Documentation (13 required files)
```

## Documentation

Required documentation files (per assignment):

1. `README.md` — This file
2. `ARCHITECTURE.md` — System architecture
3. `BUILD_LOG.md` — Six daily build entries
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

## Phase 2 Implementation Status

### Completed
- ✅ Workload input form at `/analyze` with multi-line support
- ✅ Provider selection (6 providers: OpenAI, Anthropic, Google, Mistral, DeepSeek, Groq)
- ✅ Model selection with dynamic filtering by provider
- ✅ All required workload fields (requests, tokens, task type, quality, optimization settings)
- ✅ Form validation with React Hook Form + Zod
- ✅ localStorage persistence across reloads
- ✅ Add/duplicate/remove/clear workload lines
- ✅ Model catalog with 14 verified models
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
- ✅ 36 automated backend tests (28 cost engine + 7 API + 1 health)
- ✅ Frontend TypeScript strict mode, lint, and build passing

## Phase 3 Implementation Status

### Completed
- ✅ AI natural-language workload intake at `/analyze` (AI tab)
- ✅ Groq API integration for structured extraction (llama-3.3-70b-versatile)
- ✅ System prompt + user prompt template with JSON schema in `PROMPTS.md`
- ✅ Backend AI services: GroqClient, IntakeService, Parser, Prompts, Exceptions
- ✅ API endpoint: `POST /api/v1/intake/parse` with validation & error mapping
- ✅ Frontend: AIWorkloadIntake (description input + examples), ExtractedWorkloadReview (editable table with inferred/missing indicators)
- ✅ Tab-based UI switching between AI Intake and Manual Entry
- ✅ 46 automated backend AI intake tests (8 GroqClient + 21 IntakeService + 10 Parser + 7 IntakeAPI)
- ✅ All 89 backend tests passing (43 Phase 1/2 + 46 Phase 3)
- ✅ Frontend TypeScript strict mode, lint (1 warning), and production build passing
- ✅ Deterministic cost engine remains unchanged — AI only extracts structure, never calculates costs

### In Progress / Next Phase
- ⏳ Lead capture and email delivery
- ⏳ Shareable public reports with OG images
- ⏳ Full dashboard with detailed visualizations

## License

MIT
