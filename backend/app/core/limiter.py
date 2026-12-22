"""Rolling-window admission for the public token endpoint, shared by all instances."""

from math import ceil

from sqlalchemy import text

from app.core.contracts import ErrorCode
from app.core.errors import DomainError
from app.db.session import Database, Role


async def admit(db: Database, source_key: str, per_minute: int, per_hour: int) -> None:
    """Record the attempt, or raise RATE_LIMITED with the seconds until a slot frees."""
    async with db.transaction(Role.LIMITER) as tx:
        await tx.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"), {"k": source_key}
        )
        await tx.execute(
            text(
                "DELETE FROM twiggy.eval_rate_hits "
                "WHERE source_key = :k AND occurred_at <= clock_timestamp() - interval '1 hour'"
            ),
            {"k": source_key},
        )
        retry_after = 0.0
        for window, limit in ((60, per_minute), (3600, per_hour)):
            # The slot frees when the limit-th newest attempt leaves the window.
            seconds = (
                await tx.execute(
                    text(
                        "SELECT extract(epoch FROM occurred_at + make_interval(secs => :w) "
                        "- clock_timestamp()) FROM twiggy.eval_rate_hits "
                        "WHERE source_key = :k "
                        "AND occurred_at > clock_timestamp() - make_interval(secs => :w) "
                        "ORDER BY occurred_at DESC OFFSET :skip LIMIT 1"
                    ),
                    {"k": source_key, "w": window, "skip": limit - 1},
                )
            ).scalar_one_or_none()
            if seconds is not None:
                retry_after = max(retry_after, float(seconds))
        if retry_after <= 0:
            await tx.execute(
                text(
                    "INSERT INTO twiggy.eval_rate_hits (source_key, occurred_at) "
                    "VALUES (:k, clock_timestamp())"
                ),
                {"k": source_key},
            )
            return
    raise DomainError(ErrorCode.RATE_LIMITED, retry_after_seconds=max(1, ceil(retry_after)))
