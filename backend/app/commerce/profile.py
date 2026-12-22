"""Profile, address and empty-draft writes, always bound to the acting owner."""

import json
import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.commerce.geo import haversine_km
from app.commerce.policy import SERVICE_RADIUS_KM
from app.core.contracts import Allergen, City, Diet, ErrorCode
from app.core.crypto import Secrets
from app.core.errors import DomainError


async def write_profile(
    tx: AsyncConnection,
    actor: uuid.UUID,
    city: City,
    diet: Diet,
    allergens: list[Allergen],
    budget_paise: int,
) -> None:
    await tx.execute(
        text(
            "INSERT INTO twiggy.profiles AS p "
            "(actor_id, city, diet, allergens, default_budget_paise) "
            "VALUES (:actor, :city, :diet, :allergens, :budget) "
            "ON CONFLICT (actor_id) DO UPDATE SET city = excluded.city, diet = excluded.diet, "
            "allergens = excluded.allergens, default_budget_paise = excluded.default_budget_paise, "
            "version = p.version + 1, updated_at = now()"
        ),
        {
            "actor": actor,
            "city": city.value,
            "diet": diet.value,
            "allergens": [a.value for a in allergens],
            "budget": budget_paise,
        },
    )


async def write_address(
    tx: AsyncConnection,
    secrets: Secrets,
    actor: uuid.UUID,
    city: City,
    label: str,
    detail: str,
    point: tuple[float, float] | None,
    source: str | None = None,
) -> None:
    """Replace the default address. Without coordinates the city anchor stands in."""
    anchor = (
        await tx.execute(
            text("SELECT anchor_lat, anchor_lng FROM twiggy.cities WHERE name = :c"),
            {"c": city.value},
        )
    ).one()
    if point is None:
        point, source = (anchor.anchor_lat, anchor.anchor_lng), source or "locality_anchor"
    elif haversine_km(point[0], point[1], anchor.anchor_lat, anchor.anchor_lng) > SERVICE_RADIUS_KM:
        raise DomainError(ErrorCode.INVALID_ARGUMENT, field="address")
    values = {
        "actor": actor,
        "city": city.value,
        "label": label,
        "detail": secrets.seal(json.dumps({"detail": detail}).encode()),
        "lat": point[0],
        "lng": point[1],
        "source": source or "saved",
    }
    updated = await tx.execute(
        text(
            "UPDATE twiggy.addresses SET city = :city, label = :label, address_detail = :detail, "
            "lat = :lat, lng = :lng, location_source = :source, version = version + 1, "
            "updated_at = now() WHERE actor_id = :actor AND is_default AND archived_at IS NULL"
        ),
        values,
    )
    if not updated.rowcount:
        await tx.execute(
            text(
                "INSERT INTO twiggy.addresses (actor_id, city, label, address_detail, lat, lng, "
                "location_source, is_default) "
                "VALUES (:actor, :city, :label, :detail, :lat, :lng, :source, true)"
            ),
            values,
        )


async def archive_other_city_address(tx: AsyncConnection, actor: uuid.UUID, city: City) -> None:
    await tx.execute(
        text(
            "UPDATE twiggy.addresses SET archived_at = now(), is_default = false, "
            "version = version + 1 "
            "WHERE actor_id = :actor AND archived_at IS NULL AND city <> :city"
        ),
        {"actor": actor, "city": city.value},
    )


async def ensure_personal_cart(tx: AsyncConnection, actor: uuid.UUID) -> None:
    existing = await tx.execute(
        text(
            "SELECT id FROM twiggy.carts "
            "WHERE owner_id = :a AND kind = 'personal' AND state = 'active'"
        ),
        {"a": actor},
    )
    if existing.first():
        return
    cart = (
        await tx.execute(
            text(
                "INSERT INTO twiggy.carts (owner_id, kind, state) "
                "VALUES (:a, 'personal', 'active') RETURNING id"
            ),
            {"a": actor},
        )
    ).scalar_one()
    await tx.execute(
        text(
            "INSERT INTO twiggy.cart_memberships (cart_id, actor_id, role) VALUES (:c, :a, 'host')"
        ),
        {"c": cart, "a": actor},
    )
