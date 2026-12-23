"""One browser, several requests at once, one refresh token that works only once."""

import asyncio

from app.core.auth import SESSION_COOKIE, load_session, revoke_session
from app.core.crypto import digest
from tests.api.test_identity import app_client  # noqa: F401
from tests.support.app import register
from tests.support.commerce import rows


async def _about_to_expire(app, client):
    app.state.auth_provider.expires_in = 30
    await register(app, client)
    app.state.auth_provider.expires_in = 3600
    app.state.auth_provider.refreshes = 0
    app.state.auth_provider.refresh_started.clear()
    return client.cookies[SESSION_COOKIE]


async def test_simultaneous_requests_refresh_once_and_stay_signed_in(app_client):  # noqa: F811
    app, client = app_client
    cookie = await _about_to_expire(app, client)
    first, second = await asyncio.gather(load_session(app, cookie), load_session(app, cookie))
    assert first and second and first.access_token == second.access_token
    assert app.state.auth_provider.refreshes == 1
    assert await load_session(app, cookie)


async def test_a_logout_during_a_refresh_stays_signed_out(app_client, owner_engine):  # noqa: F811
    app, client = app_client
    cookie = await _about_to_expire(app, client)
    refreshing = asyncio.create_task(load_session(app, cookie))
    await app.state.auth_provider.refresh_started.wait()
    found = await rows(
        owner_engine,
        "SELECT id, actor_id FROM twiggy.web_sessions WHERE cookie_digest = :d",
        d=digest(app.state.secrets.session, cookie),
    )
    await revoke_session(app.state.db, found[0].actor_id, found[0].id)
    assert await refreshing is None
    assert await load_session(app, cookie) is None
