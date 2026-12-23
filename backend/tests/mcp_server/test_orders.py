"""Tracking, cancellation and history through real clients."""

import pytest

from tests.mcp_server.support import (
    MODES,
    call,
    evaluator,
    failure,
    mcp_client,
    serving,
)
from tests.support.commerce import open_dishes


@pytest.fixture
def served(database_urls, seeded, owner_engine):
    return lambda: serving(database_urls[1], owner_engine)


@pytest.fixture
async def dish(owner_engine):
    return (await open_dishes(owner_engine))[0]


async def placed(client, dish):
    await call(client, "add_to_cart", dish_id=dish.id, quantity=1)
    preview = await call(client, "preview_order")
    result = await call(client, "place_order", confirmation_id=preview["confirmation_id"])
    return result["order"]["order_id"]


@pytest.mark.parametrize("mode", MODES)
async def test_an_order_is_tracked_listed_and_cancelled(served, dish, mode):
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http), mode) as client:
            order_id = await placed(client, dish)
            tracked = await call(client, "track_order", order_id=order_id)
            history = await call(client, "list_orders")
            cancelled = await call(client, "cancel_order", order_id=order_id)
            again = await call(client, "cancel_order", order_id=order_id)

    assert tracked["order"]["status"] == "PLACED" and tracked["order"]["can_cancel"]
    assert [e["status"] for e in tracked["events"]] == ["PLACED"]
    (summary,) = history["orders"]
    assert summary["order_id"] == order_id
    assert summary["items"] == [{"dish_id": dish.id, "quantity": 1}]
    assert not {"address", "street", "confirmation_id"} & set(summary)
    assert cancelled["order"]["status"] == again["order"]["status"] == "CANCELLED"


async def test_a_late_cancellation_is_refused(served, dish):
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http)) as client:
            order_id = await placed(client, dish)
            app.state.commerce.clock.advance(minutes=11)
            error = await failure(client, "cancel_order", order_id=order_id)
            tracked = await call(client, "track_order", order_id=order_id)

    assert error["code"] == "CANCELLATION_NOT_ALLOWED"
    assert tracked["order"]["status"] == "OUT_FOR_DELIVERY"


async def test_orders_are_private(served, dish):
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http)) as mine:
            order_id = await placed(mine, dish)
        async with mcp_client(app, await evaluator(http)) as theirs:
            seen = await failure(theirs, "track_order", order_id=order_id)
            stopped = await failure(theirs, "cancel_order", order_id=order_id)
            history = await call(theirs, "list_orders")
            unknown = await failure(theirs, "track_order", order_id="nothing")

    assert seen == stopped == unknown and seen["code"] == "NOT_FOUND"
    assert history["orders"] == []


async def test_history_pages_stop_at_fifty(served):
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http)) as client:
            tools = {t.name: t for t in (await client.list_tools()).tools}
            error = await failure(client, "list_orders", limit=51)

    limit = tools["list_orders"].input_schema["properties"]["limit"]
    assert (limit["default"], limit["maximum"]) == (10, 50)
    assert error["code"] == "INVALID_ARGUMENT"
    assert tools["place_order"].output_schema["required"] == ["outcome"]
