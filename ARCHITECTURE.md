# TokenWise — System Architecture

**Version:** 0.2.0 (Phase 2 Complete)
**Last Updated:** 2025-01-15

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
│  └──────────────┘  └──────┬───────┘  └──────────────────────┘  │
│                           │                                     │
│              ┌────────────┼────────────┐                        │
│              ▼            ▼            ▼                        │
│        ┌──────────┐ ┌──────────┐ ┌──────────┐                 │
│        │ Pricing  │ │ Caching  │ │ Batch    │  ...             │
│        │ Service  │ │ Service  │ │ Service  │                 │
│        └──────────┘ └──────────┘ └──────────┘                 │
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

#### Pages
- `/` — Landing page (marketing)
- `/analyze` — Workload input and results

#### State Management
- **Local state:** React `useState`/`useReducer` for UI state
- **Form state:** React Hook Form with Zod resolvers
- **Persistence:** `localStorage` for workload form data (versioned schema)
- **Server state:** TanStack Query for API caching (configured but not fully utilized yet)

#### Component Structure
```
src/components/
├── ui/              # shadcn/ui primitives (Button, Card, Select, etc.)
├── landing/         # Landing page sections (Hero, Features, FAQ, etc.)
├── analyze/         # Workload form and results components
│   ├── WorkloadForm.tsx
│   └── OptimizationResults.tsx
└── ...
```

### Data Flow (Frontend)
1. User loads `/analyze` → fetches model catalog from `GET /api/v1/models`
2. User adds/edits workload lines → form state managed by React Hook Form
3. Form changes persisted to `localStorage` (debounced via useEffect)
4. User submits → `POST /api/v1/optimize` with validated payload
5. Response displayed in `OptimizationResults` component with charts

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
│   └── __init__.py      # Router composition
├── core/                # Configuration & database
│   ├── config.py        # Pydantic Settings
│   └── database.py      # SQLAlchemy engine/session
├── schemas/             # Pydantic models (request/response)
├── services/            # Business logic
│   └── cost_engine/     # Cost calculation modules
│       ├── pricing.py   # Model catalog & pricing lookup
│       ├── calculator.py # Baseline cost math
│       ├── caching.py   # Prompt caching optimization
│       ├── batch.py     # Batch processing optimization
│       ├── routing.py   # Model routing optimization
│       ├── capacity.py  # Committed capacity optimization
│       ├── optimizer.py # Orchestrates all levers
│       └── __init__.py  # Public API
├── models/              # SQLAlchemy ORM models (pending)
└── main.py              # FastAPI app factory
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
   e. Track incremental savings at each step
3. Aggregate totals across workloads
4. Return `OptimizeResponse` with full breakdown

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

## Security Considerations

1. **No secrets in frontend** — All API keys server-side only
2. **Input validation** — Pydantic on backend, Zod on frontend
3. **Rate limiting** — Configured via settings (to be implemented)
4. **LLM spending cap** — $5/day hard limit (configurable)
5. **CORS** — Configured for development, restrict in production
6. **Environment variables** — All secrets via `.env` (not committed)

## Deployment Architecture

### Frontend (Vercel)
- Static build output from `npm run build`
- Environment variables for API URL
- Automatic deployments on push to main

### Backend (Render)
- Docker or native Python deployment
- PostgreSQL (Supabase) for persistence
- Environment variables for all configuration
- Health check endpoint for load balancer

### Database (Supabase)
- PostgreSQL 15+
- Tables: users, workloads, reports, leads (to be created via Alembic)
- Row-level security for multi-tenancy

## Future Considerations

1. **Authentication** — Add user accounts for saved reports
2. **Database Models** — Implement SQLAlchemy models for persistence
3. **AI Integration** — Groq/Mistral for natural language extraction
4. **Email Service** — Resend for transactional emails
5. **Report Sharing** — Unique public URLs with OG image generation
6. **Monitoring** — Structured logging, metrics, error tracking
7. **Caching** — Redis for model catalog and frequent queries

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
