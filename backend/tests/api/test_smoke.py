import json

import httpx
import pytest

from app.core.settings import Settings
from app.main import create_app


def make_settings(**overrides):
    return Settings(_env_file=None, **overrides)


def client_for(app):
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


async def test_liveness_needs_no_database_or_ai_keys():
    async with client_for(create_app(make_settings())) as client:
        response = await client.get("/api/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["x-trace-id"]


async def test_readiness_fails_closed_without_a_database():
    async with client_for(create_app(make_settings())) as client:
        response = await client.get("/api/health/ready")
    assert response.status_code == 503
    assert response.json()["checks"]["database"] == "not_configured"


async def test_smoke_stream_is_absent_unless_enabled():
    async with client_for(create_app(make_settings())) as client:
        assert (await client.get("/api/smoke/stream")).status_code == 404


async def test_smoke_stream_emits_numbered_timestamped_events_with_the_trace():
    app = create_app(make_settings(enable_sse_smoke=True))
    async with client_for(app) as client:
        response = await client.get(
            "/api/smoke/stream", params={"events": 3, "interval_seconds": 0}
        )
    assert response.headers["content-type"].startswith("text/event-stream")
    frames = [f for f in response.text.split("\n\n") if f.startswith("id:")]
    data = [json.loads(f.split("data: ", 1)[1]) for f in frames]
    assert [d["seq"] for d in data] == [1, 2, 3]
    assert {d["trace_id"] for d in data} == {response.headers["x-trace-id"]}
    assert all(d["at"].endswith("+00:00") for d in data)


@pytest.mark.parametrize("incoming", ["x" * 200, "bad id\n", ""])
async def test_untrusted_trace_header_is_replaced(incoming):
    async with client_for(create_app(make_settings())) as client:
        try:
            response = await client.get("/api/health/live", headers={"x-trace-id": incoming})
        except httpx.LocalProtocolError:
            return
    assert response.headers["x-trace-id"] != incoming


@pytest.mark.parametrize("field", ["llm_api_key", "embedding_api_key"])
def test_ai_keys_are_optional(field):
    assert getattr(make_settings(), field) is None
