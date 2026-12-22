"""Private rerank of an already eligible shortlist. It can reorder, never add."""

import json
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.commerce import data
from app.commerce.eligibility import violations


@dataclass(frozen=True)
class Ranking:
    dish_ids: list[str]
    mode: str  # "semantic" or "baseline"
    fallback_reason: str | None = None


async def rank(
    tx: AsyncConnection,
    customer: data.Customer,
    shortlist: list[str],
    query_vector: list[float],
    model_revision: str,
    now: datetime,
) -> Ranking:
    """Eligibility is recomputed here; incomplete vectors keep the baseline order."""
    rows = await data.dishes_by_id(tx, shortlist)
    eligible = []
    for dish_id in dict.fromkeys(shortlist):
        row = rows.get(dish_id)
        if row is None or violations(data.facts(row), customer.rules):
            continue
        if data.open_now(await data.restaurant_row(tx, row.restaurant_id), now):
            eligible.append(dish_id)
    if not eligible:
        return Ranking([], "baseline", "no_candidates")
    scored = await tx.execute(
        text(
            "SELECT dish_id, embedding OPERATOR(extensions.<=>) CAST(:q AS extensions.vector) "
            "AS distance FROM twiggy.dish_embeddings WHERE model_revision = :m "
            "AND dimensions = :n AND dish_id = ANY(:ids)"
        ),
        {
            "q": json.dumps(query_vector),
            "m": model_revision,
            "n": len(query_vector),
            "ids": eligible,
        },
    )
    distance = {row.dish_id: row.distance for row in scored}
    if len(distance) != len(eligible):
        return Ranking(eligible, "baseline", "missing_vectors")
    order = sorted(eligible, key=lambda d: (distance[d], eligible.index(d), d))
    return Ranking(order, "semantic")
