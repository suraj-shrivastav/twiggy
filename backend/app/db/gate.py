"""Write ordering: every writer shares the catalogue lock and holds its customer's lock."""

import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

GATE_KEY = 92733868296025  # Catalogue import takes this exclusively.


async def gate(connection: AsyncConnection, actor_id: uuid.UUID | None = None) -> None:
    """Held until the transaction ends. Waiting is bounded by the 2s lock_timeout."""
    if actor_id is None:  # A new actor: nothing of theirs can be contended yet.
        await connection.execute(text("SELECT pg_advisory_xact_lock_shared(:g)"), {"g": GATE_KEY})
        return
    await connection.execute(
        text("SELECT pg_advisory_xact_lock_shared(:g), pg_advisory_xact_lock(1, hashtext(:a))"),
        {"g": GATE_KEY, "a": str(actor_id)},
    )
