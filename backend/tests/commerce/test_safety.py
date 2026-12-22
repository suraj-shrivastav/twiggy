"""Regressions for bound constraints, revocation, gate-free reads and keyed approval."""

import asyncio
import uuid

import pytest
from sqlalchemy import text

from app.commerce.profile import write_profile
from app.core.auth import load_session
from app.core.contracts import (
    AddToCartInput,
    City,
    Constraints,
    Diet,
    ListOrdersInput,
    PlaceOrderInput,
    PreviewOrderInput,
    TrackOrderInput,
    ViewCartInput,
)
from app.core.errors import DomainError
from app.core.tokens import issue_external, resolve_bearer
from app.db.gate import gate
from app.db.session import Database, Role
from tests.support.app import register, running_app
from tests.support.commerce import commerce, customer, open_dishes, rows


async def reviewed(shop, me, owner_engine):
    dish = (await open_dishes(owner_engine, limit=1))[0]
    cart = await shop.add_to_cart(me, AddToCartInput(dish_id=dish.id, quantity=1))
    return await shop.preview_order(me, PreviewOrderInput(cart_id=cart.cart_id))


async def waiting_on_gate(owner_engine, count):
    for _ in range(100):
        found = await rows(
            owner_engine, "SELECT count(*) FROM pg_locks WHERE locktype='advisory' AND NOT granted"
        )
        if found[0][0] >= count:
            return
        await asyncio.sleep(0.01)
    raise AssertionError("nobody queued on the gate")


async def queued_behind(owner_engine, change_sql, params, write):
    """Run `write` while a change to its facts is already queued ahead of it on the gate."""

    async def change():
        async with owner_engine.begin() as connection:
            await gate(connection)
            await connection.execute(text(change_sql), params)

    async with owner_engine.connect() as holder:
        transaction = await holder.begin()
        await gate(holder)
        first = asyncio.create_task(change())
        await waiting_on_gate(owner_engine, 1)
        second = asyncio.create_task(write())
        await waiting_on_gate(owner_engine, 2)
        await transaction.commit()
    await first
    return await second


async def order_count(owner_engine, actor):
    sql = "SELECT count(*) FROM twiggy.orders WHERE owner_id = :a"
    return (await rows(owner_engine, sql, a=actor))[0][0]


@pytest.mark.parametrize(
    "change",
    [
        "UPDATE twiggy.mcp_tokens SET revoked_at = now() WHERE actor_id = :a",
        "UPDATE twiggy.actors SET disabled_at = now() WHERE id = :a",
    ],
)
async def test_a_revocation_that_commits_first_stops_a_queued_placement(db, owner_engine, change):
    shop = commerce(db)
    me = await customer(db)
    preview = await reviewed(shop, me, owner_engine)
    request = PlaceOrderInput(confirmation_id=preview.confirmation_id)
    with pytest.raises(DomainError) as refused:
        await queued_behind(
            owner_engine, change, {"a": me.actor_id}, lambda: shop.place_order(me, request)
        )
    assert refused.value.code in ("UNAUTHENTICATED", "INVALID_ARGUMENT")
    assert await order_count(owner_engine, me.actor_id) == 0


@pytest.mark.parametrize(
    "change",
    [
        "UPDATE twiggy.profiles SET version = version + 1 WHERE actor_id = :a",
        "UPDATE twiggy.addresses SET version = version + 1 WHERE actor_id = :a",
        "UPDATE twiggy.dishes SET price_paise = price_paise + 100 WHERE id IN "
        "(SELECT i.dish_id FROM twiggy.cart_items i JOIN twiggy.carts c ON c.id = i.cart_id "
        "WHERE c.owner_id = :a)",
    ],
)
async def test_a_fact_change_that_commits_first_stales_a_queued_placement(db, owner_engine, change):
    shop = commerce(db)
    me = await customer(db)
    preview = await reviewed(shop, me, owner_engine)
    request = PlaceOrderInput(confirmation_id=preview.confirmation_id)
    price = "SELECT id, price_paise FROM twiggy.dishes"
    before = await rows(owner_engine, price)
    try:
        with pytest.raises(DomainError) as refused:
            await queued_behind(
                owner_engine, change, {"a": me.actor_id}, lambda: shop.place_order(me, request)
            )
    finally:
        async with owner_engine.begin() as connection:
            for row in before:
                await connection.execute(
                    text(
                        "UPDATE twiggy.dishes SET price_paise = :p "
                        "WHERE id = :i AND price_paise <> :p"
                    ),
                    {"i": row.id, "p": row.price_paise},
                )
    assert refused.value.code == "STALE_PREVIEW"
    assert await order_count(owner_engine, me.actor_id) == 0


async def test_supplied_constraints_stay_bound_when_the_profile_later_widens(db, owner_engine):
    shop = commerce(db)
    me = await customer(db, diet=Diet.VEG, allergens=("peanut",), budget=60_000)
    dish = (
        await open_dishes(
            owner_engine,
            limit=1,
            where="d.veg_type = 'veg' AND d.allergen_coverage = 'known' AND d.price_paise < 60000 "
            "AND NOT EXISTS (SELECT 1 FROM twiggy.dish_allergens a "
            "WHERE a.dish_id = d.id AND a.allergen = 'peanut')",
        )
    )[0]
    asked = Constraints(diet=Diet.VEG, excluded_allergens=["peanut"], max_total_paise=60_000)
    await shop.add_to_cart(me, AddToCartInput(dish_id=dish.id, quantity=1, constraints=asked))
    async with db.transaction(Role.ACTOR, me.actor_id) as tx:
        await gate(tx)
        await write_profile(tx, me.actor_id, City.PUNE, Diet.NONVEG, [], 900_000)
    kept = (await shop.view_cart(me, ViewCartInput())).constraints
    assert (kept.diet, kept.excluded_allergens, kept.max_total_paise) == (
        Diet.VEG,
        ["peanut"],
        60_000,
    )


async def test_reads_do_not_wait_for_the_gate(db, owner_engine):
    shop = commerce(db)
    me = await customer(db)
    preview = await reviewed(shop, me, owner_engine)
    placed = await shop.place_order(me, PlaceOrderInput(confirmation_id=preview.confirmation_id))
    async with owner_engine.connect() as holder, holder.begin():
        await gate(holder)
        assert (await shop.view_cart(me, ViewCartInput())).items == []
        track = TrackOrderInput(order_id=placed.order.order_id)
        assert (await shop.track_order(me, track)).order.status == "PLACED"
        assert len((await shop.list_orders(me, ListOrdersInput())).orders) == 1


async def test_the_first_approval_step_is_recorded_under_its_key(db, owner_engine):
    shop = commerce(db)
    me = await customer(db, budget=2_000_000)
    dish = (await open_dishes(owner_engine, limit=1))[0]
    quantity = 200_000 // dish.price_paise + 1
    cart = await shop.add_to_cart(me, AddToCartInput(dish_id=dish.id, quantity=quantity))
    preview = await shop.preview_order(me, PreviewOrderInput(cart_id=cart.cart_id))
    first = PlaceOrderInput(confirmation_id=preview.confirmation_id, idempotency_key="k1")
    challenged = await shop.place_order(me, first)
    second = first.model_copy(update={"high_value_challenge": challenged.high_value_challenge})
    with pytest.raises(DomainError) as refused:
        await shop.place_order(me, second)
    assert refused.value.code == "IDEMPOTENCY_CONFLICT"
    assert await shop.place_order(me, first) == challenged
    assert await order_count(owner_engine, me.actor_id) == 0


async def test_password_reset_ends_every_other_credential(database_urls, owner_engine, seeded):
    async with running_app(database_urls[1], owner_engine) as (app, client):
        headers = await register(app, client, "reset@example.test")
        other_browser = dict(client.cookies)
        issued = await client.post("/api/mcp-tokens", json={}, headers=headers)
        token = issued.json()["token"]
        client.cookies.clear()
        await client.post("/api/auth/recover", json={"email": "reset@example.test"})
        await client.get("/api/auth/callback", params={"code": "recover-reset@example.test"})
        csrf = (await client.get("/api/session")).json()["csrf_token"]
        done = await client.post(
            "/api/auth/reset",
            json={"password": "a brand new password"},
            headers={"x-csrf-token": csrf},
        )
        assert done.status_code == 204
        client.cookies.clear()
        client.cookies.update(other_browser)
        assert (await client.get("/api/session")).json()["signed_in"] is False
        with pytest.raises(DomainError):
            await resolve_bearer(app.state.db, app.state.secrets, token)


async def test_a_dropped_pooled_connection_is_replaced(database_urls, owner_engine, seeded):
    database = Database(database_urls[1], pool_size=2)
    async with database.transaction(Role.WORKER) as tx:
        await tx.execute(text("SELECT 1"))
    async with owner_engine.begin() as connection:
        await connection.execute(
            text(
                "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                "WHERE usename = 'twiggy_app' AND datname = current_database()"
            )
        )
    await asyncio.sleep(0.2)
    async with database.transaction(Role.WORKER) as tx:
        assert (await tx.execute(text("SELECT 1"))).scalar_one() == 1
    await database.dispose()


async def test_a_logout_that_commits_first_stops_queued_web_writes(
    database_urls, owner_engine, seeded
):
    from tests.api.test_identity import PROFILE

    async with running_app(database_urls[1], owner_engine) as (app, client):
        headers = await register(app, client, f"logout-{uuid.uuid4().hex[:8]}@example.test")
        assert (await client.put("/api/profile", json=PROFILE, headers=headers)).status_code == 200
        me = (await load_session(app, client.cookies["twiggy_session"])).principal
        sql = "UPDATE twiggy.web_sessions SET revoked_at = now() WHERE id = :s"
        changed = PROFILE | {"default_budget_paise": 12_345}
        saved = await queued_behind(
            owner_engine,
            sql,
            {"s": me.session_id},
            lambda: client.put("/api/profile", json=changed, headers=headers),
        )
        assert saved.status_code == 401
        with pytest.raises(DomainError):
            await issue_external(app.state.db, app.state.secrets, me, 3600)
        budget = await rows(
            owner_engine,
            "SELECT default_budget_paise FROM twiggy.profiles WHERE actor_id = :a",
            a=me.actor_id,
        )
        assert budget[0][0] == PROFILE["default_budget_paise"]
