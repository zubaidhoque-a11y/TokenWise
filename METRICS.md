# Metrics

**Last Updated:** 2026-12-23

**Status:** TokenWise is deployed as a demo (Vercel frontend, Render backend, Supabase PostgreSQL) but is not production-ready. All metrics below are definitions and targets only. No product analytics or event-tracking pipeline is implemented, and there is no metrics dashboard. Nothing is currently collected, stored, or reported as a product metric. No reliable usage baseline or measured acquisition metrics have been established.

## 1. North Star Metric

### Successful Workload Optimizations (proposed)

Successful Workload Optimizations is the proposed North Star Metric for TokenWise. It is not currently tracked because no analytics or event-collection system is implemented.

The definition: the number of successful workload optimizations. A successful optimization means an optimization request completes and returns results from the deterministic cost engine (current costs, optimized costs, and optimization recommendations); it does not require the user to save a report. Successful Workload Optimizations remains a proposed, currently untracked metric.

The goal is to help users understand their LLM spending and make informed optimization decisions.

**Current baseline:** Not established (no analytics collection).

## 2. Key Input Metrics

| Metric | Description | Collected? |
|---|---|---|
| Workload Analyses | Number of successfully processed optimization requests. | No |
| AI Intake Usage | Number of workloads submitted through natural-language input. | No |
| Manual Input Usage | Number of workloads submitted through the manual form. | No |
| Report Save Rate | Percentage of completed analyses successfully saved. | No |
| Lead Capture Rate | Percentage of report viewers who submit their email. | No |
| Estimated Savings | Potential monthly savings identified across analyzed workloads. | No |

## 3. Instrumentation

The React frontend provides workload submission (manual form in `AnalyzePage.tsx`), AI natural-language intake (`AIWorkloadIntake` component), results viewing (`ResultsPage.tsx`), report saving (`LeadCapture` component), and email lead capture.

The FastAPI backend handles optimization requests (`POST /api/v1/optimize`), AI intake processing (`POST /api/v1/intake/parse`), report creation and retrieval (`POST /api/v1/reports`, `GET /api/v1/reports/{report_id}`), lead creation (`POST /api/v1/leads`), and email delivery via Brevo.

PostgreSQL persists application data only when a user explicitly acts: saved optimization reports store the workload and optimization snapshots, lead information is saved when the lead form is submitted, and price-drop-alert signups are saved when that form is submitted. Unsaved workload analyses are not persistently stored as usage events. This application-data persistence is separate from any product analytics or event tracking, which is not implemented.

No analytics library, event-tracking system, or metrics dashboard is implemented in either the frontend or backend. Detailed product event tracking and analytics dashboards are future improvements, not currently implemented features.

## 4. Success Thresholds

These are initial targets, not measured results.

| Metric | Initial Target | Measured? |
|---|---:|---|
| Successful workload analyses | 100 in the first 30 days | No |
| Report save rate | 90% or higher | No |
| AI intake success rate | 95% or higher | No |
| Backend availability | 99% or higher | No — not currently measured |
| Lead capture rate | 10% or higher | No |
| Automated test pass rate | 100% | Yes — 274/274 backend, 49/49 frontend |

The automated test pass rate is the only currently verifiable metric: 274 backend tests and 49 frontend Vitest tests all pass.

## 5. Product Quality Metrics

TokenWise should maintain reliable deterministic cost calculations, prevent double-counting optimization savings, validate AI-extracted workload information, recommend cost-based model alternatives that consider configured model tiers, and handle API and database failures correctly. These are quality properties verified by tests, not live metrics.

## 6. Future Improvements

Future analytics could include historical workload comparisons, pricing-change tracking, optimization strategy usage, recommendation feedback, and report-to-lead conversion tracking. None are implemented.

## 7. Privacy and Measurement Principles

These are intended principles, not implemented security or privacy guarantees:

- Collect only necessary usage information.
- Never expose API keys or sensitive credentials in logs or analytics.
- Protect workload information and distinguish estimated savings from verified financial savings.

No analytics or event-tracking system is currently implemented, so these principles have not yet been operationalized in code.


