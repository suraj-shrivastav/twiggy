"""Checkout through real clients: one snapshot, one approval per step, one order."""

import asyncio

import pytest
from sqlalchemy import text

from tests.mcp_server.support import (
    MODES,
    call,
    evaluator,
    failure,
    mcp_client,
    serving,
)
from tests.support.commerce import open_dishes, rows


@pytest.fixture
def served(database_urls, seeded, owner_engine):
    return lambda: serving(database_urls[1], owner_engine)


@pytest.fixture
async def dish(owner_engine):
    return (await open_dishes(owner_engine))[0]


async def reviewed(client, dish, quantity=1):
    """A cart with the dish and a preview of it."""
    await call(client, "add_to_cart", dish_id=dish.id, quantity=quantity)
    return await call(client, "preview_order")


async def order_count(client):
    return len((await call(client, "list_orders", limit=50))["orders"])


@pytest.mark.parametrize("mode", MODES)
async def test_one_approved_preview_places_one_order(served, dish, mode):
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http), mode) as client:
            preview = await reviewed(client, dish)
            placed = await call(client, "place_order", confirmation_id=preview["confirmation_id"])
            again = await failure(client, "place_order", confirmation_id=preview["confirmation_id"])
            count = await order_count(client)
            cart = await call(client, "view_cart")

    assert preview["destination_label"] and preview["requires_second_approval"] is False
    assert set(placed) == {"outcome", "order"} and placed["outcome"] == "PLACED"
    assert placed["order"]["total_paise"] == dish.price_paise
    assert again["code"] == "CONFIRMATION_CONSUMED"
    assert again["details"] == {"order_id": placed["order"]["order_id"]}
    assert count == 1 and cart["items"] == []


async def test_above_2000_rupees_needs_a_second_call(served, dish):
    quantity = 200_000 // dish.price_paise + 1
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http, budget=50_000)) as client:
            preview = await reviewed(client, dish, quantity)
            approval = {"confirmation_id": preview["confirmation_id"]}
            challenge = await call(client, "place_order", **approval)
            before = await order_count(client)
            bad = await failure(client, "place_order", high_value_challenge="guess", **approval)
            placed = await call(
                client,
                "place_order",
                high_value_challenge=challenge["high_value_challenge"],
                **approval,
            )
            after = await order_count(client)

    assert preview["requires_second_approval"] is True
    assert set(challenge) == {"outcome", "high_value_challenge", "total_paise", "expires_at"}
    assert challenge["total_paise"] == quantity * dish.price_paise > 200_000
    assert challenge["expires_at"] == preview["expires_at"]
    assert bad["code"] == "INVALID_HIGH_VALUE_CHALLENGE"
    assert placed["outcome"] == "PLACED" and (before, after) == (0, 1)


async def test_a_keyed_retry_returns_the_first_result(served, dish):
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http)) as client:
            preview = await reviewed(client, dish)
            write = {"confirmation_id": preview["confirmation_id"], "idempotency_key": "place-1"}
            once = await call(client, "place_order", **write)
            twice = await call(client, "place_order", **write)
            conflict = await failure(
                client, "place_order", confirmation_id="other", idempotency_key="place-1"
            )
            count = await order_count(client)

    assert once == twice and count == 1
    assert conflict["code"] == "IDEMPOTENCY_CONFLICT"


async def test_two_calls_at_once_create_one_order(served, dish):
    async with served() as (app, http):
        token = await evaluator(http)
        async with mcp_client(app, token) as first, mcp_client(app, token) as second:
            approval = {"confirmation_id": (await reviewed(first, dish))["confirmation_id"]}
            results = await asyncio.gather(
                first.call_tool("place_order", approval),
                second.call_tool("place_order", approval),
            )
            count = await order_count(first)

    assert sorted(r.is_error for r in results) == [False, True]
    assert count == 1


async def test_another_bearer_sees_an_unknown_confirmation(served, dish):
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http)) as mine:
            preview = await reviewed(mine, dish)
            async with mcp_client(app, await evaluator(http)) as theirs:
                stolen = await failure(
                    theirs, "place_order", confirmation_id=preview["confirmation_id"]
                )
                unknown = await failure(theirs, "place_order", confirmation_id="nothing")
            count = await order_count(mine)

    assert stolen == unknown and count == 0


async def test_an_empty_cart_has_no_preview(served):
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http)) as client:
            assert (await failure(client, "preview_order"))["code"] == "EMPTY_CART"
            missing = await failure(client, "place_order")

    assert missing["code"] == "INVALID_ARGUMENT"


@pytest.mark.parametrize(
    "change, code",
    [("cart", "STALE_PREVIEW"), ("price", "STALE_PREVIEW"), ("time", "EXPIRED_CONFIRMATION")],
)
async def test_a_changed_or_old_preview_places_nothing(served, dish, owner_engine, change, code):
    reprice = text("UPDATE twiggy.dishes SET price_paise = :p WHERE id = :d")
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http)) as client:
            preview = await reviewed(client, dish)
            try:
                if change == "cart":
                    await call(client, "add_to_cart", dish_id=dish.id, quantity=1)
                elif change == "price":
                    async with owner_engine.begin() as connection:
                        values = {"p": dish.price_paise + 100, "d": dish.id}
                        await connection.execute(reprice, values)
                else:
                    app.state.commerce.clock.advance(minutes=6)
                error = await failure(
                    client, "place_order", confirmation_id=preview["confirmation_id"]
                )
                count = await order_count(client)
            finally:  # The catalogue is shared by the whole run.
                async with owner_engine.begin() as connection:
                    await connection.execute(reprice, {"p": dish.price_paise, "d": dish.id})

    assert error["code"] == code and count == 0


async def test_a_dish_that_ran_out_cannot_be_added(served, dish, owner_engine):
    flag = text("UPDATE twiggy.dishes SET available = :a WHERE id = :d")
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http)) as client:
            try:
                async with owner_engine.begin() as connection:
                    await connection.execute(flag, {"a": False, "d": dish.id})
                error = await failure(client, "add_to_cart", dish_id=dish.id, quantity=1)
            finally:
                async with owner_engine.begin() as connection:
                    await connection.execute(flag, {"a": True, "d": dish.id})

    assert error["code"] == "DISH_UNAVAILABLE"
    assert await rows(owner_engine, "SELECT 1 FROM twiggy.dishes WHERE available = false") == []
