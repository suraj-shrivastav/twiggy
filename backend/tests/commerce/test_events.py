"""Every committed addition is counted, exactly once (master H03)."""

from app.commerce import orders
from app.core.contracts import (
    CancelOrderInput,
    PlaceOrderInput,
    PreviewOrderInput,
    TrackOrderInput,
    ViewCartInput,
)
from tests.commerce.test_cart import add, update
from tests.support.commerce import commerce, customer, open_dishes, rows


async def events(owner_engine, me):
    found = await rows(
        owner_engine,
        "SELECT event_type, dish_id FROM twiggy.analytics_events WHERE actor_id = :a "
        "ORDER BY event_type, dish_id",
        a=me.actor_id,
    )
    return [tuple(row) for row in found]


async def same_restaurant(owner_engine, count):
    dishes = await open_dishes(owner_engine, limit=50)
    return [d.id for d in dishes if d.restaurant_id == dishes[0].restaurant_id][:count]


async def test_an_edit_records_each_added_or_increased_dish(db, owner_engine):
    shop, me = commerce(db), await customer(db)
    one, two, three = await same_restaurant(owner_engine, 3)
    cart = await shop.add_to_cart(me, add(one))

    more = update(cart, [(one, 2)], idempotency_key="more")
    cart = await shop.update_cart(me, more)
    await shop.update_cart(me, more)  # Replay.
    assert await events(owner_engine, me) == [("add", one)] * 2

    cart = await shop.update_cart(me, update(cart, [(two, 1), (three, 1)]))
    assert await events(owner_engine, me) == sorted(
        [("add", one)] * 2 + [("swap", two), ("swap", three)]
    )

    await shop.update_cart(me, update(cart, [(two, 1)]))
    assert len(await events(owner_engine, me)) == 4
    assert (await shop.view_cart(me, ViewCartInput())).items[0].dish_id == two


async def test_tracking_reads_the_order_and_its_history_at_one_moment(
    db, owner_engine, monkeypatch
):
    shop, me = commerce(db), await customer(db)
    await shop.add_to_cart(me, add((await open_dishes(owner_engine))[0].id))
    preview = await shop.preview_order(me, PreviewOrderInput())
    placed = await shop.place_order(me, PlaceOrderInput(confirmation_id=preview.confirmation_id))
    order_id = placed.order.order_id
    read_history = orders.events_of

    async def cancelled_between_the_reads(tx, ident):
        monkeypatch.setattr(orders, "events_of", read_history)
        await shop.cancel_order(me, CancelOrderInput(order_id=order_id))
        return await read_history(tx, ident)

    monkeypatch.setattr(orders, "events_of", cancelled_between_the_reads)
    seen = await shop.track_order(me, TrackOrderInput(order_id=order_id))
    assert seen.order.status == seen.events[-1].status == "PLACED"
    after = await shop.track_order(me, TrackOrderInput(order_id=order_id))
    assert after.order.status == after.events[-1].status == "CANCELLED"
