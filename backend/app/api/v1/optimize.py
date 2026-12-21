# Optimization endpoint
from fastapi import APIRouter, HTTPException
from app.schemas import OptimizeRequest, OptimizeResponse, ErrorResponse
from app.services.cost_engine import optimize_workloads
from decimal import Decimal

router = APIRouter()

@router.post("/optimize", response_model=OptimizeResponse, responses={400: {"model": ErrorResponse}})
async def optimize(request: OptimizeRequest):
    try:
        results = optimize_workloads(request.workloads)

        # Calculate totals
        current_monthly_total = Decimal(sum(r.current_cost.total_monthly_cost for r in results))
        recommended_monthly_total = Decimal(sum(r.recommended_cost.total_monthly_cost for r in results))
        monthly_savings = current_monthly_total - recommended_monthly_total
        annual_savings = monthly_savings * Decimal("12")

        # Collect all assumptions and pricing sources
        all_assumptions = [
            "All costs calculated using verified provider pricing from official sources",
            "Prices verified as of 2025-01-15 (see PRICING_SOURCES.md)",
            "Model quality tiers based on documented benchmarks (see MODEL_TIERS.md)",
            "Prompt caching assumes 80% hit rate for repeated prefixes",
            "Batch processing uses provider-published batch discounts",
            "Model routing assumes workload can be safely split (user must validate)",
            "Committed capacity uses assignment's assumed 20% discount (not actual provider discount)",
            "Optimization levers applied sequentially to prevent double-counting",
        ]
        pricing_sources = [
            "https://openai.com/api/pricing/",
            "https://www.anthropic.com/pricing",
            "https://ai.google.dev/pricing",
            "https://mistral.ai/pricing/",
            "https://api-docs.deepseek.com/quick_start/pricing",
            "https://console.groq.com/pricing",
        ]

        return OptimizeResponse(
            current_monthly_total=current_monthly_total.quantize(Decimal("0.01")),
            recommended_monthly_total=recommended_monthly_total.quantize(Decimal("0.01")),
            monthly_savings=monthly_savings.quantize(Decimal("0.01")),
            annual_savings=annual_savings.quantize(Decimal("0.01")),
            workload_results=results,
            assumptions=all_assumptions,
            pricing_sources=pricing_sources,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Optimization failed: {str(e)}")
