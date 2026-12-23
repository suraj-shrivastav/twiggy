"""A credential is judged at the moment the gate is won, not when the request began."""

import asyncio

import pytest
from sqlalchemy import text

from app.core.contracts import UpdateCartInput
from app.core.crypto import Secrets
from app.core.errors import DomainError
from app.core.tokens import issue_delegated, issue_external, resolve_bearer, revoke_external
from app.db.gate import GATE_KEY
from tests.support.app import settings_for
from tests.support.commerce import commerce, customer, rows, signed_in

EXPIRE = {
    "bearer": "UPDATE twiggy.mcp_tokens SET expires_at = {soon} WHERE actor_id = :a",
    "actor": "UPDATE twiggy.actors SET expires_at = {soon} WHERE id = :a",
    "session": "UPDATE twiggy.web_sessions SET expires_at = {soon} WHERE actor_id = :a",
}


@pytest.mark.parametrize("credential", sorted(EXPIRE))
async def test_a_credential_that_expires_while_waiting_writes_nothing(db, owner_engine, credential):
    shop, me = commerce(db), await customer(db)
    if credential == "session":
        me = await signed_in(owner_engine, me)
    soon = "clock_timestamp() + interval '300 milliseconds'"
    async with owner_engine.connect() as holder:
        await holder.execute(text("SELECT pg_advisory_xact_lock(:k)"), {"k": GATE_KEY})
        async with owner_engine.begin() as connection:
            await connection.execute(text(EXPIRE[credential].format(soon=soon)), {"a": me.actor_id})
        empty = UpdateCartInput(items=[], expected_cart_version=1)
        waiting = asyncio.create_task(shop.update_cart(me, empty))
        await asyncio.sleep(0.8)
        await holder.rollback()
    with pytest.raises(DomainError) as refused:
        await waiting
    assert refused.value.code == "UNAUTHENTICATED"


async def test_a_signed_out_session_cannot_revoke_tokens(db, owner_engine):
    me = await signed_in(owner_engine, await customer(db))
    secrets = Secrets.from_settings(settings_for("postgresql+asyncpg://unused@localhost/unused"))
    token_id, _, _ = await issue_external(db, secrets, me, 600)
    async with owner_engine.begin() as connection:
        await connection.execute(
            text("UPDATE twiggy.web_sessions SET revoked_at = now() WHERE id = :s"),
            {"s": me.session_id},
        )
    with pytest.raises(DomainError) as refused:
        await revoke_external(db, me, token_id)
    assert refused.value.code == "UNAUTHENTICATED"
    found = await rows(
        owner_engine, "SELECT revoked_at FROM twiggy.mcp_tokens WHERE id = :t", t=token_id
    )
    assert found[0].revoked_at is None


async def test_a_bearer_cannot_issue_or_revoke_tokens(db, owner_engine):
    bearer = await customer(db)
    secrets = Secrets.from_settings(settings_for("postgresql+asyncpg://unused@localhost/unused"))
    web = await signed_in(owner_engine, bearer)
    token_id, raw, _ = await issue_external(db, secrets, web, 600)
    external = await resolve_bearer(db, secrets, raw)
    delegated = await resolve_bearer(db, secrets, await issue_delegated(db, secrets, web, 600))
    before = await rows(owner_engine, "SELECT count(*) AS n FROM twiggy.mcp_tokens")
    for principal in (bearer, external, delegated):
        for attempt in (
            issue_external(db, secrets, principal, 600),
            issue_delegated(db, secrets, principal, 600),
            revoke_external(db, principal, token_id),
        ):
            with pytest.raises(DomainError) as refused:
                await attempt
            assert refused.value.code == "UNAUTHENTICATED"
    assert await rows(owner_engine, "SELECT count(*) AS n FROM twiggy.mcp_tokens") == before
