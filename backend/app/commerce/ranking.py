"""Private rerank of an already eligible shortlist. It can reorder, never add."""

import json
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.commerce import cart as carts
from app.commerce import catalogue, data
from app.core.contracts import DishFilters


@dataclass(frozen=True)
class Ranking:
    dish_ids: list[str]
    mode: str  # "semantic" or "baseline"
    fallback_reason: str | None = None


async def _eligible(
    tx: AsyncConnection,
    customer: data.Customer,
    draft: carts.Draft | None,
    shortlist: list[str],
    filters: DishFilters,
    quantity: int,
    now: datetime,
) -> list[str]:
    """The dishes that could be added to this draft right now, in shortlist order."""
    rows = await data.dishes_by_id(tx, shortlist)
    rules = catalogue.narrowed(draft.rules(customer) if draft else customer.rules, filters)
    cap = draft.cap(customer) if draft else customer.budget_paise
    subtotal = 0
    if draft and draft.lines:
        subtotal = (await carts.quote(tx, customer, draft, now)).cart.total_paise
    point = await data.delivery_point(tx, customer, customer.city)
    restaurants = await data.restaurants_by_id(
        tx, sorted({row.restaurant_id for row in rows.values()})
    )
    eligible = []
    for dish_id in dict.fromkeys(shortlist):
        row = rows.get(dish_id)
        restaurant = restaurants.get(row.restaurant_id) if row else None
        if row is None or restaurant is None:
            continue
        if restaurant.city != customer.city.value or not data.open_now(restaurant, now):
            continue
        eta = data.dish_eta(row, restaurant, point)
        if not catalogue.passes(row, eta, rules, filters):
            continue
        if draft and draft.max_eta_minutes is not None:
            if eta is None or eta > draft.max_eta_minutes:
                continue
        # Another restaurant would replace the draft, so only the same one adds to it.
        kept = subtotal if draft and draft.restaurant_id == row.restaurant_id else 0
        if kept + row.price_paise * quantity <= cap:
            eligible.append(dish_id)
    return eligible


async def rank(
    tx: AsyncConnection,
    customer: data.Customer,
    draft: carts.Draft | None,
    shortlist: list[str],
    query_vector: list[float],
    model_revision: str,
    now: datetime,
    filters: DishFilters,
    quantity: int,
) -> Ranking:
    """Eligibility is recomputed here; incomplete vectors keep the baseline order."""
    eligible = await _eligible(tx, customer, draft, shortlist, filters, quantity, now)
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
