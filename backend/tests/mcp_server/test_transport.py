"""Streamable HTTP at exactly /mcp: authentication, Origin and both protocol modes."""

import pytest

from app.core.tokens import issue_delegated
from tests.mcp_server.support import (
    MODES,
    bearer,
    evaluator,
    initialize,
    mcp_client,
    serving,
    wire,
)
from tests.support.commerce import customer, signed_in

ACCEPT = {"accept": "application/json, text/event-stream"}


@pytest.fixture
def served(database_urls, seeded, owner_engine):
    """Entered inside each test: the MCP lifespan must start and stop in one task."""
    return lambda: serving(database_urls[1], owner_engine)


async def post(app, headers, path="/mcp"):
    async with wire(app, ACCEPT | headers) as http:
        return await http.post(path, json=initialize())


@pytest.mark.parametrize("mode", MODES)
async def test_an_evaluator_bearer_discovers_the_server_in_both_modes(served, mode):
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http), mode) as client:
            assert (await client.list_tools()).tools is not None
            assert client.server_info.name == "twiggy-genie"
            expected = "2026-07-28" if mode == "auto" else "2025-11-25"
            assert client.protocol_version == expected


@pytest.mark.parametrize("headers", [{}, {"authorization": "Bearer tg_unknown"}])
async def test_no_call_is_served_without_a_live_bearer(served, headers):
    async with served() as (app, _):
        response = await post(app, headers)

        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"
        assert response.json()["error"]["code"] == "UNAUTHENTICATED"


async def test_a_delegated_bearer_stops_working_when_its_session_ends(served, db, owner_engine):
    async with served() as (app, _):
        web = await signed_in(owner_engine, await customer(db))
        token = await issue_delegated(db, app.state.secrets, web, 600)
        assert (await post(app, bearer(token))).status_code == 200

        async with owner_engine.begin() as connection:
            from sqlalchemy import text

            await connection.execute(
                text("UPDATE twiggy.web_sessions SET revoked_at = now() WHERE id = :s"),
                {"s": web.session_id},
            )

        assert (await post(app, bearer(token))).status_code == 401


async def test_the_endpoint_answers_without_a_redirect(served):
    async with served() as (app, http):
        response = await post(app, bearer(await evaluator(http)))

        assert response.status_code == 200
        assert response.json()["result"]["serverInfo"]["name"] == "twiggy-genie"
        assert "mcp-session-id" not in response.headers


@pytest.mark.parametrize(
    "origin, status",
    [("http://localhost:3000", 200), ("https://evil.example", 403)],
)
async def test_a_supplied_origin_must_be_allowed(served, origin, status):
    async with served() as (app, http):
        headers = bearer(await evaluator(http)) | {"origin": origin}

        assert (await post(app, headers)).status_code == status


async def test_an_expired_bearer_is_refused(served, owner_engine):
    async with served() as (app, http):
        token = await evaluator(http)
        async with owner_engine.begin() as connection:
            from sqlalchemy import text

            await connection.execute(
                text(
                    "UPDATE twiggy.mcp_tokens SET expires_at = now() WHERE id = "
                    "(SELECT id FROM twiggy.mcp_tokens ORDER BY created_at DESC LIMIT 1)"
                )
            )
        assert (await post(app, bearer(token))).status_code == 401


async def test_malformed_modern_metadata_is_a_client_error(served):
    async with served() as (app, http):
        headers = bearer(await evaluator(http)) | {"mcp-protocol-version": "2026-07-28"}
        async with wire(app, ACCEPT | headers) as client:
            response = await client.post(
                "/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
            )

    assert 400 <= response.status_code < 500
    assert "tools" not in response.text
