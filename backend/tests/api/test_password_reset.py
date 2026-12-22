"""One recovery link sets one password, and old credentials die before the provider is asked."""

import asyncio

import pytest

from app.core.contracts import ErrorCode
from app.core.errors import DomainError
from app.core.supabase import AuthError
from app.core.tokens import resolve_bearer
from tests.api.test_identity import app_client  # noqa: F401
from tests.support.app import anonymous, register

NEW = {"password": "another long password"}


async def _recovering(client, email):
    """A browser that has just followed the emailed recovery link."""
    headers = await anonymous(client)
    await client.post("/api/auth/recover", json={"email": email}, headers=headers)
    await client.get(f"/api/auth/callback?code=recover-{email}")
    return {"x-csrf-token": (await client.get("/api/session")).json()["csrf_token"]}


async def _account_with_token(app, client, email):
    csrf = await register(app, client, email)
    token = (await client.post("/api/mcp-tokens", headers=csrf, json={})).json()["token"]
    client.cookies.clear()
    return token, await _recovering(client, email)


def _provider(app, monkeypatch, outcome=None):
    """Replace the password change. Records calls, then succeeds or raises `outcome`."""
    calls = []

    async def update_password(access_token, password):
        calls.append(password)
        await asyncio.sleep(0.05)
        if outcome and len(calls) == 1:
            raise outcome

    monkeypatch.setattr(app.state.auth_provider, "update_password", update_password)
    return calls


async def _is_live(app, token):
    try:
        await resolve_bearer(app.state.db, app.state.secrets, token)
    except DomainError:
        return False
    return True


async def test_two_resets_at_once_change_the_password_once(app_client, monkeypatch):  # noqa: F811
    app, client = app_client
    _, csrf = await _account_with_token(app, client, "twice@example.test")
    calls = _provider(app, monkeypatch)
    responses = await asyncio.gather(
        *[client.post("/api/auth/reset", json=NEW, headers=csrf) for _ in range(2)]
    )
    assert sorted(r.status_code for r in responses) == [204, 401]
    assert len(calls) == 1


async def test_an_unknown_outcome_leaves_no_old_credential_usable(app_client, monkeypatch):  # noqa: F811
    app, client = app_client
    token, csrf = await _account_with_token(app, client, "timeout@example.test")
    _provider(app, monkeypatch, DomainError(ErrorCode.TEMPORARILY_UNAVAILABLE))
    response = await client.post("/api/auth/reset", json=NEW, headers=csrf)
    assert response.status_code == 503
    assert not await _is_live(app, token)
    assert (await client.get("/api/session")).json()["authenticated"] is False


@pytest.mark.parametrize(
    "refusal", [AuthError("weak password"), DomainError(ErrorCode.RATE_LIMITED)]
)
async def test_a_refused_password_can_be_tried_again(app_client, monkeypatch, refusal):  # noqa: F811
    app, client = app_client
    email = f"{type(refusal).__name__.lower()}@example.test"
    token, csrf = await _account_with_token(app, client, email)
    _provider(app, monkeypatch, refusal)
    first = await client.post("/api/auth/reset", json=NEW, headers=csrf)
    assert first.status_code in (422, 429)
    assert not await _is_live(app, token)
    assert (await client.post("/api/auth/reset", json=NEW, headers=csrf)).status_code == 204
