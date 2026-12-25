"""Likes and dislikes a person has said. A wish, never a safety limit."""

import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.core.contracts import Preference, PreferenceKind

MOST = 30


async def listed(tx: AsyncConnection, actor: uuid.UUID) -> list[Preference]:
    rows = await tx.execute(
        text(
            "SELECT term, kind FROM twiggy.preferences WHERE actor_id = :a "
            "ORDER BY created_at, term"
        ),
        {"a": actor},
    )
    return [Preference(term=r.term, kind=PreferenceKind(r.kind)) for r in rows]


async def save(tx: AsyncConnection, actor: uuid.UUID, said: list[Preference]) -> None:
    if said:  # One batch, run in the order said: a term said twice ends as its last kind.
        await tx.execute(
            text(
                "INSERT INTO twiggy.preferences (actor_id, term, kind) VALUES (:a, :t, :k) "
                "ON CONFLICT (actor_id, term) DO UPDATE SET kind = excluded.kind"
            ),
            [{"a": actor, "t": one.term, "k": one.kind.value} for one in said],
        )
    await tx.execute(
        text(
            "DELETE FROM twiggy.preferences WHERE actor_id = :a AND term IN ("
            "SELECT term FROM twiggy.preferences WHERE actor_id = :a "
            "ORDER BY created_at DESC, term OFFSET :most)"
        ),
        {"a": actor, "most": MOST},
    )


async def forget(tx: AsyncConnection, actor: uuid.UUID, term: str) -> None:
    await tx.execute(
        text("DELETE FROM twiggy.preferences WHERE actor_id = :a AND term = :t"),
        {"a": actor, "t": term.strip().lower()},
    )
