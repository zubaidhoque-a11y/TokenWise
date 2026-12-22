import logging
import pytest
from unittest.mock import AsyncMock, MagicMock
from httpx import ASGITransport, AsyncClient
from app.main import app
from app.core.database import get_db


@pytest.mark.asyncio
async def test_health_endpoint():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "version" in data


@pytest.mark.asyncio
async def test_health_database_connected():
    mock_session = AsyncMock(spec=MagicMock)
    mock_session.execute = AsyncMock(return_value=MagicMock())
    app.dependency_overrides[get_db] = lambda: mock_session

    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/api/v1/health/database")
        assert response.status_code == 200
        assert response.json() == {"status": "ok", "database": "connected"}
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.mark.asyncio
async def test_health_database_disconnected():
    mock_session = AsyncMock(spec=MagicMock)
    mock_session.execute = AsyncMock(side_effect=Exception("connection failed"))
    app.dependency_overrides[get_db] = lambda: mock_session

    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/api/v1/health/database")
        assert response.status_code == 503
        data = response.json()
        assert "detail" in data
        assert "Database connection unavailable" in data["detail"]
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.mark.asyncio
async def test_health_database_logs_diagnostic_on_failure(caplog):
    mock_session = AsyncMock(spec=MagicMock)
    mock_session.execute = AsyncMock(
        side_effect=Exception("connection failed: ssl required")
    )
    app.dependency_overrides[get_db] = lambda: mock_session

    try:
        caplog.set_level(logging.ERROR)
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/api/v1/health/database")
        assert response.status_code == 503

        # Verify diagnostic logging occurred
        assert any(
            "Database health check failed" in record.message
            for record in caplog.records
        ), "Expected diagnostic log entry for database health check failure"

        # Verify exception type is logged
        assert any(
            "Exception" in record.message for record in caplog.records
        ), "Expected exception type in log message"
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.mark.asyncio
async def test_health_database_logs_sanitized_secrets(caplog):
    """Verify that connection strings and credentials are not exposed in logs."""
    mock_session = AsyncMock(spec=MagicMock)
    # Simulate an exception that contains a connection string with credentials
    mock_session.execute = AsyncMock(
        side_effect=Exception(
            "failed to connect to postgresql+asyncpg://user:secret-password@db.supabase.co:5432/postgres"
        )
    )
    app.dependency_overrides[get_db] = lambda: mock_session

    try:
        caplog.set_level(logging.ERROR)
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/api/v1/health/database")
        assert response.status_code == 503

        # Collect all log messages
        all_log_messages = " ".join(record.message for record in caplog.records)

        # Verify no full connection string is leaked
        assert "postgresql+asyncpg" not in all_log_messages, (
            "Connection string should be redacted in logs"
        )
        assert "secret-password" not in all_log_messages, (
            "Password should be redacted in logs"
        )
        assert "db.supabase.co" not in all_log_messages, (
            "Database host should be redacted in logs"
        )
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.mark.asyncio
async def test_health_database_logs_redacts_plain_hostname(caplog):
    """Verify plain hostnames outside URLs are redacted."""
    mock_session = AsyncMock(spec=MagicMock)
    mock_session.execute = AsyncMock(
        side_effect=Exception("connection to server at \"db.cluster.region.rds.amazonaws.com\", port 5432 failed")
    )
    app.dependency_overrides[get_db] = lambda: mock_session

    try:
        caplog.set_level(logging.ERROR)
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/api/v1/health/database")
        assert response.status_code == 503

        all_log_messages = " ".join(record.message for record in caplog.records)

        assert "db.cluster.region.rds.amazonaws.com" not in all_log_messages, (
            "Plain hostname should be redacted in logs"
        )
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.mark.asyncio
async def test_health_database_logs_redacts_ipv4_address(caplog):
    """Verify standalone IPv4 addresses are redacted."""
    mock_session = AsyncMock(spec=MagicMock)
    mock_session.execute = AsyncMock(
        side_effect=Exception("connect to 10.0.0.42:5432 failed: timeout")
    )
    app.dependency_overrides[get_db] = lambda: mock_session

    try:
        caplog.set_level(logging.ERROR)
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/api/v1/health/database")
        assert response.status_code == 503

        all_log_messages = " ".join(record.message for record in caplog.records)

        assert "10.0.0.42" not in all_log_messages, (
            "IPv4 address should be redacted in logs"
        )
    finally:
        app.dependency_overrides.pop(get_db, None)