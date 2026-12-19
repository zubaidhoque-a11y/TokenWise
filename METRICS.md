# Metrics

## 1. North Star Metric

### Successful Workload Optimizations

The primary success metric for TokenWise is the number of workload analyses that produce a completed optimization report.

A successful optimization means that a workload has been processed by the deterministic cost engine and returned with current costs, optimized costs, and optimization recommendations.

The goal is to help users understand their LLM spending and make informed optimization decisions.

## 2. Key Input Metrics

| Metric | Description |
|---|---|
| Workload Analyses | Number of successfully processed optimization requests. |
| AI Intake Usage | Number of workloads submitted through natural-language input. |
| Manual Input Usage | Number of workloads submitted through the manual form. |
| Report Save Rate | Percentage of completed analyses successfully saved. |
| Lead Capture Rate | Percentage of report viewers who submit their email. |
| Estimated Savings | Potential monthly savings identified across analyzed workloads. |

## 3. Instrumentation

The React frontend provides the main interaction points for workload submission, AI intake, manual input, results viewing, report saving, and email lead capture.

The FastAPI backend handles optimization requests, AI intake processing, report creation and retrieval, lead creation, and email delivery.

PostgreSQL stores optimization reports and lead information.

Detailed product event tracking and analytics dashboards are future improvements, not currently implemented features unless verified in the codebase.

## 4. Success Thresholds

These are initial targets, not measured results.

| Metric | Initial Target |
|---|---:|
| Successful workload analyses | 100 in the first 30 days |
| Report save rate | 90% or higher |
| AI intake success rate | 95% or higher |
| Backend availability | 99% or higher |
| Lead capture rate | 10% or higher |
| Automated test pass rate | 100% |

## 5. Product Quality Metrics

TokenWise should maintain reliable deterministic cost calculations, prevent double-counting optimization savings, validate AI-extracted workload information, recommend quality-compatible alternatives, and handle API and database failures correctly.

## 6. Future Improvements

Future analytics could include historical workload comparisons, pricing-change tracking, optimization strategy usage, recommendation feedback, and report-to-lead conversion tracking.

## 7. Privacy and Measurement Principles

Collect only necessary usage information. Never expose API keys or sensitive credentials in logs or analytics. Protect workload information and distinguish estimated savings from verified financial savings.

## Final Verification

After creating the file:

- Confirm `METRICS.md` exists in the project root.
- Verify that the document is between 200 and 500 words.
- Confirm all seven required sections are present.
- Check that implemented capabilities and future improvements are accurately distinguished.
- Confirm that no other files were modified.
- Report the file path and verification results.
