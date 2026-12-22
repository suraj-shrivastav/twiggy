"""A provider refusal is diagnosable from logs without recording who was refused."""

import io
import logging

import httpx
import pytest

from app.core.supabase import AuthError, SupabaseAuth
from app.core.telemetry import JsonFormatter


@pytest.mark.parametrize(
    "body, logged",
    [
        ({"error_code": "email_address_not_authorized", "msg": "a@b.test"}, True),
        ({"error_code": "not safe: a@b.test"}, False),
    ],
)
async def test_refusals_log_only_the_provider_code(monkeypatch, body, logged):
    real = httpx.AsyncClient
    transport = httpx.MockTransport(lambda request: httpx.Response(400, json=body))
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: real(transport=transport, **kw))
    log = io.StringIO()
    handler = logging.StreamHandler(log)
    handler.setFormatter(JsonFormatter())
    logger = logging.getLogger("twiggy")
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    try:
        with pytest.raises(AuthError):
            await SupabaseAuth("https://p.test", "k").signup("a@b.test", "pw", "https://r", "c")
    finally:
        logger.removeHandler(handler)
    assert "auth_provider_refused" in log.getvalue()
    assert ("email_address_not_authorized" in log.getvalue()) is logged
    assert "a@b.test" not in log.getvalue()
