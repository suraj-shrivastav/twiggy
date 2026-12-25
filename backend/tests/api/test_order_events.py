"""The page's stream of order snapshots (prd.md, "Live streamed updates")."""

import asyncio
import json
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

import httpx
import pytest

from app.api.orders import snapshots
from app.core import jobs
from app.core.auth import SESSION_COOKIE, load_session
from app.core.contracts import AddToCartInput, PlaceOrderInput, PreviewOrderInput
from app.genie.events import KEEPALIVE
from tests.genie.support import PROFILE
from tests.support.app import ORIGIN, register, running_app
from tests.support.commerce import Clock, open_dishes

WAIT = 5  # Seconds a test waits for a frame before it fails.


@dataclass
class Page:
    """One signed-in person with a saved profile, on a clock the test moves."""

    app: Any
    client: httpx.AsyncClient
    headers: dict[str, str]
    me: Any
    clock: Clock

    def stream(self):
        return snapshots(self.app, self.client.cookies[SESSION_COOKIE], self.me)

    async def order(self, at=None) -> str:
        """Place one order now, or book it for `at`. Returns its id."""
        shop = self.app.state.commerce
        (dish,) = await open_dishes(self.owner_engine, limit=1)
        await shop.add_to_cart(self.me, AddToCartInput(dish_id=dish.id, quantity=1))
        preview = await shop.preview_order(self.me, PreviewOrderInput(order_at=at))
        placed = await shop.place_order(
            self.me, PlaceOrderInput(confirmation_id=preview.confirmation_id)
        )
        return placed.order.order_id

    async def work(self) -> int:
        """One round of the background worker."""
        state, shop = self.app.state, self.app.state.commerce
        return await jobs.advance_due_orders(
            state.db, state.secrets, shop.clock, shop.timeline, state.feed
        )

    owner_engine: Any = None


async def signed_in(app, client, owner_engine, clock) -> Page:
    headers = await register(app, client)
    saved = await client.put("/api/profile", json=PROFILE, headers=headers)
    assert saved.status_code == 200, saved.text
    session = await load_session(app, client.cookies[SESSION_COOKIE])
    return Page(app, client, headers, session.principal, clock, owner_engine)


@pytest.fixture
async def page(database_urls, seeded, owner_engine):
    options = {
        "enable_live_tracking": True,
        "enable_meal_scheduling": True,
        "sse_keepalive_seconds": 0.02,
    }
    async with running_app(database_urls[1], owner_engine, **options) as (app, client):
        app.state.commerce.clock = clock = Clock()
        yield await signed_in(app, client, owner_engine, clock)


async def sent(stream, count: int) -> list[dict[str, Any]]:
    """The next `count` snapshots, past any keep-alive lines."""
    found: list[dict[str, Any]] = []
    async with asyncio.timeout(WAIT):
        while len(found) < count:
            frame = await anext(stream)
            if frame == KEEPALIVE:
                continue
            kind, data = frame.decode().removesuffix("\n\n").split("\n", 1)
            assert kind == "event: order_snapshot" and data.startswith("data: ")
            found.append(json.loads(data.removeprefix("data: ")))
    return found


async def quiet(stream, frames: int = 5) -> None:
    """Only keep-alive lines come for a while."""
    async with asyncio.timeout(WAIT):
        for _ in range(frames):
            assert await anext(stream) == KEEPALIVE


def statuses(found) -> dict[str, str]:
    return {s["order"]["order_id"]: s["order"]["status"] for s in found}


async def test_the_stream_opens_with_orders_in_progress_and_just_finished(page):
    now = page.clock.at
    page.clock.at = now - timedelta(minutes=76)
    long_ago = await page.order()  # Delivered an hour ago.
    page.clock.at = now - timedelta(minutes=26)
    just_now = await page.order()  # Delivered ten minutes ago.
    page.clock.at = now
    active = await page.order()

    stream = page.stream()
    found = await sent(stream, 2)

    assert statuses(found) == {just_now: "DELIVERED", active: "PLACED"}
    assert long_ago not in statuses(found)
    assert all(s["verified_at"] == "2026-12-22T07:30:00Z" for s in found)
    await quiet(stream)
    await stream.aclose()


async def test_a_change_made_by_the_worker_is_sent_as_it_happens(page):
    order = await page.order()
    stream = page.stream()
    assert statuses(await sent(stream, 1)) == {order: "PLACED"}

    page.clock.advance(minutes=3)
    assert await page.work()  # Other tests leave orders in the database too.

    (snapshot,) = await sent(stream, 1)
    assert statuses([snapshot]) == {order: "ACCEPTED"}
    assert snapshot["verified_at"] == "2026-12-22T07:33:00Z"
    await quiet(stream)  # One change, one snapshot.
    await stream.aclose()


async def test_every_five_minutes_an_active_order_is_sent_again_until_it_ends(page):
    order = await page.order()
    page.clock.advance(minutes=10, seconds=30)
    stream = page.stream()
    (first,) = await sent(stream, 1)
    assert statuses([first]) == {order: "OUT_FOR_DELIVERY"}

    page.clock.advance(minutes=4, seconds=59)
    await quiet(stream)
    page.clock.advance(seconds=1)  # Five minutes, and nothing changed.
    (again,) = await sent(stream, 1)
    assert statuses([again]) == {order: "OUT_FOR_DELIVERY"}
    assert again["verified_at"] > first["verified_at"]

    page.clock.advance(minutes=1)
    await page.work()
    assert statuses(await sent(stream, 1)) == {order: "DELIVERED"}
    page.clock.advance(minutes=5)  # It has ended: no further snapshot comes.
    await quiet(stream)
    await stream.aclose()


async def test_a_cancellation_from_another_page_is_sent(page):
    order = await page.order()
    stream = page.stream()
    await sent(stream, 1)

    cancelled = await page.client.post(
        f"/api/orders/{order}/cancel", json={"idempotency_key": "c-1"}, headers=page.headers
    )
    assert cancelled.status_code == 200, cancelled.text

    assert statuses(await sent(stream, 1)) == {order: "CANCELLED"}
    await stream.aclose()


@pytest.mark.parametrize("read", ["/api/orders/{order}", "/api/orders"])
async def test_a_step_applied_when_the_person_reads_their_orders_is_sent(page, read):
    order = await page.order()
    stream = page.stream()
    await sent(stream, 1)

    page.clock.advance(minutes=3)  # The worker has not run: the read applies the step.
    assert (await page.client.get(read.format(order=order))).status_code == 200

    assert statuses(await sent(stream, 1)) == {order: "ACCEPTED"}
    await quiet(stream)
    await stream.aclose()


async def test_an_order_placed_while_the_stream_is_open_is_sent(page):
    stream = page.stream()
    await quiet(stream)  # No order yet.

    order = await page.order()

    assert statuses(await sent(stream, 1)) == {order: "PLACED"}
    await stream.aclose()


async def test_a_booking_that_the_worker_places_is_sent(page):
    order = await page.order(at=page.clock() + timedelta(hours=1))
    stream = page.stream()
    assert statuses(await sent(stream, 1)) == {order: "SCHEDULED"}

    page.clock.advance(minutes=61)
    assert await page.work()  # Other tests leave orders in the database too.

    assert statuses(await sent(stream, 1)) == {order: "PLACED"}
    await stream.aclose()


async def test_another_persons_change_is_never_sent(page, owner_engine):
    transport = httpx.ASGITransport(app=page.app, client=("203.0.113.8", 4242))
    async with httpx.AsyncClient(
        transport=transport, base_url="http://localhost:8000", headers={"origin": ORIGIN}
    ) as client:
        other = await signed_in(page.app, client, owner_engine, page.clock)
        stream = page.stream()
        await quiet(stream)

        theirs = await other.order()
        page.clock.advance(minutes=3)
        assert await page.work()  # Other tests leave orders in the database too.

        await quiet(stream)
        their_stream = other.stream()
        assert statuses(await sent(their_stream, 1)) == {theirs: "ACCEPTED"}
        await their_stream.aclose()
        await stream.aclose()


async def test_a_session_that_ends_closes_the_stream(page):
    await page.order()
    stream = page.stream()
    await sent(stream, 1)

    assert (await page.client.post("/api/auth/logout", headers=page.headers)).status_code < 300

    async with asyncio.timeout(WAIT):
        with pytest.raises(StopAsyncIteration):
            while True:
                await anext(stream)
    assert page.app.state.feed.listening(page.me.actor_id) == 0


async def test_the_route_is_a_stream_and_is_not_taken_for_an_order_id(page):
    order = await page.order()
    cookie = page.client.cookies[SESSION_COOKIE]
    reading = asyncio.create_task(page.client.get("/api/orders/events"))
    while not page.app.state.feed.listening(page.me.actor_id):  # noqa: ASYNC110
        await asyncio.sleep(0.01)
    # The test client returns a response only when it is complete, so end the session.
    await page.client.post("/api/auth/logout", headers=page.headers)

    async with asyncio.timeout(WAIT):
        response = await reading
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.headers["cache-control"] == "no-store"
    assert f'"order_id":"{order}"' in response.text and "event: order_snapshot" in response.text
    assert cookie  # The stream was opened by the signed-in page.


async def test_the_route_refuses_an_anonymous_request(page):
    page.client.cookies.clear()
    response = await page.client.get("/api/orders/events")
    assert response.status_code == 401 and response.json()["error"]["code"] == "UNAUTHENTICATED"


async def test_with_the_switch_off_there_is_no_route_and_the_page_is_told(
    database_urls, seeded, owner_engine
):
    async with running_app(database_urls[1], owner_engine) as (app, client):
        await register(app, client)
        response = await client.get("/api/orders/events")
        features = (await client.get("/api/session")).json()["features"]
    assert response.status_code == 404 and response.json()["error"]["code"] == "NOT_FOUND"
    assert features["tracking"] is False


async def test_with_the_switch_on_the_page_is_told(page):
    assert (await page.client.get("/api/session")).json()["features"]["tracking"] is True
