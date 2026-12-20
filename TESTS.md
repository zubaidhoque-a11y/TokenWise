# TokenWise — Test Documentation

This document describes the automated test suite for TokenWise.

**Last Updated:** 2026-12-20

## Test Overview

| Test Suite | Tests | Status |
|---|---:|:---|
| Backend Cost Engine | 35 | ✅ Passing |
| Backend API | 7 | ✅ Passing |
| Backend Health | 1 | ✅ Passing |
| Backend AI Intake | 46 | ✅ Passing |
| Backend Phase 5 (Reports, Leads, Email) | 20 | ✅ Passing |
| Backend Rate Limiting | 6 | ✅ Passing |
| Backend Public Sharing | 24 | ✅ Passing |
| Backend OG / Share Pages | 10 | ✅ Passing |
| **Total Backend** | **149** | ✅ **All Passing** |
| Frontend TypeCheck | — | ✅ Passing |
| Frontend Lint | — | ✅ Passing (1 warning) |
| Frontend Build | — | ✅ Passing |

## Backend Tests (pytest)

### Configuration
- **Framework:** pytest 9.2.0 with pytest-asyncio
- **Test Location:** `backend/tests/`
- **Config:** `backend/pytest.ini`
- **Async Mode:** Auto

### Test Files

#### `test_health.py` (1 test)
- `test_health_endpoint` — Verifies `GET /api/v1/health` returns 200 with correct schema

#### `test_cost_engine.py` (35 tests)

**Pricing Service (6 tests)**
- `test_get_model_by_id_existing` — Retrieves known model
- `test_get_model_by_id_nonexistent` — Returns None for unknown model
- `test_get_quality_compatible_models_frontier_only` — Filters to frontier tier only
- `test_get_quality_compatible_models_good_enough` — Includes frontier + mid
- `test_get_quality_compatible_models_cheapest` — Includes all tiers
- `test_get_cheapest_compatible_model` — Returns lowest-cost compatible model

**Calculator (4 tests)**
- `test_calculate_monthly_tokens` — Correctly computes monthly input/output tokens
- `test_calculate_baseline_cost` — Verifies cost calculation with Decimal precision
- `test_calculate_annual_cost` — Monthly × 12 with rounding
- `test_decimal_precision` — Handles small token counts correctly

**Caching Optimization (3 tests)**
- `test_calculate_caching_savings_supported` — Computes savings for models with cache pricing
- `test_calculate_caching_savings_unsupported` — Returns zero for models without cache pricing
- `test_calculate_caching_savings_zero_prefix` — Returns zero when prefix share is 0%

**Batch Processing (3 tests)**
- `test_calculate_batch_savings_supported` — Applies provider batch discount
- `test_calculate_batch_savings_unsupported` — Returns zero for non-batch models
- `test_calculate_batch_savings_zero_eligible` — Returns zero when batch share is 0%

**Model Routing (2 tests)**
- `test_calculate_routing_savings_no_routing_for_frontier` — No routing for must_stay_frontier
- `test_calculate_routing_savings_good_enough` — Routes 30% traffic for good_enough

**Committed Capacity (1 test)**
- `test_calculate_capacity_savings` — Applies 20% discount assumption

**Optimizer (13 tests)**
- `test_optimize_workload_basic` — Full optimization pipeline works
- `test_optimize_workload_already_optimal` — Handles cheapest model gracefully
- `test_optimize_workload_zero_requests` — Zero requests = zero cost
- `test_optimize_workload_zero_tokens` — Zero tokens = zero cost
- `test_optimize_multiple_workloads` — Processes multiple workloads independently
- `test_prevents_double_counting` — **Critical**: Lever savings sum equals total savings
- `test_combined_caching_and_batching` — Caching and batching work together without double-counting
- `test_routing_and_model_substitution_interaction` — Routing works after model substitution
- `test_committed_capacity_interaction` — Committed capacity applies to final running cost
- `test_unsupported_model_handling` — Unsupported models handled gracefully
- `test_zero_volume_workload` — Workload with zero requests returns zero costs
- `test_quality_compatibility_frontier_only` — must_stay_frontier only allows frontier models
- `test_quality_compatibility_cheapest_that_works` — cheapest_that_works allows all tiers

**Validation (3 tests)**
- `test_invalid_workload_rejected` — Negative requests rejected
- `test_invalid_percentage_rejected` — Percentages > 100 rejected
- `test_unsupported_model_rejected` — Unknown model ID raises ValueError

#### `test_api.py` (7 tests)
- `test_models_endpoint` — Returns full model catalog with correct structure
- `test_optimize_valid_request` — Successful optimization returns all fields
- `test_optimize_invalid_model` — Returns 400 for unknown model
- `test_optimize_empty_workloads` — Returns 422 for empty array
- `test_optimize_negative_values` — Returns 422 for negative values
- `test_optimize_invalid_percentage` — Returns 422 for percentage > 100
- `test_optimize_multiple_workloads` — Handles multiple workloads correctly

#### `test_ai_intake.py` (46 tests)

**GroqClient (7 tests)**
- `test_complete_success` — Successful completion with valid JSON response
- `test_complete_missing_api_key` — Raises AIConfigurationError when key missing
- `test_complete_timeout` — Raises AITimeoutError on httpx.TimeoutException
- `test_complete_rate_limit` — Raises AIRateLimitError on 429 status
- `test_complete_invalid_key` — Raises AIProviderError with status 401
- `test_complete_server_error` — Raises AIProviderError on 500 status
- `test_complete_invalid_json` — Raises AIInvalidResponseError on malformed JSON
- `test_complete_malformed_response` — Raises AIInvalidResponseError on empty choices

**IntakeService (22 tests)**
- `test_extract_workloads_success` — Single workload extraction with all fields
- `test_extract_workloads_multiple` — Two workloads from one description
- `test_extract_workloads_missing_provider` — Marks provider as inferred/confirmation
- `test_extract_workloads_missing_model` — Marks model as needs_confirmation
- `test_extract_workloads_missing_requests` — Handles null monthly_requests
- `test_extract_workloads_missing_tokens` — Handles null input/output tokens
- `test_extract_workloads_inferred_values` — Correctly marks inferred_fields
- `test_extract_workloads_ambiguous_values` — Correctly marks needs_confirmation
- `test_extract_workloads_invalid_provider` — Rejects unknown provider
- `test_extract_workloads_invalid_json` — Propagates AIInvalidResponseError
- `test_extract_workloads_invalid_model` — Rejects model not in catalog
- `test_extract_workloads_negative_values` — Rejects negative request count
- `test_extract_workloads_invalid_percentage` — Rejects percentage > 100
- `test_extract_workloads_empty_description` — Rejects empty string
- `test_extract_workloads_short_description` — Rejects < 10 chars
- `test_extract_workloads_long_description` — Rejects > 5000 chars
- `test_extract_workloads_missing_api_key` — Raises AIConfigurationError
- `test_extract_workloads_provider_timeout` — Raises AITimeoutError
- `test_extract_workloads_provider_rate_limit` — Raises AIRateLimitError
- `test_extract_workloads_provider_unavailable` — Raises AIProviderError
- `test_extract_and_prepare_optimization` — Converts to WorkloadItem format

**Parser (8 tests)**
- `test_parse_workload_extraction_valid` — Parses valid extraction correctly
- `test_parse_workload_extraction_missing_keys` — Rejects missing top-level keys
- `test_parse_workload_extraction_empty_workloads` — Rejects empty workloads array
- `test_parse_workload_extraction_invalid_provider` — Rejects unknown provider
- `test_parse_workload_extraction_invalid_model` — Rejects model not in catalog
- `test_parse_workload_extraction_negative_values` — Rejects negative values
- `test_parse_workload_extraction_invalid_percentage` — Rejects percentage > 100
- `test_convert_to_workload_items_complete` — Converts complete workloads
- `test_convert_to_workload_items_incomplete` — Skips incomplete workloads
- `test_convert_to_workload_items_mixed` — Handles mix of complete/incomplete

**Intake API (6 tests)**
- `test_parse_endpoint_success` — Returns 200 with extracted workloads
- `test_parse_endpoint_validation_error` — Returns 400 for business logic validation
- `test_parse_endpoint_missing_api_key` — Returns 503 when AI not configured
- `test_parse_endpoint_timeout` — Returns 408 on AI timeout
- `test_parse_endpoint_rate_limit` — Returns 429 on rate limit
- `test_parse_endpoint_invalid_response` — Returns 500 on invalid AI response
- `test_parse_endpoint_provider_unavailable` — Returns 503 on provider error

#### `test_phase5.py` (20 tests)

**Report Schemas (8 tests)**
- `test_report_create_valid` — Valid report creation passes validation
- `test_report_create_missing_title` — Missing title raises ValidationError
- `test_report_create_negative_cost` — Negative cost raises ValidationError
- `test_report_create_savings_percentage_out_of_range` — Percentage > 100 raises error
- `test_report_create_savings_percentage_optional` — Savings percentage is optional
- `test_report_response_valid` — Valid report response schema passes with all fields
- `test_report_response_savings_percentage_none` — Savings percentage can be None

**Lead Schemas (6 tests)**
- `test_lead_create_valid` — Valid lead creation passes validation
- `test_lead_create_invalid_email` — Invalid email raises ValidationError
- `test_lead_create_missing_email` — Missing email raises ValidationError
- `test_lead_create_missing_report_id` — Missing report_id raises ValidationError
- `test_lead_response_valid` — Valid lead response schema passes
- `test_lead_response_invalid_email` — Invalid email in lead response raises error

**Email Service (4 tests)**
- `test_email_service_not_configured` — Reports not configured when no API key
- `test_email_service_send_failure` — Raises EmailSendError on Resend failure
- `test_email_service_send_success` — Successful send returns True (mocked)
- `test_email_service_send_timeout` — Timeout raises EmailSendError

**Repository (2 tests)**
- `test_create_report_repository` — Report repository adds and commits
- `test_create_lead_duplicate_prevention` — Duplicate lead detection works
- `test_get_report_repository_returns_none_when_not_found` — Returns None when no match

#### `test_rate_limit.py` (6 tests)

**Rate Limiting Middleware**
- `test_rate_limit_allows_requests_under_limit` — Requests below limit return 200
- `test_rate_limit_rejects_requests_over_limit` — Requests over limit return 429
- `test_rate_limit_includes_retry_after_header` — 429 includes Retry-After header
- `test_rate_limit_tracks_ips_separately` — Different IPs have independent limits
- `test_rate_limit_uses_x_forwarded_for` — X-Forwarded-For used for IP extraction
- `test_rate_limit_does_not_affect_health_endpoint_middleware_registered` — Middleware registered without breaking app startup

#### `test_public_sharing.py` (24 tests)

**Schema Tests (4)**
- `test_public_share_create_valid` — Valid share creation passes
- `test_public_share_response_valid` — Valid share response passes
- `test_public_report_response_valid` — Valid public report response passes
- `test_public_report_response_excludes_internal_id` — Response has no internal `id`

**Service Tests (8)**
- `test_generate_share_link_creates_token` — Generates token and marks public
- `test_generate_share_link_report_not_found` — Returns None for missing report
- `test_get_report_by_public_token_returns_public_report` — Returns report when token matches and public
- `test_get_report_by_public_token_invalid_token` — Returns None for invalid token
- `test_get_report_by_public_token_private_report` — Returns None for non-public report
- `test_disable_public_sharing_clears_token` — Clears token and marks not public
- `test_disable_public_sharing_report_not_found` — Returns None for missing report
- `test_check_public_access_returns_true` / `..._returns_false` — Access checks

**Model Method Tests (3)**
- `test_generate_share_token_sets_fields` — Sets token and is_public
- `test_generate_share_token_is_unpredictable` — Tokens differ per call
- `test_disable_public_sharing_clears_fields` — Clears token and flag

**API Endpoint Tests (9)**
- `test_api_generate_share_link_report_not_found` — 404 for missing report
- `test_api_generate_share_link_mismatched_id` — 400 on ID mismatch
- `test_api_get_public_report_invalid_token` — 404 for invalid token
- `test_api_get_public_report_private_report` — 404 for non-public report
- `test_api_get_public_report_valid_token` — **200 with public fields only; no internal leaks**
- `test_api_disable_share_link_report_not_found` — 404 for missing report
- `test_api_get_share_status_report_not_found` — 404 for missing report
- `test_api_public_report_response_excludes_internal_fields` — Schema excludes internals

#### `test_share_og.py` (10 tests)

**Share Page (5)**
- `test_share_page_returns_html_with_og_metadata` — Returns HTML with og:*/twitter:* tags
- `test_share_page_canonical_url` — og:url points to `/shared/:token`
- `test_share_page_twitter_card_large_image` — twitter:card is summary_large_image
- `test_share_page_invalid_token_returns_404` — 404 for invalid token
- `test_share_page_private_report_returns_404` — 404 for non-public report

**Privacy (1)**
- `test_share_page_excludes_private_fields` — No internal ID, workload_input, or optimization_results in HTML

**Preview Image (4)**
- `test_share_image_returns_png` — 200, image/png, valid 1200×630 PNG
- `test_share_image_invalid_token_returns_404` — 404 for invalid token
- `test_share_image_long_title` — Handles 200-char title without error
- `test_share_page_image_url_points_to_image_endpoint` — og:image points to `/share/:token/image`

### Running Tests

```bash
cd backend
python3 -m pytest tests/ -v
```

### Test Coverage Areas

| Area | Covered | Notes |
|---|---:|---|
| Input token calculation | ✅ | `calculate_monthly_tokens` |
| Output token calculation | ✅ | `calculate_monthly_tokens` |
| Baseline monthly cost | ✅ | `calculate_baseline_cost` |
| Annual cost | ✅ | `calculate_annual_cost` |
| Decimal currency precision | ✅ | All calculations use `Decimal` |
| Quality-compatible recommendation | ✅ | `get_quality_compatible_models` |
| Cheapest compatible model | ✅ | `get_cheapest_compatible_model` |
| Unsupported model rejection | ✅ | Returns None / raises ValueError |
| Invalid workload validation | ✅ | Pydantic + custom validators |
| Prompt caching calculation | ✅ | `calculate_caching_savings` |
| Cache pricing unavailable | ✅ | Returns `supported: false` |
| Batch discount calculation | ✅ | `calculate_batch_savings` |
| Batch eligibility handling | ✅ | Zero share returns zero savings |
| Routing calculation | ✅ | `calculate_routing_savings` |
| Committed capacity assumption | ✅ | `calculate_capacity_savings` |
| Double-counting prevention | ✅ | `test_prevents_double_counting` |
| Zero requests | ✅ | `test_optimize_workload_zero_requests` |
| Zero input/output tokens | ✅ | `test_optimize_workload_zero_tokens` |
| Models endpoint | ✅ | `test_models_endpoint` |
| Valid optimization request | ✅ | `test_optimize_valid_request` |
| Invalid optimization request | ✅ | 400/422 responses |
| Health endpoint | ✅ | `test_health_endpoint` |
| AI workload extraction | ✅ | `test_ai_intake.py` (46 tests) |
| AI provider error handling | ✅ | All error types tested |
| AI response validation | ✅ | Catalog, range, enum validation |
| Intake API error mapping | ✅ | Correct HTTP status codes |

## Frontend Tests

### Configuration
- **Framework:** Vitest + React Testing Library + jsdom
- **Test Location:** `frontend/src/**/*.test.{ts,tsx}`
- **Config:** `frontend/vite.config.ts` (test section)
- **Setup:** `frontend/src/test/setup.ts` (@testing-library/jest-dom)
- **Command:** `cd frontend && npm test` (runs `vitest run`)

### Test Files

#### `LeadCapture.test.tsx` (4 tests)
- Renders initial idle state with savings info
- Calls saveReport and shows success state on Save Report click
- Shows email validation error for invalid email
- Calls submitLead with valid email and report ID

#### `PublicReportPage.test.tsx` (7 tests)
- Renders loading state initially
- Renders report data successfully (costs, savings, percentage, link)
- Handles 404 not-found state
- Handles 500 error state
- Renders Start New Analysis link to /analyze
- **Fetches the report using the token from the URL** (verifies `useParams` extraction)
- **Does not leak internal data fields** (id, workload_input absent from DOM)

#### `PublicReportPage.og.test.tsx` (11 tests)
- Sets document.title when report loads
- Sets og:title, og:type, og:url, og:description, og:image meta tags
- Sets twitter:card, twitter:title, twitter:description, twitter:image meta tags
- Cleans up meta tags on unmount

> Note: The two hardening tests in `PublicReportPage.test.tsx` (URL token extraction and no-internal-leak) were added during Phase 6 verification but the frontend suite has not been re-run in this headless environment (no Node.js). Run `cd frontend && npm test` locally to confirm.

### Manual Verification (Phase 4)
The following were verified manually during development:

1. OptimizationBreakdown renders strategy contributions from `lever_breakdown`
2. CostComparisonChart renders current vs optimized cost bar chart
3. OptimizationExplanations renders plain-English explanations
4. No-savings state renders when no strategies applied
5. Missing strategy data handled gracefully
6. Navigation between all dashboard sections works
7. Components handle invalid/missing data without runtime errors
8. Responsive layouts at desktop, tablet, mobile breakpoints

### Manual Verification (Phase 5)
The following were verified manually during development:

1. Backend: `POST /api/v1/reports` saves report and returns report ID
2. Backend: `GET /api/v1/reports/{report_id}` retrieves saved report
3. Backend: `POST /api/v1/leads` captures email lead associated with report
4. Backend: Duplicate lead detection returns 409 conflict
5. Backend: Unknown report ID returns 404
6. Backend: Invalid email format returns 422
7. Frontend: LeadCapture component renders correctly
8. Frontend: Email validation with Zod schema
9. Frontend: Loading state during save/submit
10. Frontend: Success state after report saved
11. Frontend: Error state on API failure
12. Frontend: Duplicate submission prevention while processing

### Planned Frontend Tests
1. Adding a workload line
2. Removing a workload line
3. Duplicating a workload line
4. Provider/model selection sync
4. Form validation (required fields, ranges, percentages)
5. localStorage persistence and restore
6. Successful calculation flow
7. Error handling display
8. AI intake description input
9. Example description selection
10. Loading state during AI extraction
11. Successful extraction display
12. Extraction error handling
13. Retry behavior
14. Editable extracted fields
15. Inferred-field indicators
16. Missing-information indicators
17. Manual fallback
18. Preservation of existing workloads
19. User confirmation before optimization
21. OptimizationBreakdown renders strategy contributions
22. CostComparisonChart renders current vs optimized cost
23. OptimizationExplanations renders plain-English explanations
24. No-savings state renders correctly
25. Missing strategy data handled gracefully
26. Navigation between all sections works
27. Invalid data does not cause runtime failures

## CI/CD

GitHub Actions workflow (`.github/workflows/ci.yml`) runs:
1. Frontend: install → typecheck → lint → build
2. Backend: install → pytest
3. Both must pass for merge

## Quality Gates

All merges require:
- ✅ 149 backend tests passing
- ✅ Frontend TypeScript strict check (0 errors)
- ✅ Frontend lint (0 errors, warnings allowed)
- ✅ Frontend production build succeeds
- ✅ No hardcoded secrets
- ✅ No broken imports

## Future Test Improvements

- [x] Add frontend component tests with Vitest + React Testing Library
- [ ] Add integration tests for full user flows
- [ ] Add performance benchmarks for cost engine
- [ ] Add property-based testing for edge cases
- [ ] Add visual regression tests for dashboard charts
