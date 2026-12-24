import asyncio

from app.core.contracts import CancelOrderInput, ListOrdersInput, TrackOrderInput
from app.core.jobs import advance_due_orders
from tests.commerce.test_checkout import filled, place, refused
from tests.support.commerce import customer


async def ordered(db, owner_engine):
    shop, me, _, preview = await filled(db, owner_engine)
    order = (await shop.place_order(me, place(preview))).order
    return shop, me, order.order_id


def track(order_id):
    return TrackOrderInput(order_id=order_id)


async def test_timeline_follows_the_configured_minutes(db, owner_engine):
    shop, me, order_id = await ordered(db, owner_engine)
    seen = []
    for minutes in (0, 2, 3, 5, 6):
        shop.clock.advance(minutes=minutes)
        seen.append((await shop.track_order(me, track(order_id))).order.status)
    assert seen == ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]
    final = await shop.track_order(me, track(order_id))
    offsets = [(e.at - final.order.placed_at).total_seconds() / 60 for e in final.events]
    assert offsets == [0, 2, 5, 10, 16]
    assert final.order.can_cancel is False


async def test_restarts_and_concurrent_reads_record_each_step_once(db, owner_engine):
    shop, me, order_id = await ordered(db, owner_engine)
    shop.clock.advance(minutes=20)
    await asyncio.gather(
        advance_due_orders(db, shop.secrets, shop.clock, shop.timeline),
        advance_due_orders(db, shop.secrets, shop.clock, shop.timeline),
        shop.track_order(me, track(order_id)),
    )
    result = await shop.track_order(me, track(order_id))
    assert [e.status for e in result.events] == [
        "PLACED",
        "ACCEPTED",
        "PREPARING",
        "OUT_FOR_DELIVERY",
        "DELIVERED",
    ]


async def test_cancel_until_preparing_then_refused(db, owner_engine):
    shop, me, order_id = await ordered(db, owner_engine)
    shop.clock.advance(minutes=4, seconds=59)
    cancelled = await shop.cancel_order(me, CancelOrderInput(order_id=order_id))
    assert cancelled.order.status == "CANCELLED" and cancelled.order.can_cancel is False
    shop.clock.advance(minutes=60)
    again = await shop.cancel_order(me, CancelOrderInput(order_id=order_id))
    assert again == cancelled
    events = (await shop.track_order(me, track(order_id))).events
    assert [e.status for e in events] == ["PLACED", "ACCEPTED", "CANCELLED"]

    shop, me, order_id = await ordered(db, owner_engine)
    shop.clock.advance(minutes=5)
    await refused(
        "CANCELLATION_NOT_ALLOWED", shop.cancel_order(me, CancelOrderInput(order_id=order_id))
    )


async def test_history_is_private_and_newest_first(db, owner_engine):
    shop, me, order_id = await ordered(db, owner_engine)
    stranger = await customer(db)
    await refused("NOT_FOUND", shop.track_order(stranger, track(order_id)))
    await refused("NOT_FOUND", shop.cancel_order(stranger, CancelOrderInput(order_id=order_id)))
    await refused("NOT_FOUND", shop.track_order(stranger, track("not-an-id")))
    assert (await shop.list_orders(stranger, ListOrdersInput())).orders == []
    history = await shop.list_orders(me, ListOrdersInput())
    assert [o.order_id for o in history.orders] == [order_id]
    assert history.orders[0].items[0].quantity == 1 and history.next_cursor is None
