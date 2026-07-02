import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_shallow_health_check_returns_ok():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/api/v1/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_deep_health_check_verifies_real_dependencies():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/api/v1/health/ready")
        assert r.status_code == 200
        body = r.json()
        assert set(body["checks"].keys()) == {"database", "redis", "vector_store"}
        # Against the real local Postgres/Redis/Chroma this test suite runs
        # against, all three must report healthy.
        assert all(check["ok"] for check in body["checks"].values())


@pytest.mark.asyncio
async def test_metrics_endpoint_returns_prometheus_format():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/metrics")
        assert r.status_code == 200
        assert "# HELP" in r.text
        assert "# TYPE" in r.text


@pytest.mark.asyncio
async def test_security_headers_present_on_responses():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/api/v1/health")
        assert r.headers.get("x-content-type-options") == "nosniff"
        assert r.headers.get("x-frame-options") == "DENY"
        assert "strict-transport-security" in r.headers
