"""Database round trips per action. Each one costs network time on a hosted database.

The limits are what the code needs today. Raise one only with a reason.
Before this was measured, on 23 December 2026, the same actions took 64, 167, 97, 11, 27 and
12 round trips, plus three more per transaction for the connection test.
"""

import os
from collections.abc import Iterator
from contextlib import contextmanager

import pytest
from sqlalchemy import event

from tests.genie.support import ORDER, chatting, payloads, searched_earlier  # noqa: F401
from tests.genie.test_chat import REVIEW, adds, approve, cheap

pytestmark = pytest.mark.usefixtures("searched_earlier")


class Trips:
    count = 0


@contextmanager
def counted(app, name: str, limit: int) -> Iterator[None]:
    """Round trips: each statement, and a start and an end for each transaction.

    A transaction is one checkout of the pool. Counting it so holds whether the driver
    or the application sends BEGIN and COMMIT.
    """
    engine = app.state.db.engine.sync_engine
    trips = Trips()

    def statement(*_: object) -> None:
        trips.count += 1

    def transaction(*_: object) -> None:
        trips.count += 2

    reader = app.state.db.identity.sync_engine  # One statement a read, no transaction.
    event.listen(engine, "before_cursor_execute", statement)
    event.listen(engine, "checkout", transaction)
    event.listen(reader, "before_cursor_execute", statement)
    try:
        yield
    finally:
        event.remove(engine, "before_cursor_execute", statement)
        event.remove(engine, "checkout", transaction)
        event.remove(reader, "before_cursor_execute", statement)
    if os.environ.get("SHOW_ROUND_TRIPS"):
        print(f"\nROUND_TRIPS {name} {trips.count}")
    assert trips.count <= limit, f"{name}: {trips.count} round trips, limit {limit}"


@pytest.fixture
def chat(database_urls, seeded, owner_engine):
    return lambda **options: chatting(database_urls[1], owner_engine, **options)


async def test_round_trips_stay_within_their_limits(chat, owner_engine):
    dish = await cheap(owner_engine)
    async with chat() as c:
        c.llm.then("Hello.")
        await c.send("hello")  # The first turn also learns what the MCP server supports.

        with counted(c.app, "chat_hello", 29):
            c.llm.then("Hello again.")
            await c.send("hello")

        with counted(c.app, "chat_order_to_review", 87):
            c.llm.then(adds(dish.id), REVIEW)
            events = await c.send("order this dish for me", read=ORDER)
        (prompt,) = payloads(events, "review_required")

        with counted(c.app, "chat_approve", 65):
            placed = await c.send(**approve(prompt))
        assert payloads(placed, "order_updated")

        with counted(c.app, "web_cart_read", 5):
            cart = (await c.http.get("/api/cart")).json()

        with counted(c.app, "web_cart_add", 15):
            added = await c.http.post(
                "/api/cart/items",
                json={"dish_id": dish.id, "quantity": 1, "cart_id": cart["cart_id"]},
                headers=c.headers
                | {"if-match": f'"{cart["cart_version"]}"', "idempotency-key": "trips-add-1"},
            )
            assert added.status_code == 200, added.text

        with counted(c.app, "web_search", 7):
            assert (await c.http.get("/api/restaurants")).status_code == 200

        with counted(c.app, "web_session", 4):
            assert (await c.http.get("/api/session")).status_code == 200

        with counted(c.app, "web_profile", 4):
            assert (await c.http.get("/api/profile")).json()["address"]

        cart = added.json()
        with counted(c.app, "web_cart_quantity", 15):
            changed = await c.http.put(
                "/api/cart",
                json={
                    "cart_id": cart["cart_id"],
                    "expected_cart_version": cart["cart_version"],
                    "idempotency_key": "trips-quantity-1",
                    "items": [{"dish_id": dish.id, "quantity": 2}],
                },
                headers=c.headers,
            )
            assert changed.status_code == 200, changed.text

        order_id = payloads(placed, "order_updated")[0]["order"]["order_id"]
        with counted(c.app, "web_order_cancel", 14):
            cancelled = await c.http.post(
                f"/api/orders/{order_id}/cancel",
                json={"idempotency_key": "trips-cancel-1"},
                headers=c.headers,
            )
            assert cancelled.status_code == 200, cancelled.text
