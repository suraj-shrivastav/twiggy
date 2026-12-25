"""One transaction: its role, its isolation, and what is left on the pool after it."""

import asyncio

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.db import session
from app.db.session import Role
from tests.core.test_rls import make_actor

STATE = text(
    "SELECT current_user, coalesce(current_setting('twiggy.actor_id', true), ''), "
    "current_setting('transaction_isolation')"
)
OPEN = text(
    "SELECT count(*) FROM pg_stat_activity "
    "WHERE usename = :user AND state LIKE 'idle in transaction%'"
)
PID = text("SELECT pg_backend_pid()")


async def left_open(db, owner_engine) -> int:
    user = db.engine.url.username.split(".")[0]
    async with owner_engine.connect() as connection:
        return (await connection.execute(OPEN, {"user": user})).scalar_one()


async def test_it_runs_as_the_role_and_actor_it_was_given(db):
    actor = await make_actor(db)
    async with db.transaction(Role.ACTOR, actor) as tx:
        assert tuple((await tx.execute(STATE)).one()) == (
            "twiggy_actor",
            str(actor),
            "read committed",
        )


async def test_a_snapshot_is_repeatable_read(db):
    async with db.transaction(Role.IDENTITY, snapshot=True) as tx:
        assert (await tx.execute(STATE)).one()[2] == "repeatable read"
    async with db.transaction(Role.IDENTITY) as tx:  # The next one is not.
        assert (await tx.execute(STATE)).one()[2] == "read committed"


async def test_what_it_wrote_is_there_after_it_and_gone_after_a_failure(db):
    kept = await make_actor(db)
    with pytest.raises(RuntimeError):
        async with db.transaction(Role.IDENTITY) as tx:
            lost = (
                await tx.execute(
                    text(
                        "INSERT INTO twiggy.actors (id, kind, expires_at) VALUES "
                        "(gen_random_uuid(), 'evaluator', now() + interval '1 day') RETURNING id"
                    )
                )
            ).scalar_one()
            raise RuntimeError("roll back")
    async with db.transaction(Role.IDENTITY) as tx:
        found = (
            (
                await tx.execute(
                    text("SELECT id FROM twiggy.actors WHERE id = ANY(:ids)"),
                    {"ids": [kept, lost]},
                )
            )
            .scalars()
            .all()
        )
    assert found == [kept]


@pytest.mark.parametrize("how", ["error", "bad statement", "cancelled"])
async def test_nothing_is_left_open_on_the_pool(db, owner_engine, how):
    async def work() -> None:
        async with db.transaction(Role.IDENTITY) as tx:
            if how == "error":
                raise RuntimeError("roll back")
            if how == "bad statement":
                await tx.execute(text("SELECT 1 / 0"))
            await asyncio.sleep(30)

    task = asyncio.create_task(work())
    if how == "cancelled":
        await asyncio.sleep(0.2)
        task.cancel()
    with pytest.raises(BaseException):  # noqa: B017, PT011  The three ways end differently.
        await task
    assert await left_open(db, owner_engine) == 0
    for _ in range(4):  # More transactions than the pool has connections.
        async with db.transaction(Role.ACTOR) as tx:
            assert (await tx.execute(STATE)).one()[0] == "twiggy_actor"


async def test_a_failed_statement_is_a_database_error(db):
    with pytest.raises(DBAPIError):
        async with db.transaction(Role.ACTOR) as tx:
            await tx.execute(text("SELECT count(*) FROM twiggy.web_sessions"))


async def test_a_savepoint_keeps_what_came_before_it(db):
    async with db.transaction(Role.IDENTITY) as tx:
        try:
            async with tx.begin_nested():
                await tx.execute(text("SELECT 1 / 0"))
        except DBAPIError:
            pass
        assert (await tx.execute(STATE)).one()[0] == "twiggy_identity"


async def both_open(db) -> set[int]:
    """Two transactions at once, so the pool holds two connections. Their backends."""

    async def one() -> int:
        async with db.transaction(Role.ACTOR) as tx:
            return (
                await tx.execute(text("SELECT pg_backend_pid() FROM pg_sleep(0.05)"))
            ).scalar_one()

    return set(await asyncio.gather(one(), one()))


async def test_work_in_sequence_stays_on_the_connection_used_last(db):
    assert len(await both_open(db)) == 2
    used = set()
    for _ in range(4):
        async with db.transaction(Role.ACTOR) as tx:
            used.add((await tx.execute(PID)).scalar_one())
    assert len(used) == 1


@pytest.fixture
async def own(database_urls, seeded):
    """A pool of its own, for a test that breaks connections."""
    database = session.Database(database_urls[1], pool_size=2)
    yield database
    await database.dispose()


async def test_a_connection_lost_while_idle_is_replaced(own, owner_engine, monkeypatch):
    lost = await both_open(own)
    monkeypatch.setattr(session, "IDLE_PING_SECONDS", 0.0)
    async with owner_engine.connect() as connection:
        await connection.execute(
            text("SELECT pg_terminate_backend(pid) FROM unnest(CAST(:pids AS int[])) AS pid"),
            {"pids": sorted(lost)},
        )
    for _ in range(3):
        async with own.transaction(Role.ACTOR) as tx:
            assert (await tx.execute(PID)).scalar_one() not in lost


async def test_an_idle_connection_is_tested_with_one_statement(own, monkeypatch):
    tested = []
    await both_open(own)
    monkeypatch.setattr(session, "IDLE_PING_SECONDS", 0.0)
    # The dialect's own test wraps its statement in a transaction: three round trips.
    monkeypatch.setattr(own.engine.sync_engine.dialect, "do_ping", tested.append)
    async with own.transaction(Role.ACTOR) as tx:
        assert (await tx.execute(STATE)).one()[0] == "twiggy_actor"
    assert tested == []


async def test_an_idle_connection_that_still_works_is_kept(own, monkeypatch):
    opened = await both_open(own)
    monkeypatch.setattr(session, "IDLE_PING_SECONDS", 0.0)
    for _ in range(3):
        async with own.transaction(Role.ACTOR) as tx:
            assert (await tx.execute(PID)).scalar_one() in opened
        assert (await own.identity_row("SELECT current_user AS role", {})).role == "twiggy_identity"


async def test_a_batch_statement_is_kept_for_the_life_of_its_connection(db):
    # The driver's own cache prepares a batch. By default it drops a statement 300 s after
    # preparing it, and the next batch pays to prepare it again. The driver offers no
    # public reading of the setting.
    async with db.engine.connect() as connection:
        driver = (await connection.get_raw_connection()).driver_connection
        assert driver._stmt_cache.get_max_lifetime() == 0  # 0 is no limit.
