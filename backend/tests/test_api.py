import pytest
from httpx import ASGITransport, AsyncClient
from app.main import app

@pytest.mark.asyncio
async def test_models_endpoint():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/api/v1/models")
    assert response.status_code == 200
    data = response.json()
    assert "models" in data
    assert len(data["models"]) > 0
    
    # Check model structure
    model = data["models"][0]
    assert "provider_id" in model
    assert "model_id" in model
    assert "display_name" in model
    assert "input_price_per_million" in model
    assert "output_price_per_million" in model
    assert "tier" in model

@pytest.mark.asyncio
async def test_optimize_valid_request():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/api/v1/optimize", json={
            "workloads": [{
                "provider_id": "openai",
                "model_id": "gpt-4o",
                "monthly_requests": 10000,
                "average_input_tokens": 1000,
                "average_output_tokens": 500,
                "task_type": "chat",
                "quality_requirement": "good_enough",
                "repeated_prefix_share": 50,
                "batch_eligible_share": 30
            }]
        })
    assert response.status_code == 200
    data = response.json()
    assert "current_monthly_total" in data
    assert "recommended_monthly_total" in data
    assert "monthly_savings" in data
    assert "annual_savings" in data
    assert "workload_results" in data
    assert len(data["workload_results"]) == 1
    assert "assumptions" in data
    assert "pricing_sources" in data

@pytest.mark.asyncio
async def test_optimize_invalid_model():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/api/v1/optimize", json={
            "workloads": [{
                "provider_id": "openai",
                "model_id": "nonexistent-model",
                "monthly_requests": 10000,
                "average_input_tokens": 1000,
                "average_output_tokens": 500,
                "task_type": "chat",
                "quality_requirement": "good_enough",
                "repeated_prefix_share": 50,
                "batch_eligible_share": 30
            }]
        })
    assert response.status_code == 400
    data = response.json()
    assert "detail" in data

@pytest.mark.asyncio
async def test_optimize_empty_workloads():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/api/v1/optimize", json={
            "workloads": []
        })
    assert response.status_code == 422  # Pydantic validation error

@pytest.mark.asyncio
async def test_optimize_negative_values():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/api/v1/optimize", json={
            "workloads": [{
                "provider_id": "openai",
                "model_id": "gpt-4o",
                "monthly_requests": -100,
                "average_input_tokens": 1000,
                "average_output_tokens": 500,
                "task_type": "chat",
                "quality_requirement": "good_enough",
                "repeated_prefix_share": 50,
                "batch_eligible_share": 30
            }]
        })
    assert response.status_code == 422  # Pydantic validation error

@pytest.mark.asyncio
async def test_optimize_invalid_percentage():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/api/v1/optimize", json={
            "workloads": [{
                "provider_id": "openai",
                "model_id": "gpt-4o",
                "monthly_requests": 10000,
                "average_input_tokens": 1000,
                "average_output_tokens": 500,
                "task_type": "chat",
                "quality_requirement": "good_enough",
                "repeated_prefix_share": 150,
                "batch_eligible_share": 30
            }]
        })
    assert response.status_code == 422  # Pydantic validation error

@pytest.mark.asyncio
async def test_optimize_multiple_workloads():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/api/v1/optimize", json={
            "workloads": [
                {
                    "provider_id": "openai",
                    "model_id": "gpt-4o",
                    "monthly_requests": 10000,
                    "average_input_tokens": 1000,
                    "average_output_tokens": 500,
                    "task_type": "chat",
                    "quality_requirement": "good_enough",
                    "repeated_prefix_share": 50,
                    "batch_eligible_share": 30
                },
                {
                    "provider_id": "openai",
                    "model_id": "gpt-4o",
                    "monthly_requests": 5000,
                    "average_input_tokens": 2000,
                    "average_output_tokens": 1000,
                    "task_type": "code_generation",
                    "quality_requirement": "must_stay_frontier",
                    "repeated_prefix_share": 30,
                    "batch_eligible_share": 20
                }
            ]
        })
    assert response.status_code == 200
    data = response.json()
    assert len(data["workload_results"]) == 2
    assert data["workload_results"][0]["workload_index"] == 0
    assert data["workload_results"][1]["workload_index"] == 1


def _synthetic_catalog_model(provider_id, model_id, availability, input_price=None, output_price=None):
    """Build a catalog entry for a model that does not exist in the verified catalog."""
    return {
        "provider_id": provider_id,
        "provider_name": provider_id.title(),
        "model_id": model_id,
        "display_name": model_id,
        "tier": "mid",
        "supported_tasks": ["chat"],
        "input_price_per_million": input_price,
        "output_price_per_million": output_price,
        "cache_read_price_per_million": None,
        "cache_write_price_per_million": None,
        "batch_supported": True,
        "batch_discount": 0.5,
        "source_url": "https://example.com/pricing",
        "verified_at": "2025-01-15",
        "availability": availability,
        "availability_note": f"Synthetic {availability} model for tests",
    }


@pytest.mark.asyncio
async def test_models_endpoint_excludes_unselectable_models(monkeypatch):
    """Models endpoint must exclude retired/shut_down/enterprise_only models
    and models with null pricing."""
    from app.services.cost_engine import pricing

    catalog = [dict(m) for m in pricing.load_catalog()]
    catalog.extend([
        _synthetic_catalog_model("anthropic", "retired-model-x", "retired", 3.0, 15.0),
        _synthetic_catalog_model("openai", "shut-down-model-x", "shut_down", 0.5, 1.5),
        _synthetic_catalog_model("groq", "enterprise-model-x", "enterprise_only", 1.0, 2.0),
        _synthetic_catalog_model("google", "null-price-model-x", "active", None, None),
    ])
    monkeypatch.setattr(pricing, "_catalog_cache", catalog)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/api/v1/models")
    assert response.status_code == 200
    data = response.json()
    model_ids = {(m["provider_id"], m["model_id"]) for m in data["models"]}

    # Unavailable / unpriced synthetic models must not appear
    assert ("anthropic", "retired-model-x") not in model_ids
    assert ("openai", "shut-down-model-x") not in model_ids
    assert ("groq", "enterprise-model-x") not in model_ids
    assert ("google", "null-price-model-x") not in model_ids

    # Verified priced catalog models must still be returned
    assert ("openai", "gpt-4o") in model_ids
    assert ("openai", "gpt-4o-mini") in model_ids
    assert ("openai", "gpt-3.5-turbo") in model_ids
    assert ("google", "gemini-1.5-flash") in model_ids
    assert ("deepseek", "deepseek-chat") in model_ids

    # Every returned model must have non-null input and output pricing
    for m in data["models"]:
        assert m["input_price_per_million"] is not None
        assert m["output_price_per_million"] is not None


@pytest.mark.asyncio
async def test_optimize_retired_model_returns_400(monkeypatch):
    """Submitting a workload with a retired model returns a structured 400
    error, not a 500."""
    from app.services.cost_engine import pricing

    catalog = [dict(m) for m in pricing.load_catalog()]
    catalog.append(_synthetic_catalog_model("anthropic", "retired-model-x", "retired"))
    monkeypatch.setattr(pricing, "_catalog_cache", catalog)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/api/v1/optimize", json={
            "workloads": [{
                "provider_id": "anthropic",
                "model_id": "retired-model-x",
                "monthly_requests": 10000,
                "average_input_tokens": 1000,
                "average_output_tokens": 500,
                "task_type": "chat",
                "quality_requirement": "must_stay_frontier",
                "repeated_prefix_share": 50,
                "batch_eligible_share": 30
            }]
        })
    assert response.status_code == 400
    data = response.json()
    assert "detail" in data
    assert "retired" in data["detail"].lower()
    assert "no available pricing" in data["detail"].lower()


@pytest.mark.asyncio
async def test_optimize_shut_down_model_returns_400(monkeypatch):
    """Submitting a workload with a shut-down model returns a structured 400 error."""
    from app.services.cost_engine import pricing

    catalog = [dict(m) for m in pricing.load_catalog()]
    catalog.append(_synthetic_catalog_model("openai", "shut-down-model-x", "shut_down"))
    monkeypatch.setattr(pricing, "_catalog_cache", catalog)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/api/v1/optimize", json={
            "workloads": [{
                "provider_id": "openai",
                "model_id": "shut-down-model-x",
                "monthly_requests": 10000,
                "average_input_tokens": 1000,
                "average_output_tokens": 500,
                "task_type": "chat",
                "quality_requirement": "good_enough",
                "repeated_prefix_share": 50,
                "batch_eligible_share": 30
            }]
        })
    assert response.status_code == 400
    data = response.json()
    assert "detail" in data
    assert "shut_down" in data["detail"].lower()


@pytest.mark.asyncio
async def test_optimize_enterprise_only_model_returns_400(monkeypatch):
    """Submitting a workload with an enterprise-only model returns a structured 400 error."""
    from app.services.cost_engine import pricing

    catalog = [dict(m) for m in pricing.load_catalog()]
    catalog.append(
        _synthetic_catalog_model("groq", "enterprise-model-x", "enterprise_only")
    )
    monkeypatch.setattr(pricing, "_catalog_cache", catalog)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/api/v1/optimize", json={
            "workloads": [{
                "provider_id": "groq",
                "model_id": "enterprise-model-x",
                "monthly_requests": 10000,
                "average_input_tokens": 1000,
                "average_output_tokens": 500,
                "task_type": "chat",
                "quality_requirement": "good_enough",
                "repeated_prefix_share": 50,
                "batch_eligible_share": 30
            }]
        })
    assert response.status_code == 400
    data = response.json()
    assert "detail" in data
    assert "enterprise_only" in data["detail"].lower()


@pytest.mark.asyncio
async def test_optimize_active_model_returns_200():
    """Submitting a workload with an active, priced model returns 200."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/api/v1/optimize", json={
            "workloads": [{
                "provider_id": "openai",
                "model_id": "gpt-4o-mini",
                "monthly_requests": 10000,
                "average_input_tokens": 1000,
                "average_output_tokens": 500,
                "task_type": "chat",
                "quality_requirement": "good_enough",
                "repeated_prefix_share": 50,
                "batch_eligible_share": 30
            }]
        })
    assert response.status_code == 200
    data = response.json()
    assert "current_monthly_total" in data
    assert "recommended_monthly_total" in data
    assert "monthly_savings" in data
