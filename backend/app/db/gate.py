"""The single lock that serializes every writer of commerce facts (master C01)."""

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

GATE_KEY = 92733868296025  # 0x545749474759


async def gate(connection: AsyncConnection) -> None:
    """Held until the transaction ends. Waiting is bounded by the 2s lock_timeout."""
    await connection.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": GATE_KEY})
