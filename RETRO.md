# TokenWise — Retrospective

**Last updated:** 2026-12-22

This retrospective covers the verified project experience through commit `22320a9` (2026-12-22, "docs: update Day 6 build log"). It distinguishes confirmed facts from items requiring user input. Nothing here is invented.

## What Worked

- **Deterministic backend cost engine separate from AI extraction.** AI (Groq) only extracts structured workload data; all pricing, savings, and recommendations come from the Python backend using verified provider pricing and `Decimal` arithmetic. This prevented LLM math from corrupting financial figures.
- **Sequential optimization levers.** Applying model substitution, prompt caching, batch processing, model routing, and committed capacity in sequence (each on the running cost) prevented double-counting savings. `test_prevents_double_counting` and related numerical-accuracy tests pass.
- **Quality-compatible model alternatives.** Filtering cheaper model recommendations to the workload's declared quality tier and supported task types avoided recommending models that cannot meet the user's quality bar.
- **Test-driven stabilization.** Updating stale catalog/test expectations to match the verified 14-model catalog resolved 31 failures; they were expectation mismatches, not engine regressions. Full backend suite: 264/264 (Python 3.9.6/pytest 8.4.2 and Python 3.12.4/pytest 9.2.0). Frontend: 49/49 Vitest; TypeScript strict check passes, lint passes (one pre-existing `badge.tsx` warning), production build succeeds.
- **Lever fix: common denominator + reconciliation.** All lever `percentage_savings` values now use `current_total_cost` as the common denominator (not the running cost after prior levers). Reconciliation after each adjustment recalculates percentages so lever savings sum exactly to `monthly_savings`. Regression tests added: `TestCapacityUpperBound`, `TestLeverReconciliation`, `TestLeverPercentages`, `TestAlternativeModelPricing`.
- **Email report consistency.** Email HTML now includes recommended model section, savings breakdown table by strategy, assumptions & disclosures block, and tier labels. Leads service passes `recommended_model` and dict-form strategies with `monthly_savings`.
- **Frontend numeric handling.** `ResultsOverview`, `LeadCapture`, `WorkloadComparison` use `Number()` conversion and `> 0` guards to avoid NaN/Infinity/div-by-zero. Alternative model cost labels clarify baseline vs. optimized pricing.
- **Public sharing + OG previews (Phase 6).** Unique share tokens, `GET /api/v1/reports/public/{token}` returning public fields only, crawler-readable HTML at `GET /share/{token}`, 1200×630 PNG previews, per-IP rate limiting, and frontend `PublicReportPage` all implemented and tested.

## Mistakes and Debugging

- **Stale documentation vs. code.** Docs claimed Resend email, `llama-3.3-70b-versatile` Groq default, an 89/102/149-test suite, a hard $5/day cap, MIT license, Vercel/Render/Supabase deployment, and `.github` CI. None matched the codebase. Root cause: docs were not updated as implementation decisions changed.
- **Mocking sync session methods with AsyncMock.** Phase 5 tests produced a `RuntimeWarning`; fixed by using `MagicMock()` for synchronous `session.add()` while keeping async methods as `AsyncMock()`.
- **Recharts v3 TypeScript callback compatibility.** Dashboard chart rendering needed component updates to satisfy strict TypeScript.
- **Database configuration.** Local PostgreSQL connection (`DATABASE_URL`, port, missing database) caused startup errors; resolved by configuring the URL and creating the database/applying migrations.
- **Brevo IP authorization.** Initial Brevo requests were rejected because the server IP was not authorized; resolved by adding the IP to Brevo's authorized list. Live email delivery remains unverified (no API key configured in this environment).
- **Unawaited coroutine warning** in Phase 5 tests resolved.
- **Antigravity file-writing errors** and running Uvicorn from the wrong directory during early backend setup.

## Decisions and Trade-offs

- **Browser-first results with optional PostgreSQL persistence.** Unsaved workload data/results live in `localStorage`/`sessionStorage`; PostgreSQL stores `optimization_reports` and `leads` only when explicitly saved/submitted. Trade-off: no per-user report history or accounts, but avoids auth/tenancy complexity. Confirmed: no authentication, login, accounts, or user tenancy exists.
- **No enforced spending cap.** `MAX_DAILY_LLM_COST_USD` (default 5.0) is defined but never read, enforced, or monitored. Docs previously claimed a monitored/hard cap; corrected to "unused."
- **Catalog as source of truth.** The 14-model `model_catalog.json` is authoritative. All 14 are priced and selectable; null-priced/retired/shut_down/enterprise_only models are flagged for confirmation rather than silently applied. A newer 17-model catalog is not recoverable from git.
- **Brevo for email** (not Resend). Migration completed in code and tests; docs updated.

## AI-Assisted Development

- This project was developed with AI assistance across frontend (React/Vite/Tailwind/shadcn/ui/Recharts), backend (FastAPI/SQLAlchemy/Alembic/cost engine), tests (pytest/Vitest), and documentation.
- AI-assisted work included generating test expectations, which introduced stale counts/claims that later had to be corrected against the actual codebase. Lesson: verify AI-generated test expectations and docs against source before treating them as facts.
- AI was used for debugging (mock fixes, Recharts compatibility, Brevo IP auth) and for refactoring components (`WorkloadForm`, `ExtractedWorkloadReview`, `CostComparisonChart`, `ErrorBoundary`).

## Lessons Learned

1. **Verify docs against code.** Stale claims (Resend, qwen default, test counts, license, deployment, spend cap) accumulated because documentation was not updated in lockstep with implementation.
2. **Do not force tests to match a desired outcome.** The 31 failures were fixed by aligning test expectations with the verified catalog and engine behavior, not by weakening assertions or marking models unavailable.
3. **Preserve numerical-accuracy assertions.** Double-counting and effective-cost tests are the highest-value safety net for the cost engine; do not delete or weaken them.
4. **Track working hours explicitly.** Day 4's hours were 5.5 and Day 5's were 5 hours; record them explicitly in BUILD_LOG.md.
5. **State deployment honestly.** No `.github` CI, deployment config, `LICENSE`, or production deployment exists. Docs must say "pending" rather than implying Vercel/Render/Supabase.

## Action Items

- [ ] Create `RETRO.md` — done (this file).
- [ ] Confirm or replace `CREDEX` branding reference in `LANDING_COPY.md` (`[NEEDS USER INPUT]`).
- [ ] Replace unresolved `Meterline` references in `UNIT_ECONOMICS.md` (line 26: qualified lead → Meterline consultation; line 54: 1.2 Meterline consultations) with a generic consultation/sales step (`[NEEDS USER INPUT]`).
- [ ] Confirm social/contact links and footer route targets (`/pricing`, `/privacy`, `/terms`) in `LANDING_COPY.md` (`[NEEDS USER INPUT]`).
- [ ] Decide on a license and add a `LICENSE` file; update README license section.
- [ ] Record Day 4 (5.5 hours) and Day 5 (5 hours) working hours in BUILD_LOG.md.
- [ ] Decide whether to add CI, deployment configuration, or keep deployment status as "pending."
- [ ] Consider whether to remove unused `SECRET_KEY`/`ACCESS_TOKEN_EXPIRE_MINUTES`/`MAX_DAILY_LLM_COST_USD` from config or keep them marked as reserved/unused.

## Metrics (Verified)

- Backend tests: 264/264 passing
- Frontend tests: 49/49 passing across 7 files
- Latest commit: `22320a9` (2026-12-22), 23 files changed since `ace092e`
- Cost-engine verification: gpt-4o workload $75.00 → $1.89 optimized, $73.11 savings, $877.32 annual, 97.5% savings; lever breakdown reconciles to $0.00 difference vs. monthly_savings
