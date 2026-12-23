"""Transactions bound to one capability role and one verified actor.

The login role has no privileges of its own. Every transaction assumes exactly one
capability role and sets the actor locally, so nothing survives commit or rollback.
"""

import uuid
from collections.abc import AsyncIterator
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


async def assume(connection: AsyncConnection, role: Role, actor_id: uuid.UUID | None) -> None:
    """Switch role and actor for the rest of the current transaction only.

    One statement, because every round trip to a hosted database is felt by the customer.
    The settings are transaction-local, the same as SET LOCAL.
    """
    await connection.execute(
        text(
            "SELECT set_config('lock_timeout', '2s', true), set_config('role', :role, true), "
            "set_config('twiggy.actor_id', :actor, true)"
        ),
        {"role": Role(role).value, "actor": str(actor_id) if actor_id else ""},
    )


IDLE_PING_SECONDS = 30.0


def _ping_after_idle(engine: Engine) -> None:
    """Test a connection only if it sat unused, so a busy pool pays no extra round trips."""

    @event.listens_for(engine, "checkin")
    def returned(connection: Any, record: Any) -> None:
        record.info["idle_since"] = monotonic()

    @event.listens_for(engine, "checkout")
    def taken(connection: Any, record: Any, proxy: Any) -> None:
        since = record.info.get("idle_since")
        if since is None or monotonic() - since < IDLE_PING_SECONDS:
            return
        try:
            engine.dialect.do_ping(connection)
        except Exception as error:
            raise exc.DisconnectionError() from error  # The pool reconnects and retries.


class Database:
    def __init__(self, url: str, pool_size: int = 10) -> None:
        # No overflow: a connection opened for one burst and closed after it costs a new
        # TLS and login exchange each time. The ceiling is the same ten as before.
        self.engine = create_async_engine(
            url,
            pool_size=pool_size,
            max_overflow=0,
            hide_parameters=True,
        )
        _ping_after_idle(self.engine.sync_engine)

    @asynccontextmanager
    async def transaction(
        self, role: Role, actor_id: uuid.UUID | None = None, snapshot: bool = False
    ) -> AsyncIterator[AsyncConnection]:
        """`snapshot` makes every statement see one moment, for reads that span several."""
        async with self.engine.connect() as connection:
            if snapshot:
                await connection.execution_options(isolation_level="REPEATABLE READ")
            async with connection.begin():
                await assume(connection, role, actor_id)
                yield connection

    async def dispose(self) -> None:
        await self.engine.dispose()
