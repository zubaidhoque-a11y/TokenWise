# TokenWise — Test Documentation

This document describes the automated test suite for TokenWise.

**Last Updated:** 2025-01-15

## Test Overview

| Test Suite | Tests | Status |
|---|---:|:---|
| Backend Cost Engine | 28 | ✅ Passing |
| Backend API | 7 | ✅ Passing |
| Backend Health | 1 | ✅ Passing |
| **Total Backend** | **36** | ✅ **All Passing** |
| Frontend TypeCheck | — | ✅ Passing |
| Frontend Lint | — | ✅ Passing (2 warnings) |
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

#### `test_cost_engine.py` (28 tests)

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

**Optimizer (6 tests)**
- `test_optimize_workload_basic` — Full optimization pipeline works
- `test_optimize_workload_already_optimal` — Handles cheapest model gracefully
- `test_optimize_workload_zero_requests` — Zero requests = zero cost
- `test_optimize_workload_zero_tokens` — Zero tokens = zero cost
- `test_optimize_multiple_workloads` — Processes multiple workloads independently
- `test_prevents_double_counting` — **Critical**: Lever savings sum equals total savings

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

## Frontend Tests

### Configuration
- **Framework:** Vitest (not yet configured)
- **Test Location:** `frontend/src/**/*.test.tsx` (pending)
- **Current Status:** TypeScript strict mode + oxlint only

### Planned Frontend Tests
1. Adding a workload line
2. Removing a workload line
3. Duplicating a workload line
4. Provider/model selection sync
4. Form validation (required fields, ranges, percentages)
5. localStorage persistence and restore
6. Successful calculation flow
7. Error handling display

## CI/CD

GitHub Actions workflow (`.github/workflows/ci.yml`) runs:
1. Frontend: install → typecheck → lint → build
2. Backend: install → pytest
3. Both must pass for merge

## Quality Gates

All merges require:
- ✅ 36 backend tests passing
- ✅ Frontend TypeScript strict check (0 errors)
- ✅ Frontend lint (0 errors, warnings allowed)
- ✅ Frontend production build succeeds
- ✅ No hardcoded secrets
- ✅ No broken imports

## Future Test Improvements

- [ ] Add frontend component tests with Vitest + React Testing Library
- [ ] Add integration tests for full user flows
- [ ] Add performance benchmarks for cost engine
- [ ] Add property-based testing for edge cases
- [ ] Add visual regression tests for dashboard charts
