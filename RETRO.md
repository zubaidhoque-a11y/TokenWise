# TokenWise — Retrospective

**Last updated:** 2026-12-23

This retrospective covers the verified project experience through commit `28b2bbb` (2026-12-22, "docs : updated with live urls"). It distinguishes confirmed facts from items requiring user input. Nothing here is invented.

## What Worked

- **Deterministic backend cost engine separate from AI extraction.** AI (Groq) only extracts structured workload data; all pricing, savings, and recommendations come from the Python backend using verified provider pricing and `Decimal` arithmetic. This prevented LLM math from corrupting financial figures.
- **Sequential optimization levers.** Applying model substitution, prompt caching, batch processing, model routing, and committed capacity in sequence (each on the running cost) prevented double-counting savings. `test_prevents_double_counting` and related numerical-accuracy tests pass.
- **Quality-compatible model alternatives.** Filtering cheaper model recommendations to the workload's declared quality tier and supported task types avoided recommending models that cannot meet the user's quality bar.
- **Test-driven stabilization.** Updating stale catalog/test expectations to match the verified 14-model catalog resolved 31 failures; they were expectation mismatches, not engine regressions. Full backend suite at that point: 264/264 (historical snapshot; current suite: 274/274), previously verified on Python 3.9.6/pytest 8.4.2 and Python 3.12.4/pytest 9.2.0. Frontend: 49/49 Vitest; TypeScript strict check passes, lint passes (one pre-existing `badge.tsx` warning), production build succeeds.
- **Lever fix: common denominator + reconciliation.** All lever `percentage_savings` values now use `current_total_cost` as the common denominator (not the running cost after prior levers). Reconciliation after each adjustment recalculates percentages so lever savings sum exactly to `monthly_savings`. Regression tests added: `TestCapacityUpperBound`, `TestLeverReconciliation`, `TestLeverPercentages`, `TestAlternativeModelPricing`.
- **Email report consistency.** Email HTML now includes recommended model section, savings breakdown table by strategy, assumptions & disclosures block, and tier labels. Leads service passes `recommended_model` and dict-form strategies with `monthly_savings`.
- **Frontend numeric handling.** `ResultsOverview`, `LeadCapture`, `WorkloadComparison` use `Number()` conversion and `> 0` guards to avoid NaN/Infinity/div-by-zero. Alternative model cost labels clarify baseline vs. optimized pricing.
- **Public sharing + OG previews (Phase 6).** Unique share tokens, `GET /api/v1/reports/public/{token}` returning public fields only, crawler-readable HTML at `GET /share/{token}`, 1200×630 PNG previews, per-IP rate limiting, and frontend `PublicReportPage` all implemented and tested.

## Mistakes and Debugging

- **Stale documentation vs. code.** Early docs claimed Resend email, `llama-3.3-70b-versatile` as the Groq default, an 89/102/149-test suite, a hard $5/day cap, an MIT license, Vercel, Render, and Supabase PostgreSQL deployment, and `.github` CI; none matched the codebase at the time. Several have since been corrected or implemented (Brevo migration, qwen default, updated test counts, the in-memory per-process spending tracker, a deployed demo on Vercel, Render, and Supabase PostgreSQL, and GitHub Actions workflows), while the license is still undecided. Root cause: docs were not updated in lockstep with implementation decisions.
- **Mocking sync session methods with AsyncMock.** Phase 5 tests produced a `RuntimeWarning`; fixed by using `MagicMock()` for synchronous `session.add()` while keeping async methods as `AsyncMock()`.
- **Recharts v3 TypeScript callback compatibility.** Dashboard chart rendering needed component updates to satisfy strict TypeScript.
- **Database configuration.** Local PostgreSQL connection (`DATABASE_URL`, port, missing database) caused startup errors; resolved by configuring the URL and creating the database/applying migrations.
- **Brevo IP authorization.** Initial Brevo requests were rejected because the server IP was not authorized; resolved by adding the IP to Brevo's authorized list. Brevo API credentials and sender settings were later configured and verified, and successful delivery had been confirmed on Day 4; a subsequent Day 6 request returned HTTP 401 (unauthorized IP) and remains unresolved, with the cause not yet verified.
- **Unawaited coroutine warning** in Phase 5 tests resolved.
- **Antigravity file-writing errors** and running Uvicorn from the wrong directory during early backend setup.

## Decisions and Trade-offs

- **Browser-first results with optional PostgreSQL persistence.** Unsaved workload data/results live in `localStorage`/`sessionStorage`; PostgreSQL stores `optimization_reports` and `leads` only when explicitly saved/submitted. Trade-off: no per-user report history or accounts, but avoids auth/tenancy complexity. Confirmed: no authentication, login, accounts, or user tenancy exists.
- **In-memory spending budget (not a distributed hard cap).** `LLMSpendingTracker` enforces a best-effort in-memory daily spending budget read from `MAX_DAILY_LLM_COST_USD` (default $5.00/day). It checks and reserves estimated cost before each Groq request and charges actual usage afterward, blocking requests that would exceed the remaining budget. Tracking is per process in memory, resets on restart and at midnight UTC, and is not shared across workers or processes, so it is not a distributed or guaranteed hard cap.
- **Catalog as source of truth.** The 14-model `model_catalog.json` is authoritative. All 14 are priced and selectable; null-priced/retired/shut_down/enterprise_only models are flagged for confirmation rather than silently applied. A newer 17-model catalog is not recoverable from git. **Known inconsistency (GPT-3.5 Turbo):** `gpt-3.5-turbo` remains in the 14-entry catalog and is currently treated as selectable (non-null pricing, no `availability` field), but its availability is outdated — `PRICING_SOURCES.md` documents that OpenAI's current API documentation states it was shut down on 2026-10-23 (July 2024 was when OpenAI recommended GPT-4o mini as its replacement). Excluding it from recommendations or marking it unavailable is an implementation follow-up and has not been applied.
- **Brevo for email** (not Resend). Migration completed in code and tests; docs updated.

## AI-Assisted Development

- This project was developed with AI assistance across frontend (React/Vite/Tailwind/shadcn/ui/Recharts), backend (FastAPI/SQLAlchemy/Alembic/cost engine), tests (pytest/Vitest), and documentation.
- AI-assisted work included generating test expectations, which introduced stale counts/claims that later had to be corrected against the actual codebase. Lesson: verify AI-generated test expectations and docs against source before treating them as facts.
- AI was used for debugging (mock fixes, Recharts compatibility, Brevo IP auth) and for refactoring components (`WorkloadForm`, `ExtractedWorkloadReview`, `CostComparisonChart`, `ErrorBoundary`).

## Lessons Learned

1. **Verify docs against code.** Stale claims (Resend, qwen default, test counts, license, deployment, spend cap) accumulated because documentation was not updated in lockstep with implementation.
2. **Do not force tests to match a desired outcome.** The 31 failures were fixed by aligning test expectations with the verified catalog and engine behavior, not by weakening assertions or marking models unavailable.
3. **Preserve numerical-accuracy assertions.** Double-counting and effective-cost tests are the highest-value safety net for the cost engine; do not delete or weaken them.
4. **Track working hours explicitly.** Day 4's hours were 5.5 and Day 5's were 6.5 hours; they are recorded in BUILD_LOG.md.
5. **State deployment honestly.** GitHub Actions CI exists (a test/build workflow plus a manual database-migration workflow), and the app is deployed as a demo on Vercel, Render, and Supabase PostgreSQL, but it is not production-ready; the license is still undecided. Docs should describe a deployed demo rather than claim production readiness.

## Action Items

- [x] Create `RETRO.md` — done (this file).
- [x] Confirm or replace `CREDEX` branding reference in `LANDING_COPY.md` — resolved (no CREDEX reference remains; brand is TokenWise).
- [x] Replace unresolved `Meterline` references in `UNIT_ECONOMICS.md` — resolved (no Meterline references remain in the file).
- [ ] Confirm social/contact links and footer route targets (`/pricing`, `/privacy`, `/terms`) in `LANDING_COPY.md` (`[NEEDS USER INPUT]`).
- [ ] Decide on a license and add a `LICENSE` file; update README license section.
- [x] Record Day 4 (5.5 hours) and Day 5 (6.5 hours) working hours in BUILD_LOG.md — done.
- [x] CI/deployment decision — resolved: GitHub Actions CI (`ci.yml` tests/build, `migrate.yml` migrations) and a deployed demo on Vercel, Render, and Supabase PostgreSQL are in place (not production-ready).
- [ ] Consider whether to remove unused `SECRET_KEY`/`ACCESS_TOKEN_EXPIRE_MINUTES` (reserved, not used for authentication) from config or keep them marked reserved; `MAX_DAILY_LLM_COST_USD` is used by `LLMSpendingTracker` and is not unused.

## Metrics (Verified)

- Backend tests: 274/274 passing
- Frontend tests: 49/49 passing across 7 files
- Latest commit: `28b2bbb` (2026-12-22), 64 files changed since `ace092e`
- Cost-engine verification: gpt-4o workload $75.00 → $1.89 optimized, $73.11 savings, $877.32 annual, 97.5% savings; lever breakdown reconciles to $0.00 difference vs. monthly_savings
