"""Search and menu reads."""

import base64
import json
from datetime import datetime
from difflib import get_close_matches
from typing import Any

from sqlalchemy.ext.asyncio import AsyncConnection

from app.commerce import data
from app.commerce.eligibility import Rules, stricter_diet, violations
from app.commerce.policy import normalize_allergens
from app.commerce.similar import MOST, dish_text
from app.core.contracts import (
    DishFilters,
    ErrorCode,
    GetMenuInput,
    GetMenuResult,
    RestaurantMatch,
    SearchRestaurantsInput,
    SearchRestaurantsResult,
)
from app.core.crypto import Secrets, digest
from app.core.errors import DomainError


def narrowed(base: Rules, filters: DishFilters) -> Rules:
    """Filters can only narrow what already applies."""
    diet = stricter_diet(base.diet, filters.diet) if filters.diet else base.diet
    extra = normalize_allergens(filters.excluded_allergens or [], "excluded_allergens")
    return Rules(diet, base.excluded | frozenset(extra))


def passes(row: object, eta: int | None, rules: Rules, filters: DishFilters) -> bool:
    facts = data.facts(row)
    if violations(facts, rules):
        return False
    if filters.max_price_paise is not None and facts.price_paise > filters.max_price_paise:
        return False
    if filters.max_eta_minutes is not None and (eta is None or eta > filters.max_eta_minutes):
        return False
    low, high = filters.min_spice_level, filters.max_spice_level
    if (low is not None or high is not None) and facts.spice_level is None:
        return False
    if low is not None and facts.spice_level is not None and facts.spice_level < low:
        return False
    return not (high is not None and facts.spice_level is not None and facts.spice_level > high)


def _words(text: str) -> list[str]:
    """Lower-case words, with a plain plural reduced: "biryanis" finds "Biryani"."""
    return [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in text.casefold().split()]


def named(name: str, asked: str | None) -> bool:
    """Every word the person used appears in the name, in any order."""
    return asked is None or all(word in name.casefold() for word in _words(asked))


def similar_spellings(names: list[str], asked: str) -> list[str]:
    """Dish names that match once each asked word is corrected to a word on these menus.

    Spelling only: "panner" finds "Paneer". Names are suggested, never searched or added.
    """
    plain = sorted({dish_text(name) for name in names})
    known = sorted({word for name in plain for word in _words(name)})
    words = _words(asked)
    fixed = [(get_close_matches(word, known, n=1, cutoff=0.7) or [word])[0] for word in words]
    if fixed == words:
        return []
    meant = " ".join(fixed)
    return sorted((name for name in plain if named(name, meant)), key=len)[:MOST]


class Cursor:
    """An opaque position that only works for the same customer and the same query."""

    def __init__(self, secrets: Secrets, *scope: object) -> None:
        self.secrets = secrets
        self.scope = digest(secrets.token, json.dumps(scope, sort_keys=True, default=str))

    def read(self, value: str | None) -> list[object] | None:
        if value is None:
            return None
        try:
            sealed = base64.urlsafe_b64decode(value.encode())
            scope, position = json.loads(self.secrets.unseal(sealed))
        except Exception as error:
            raise DomainError(ErrorCode.INVALID_ARGUMENT, field="cursor") from error
        if scope != self.scope:
            raise DomainError(ErrorCode.INVALID_ARGUMENT, field="cursor")
        return list(position)

    def write(self, *position: object) -> str:
        sealed = self.secrets.seal(json.dumps([self.scope, position]).encode())
        return base64.urlsafe_b64encode(sealed).decode()


async def search(
    tx: AsyncConnection,
    secrets: Secrets,
    customer: data.Customer,
    query: SearchRestaurantsInput,
    now: datetime,
) -> SearchRestaurantsResult:
    filters = query.filters or DishFilters()
    rules = narrowed(customer.rules, filters)
    city = query.city or customer.city
    cursor = Cursor(
        secrets,
        "search",
        customer.actor_id,
        city,
        query.model_dump(mode="json", exclude={"cursor", "limit"}),
    )
    after = cursor.read(query.cursor)
    point = await data.delivery_point(tx, customer, city)
    # Part of a cuisine is enough: "indian" finds North Indian and South Indian.
    cuisine = query.cuisine.strip().casefold() if query.cuisine else ""
    candidates = [
        r
        for r in await data.restaurants_in(tx, city)
        if data.open_now(r, now)
        and cuisine in r.cuisine.casefold()
        and named(r.name, query.restaurant_name)
        and (query.min_rating is None or float(r.rating) >= query.min_rating)
    ]
    if after:
        rating, last_id = float(str(after[0])), str(after[1])
        candidates = [r for r in candidates if (-float(r.rating), r.id) > (-rating, last_id)]

    by_restaurant: dict[str, list[Any]] = {r.id: [] for r in candidates}
    for row in await data.dishes_of(tx, list(by_restaurant)):
        by_restaurant[row.restaurant_id].append(row)

    matches: list[RestaurantMatch] = []
    more = False
    for restaurant in candidates:
        eligible = []
        for row in by_restaurant[restaurant.id]:
            eta = data.dish_eta(row, restaurant, point)
            if named(row.name, query.dish_name) and passes(row, eta, rules, filters):
                eligible.append((row, eta))
        if not eligible:
            continue
        if len(matches) == query.limit:
            more = True
            break
        eligible.sort(key=lambda pair: (pair[0].price_paise, pair[0].id))
        etas = [eta for _, eta in eligible if eta is not None]
        matches.append(
            RestaurantMatch(
                restaurant=data.to_restaurant(restaurant, now),
                eta_minutes=min(etas) if etas else None,
                matching_dishes=[data.to_dish(row, eta, rules) for row, eta in eligible[:3]],
            )
        )
    similar: list[str] = []
    if query.dish_name and not matches:
        names = [row.name for rows in by_restaurant.values() for row in rows]
        if not any(named(name, query.dish_name) for name in names):
            similar = similar_spellings(names, query.dish_name)

    next_cursor = None
    if more:
        last = matches[-1].restaurant
        next_cursor = cursor.write(last.rating, last.restaurant_id)
    return SearchRestaurantsResult(
        restaurants=matches, next_cursor=next_cursor, similar_dish_names=similar
    )


async def menu(
    tx: AsyncConnection,
    secrets: Secrets,
    customer: data.Customer,
    query: GetMenuInput,
    now: datetime,
) -> GetMenuResult:
    """Every dish is listed; the ones this customer cannot order are marked."""
    filters = query.filters or DishFilters()
    rules = narrowed(customer.rules, filters)
    restaurant = await data.restaurant_row(tx, query.restaurant_id)
    public = data.to_restaurant(restaurant, now)
    cursor = Cursor(
        secrets,
        "menu",
        customer.actor_id,
        query.model_dump(mode="json", exclude={"cursor", "limit"}),
    )
    after = cursor.read(query.cursor)
    point = await data.delivery_point(tx, customer, public.city)
    rows = [
        row
        for row in await data.dishes_of(tx, [restaurant.id])
        if not after or row.id > str(after[0])
    ]
    dishes = []
    for row in rows[: query.limit]:
        eta = data.dish_eta(row, restaurant, point)
        dishes.append(data.to_dish(row, eta, rules, passes(row, eta, rules, filters)))
    next_cursor = cursor.write(dishes[-1].dish_id) if len(rows) > query.limit else None
    return GetMenuResult(restaurant=public, dishes=dishes, next_cursor=next_cursor)
