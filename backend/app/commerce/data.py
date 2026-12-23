"""Catalogue rows and their projection into public dish and restaurant values."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.commerce.eligibility import DishFacts, Rules, eta_minutes, is_open_at, violations
from app.commerce.geo import haversine_km
from app.core.contracts import (
    Allergen,
    Availability,
    City,
    Diet,
    Dish,
    ErrorCode,
    Restaurant,
    VegType,
)
from app.core.errors import DomainError

LOCAL = ZoneInfo("Asia/Kolkata")

_DISHES = """
SELECT d.id, d.restaurant_id, d.name, d.price_paise, d.available, d.veg_type, d.jain_friendly,
       d.spice_level, d.prep_minutes, d.allergen_coverage,
       coalesce((SELECT array_agg(a.allergen ORDER BY a.allergen)
                 FROM twiggy.dish_allergens a WHERE a.dish_id = d.id), '{}') AS allergens
FROM twiggy.dishes d
"""


@dataclass(frozen=True)
class Address:
    id: uuid.UUID
    version: int
    city: str
    label: str
    address_detail: bytes
    lat: float
    lng: float


@dataclass(frozen=True)
class Customer:
    """The profile and delivery point, read fresh inside the current transaction."""

    actor_id: uuid.UUID
    city: City
    diet: Diet
    allergens: frozenset[Allergen]
    budget_paise: int
    address: Address | None  # The default address in the profile city.
    profile_version: int = 0

    @property
    def rules(self) -> Rules:
        return Rules(self.diet, self.allergens)


async def load_customer(tx: AsyncConnection, actor: uuid.UUID) -> Customer:
    """One statement: the profile and its address are read as of the same moment."""
    row = (
        await tx.execute(
            text(
                "SELECT p.city, p.diet, p.allergens, p.default_budget_paise, p.version, "
                "a.id AS address_id, a.version AS address_version, a.label, a.address_detail, "
                "a.lat, a.lng FROM twiggy.profiles p LEFT JOIN twiggy.addresses a "
                "ON a.actor_id = p.actor_id AND a.is_default AND a.archived_at IS NULL "
                "AND a.city = p.city WHERE p.actor_id = :a"
            ),
            {"a": actor},
        )
    ).first()
    if row is None:
        raise DomainError(ErrorCode.INVALID_ARGUMENT, reason="profile_required")
    address = None
    if row.address_id is not None:
        address = Address(
            row.address_id,
            row.address_version,
            row.city,
            row.label,
            row.address_detail,
            row.lat,
            row.lng,
        )
    return Customer(
        actor,
        City(row.city),
        Diet(row.diet),
        frozenset(Allergen(a) for a in row.allergens),
        row.default_budget_paise,
        address,
        row.version,
    )


async def delivery_point(
    tx: AsyncConnection, customer: Customer, city: City
) -> tuple[float, float]:
    """The saved address in that city, otherwise the documented city anchor."""
    if customer.address is not None and city == customer.city:
        return customer.address.lat, customer.address.lng
    anchor = (
        await tx.execute(
            text("SELECT anchor_lat, anchor_lng FROM twiggy.cities WHERE name = :c"),
            {"c": city.value},
        )
    ).one()
    return anchor.anchor_lat, anchor.anchor_lng


async def restaurants_in(tx: AsyncConnection, city: City) -> Sequence[Any]:
    result = await tx.execute(
        text(
            "SELECT * FROM twiggy.restaurants WHERE city = :c AND active ORDER BY rating DESC, id"
        ),
        {"c": city.value},
    )
    return result.all()


async def restaurant_row(tx: AsyncConnection, restaurant_id: str) -> Any:
    row = (
        await tx.execute(
            text("SELECT * FROM twiggy.restaurants WHERE id = :i AND active"),
            {"i": restaurant_id},
        )
    ).first()
    if row is None:
        raise DomainError(ErrorCode.NOT_FOUND)
    return row


async def restaurants_by_id(tx: AsyncConnection, restaurant_ids: list[str]) -> dict[str, Any]:
    result = await tx.execute(
        text("SELECT * FROM twiggy.restaurants WHERE id = ANY(:ids) AND active"),
        {"ids": restaurant_ids},
    )
    return {row.id: row for row in result}


async def dishes_of(tx: AsyncConnection, restaurant_ids: list[str]) -> Sequence[Any]:
    result = await tx.execute(
        text(_DISHES + " WHERE d.restaurant_id = ANY(:ids) ORDER BY d.id"),
        {"ids": restaurant_ids},
    )
    return result.all()


async def dishes_by_id(tx: AsyncConnection, dish_ids: list[str]) -> dict[str, Any]:
    result = await tx.execute(text(_DISHES + " WHERE d.id = ANY(:ids)"), {"ids": dish_ids})
    return {row.id: row for row in result}


@dataclass
class Known:
    """Catalogue rows already read in this transaction. One request reads each row once."""

    dishes: dict[str, Any] = field(default_factory=dict)
    restaurants: dict[str, Any] = field(default_factory=dict)
    points: dict[City, tuple[float, float]] = field(default_factory=dict)

    async def dish_rows(self, tx: AsyncConnection, dish_ids: list[str]) -> dict[str, Any]:
        missing = [i for i in dish_ids if i not in self.dishes]
        if missing:
            self.dishes.update(await dishes_by_id(tx, missing))
        return {i: self.dishes[i] for i in dish_ids if i in self.dishes}

    async def restaurant(self, tx: AsyncConnection, restaurant_id: str) -> Any:
        if restaurant_id not in self.restaurants:
            self.restaurants[restaurant_id] = await restaurant_row(tx, restaurant_id)
        return self.restaurants[restaurant_id]

    async def point(
        self, tx: AsyncConnection, customer: Customer, city: City
    ) -> tuple[float, float]:
        if city not in self.points:
            self.points[city] = await delivery_point(tx, customer, city)
        return self.points[city]


def facts(row: Any) -> DishFacts:
    return DishFacts(
        veg_type=VegType(row.veg_type) if row.veg_type else None,
        jain_friendly=row.jain_friendly,
        allergens=frozenset(Allergen(a) for a in row.allergens),
        coverage=row.allergen_coverage,
        available=row.available,
        price_paise=row.price_paise,
        spice_level=row.spice_level,
    )


def open_now(restaurant: Any, at: datetime) -> bool:
    local = at.astimezone(LOCAL).time()
    return is_open_at(restaurant.is_open, restaurant.opens_at, restaurant.closes_at, local)


def dish_eta(dish: Any, restaurant: Any, point: tuple[float, float]) -> int | None:
    km = None
    if restaurant.lat is not None:
        km = haversine_km(restaurant.lat, restaurant.lng, point[0], point[1])
    return eta_minutes(dish.prep_minutes, restaurant.fallback_prep_minutes, km)


def to_restaurant(row: Any, at: datetime) -> Restaurant:
    return Restaurant(
        restaurant_id=row.id,
        name=row.name,
        city=City(row.city),
        cuisine=row.cuisine,
        rating=float(row.rating),
        is_open=open_now(row, at),
    )


def to_dish(row: Any, eta: int | None, rules: Rules, allowed: bool = True) -> Dish:
    """Availability says whether this customer could order it under the active rules."""
    reasons = violations(facts(row), rules)
    if not row.available:
        availability = Availability.UNAVAILABLE
    elif reasons or not allowed:
        availability = Availability.RESTRICTED
    else:
        availability = Availability.AVAILABLE
    return Dish(
        dish_id=row.id,
        name=row.name,
        veg_type=row.veg_type,
        jain_friendly=row.jain_friendly,
        spice_level=row.spice_level,
        allergens=list(row.allergens) if row.allergen_coverage == "known" else None,
        price_paise=row.price_paise,
        prep_minutes=row.prep_minutes,
        eta_minutes=eta,
        availability=availability,
    )
