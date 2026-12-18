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
                    "provider_id": "anthropic",
                    "model_id": "claude-3-5-sonnet-20241022",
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
