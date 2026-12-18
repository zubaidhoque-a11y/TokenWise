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
- React 19 + TypeScript (strict)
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

## License

MIT
