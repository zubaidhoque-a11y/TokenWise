# TokenWise — Development Log

**Assignment:** Credex
**Last updated:** 2026-12-23
**Source:** Consolidated from `BUILD_LOG.md` (primary source). Test counts from earlier days are historical; current totals are stated separately.

## Project Overview

TokenWise is an LLM cost-optimization application. Users describe a workload in natural language; Groq extracts structured data, and a deterministic Python cost engine computes current and optimized costs, savings, and model recommendations using optimization levers (model substitution, prompt caching, batch processing, model routing, and committed capacity). The app also includes saved reports, lead capture with email delivery, public report sharing with Open Graph/PNG previews, and price-drop alert signups.

**Stack:** React + TypeScript + Vite/Tailwind/shadcn/ui + Recharts (frontend); FastAPI + SQLAlchemy (async) + Alembic + PostgreSQL/Supabase + Groq + Brevo (backend).

## Current Implementation Status (verified)

- **Implementation:** Natural-language intake with structured extraction and Pydantic validation, editable workload review, manual-entry fallback, and AI error handling; deterministic cost engine with levers and numerical-accuracy/no-double-counting safeguards; reports, leads, email delivery, public sharing with OG/PNG previews, and price-drop alerts.
- **Testing (current):** Backend 274/274 passing; frontend 49/49 Vitest tests across 7 files. TypeScript strict check, lint (one pre-existing `badge.tsx` warning), and production build pass.
- **CI / deployment:** GitHub Actions is configured — a push/pull-request workflow (backend/frontend tests, typecheck, lint, build, CodeQL) and a manual workflow that runs database migrations (`alembic upgrade head`). Deployed as a demo: frontend on Vercel, backend on Render, PostgreSQL on Supabase. This is a demo deployment, not production-ready.
- **Database / migrations:** Alembic migrations applied to Supabase; `alembic_version`, `optimization_reports`, `leads`, and `price_drop_alerts` tables verified.
- **Spending protection:** `LLMSpendingTracker` enforces a best-effort in-memory, per-process daily budget (default $5/day), resetting on restart and at midnight UTC; it is not distributed across processes and is not a guaranteed hard cap. (BUILD_LOG Day 4 recorded the cap as unused at that time; the current implementation enforces it.)
- **Model catalog:** 14 models across six providers. Known inconsistency: `gpt-3.5-turbo` remains in the catalog and is treated as selectable although `PRICING_SOURCES.md` documents it as shut down (2026-10-23); excluding it or marking it unavailable is an unimplemented implementation follow-up.
- **Email (Brevo):** Credentials and sender settings configured; delivery was confirmed on Day 4. A subsequent Day 6 request returned HTTP 401 (unauthorized IP) and remains unresolved (cause not verified).
- **Documentation:** All 13 documentation files are present; this log consolidates `BUILD_LOG.md`.

## Outstanding Items / Follow-ups

- Add a license (`LICENSE`) and update the README license section.
- Confirm social/contact links and footer route targets (`/pricing`, `/privacy`, `/terms`) in `LANDING_COPY.md` (user input).
- Exclude `gpt-3.5-turbo` from recommendations or mark it unavailable in the catalog.
- Resolve the Day 6 Brevo HTTP 401 (unauthorized public IP).
- Treat the deployment as a demo only; it is not production-ready.

## Development History

### Day 1 — 2026-12-18 — 2.5 hours

**Shipped:**
- Established the project foundation using React, TypeScript, and FastAPI, and created the landing page.
- Implemented workload input, the model catalog, and a deterministic LLM cost-optimization engine.
- Implemented AI-powered natural-language workload intake using Groq.
- Added structured AI extraction, Pydantic validation, and editable workload review.
- Implemented manual-entry fallback and AI error handling.
- Verified all 89 backend tests passed (historical).
- Completed frontend TypeScript checks, linting, and production build.
- Updated `README.md`, `ARCHITECTURE.md`, `TESTS.md`, and `PROMPTS.md`.
- Started the backend and frontend locally.

**Learned:**
- Integrating LLM APIs with FastAPI.
- Extracting structured information from natural-language input.
- Validating AI-generated responses using Pydantic.
- Separating AI extraction from deterministic cost calculations.
- Testing AI integrations using mocked API responses.

**Stuck on:**
- Encountered Antigravity file-writing errors and resolved them using terminal-based file creation.
- Initially encountered a backend startup error because Uvicorn was executed from the wrong directory.

**Tomorrow:**
- Implement the results dashboard and optimization enhancements.
- Begin Phase 4.

### Day 2 — 2026-12-19 — 3 hours

**Shipped:**
- Completed Phase 4: implemented the results dashboard with cost overview, monthly and annual savings, and savings percentage.
- Added workload comparisons, alternative model recommendations, and optimization strategy breakdowns.
- Integrated Recharts visualizations and plain-English explanations.
- Added responsive layouts, navigation, loading, empty, and error states.
- Completed Phase 5: implemented SQLAlchemy models for `OptimizationReport` and `Lead`.
- Created an Alembic migration and implemented report and lead repository operations.
- Added report creation, retrieval, and lead submission API endpoints.
- Integrated Resend email service and frontend lead capture using React Hook Form and Zod.
- Configured local PostgreSQL, created the TokenWise database, and successfully applied migrations.
- Fixed the `RuntimeWarning` caused by incorrectly mocking the synchronous SQLAlchemy `session.add()` with `AsyncMock()`; replaced it with `MagicMock()` while keeping asynchronous methods as `AsyncMock()`.
- Verified backend tests, frontend TypeScript checks, production build, and linting.

**Learned:**
- Using SQLAlchemy async sessions with FastAPI dependency injection.
- Storing workload and optimization snapshots using PostgreSQL JSONB.
- Implementing database migrations with Alembic.
- Integrating email services using httpx.
- Building frontend forms with React Hook Form and Zod.
- Understanding sequential optimization savings to avoid double-counting.
- Using appropriate mocks for synchronous and asynchronous methods.

**Stuck on:**
- Fixed landing page navigation links and login button interactions.
- Investigated and resolved a model catalog API request error.
- Investigated the AI provider integration issue affecting natural-language intake.
- Resolved Recharts v3 TypeScript callback compatibility issues.
- Fixed database configuration problems involving `DATABASE_URL`, the PostgreSQL port, and a missing local database.
- Real Resend email delivery remains unverified because no API key is configured.
- Resolved the unawaited coroutine warning in the Phase 5 tests.

**Tomorrow:**
- Begin Phase 6: public report sharing.
- Implement public report access through unique shareable URLs.
- Add Open Graph metadata and image generation for shared reports.

### Day 3 — 2026-12-20 — 4.5 hours

**Shipped:**
- Completed Phase 6 Part 1: backend infrastructure for public report sharing with unique URLs.
- Completed Phase 6 Part 2: the public report frontend page and the `/shared/:token` route.
- Completed Phase 6 Part 3: Open Graph and Twitter metadata for shared reports.
- Implemented PNG preview image generation (1200×630) using public report information.
- Added per-IP rate-limiting middleware.
- Added frontend automated tests using Vitest and React Testing Library.
- Improved dashboard charts and removed unnecessary login prompts.
- Updated architecture, testing, and build documentation.
- Verified 149 backend tests and 20 frontend tests passed (historical).
- Verified frontend production build and linting with zero errors and one pre-existing warning.
- Hardened Phase 6 verification: fixed a weak privacy assertion in `test_share_og.py`, added a happy-path `/api/v1/reports/public/{token}` 200 test, and added frontend tests for URL token extraction and no-internal-leak. Pillow floor bumped to `>=11.3.0` (verified `font_size=` support). Rate limiting confirmed wired in `main.py`.

**Learned:**
- Implementing public report sharing using unique tokens.
- How social media crawlers retrieve Open Graph and Twitter metadata.
- Generating dynamic PNG preview images using Pillow.
- Implementing per-IP rate limiting in FastAPI.
- Writing frontend component tests using Vitest and React Testing Library.
- Protecting private report information when generating public previews.

**Stuck on:**
- Social media crawlers could not directly access React-rendered metadata; resolved by implementing a dedicated FastAPI route serving crawler-readable HTML metadata.
- Needed to generate preview images without exposing private report information; restricted previews to public report data.
- Needed better automated frontend verification; added Vitest and React Testing Library.
- Dashboard chart and login interactions needed refinement; updated the relevant frontend components.

**Tomorrow:**
- Complete the remaining Phase 6 social sharing functionality.
- Perform integration and security testing for public report sharing.
- Continue final project verification and documentation review.

### Day 4 — 2026-12-20 — 5.5 hours

**Shipped:**
- Completed public shareable reports with unique URLs.
- Implemented dynamic Open Graph previews.
- Improved public report privacy and testing.
- Migrated transactional emails from Resend to the Brevo HTTP API.
- Fixed lead-to-email integration and Brevo IP authorization; successful Brevo delivery confirmed after IP authorization.
- Cost-engine stabilization: fixed optimization levers (model substitution, prompt caching, batch processing, model routing, committed capacity) and numerical-accuracy/no-double-counting assertions; verified `effective_monthly_cost` and effective cost for gpt-4o-mini.
- Added parser model-pricing/selectability validation: `is_model_selectable`, `validate_single_workload`, `get_selectable_models_for_provider`, and the `TestParserModelPricingValidation` class so retired/shut_down/enterprise_only and null-priced models are flagged for confirmation rather than silently applied.
- Updated backend test expectations in `test_ai_intake.py`, `test_api.py`, and `test_cost_engine.py` to match the verified 14-model catalog; full backend suite passed 231/231 on Python 3.9.6/pytest 8.4.2 and Python 3.12.4/pytest 9.2.0 (historical).
- Frontend fixes: model `<Select>` trigger overflow and compact tier/pricing summary in `WorkloadForm.tsx` and `ExtractedWorkloadReview.tsx`; `formatModelPrice`, `?? []` guards, and a null-priced baseline guard in `calculateBaselineCost`; rewrote `CostComparisonChart.tsx` to a single `<Bar>`/`<Cell>` per entry with `barSize={32}`, `barCategoryGap={24}`, and custom `Legend` content; added `ErrorBoundary.tsx`; `blankScreen.test.tsx` covers the null-price baseline dash.
- Verified frontend: 38/38 Vitest tests pass, TypeScript strict check passes, lint passes (one pre-existing `badge.tsx` warning), and production build succeeds.
- Added `blankScreen.test.tsx` (16 tests) covering baseline dashboard behavior with null prices.
- Documentation audit: identified stale claims across `README`, `ARCHITECTURE`, `BUILD_LOG`, `TESTS`, `PRICING_SOURCES`, `MODEL_TIERS`, `PROMPTS`, `GTM`, `UNIT_ECONOMICS`, `LANDING_COPY`, and `METRICS`; confirmed `RETRO.md` was missing.

**Learned:**
- Public report sharing, OG metadata, API integration, and external service debugging.
- Stale catalog/test expectations caused 31 failures; they were expectation mismatches, not engine regressions.
- The 14-model catalog is authoritative; a newer 17-model catalog is not recoverable from git.
- No `.github` CI workflow, deployment config, `LICENSE`, or production deployment existed at that time.
- `MAX_DAILY_LLM_COST_USD` was defined but never read/enforced/monitored at that time.

**Tomorrow:**
- Documentation remediation complete (`RETRO.md` created; all root docs updated). Final verification only.

### Day 5 — 2026-12-22 — 6.5 hours

**Shipped:**
- Reviewed and improved Optimization Explanations.
- Reviewed and improved Email Report functionality.
- Fixed the backend CI failure in the public-report private-report test by mocking the report service correctly.
- Fixed frontend Vite alias resolution and the missing `@/lib/utils` utility issues.
- Fixed related API TypeScript types and Vite environment-variable usage.
- Added frontend regression tests.
- Fixed GitHub Actions CI failures and reviewed Copilot-generated changes.
- Merged the fixes and confirmed both backend and frontend GitHub Actions checks are green.
- Verified frontend tests (49 passed), TypeScript typecheck, lint, production build, and CodeQL (0 alerts).
- Completed frontend deployment on Vercel.
- Completed backend deployment on Render.
- Configured Vercel rewrites to connect the frontend with the Render backend.
- Fixed the Supabase PostgreSQL connection and DNS configuration.
- Created and configured the GitHub Actions workflow for database migrations.
- Successfully executed all three Alembic migrations against Supabase.
- Verified the `alembic_version`, `optimization_reports`, `leads`, and `price_drop_alerts` tables.
- Configured the Groq API key in Render for AI-powered workload parsing.
- Configured Brevo API credentials and verified sender settings for email delivery.
- Tested the deployed application and confirmed that the main application workflows are working.

**Learned:**
- Improving consistency between frontend optimization results and backend-generated email reports.
- Formatting dynamic email reports with reusable helper functions.
- Making optimization assumptions and savings breakdowns more transparent.

**Stuck on:**
- Brevo email delivery returned HTTP 401 because the public IP was reported as unauthorized. Although successful delivery had been confirmed on Day 4, this subsequent request remains unresolved; the cause of the discrepancy has not been verified.

**Tomorrow:**
- Add the video demonstration to the project and perform a final documentation review and consistency check.

### Day 6 — 2026-12-23 — 0.5 hours

**Shipped:**
- Completed the final source-code verification of `ARCHITECTURE.md`.
- Verified the model catalog caching mechanism and corrected its documentation to distinguish backend process-level caching from frontend fetching.
- Confirmed the Vite alias configuration, Groq temperature setting, model catalog details (14 selectable models across six providers), and architecture diagram against the actual implementation.
- Completed the final review of the architecture documentation without modifying application code.
- Created a Demo Video with explanation and provided it in `README.md`.

**Learned:**
- Understood the difference between backend process-level caching and frontend data fetching on each page load.
- Improved the practice of verifying technical documentation directly against source code.

**Stuck on:**
- Nothing.

**Tomorrow:**
- Nothing left.
