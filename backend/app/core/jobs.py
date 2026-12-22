"""In-process background work: advance due simulated orders and drop dead credentials."""

import asyncio
from collections.abc import Callable
from datetime import datetime

from sqlalchemy import text

from app.commerce import orders
from app.core.telemetry import event
from app.core.tokens import cleanup_expired
from app.db.gate import gate
from app.db.session import Database, Role

BATCH = 50
INTERVAL_SECONDS = 15
CLEANUP_EVERY = 40  # about ten minutes


async def advance_due_orders(
    db: Database, clock: Callable[[], datetime], timeline: orders.Timeline
) -> int:
    """Safe to run concurrently and after a restart: the gate makes each step happen once."""
    async with db.transaction(Role.WORKER) as tx:
        await gate(tx)
        now = clock()
        due = (
            await tx.execute(
                text(
                    "SELECT * FROM twiggy.orders WHERE next_action_at <= :now "
                    "AND status NOT IN ('DELIVERED','CANCELLED') "
                    "ORDER BY next_action_at, id LIMIT :n"
                ),
                {"now": now, "n": BATCH},
            )
        ).all()
        for row in due:
            await orders.reconcile(tx, row, timeline, now)
    return len(due)


async def run(db: Database, clock: Callable[[], datetime], timeline: orders.Timeline) -> None:
    tick = 0
    while True:
        try:
            await advance_due_orders(db, clock, timeline)
            if tick % CLEANUP_EVERY == 0:
                await cleanup_expired(db)
        except Exception as error:  # A database blip must not end the loop.
            event("job_failed", error_code=type(error).__name__)
        tick += 1
        await asyncio.sleep(INTERVAL_SECONDS)
