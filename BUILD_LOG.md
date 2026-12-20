# TokenWise Build Log

## Day 1 — 2026-12-18

**Hours worked:** 2.5

**Shipped today:**
- Phase 1: Established the project foundation using React, TypeScript, FastAPI and created the landing page.
- Phase 2: Implemented workload input, model catalog and deterministic LLM cost optimization engine.
- Phase 3: Implemented AI-powered natural-language workload intake using Groq.
- Added structured AI extraction, Pydantic validation and editable workload review.
- Implemented manual entry fallback and AI error handling.
- Verified all 89 backend tests pass.
- Completed frontend TypeScript checks and production build.
- Completed frontend linting with one non-blocking warning.
- Updated README.md, ARCHITECTURE.md, TESTS.md and PROMPTS.md.
- Started the backend and frontend locally.

**Learned:**
- Integrating LLM APIs with FastAPI.
- Extracting structured information from natural-language input.
- Validating AI-generated responses using Pydantic.
- Separating AI extraction from deterministic cost calculations.
- Testing AI integrations using mocked API responses.

**Stuck on:**
- Encountered Antigravity file-writing tool errors and resolved them using terminal-based file creation.
- Initially encountered a backend startup error because Uvicorn was executed from the wrong directory.

**Tomorrow:**
- Begin Phase 4: Results Dashboard and Optimization Enhancements

## Day 2 — 2026-12-19

**Hours worked:** 3

**Shipped today:**
- Resolved the RuntimeWarning in `backend/tests/test_phase5.py` by replacing the incorrect asynchronous mock for SQLAlchemy's synchronous `session.add()` method with `MagicMock()`.
- Kept `session.commit()` and `session.refresh()` as `AsyncMock()` because these methods are asynchronous.
- Confirmed that `pytest-asyncio>=0.23.0` is already included in `backend/requirements.txt`.
- Re-ran the complete backend test suite successfully: **115 passed, 0 failed, 0 skipped, 0 warnings**.

### Phase 4 — Results Dashboard and Optimization Enhancements

- Completed Phase 4: Results Dashboard and Optimization Enhancements.
- Implemented the complete results dashboard with cost overview, monthly and annual savings, and savings percentage using actual backend values.
- Implemented workload comparison with per-workload cost and savings details, including expandable workload information.
- Implemented alternative model recommendations with up to three quality-compatible alternatives per workload, including pricing, savings, tier information, and trade-offs.
- Implemented optimization strategy breakdown covering Model Substitution, Prompt Caching, Batch Processing, Model Routing, and Committed Capacity.
- Added Recharts visualizations for savings by optimization strategy and current versus optimized monthly cost.
- Preserved sequential optimization lever aggregation to prevent double-counting savings.
- Added plain-English explanations for overall results, optimization strategies, model recommendations, and workload-specific insights.
- Integrated all results dashboard sections with navigation.
- Improved responsive layouts, accessibility, and loading, empty, and error states.
- Verified all 89 backend tests passed.
- Verified frontend TypeScript checks and production build.
- Completed frontend linting with one pre-existing warning in badge.tsx.

### Phase 5 — Database, Lead Capture and Email Reports

- Implemented SQLAlchemy models: OptimizationReport (JSONB snapshots) and Lead (email + report FK).
- Created Alembic migration 1d083ba153a4 for optimization_reports and leads tables.
- Added Pydantic schemas: ReportCreate, ReportResponse, LeadCreate, LeadResponse.
- Implemented repository layer: report and lead CRUD using existing async_session_maker.
- Added Resend email service via httpx (mocked when credentials unavailable).
- Added API endpoints: POST /api/v1/reports, GET /api/v1/reports/{report_id}, POST /api/v1/leads.
- Added frontend types: Report, ReportCreate, Lead, LeadCreate.
- Added API service functions: saveReport, getReport, submitLead.
- Added LeadCapture component to Results Dashboard with React Hook Form + Zod validation.
- Integrated lead capture section into ResultsPage (Email Report tab).
- Configured the local PostgreSQL connection using DATABASE_URL.
- Created the local tokenwise database and successfully applied Alembic migrations.
- Verified that optimization reports can be saved and retrieved from PostgreSQL.

**Verification:**
- Backend: 102 tests passed (89 original + 13 Phase 5).
- Frontend TypeScript checks passed.
- Production build succeeded.
- Frontend lint completed with one pre-existing warning in badge.tsx.
- Verified successful report creation, retrieval, and 404 handling for nonexistent reports.

**Learned:**
- The backend already provides alternative_models with up to three alternatives per workload, including tier, monthly_cost, and tradeoffs.
- The lever_breakdown response provides sequential optimization strategy contributions, allowing the frontend to display savings without implementing a second cost calculation engine.
- Existing frontend types already covered AlternativeModel, WorkloadOptimizationResult, OptimizeResponse, and OptimizationLever.
- Recharts v3 has stricter TypeScript requirements for Tooltip labelFormatter and formatter, requiring careful type handling.
- SQLAlchemy async session pattern integrates cleanly with FastAPI Depends injection.
- JSONB columns work well for storing workload input and optimization result snapshots.
- Resend API integration via httpx avoids adding a new SDK dependency.
- Frontend lead capture form uses existing shadcn/ui components and validation patterns.
- Environment configuration and database migrations are essential for making persistence work locally.
- Understood the difference between synchronous and asynchronous SQLAlchemy session methods and how using the correct mock type prevents unawaited coroutine warnings.

**Stuck on:**
- **Landing page navigation (Phase 1):** Features, Pricing, and FAQ navigation links were not responding to clicks. The Login button also produced no response. Investigated and fixed these interaction issues.
- **Model catalog API integration (Phase 2):** Clicking "Analyze My AI Costs" produced the error `Failed to load models: The string did not match the expected pattern.` Investigated the frontend API request and resolved the model-loading issue.
- **AI intake integration (Phase 3):** Submitting a workload description through "Describe with AI" displayed `AI provider temporarily unavailable. Please try again later.` Investigated the AI intake and provider integration and resolved the issue.
- **Results dashboard TypeScript compatibility (Phase 4):** Recharts v3 introduced stricter TypeScript requirements for tooltip formatter callbacks. Reviewed the expected callback types and applied appropriate type assertions.
- **Optimization savings aggregation (Phase 4):** Aggregating optimization lever contributions across multiple workloads required careful handling of sequential savings to prevent double-counting.
- **Database configuration (Phase 5):** The initial report-saving request failed because DATABASE_URL was missing, the PostgreSQL port was incorrect (5433 not 5432), and the tokenwise database did not exist. Configured the correct local PostgreSQL connection, created the database, applied migrations, and verified report persistence.
- **Email delivery (Phase 5):** Real Resend email delivery remains unverified because no API key is configured. Mocked tests cover success and failure scenarios.
- **Rate limiting and frontend automated tests:** Rate-limiting middleware and frontend automated tests remain pending.
- **Unawaited coroutine warning (Phase 5 test):** The RuntimeWarning from incorrectly mocking `session.add()` as async was identified and resolved. No application business logic needed modification.

**Tomorrow:**
- Begin Phase 6: Public Report Sharing.
- Implement public report access through unique shareable URLs.
- Add Open Graph image generation for shared reports.
- Add social sharing previews.


