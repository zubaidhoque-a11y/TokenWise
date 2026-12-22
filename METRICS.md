# Metrics

**Last Updated:** 2026-12-22

**Status:** All metrics below are definitions and targets only. TokenWise has no event tracking, analytics pipeline, or metrics dashboard. Nothing is currently collected, stored, or reported as a metric. Baselines are not established because there is no production usage.

## 1. North Star Metric

### Successful Workload Optimizations (proposed)

Successful Workload Optimizations is the proposed North Star Metric for TokenWise. It is not currently tracked because no analytics or event-collection system is implemented.

The definition: the number of workload analyses that produce a completed optimization report. A successful optimization means that a workload has been processed by the deterministic cost engine and returned with current costs, optimized costs, and optimization recommendations.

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

PostgreSQL stores optimization reports and lead information only when a user explicitly saves a report or submits a lead; it does not store workload analyses or usage events.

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
| Automated test pass rate | 100% | Yes — 264/264 backend, 49/49 frontend |

The automated test pass rate is the only currently verifiable metric: 264 backend tests and 49 frontend Vitest tests all pass.

## 5. Product Quality Metrics

TokenWise should maintain reliable deterministic cost calculations, prevent double-counting optimization savings, validate AI-extracted workload information, recommend quality-compatible alternatives, and handle API and database failures correctly. These are quality properties verified by tests, not live metrics.

## 6. Future Improvements

Future analytics could include historical workload comparisons, pricing-change tracking, optimization strategy usage, recommendation feedback, and report-to-lead conversion tracking. None are implemented.

## 7. Privacy and Measurement Principles

These are intended principles, not implemented security or privacy guarantees:

- Collect only necessary usage information.
- Never expose API keys or sensitive credentials in logs or analytics.
- Protect workload information and distinguish estimated savings from verified financial savings.

No analytics or event-tracking system is currently implemented, so these principles have not yet been operationalized in code.


