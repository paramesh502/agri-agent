"""Integration test for FastAPI health endpoint."""
import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, patch


@pytest.mark.asyncio
async def test_health_endpoint():
    with patch("app.db.database.init_db", new_callable=AsyncMock):
        from app.main import app
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert data["service"] == "AgriAgent"


@pytest.mark.asyncio
async def test_chat_without_gemini_key_returns_503(monkeypatch):
    from app.core.config import get_settings
    from app.main import app

    monkeypatch.setattr(get_settings(), "gemini_api_key", "")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/api/v1/chat/", json={"session_id": "s1", "message": "hi"})
    assert resp.status_code == 503


@pytest.mark.asyncio
async def test_chat_rejects_oversized_message():
    from app.main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/chat/", json={"session_id": "s1", "message": "x" * 2001}
        )
    assert resp.status_code == 422
