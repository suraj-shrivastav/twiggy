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
REPLAY_BATCH = 500
INTERVAL_SECONDS = 15
CLEANUP_EVERY = 40  # about ten minutes


async def advance_due_orders(
    db: Database, clock: Callable[[], datetime], timeline: orders.Timeline
) -> int:
    """Safe to run concurrently and after a restart: the gate makes each step happen once.

    One transaction per order, so the batch never holds the gate for long.
    """
    due = "next_action_at <= :now AND status NOT IN ('DELIVERED','CANCELLED')"
    now = clock()
    async with db.transaction(Role.WORKER) as tx:
        found = await tx.execute(
            text(
                f"SELECT id, owner_id FROM twiggy.orders WHERE {due} "  # noqa: S608
                "ORDER BY next_action_at, id LIMIT :n"
            ),
            {"now": now, "n": BATCH},
        )
        targets = [(row.id, row.owner_id) for row in found]
    advanced = 0
    for order_id, owner_id in targets:
        async with db.transaction(Role.WORKER) as tx:
            await gate(tx, owner_id)
            row = (
                await tx.execute(
                    text(f"SELECT * FROM twiggy.orders WHERE id = :o AND {due}"),  # noqa: S608
                    {"o": order_id, "now": now},
                )
            ).first()
            if row is not None:
                await orders.reconcile(tx, row, timeline, now)
                advanced += 1
    return advanced


async def clear_expired_replays(db: Database) -> None:
    """Erase sealed results past their window, keeping key and fingerprint as a tombstone."""
    async with db.transaction(Role.WORKER) as tx:
        await tx.execute(
            text(
                "UPDATE twiggy.idempotency_results SET result = NULL WHERE ctid IN ("
                " SELECT ctid FROM twiggy.idempotency_results "
                " WHERE expires_at <= now() AND result IS NOT NULL LIMIT :n)"
            ),
            {"n": REPLAY_BATCH},
        )


async def run(db: Database, clock: Callable[[], datetime], timeline: orders.Timeline) -> None:
    tick = 0
    while True:
        try:
            await advance_due_orders(db, clock, timeline)
            if tick % CLEANUP_EVERY == 0:
                await cleanup_expired(db)
                await clear_expired_replays(db)
        except Exception as error:  # A database blip must not end the loop.
            event("job_failed", error_code=type(error).__name__)
        tick += 1
        await asyncio.sleep(INTERVAL_SECONDS)
