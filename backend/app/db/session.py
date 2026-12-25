"""Transactions bound to one capability role and one verified actor.

The login role has no privileges of its own. Every transaction assumes exactly one
capability role and sets the actor locally, so nothing survives commit or rollback.
One small pool is the exception: its connections hold the identity role and are used
only by `identity_row`, to read a credential.

Both rest on one server session per connection, as the driver's prepared statements do.
"""

import asyncio
import uuid
from collections.abc import AsyncIterator, Callable, Coroutine
from contextlib import asynccontextmanager
from enum import StrEnum
from time import monotonic
from typing import Any

from sqlalchemy import Engine, event, exc, text
from sqlalchemy.ext.asyncio import AsyncConnection, create_async_engine


class Role(StrEnum):
    ACTOR = "twiggy_actor"
    IDENTITY = "twiggy_identity"
    LIMITER = "twiggy_limiter"
    CHECKOUT = "twiggy_checkout"
    WORKER = "twiggy_worker"


def _settings(role: str, actor: str, local: bool) -> str:
    """The one statement that sets who a connection works as: lock timeout, role, actor.

    `role` and `actor` are SQL: a quoted literal or a parameter. `local` ends the
    settings with the transaction, the same as SET LOCAL.
    """
    scope = "true" if local else "false"
    return (
        f"SELECT set_config('lock_timeout', '2s', {scope}), set_config('role', {role}, {scope}), "
        f"set_config('twiggy.actor_id', {actor}, {scope})"
    )


def _literal(role: Role, actor_id: uuid.UUID | None) -> tuple[str, str]:
    """Role and actor as quoted literals, for a message that takes no parameters.

    The role is a member of Role and the actor is a UUID, so neither can carry SQL.
    """
    actor = str(uuid.UUID(str(actor_id))) if actor_id else ""
    return f"'{Role(role).value}'", f"'{actor}'"


async def assume(connection: AsyncConnection, role: Role, actor_id: uuid.UUID | None) -> None:
    """Switch role and actor for the rest of the current transaction only.

    One statement, because every round trip to a hosted database is felt by the customer.
    """
    await connection.execute(
        text(_settings(":role", ":actor", local=True)),
        {"role": Role(role).value, "actor": str(actor_id) if actor_id else ""},
    )


IDLE_PING_SECONDS = 30.0


def _ping_after_idle(engine: Engine) -> Callable[[], None]:
    """Test a connection only if it sat unused, so a busy pool pays no extra round trips.

    Returns a function for when a connection was found lost: its neighbours may be lost
    too, so each one that was in the pool then is tested at its next use, whatever its age.
    """
    doubted = 0.0

    @event.listens_for(engine, "checkin")
    def returned(connection: Any, record: Any) -> None:
        record.info["idle_since"] = monotonic()

    @event.listens_for(engine, "checkout")
    def taken(connection: Any, record: Any, proxy: Any) -> None:
        since = record.info.get("idle_since")
        if since is None or (monotonic() - since < IDLE_PING_SECONDS and since > doubted):
            return
        try:
            # One message. The dialect's own test prepares its statement inside a
            # transaction, which is three round trips or more.
            connection.run_async(lambda driver: driver.execute("SELECT 1"))
        except Exception as error:
            raise exc.DisconnectionError() from error  # The pool reconnects and retries.

    def doubt() -> None:
        nonlocal doubted
        doubted = monotonic()

    return doubt


def _hold_role(engine: Engine, role: Role) -> None:
    """Give every connection of this pool one role for its whole life.

    Set at connect, outside any transaction, so no rollback undoes it.
    """
    held = _settings(*_literal(role, None), local=False)

    @event.listens_for(engine, "connect")
    def connected(connection: Any, record: Any) -> None:
        connection.run_async(lambda driver: driver.execute(held))


def _opening(role: Role, actor_id: uuid.UUID | None, snapshot: bool) -> str:
    """BEGIN and the role switch as one message: one round trip, not two."""
    level = "REPEATABLE READ" if snapshot else "READ COMMITTED"
    return f"BEGIN ISOLATION LEVEL {level}; {_settings(*_literal(role, actor_id), local=True)}"


async def _send(driver: Any, word: str, message: str = "") -> None:
    """One message straight to the driver. A failure is a database error like any other."""
    try:
        await driver.execute(message or word)
    except Exception as error:
        raise exc.DBAPIError(word, None, error, hide_parameters=True) from error


async def _end(connection: AsyncConnection, driver: Any, word: str) -> None:
    """COMMIT or ROLLBACK. A connection that cannot end its transaction is thrown away."""
    try:
        await _send(driver, word)
    except exc.DBAPIError:
        await connection.invalidate()
        if word == "COMMIT":
            raise


async def _settled(ending: Coroutine[Any, Any, None]) -> None:
    """Run `ending` to its end, however often the waiting task is cancelled meanwhile.

    A connection must not go back to the pool while its COMMIT or ROLLBACK is in flight:
    the next request on it would join a transaction that is not its own. A cancellation
    that arrived while waiting is raised once the ending is over.
    """
    task = asyncio.ensure_future(ending)
    cancelled = False
    while not task.done():
        try:
            await asyncio.shield(task)
        except asyncio.CancelledError:
            cancelled = True
    task.result()
    if cancelled:
        raise asyncio.CancelledError


class Database:
    def __init__(self, url: str, pool_size: int = 10, readers: int = 2) -> None:
        # No overflow: a connection opened for one burst and closed after it costs a new
        # TLS and login exchange each time. Last in, first out: work in sequence stays on
        # one connection, which is then never idle long enough to need its test.
        self.engine = create_async_engine(
            url,
            pool_size=pool_size,
            max_overflow=0,
            pool_use_lifo=True,
            hide_parameters=True,
            # A batch is prepared by the driver's own cache, which by default drops a
            # statement 300 s after preparing it. 0 keeps it for the connection's life,
            # as single statements are kept.
            connect_args={"max_cached_statement_lifetime": 0},
        )
        self._doubt = _ping_after_idle(self.engine.sync_engine)
        # Credentials are read on every request. These connections hold the identity role,
        # so that read is one statement with no transaction and no role switch around it.
        self.identity = create_async_engine(
            url,
            pool_size=readers,
            max_overflow=0,
            pool_use_lifo=True,
            hide_parameters=True,
            isolation_level="AUTOCOMMIT",
        )
        _hold_role(self.identity.sync_engine, Role.IDENTITY)
        _ping_after_idle(self.identity.sync_engine)

    async def identity_row(self, statement: str, values: dict[str, Any]) -> Any:
        """The first row of one read as the identity role, in one round trip."""
        async with self.identity.connect() as connection:
            return (await connection.execute(text(statement), values)).first()

    @asynccontextmanager
    async def transaction(
        self, role: Role, actor_id: uuid.UUID | None = None, snapshot: bool = False
    ) -> AsyncIterator[AsyncConnection]:
        """`snapshot` makes every statement see one moment, for reads that span several."""
        async with self.engine.connect() as connection:
            # This code starts and ends the transaction, so that the start and the role
            # switch go as one message. The driver is told to start nothing itself.
            await connection.execution_options(isolation_level="AUTOCOMMIT")
            driver: Any = (await connection.get_raw_connection()).driver_connection
            try:
                try:
                    await _send(driver, "BEGIN", _opening(role, actor_id, snapshot))
                    yield connection
                except BaseException:
                    await _settled(_end(connection, driver, "ROLLBACK"))
                    raise
                await _settled(_end(connection, driver, "COMMIT"))
            finally:
                # These messages do not pass through the pool's own handling of a lost
                # connection, which puts the rest of the pool to the test.
                if driver.is_closed():
                    self._doubt()

    async def dispose(self) -> None:
        await self.engine.dispose()
        await self.identity.dispose()
