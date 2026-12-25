"""The pool that reads credentials: the identity role for its whole life, and nothing more."""

import pytest
from sqlalchemy.exc import DBAPIError

WHO = "SELECT current_user AS role, coalesce(current_setting('twiggy.actor_id', true), '') AS actor"


async def test_it_reads_as_the_identity_role_with_no_actor(db):
    row = await db.identity_row(WHO, {})
    assert (row.role, row.actor) == ("twiggy_identity", "")


async def test_it_cannot_read_what_identity_may_not(db):
    with pytest.raises(DBAPIError):
        await db.identity_row("SELECT count(*) FROM twiggy.carts", {})


async def test_a_failed_read_leaves_the_role_in_place(db):
    with pytest.raises(DBAPIError):
        await db.identity_row("SELECT 1 / 0", {})
    for _ in range(4):  # More reads than the pool has connections.
        assert (await db.identity_row(WHO, {})).role == "twiggy_identity"


async def test_the_main_pool_still_starts_with_no_role(db):
    async with db.engine.connect() as connection:
        row = (await connection.exec_driver_sql("SELECT current_user")).one()
    assert row[0] == db.engine.url.username.split(".")[0]
