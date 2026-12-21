# Metrics

**Last Updated:** 2026-12-21

**Status:** All metrics below are definitions and targets only. TokenWise has no event tracking, analytics pipeline, or metrics dashboard. Nothing is currently collected, stored, or reported as a metric. Baselines are not established because there is no production usage.

## 1. North Star Metric

### Successful Workload Optimizations

The primary success metric for TokenWise is the number of workload analyses that produce a completed optimization report.

A successful optimization means that a workload has been processed by the deterministic cost engine and returned with current costs, optimized costs, and optimization recommendations.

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

The React frontend provides the main interaction points for workload submission, AI intake, manual input, results viewing, report saving, and email lead capture.

The FastAPI backend handles optimization requests, AI intake processing, report creation and retrieval, lead creation, and email delivery.

PostgreSQL stores optimization reports and lead information only when a user explicitly saves a report or submits a lead; it does not store workload analyses or usage events.

Detailed product event tracking and analytics dashboards are future improvements, not currently implemented features.

## 4. Success Thresholds

These are initial targets, not measured results.

| Metric | Initial Target | Measured? |
|---|---:|---|
| Successful workload analyses | 100 in the first 30 days | No |
| Report save rate | 90% or higher | No |
| AI intake success rate | 95% or higher | No |
| Backend availability | 99% or higher | No |
| Lead capture rate | 10% or higher | No |
| Automated test pass rate | 100% | Yes — 231/231 backend, 38/38 frontend |

The automated test pass rate is the only currently verifiable metric: 231 backend tests and 38 frontend Vitest tests all pass.

## 5. Product Quality Metrics

TokenWise should maintain reliable deterministic cost calculations, prevent double-counting optimization savings, validate AI-extracted workload information, recommend quality-compatible alternatives, and handle API and database failures correctly. These are quality properties verified by tests, not live metrics.

## 6. Future Improvements

Future analytics could include historical workload comparisons, pricing-change tracking, optimization strategy usage, recommendation feedback, and report-to-lead conversion tracking. None are implemented.

## 7. Privacy and Measurement Principles

Collect only necessary usage information. Never expose API keys or sensitive credentials in logs or analytics. Protect workload information and distinguish estimated savings from verified financial savings.


