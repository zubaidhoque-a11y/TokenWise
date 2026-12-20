# TokenWise Build Log

## Day 1 — 2026-12-18

**Hours worked:** 2.5

**Shipped today:**
- Established the project foundation using React, TypeScript, FastAPI and created the landing page.
- Implemented workload input, model catalog and deterministic LLM cost optimization engine.
- Implemented AI-powered natural-language workload intake using Groq.
- Added structured AI extraction, Pydantic validation and editable workload review.
- Implemented manual entry fallback and AI error handling.
- Verified all 89 backend tests passed.
- Completed frontend TypeScript checks, linting and production build.
- Updated README.md, ARCHITECTURE.md, TESTS.md and PROMPTS.md.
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

## Day 2 — 2026-12-19

**Hours worked:** 3

**Shipped today:**
- Completed Phase 4: Implemented the results dashboard with cost overview, monthly and annual savings, and savings percentage.
- Added workload comparisons, alternative model recommendations and optimization strategy breakdowns.
- Integrated Recharts visualizations and plain-English explanations.
- Added responsive layouts, navigation, loading, empty and error states.
- Completed Phase 5: Implemented SQLAlchemy models for OptimizationReport and Lead.
- Created Alembic migration and implemented report and lead repository operations.
- Added report creation, retrieval and lead submission API endpoints.
- Integrated Resend email service and frontend lead capture using React Hook Form and Zod.
- Configured local PostgreSQL, created the TokenWise database and successfully applied migrations.
- Fixed the RuntimeWarning caused by incorrectly mocking the synchronous SQLAlchemy session.add() method with AsyncMock().
- Replaced the incorrect mock with MagicMock() while keeping asynchronous methods as AsyncMock().
- Verified backend tests, frontend TypeScript checks, production build and linting.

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
- Fixed database configuration problems involving DATABASE_URL, the PostgreSQL port and missing local database.
- Real Resend email delivery remains unverified because no API key is configured.
- Resolved the unawaited coroutine warning in the Phase 5 tests.

**Tomorrow:**
- Begin Phase 6: Public Report Sharing.
- Implement public report access through unique shareable URLs.
- Add Open Graph metadata and image generation for shared reports.

## Day 3 — 2026-12-20

**Hours worked:** 4.5

**Shipped today:**
- Completed Phase 6 Part 1: Implemented backend infrastructure for public report sharing with unique URLs.
- Completed Phase 6 Part 2: Developed the public report frontend page and integrated the /shared/:token route.
- Completed Phase 6 Part 3: Added Open Graph and Twitter metadata for shared reports.
- Implemented PNG preview image generation (1200×630) using public report information.
- Added per-IP rate-limiting middleware.
- Added frontend automated tests using Vitest and React Testing Library.
- Improved dashboard charts and removed unnecessary login prompts.
- Updated architecture, testing and build documentation.
- Verified 149 backend tests and 20 frontend tests passed.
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
- Social media crawlers could not directly access React-rendered metadata. Resolved this by implementing a dedicated FastAPI route serving crawler-readable HTML metadata.
- Needed to generate preview images without exposing private report information. Restricted previews to public report data.
- Needed better automated frontend verification. Added Vitest and React Testing Library.
- Dashboard chart and login interactions needed refinement. Updated the relevant frontend components.

**Tomorrow:**
- Complete the remaining Phase 6 social sharing functionality.
- Perform integration and security testing for public report sharing.
- Continue final project verification and documentation review.

## Day 4 — 2026-12-20

**Hours worked:** 

**Shipped today:**
- Completed public shareable reports with unique URLs.
- Implemented dynamic Open Graph previews.
- Improved public report privacy and testing.
- Migrated transactional emails from Resend to Brevo HTTP API.
- Fixed lead-to-email integration and Brevo IP authorisation.
- Successfully tested real email delivery.

**Learned:**
- Public report sharing, OG metadata, API integration, and external service debugging.

**Stuck on:**
- Brevo initially rejected requests because the server IP was not authorised. Resolved by adding the IP to Brevo's authorised IP list.

**Tomorrow:**
- Final testing, documentation review, bug fixes, and deployment preparation.