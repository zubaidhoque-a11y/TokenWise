import logging
import socket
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


@pytest.mark.asyncio
async def test_dns_diagnostic_unauthorized(monkeypatch):
    """Verify DNS diagnostic rejects requests without a valid secret."""
    import app.api.v1.health as health_module

    monkeypatch.setattr(health_module, "_DIAGNOSTIC_SECRET", "test-secret-123")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # No secret provided
        response = await ac.get("/api/v1/diagnostics/dns")
        assert response.status_code == 401

        # Wrong secret provided
        response = await ac.get("/api/v1/diagnostics/dns?secret=wrong-secret")
        assert response.status_code == 401


@pytest.mark.asyncio
async def test_dns_diagnostic_success(monkeypatch):
    """Verify DNS diagnostic returns ok when hostname resolves."""
    import app.api.v1.health as health_module

    monkeypatch.setattr(health_module, "_DIAGNOSTIC_SECRET", "test-secret-123")
    monkeypatch.setattr(
        health_module.settings, "DATABASE_URL", "postgresql+asyncpg://user:pass@db.supabase.co:5432/postgres"
    )
    monkeypatch.setattr(socket, "getaddrinfo", lambda host, port: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (host, port))])

    app.dependency_overrides[get_db] = lambda: None

    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/api/v1/diagnostics/dns?secret=test-secret-123")
        assert response.status_code == 200
        data = response.json()
        assert data["hostname"] == "db.supabase.co"
        assert data["status"] == "ok"
        assert data["error_category"] is None
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.mark.asyncio
async def test_dns_diagnostic_dns_failure(monkeypatch):
    """Verify DNS diagnostic returns dns_resolution_failed when hostname does not resolve."""
    import app.api.v1.health as health_module

    monkeypatch.setattr(health_module, "_DIAGNOSTIC_SECRET", "test-secret-123")
    monkeypatch.setattr(
        health_module.settings, "DATABASE_URL", "postgresql+asyncpg://user:pass@nonexistent.invalid.host:5432/postgres"
    )
    monkeypatch.setattr(socket, "getaddrinfo", lambda host, port: (_ for _ in ()).throw(socket.gaierror("Name or service not known")))

    app.dependency_overrides[get_db] = lambda: None

    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/api/v1/diagnostics/dns?secret=test-secret-123")
        assert response.status_code == 200
        data = response.json()
        assert data["hostname"] == "nonexistent.invalid.host"
        assert data["status"] == "error"
        assert data["error_category"] == "dns_resolution_failed"
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.mark.asyncio
async def test_dns_diagnostic_parse_error(monkeypatch):
    """Verify DNS diagnostic returns parse_error when DATABASE_URL is malformed."""
    import app.api.v1.health as health_module

    monkeypatch.setattr(health_module, "_DIAGNOSTIC_SECRET", "test-secret-123")
    monkeypatch.setattr(health_module.settings, "DATABASE_URL", "not-a-valid-url")

    app.dependency_overrides[get_db] = lambda: None

    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/api/v1/diagnostics/dns?secret=test-secret-123")
        assert response.status_code == 200
        data = response.json()
        assert data["hostname"] is None
        assert data["status"] == "error"
        assert data["error_category"] == "parse_error"
    finally:
        app.dependency_overrides.pop(get_db, None)