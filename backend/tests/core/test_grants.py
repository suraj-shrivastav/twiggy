"""Each capability role can change only what its operations need (DB_SCHEMA.md matrix)."""

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.db.session import Role
from tests.support.commerce import customer, rows, signed_in

DENIED = [
    (Role.ACTOR, "UPDATE twiggy.idempotency_results SET request_digest = 'x'"),
    (Role.ACTOR, "DELETE FROM twiggy.idempotency_results"),
    (Role.CHECKOUT, "UPDATE twiggy.idempotency_results SET result = NULL"),
    (Role.IDENTITY, "UPDATE twiggy.web_sessions SET cookie_digest = 'x'"),
    (Role.IDENTITY, "UPDATE twiggy.web_sessions SET expires_at = now() + interval '1 year'"),
    (Role.CHECKOUT, "UPDATE twiggy.orders SET owner_id = owner_id"),
    (Role.CHECKOUT, "UPDATE twiggy.orders SET restaurant_id = restaurant_id"),
    (Role.CHECKOUT, "UPDATE twiggy.order_confirmations SET total_paise = 0"),
    (Role.CHECKOUT, "UPDATE twiggy.order_confirmations SET expires_at = now()"),
    (Role.CHECKOUT, "UPDATE twiggy.order_confirmations SET snapshot_digest = 'x'"),
]


@pytest.mark.parametrize(("role", "statement"), DENIED)
async def test_fixed_columns_and_records_cannot_be_changed(db, role, statement):
    me = await customer(db)
    with pytest.raises(DBAPIError, match="permission denied"):
        async with db.transaction(role, me.actor_id) as tx:
            await tx.execute(text(statement))


@pytest.mark.parametrize("table", ["web_sessions", "mcp_tokens"])
async def test_identity_can_delete_only_dead_credentials(db, owner_engine, table):
    me = await signed_in(owner_engine, await customer(db))  # One live token and session.
    async with db.transaction(Role.IDENTITY) as tx:
        await tx.execute(
            text(f"DELETE FROM twiggy.{table} WHERE actor_id = :a"), {"a": me.actor_id}
        )
    found = await rows(
        owner_engine, f"SELECT 1 FROM twiggy.{table} WHERE actor_id = :a", a=me.actor_id
    )
    assert len(found) == 1
