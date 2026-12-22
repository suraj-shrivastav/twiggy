"""Real service on the seeded catalogue, with a controllable clock."""

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import text

from app.commerce.service import Commerce
from app.core.contracts import City, Diet
from app.core.crypto import Secrets
from app.core.tokens import Principal, resolve_bearer
from app.db.session import Database
from tests.support.app import settings_for

LUNCH = datetime(2026, 12, 22, 7, 30, tzinfo=UTC)  # 13:00 in India


class Clock:
    def __init__(self, at=LUNCH):
        self.at = at

    def __call__(self):
        return self.at

    def advance(self, **delta):
        self.at += timedelta(**delta)


def commerce(db: Database, clock=None) -> Commerce:
    settings = settings_for("postgresql+asyncpg://unused@localhost/unused")
    return Commerce(db, Secrets.from_settings(settings), clock or Clock())


async def customer(
    db: Database,
    city=City.PUNE,
    diet=Diet.NONVEG,
    allergens=(),
    budget=500_000,
) -> Principal:
    """A fresh evaluator with a profile, address and empty cart."""
    from app.commerce.accounts import create_evaluator

    settings = settings_for("postgresql+asyncpg://unused@localhost/unused")
    actor = await create_evaluator(
        db, Secrets.from_settings(settings), city, diet, list(allergens), budget, 3600
    )
    return await resolve_bearer(db, Secrets.from_settings(settings), actor.token)


async def rows(owner_engine, sql, **params):
    async with owner_engine.connect() as connection:
        return (await connection.execute(text(sql), params)).all()


async def open_dishes(owner_engine, city="Pune", where="true", limit=10, **params):
    """Dishes of restaurants that are open at the lunchtime test clock, one restaurant first."""
    return await rows(
        owner_engine,
        "SELECT d.id, d.restaurant_id, d.price_paise, d.veg_type, d.spice_level, d.prep_minutes "
        "FROM twiggy.dishes d JOIN twiggy.restaurants r ON r.id = d.restaurant_id "
        "WHERE r.city = :city AND r.is_open AND r.opens_at = '10:00' AND d.available "
        f"AND {where} ORDER BY d.restaurant_id, d.price_paise, d.id LIMIT {limit}",
        city=city,
        **params,
    )


def has_allergen(label):
    return (
        "EXISTS (SELECT 1 FROM twiggy.dish_allergens a "
        f"WHERE a.dish_id = d.id AND a.allergen = '{label}')"
    )


async def signed_in(owner_engine, principal: Principal) -> Principal:
    """The same actor as the browser sees it: a live web session and no bearer token."""
    async with owner_engine.begin() as connection:
        session_id = (
            await connection.execute(
                text(
                    "INSERT INTO twiggy.web_sessions "
                    "(actor_id, cookie_digest, csrf_digest, expires_at) "
                    "VALUES (:a, :cookie, 'unused', now() + interval '1 hour') RETURNING id"
                ),
                {"a": principal.actor_id, "cookie": uuid.uuid4().hex},
            )
        ).scalar_one()
    return Principal(principal.actor_id, principal.kind, session_id=session_id)
