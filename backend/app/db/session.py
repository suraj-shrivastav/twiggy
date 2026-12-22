"""Transactions bound to one capability role and one verified actor.

The login role has no privileges of its own. Every transaction assumes exactly one
capability role and sets the actor locally, so nothing survives commit or rollback.
"""

import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from enum import StrEnum

from sqlalchemy import text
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


class Database:
    def __init__(self, url: str, pool_size: int = 5) -> None:
        self.engine = create_async_engine(
            url,
            pool_size=pool_size,
            max_overflow=pool_size,
            pool_pre_ping=True,
            hide_parameters=True,
        )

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
