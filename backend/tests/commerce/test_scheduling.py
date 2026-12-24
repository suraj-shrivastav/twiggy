"""A booking: approved once, placed at its time only if nothing that was approved changed."""

from datetime import timedelta

import pytest
from sqlalchemy import text

from app.core import jobs
from app.core.contracts import (
    AddToCartInput,
    CancelOrderInput,
    ListOrdersInput,
    PlaceOrderInput,
    PreviewOrderInput,
    TrackOrderInput,
    ViewCartInput,
)
from app.core.errors import DomainError
from tests.support.commerce import Clock, commerce, customer, open_dishes


@pytest.fixture
async def booking(db, seeded, owner_engine):
    """A customer with one dish in the cart, on a clock the test moves."""
    clock = Clock()
    service = commerce(db, clock)
    service.scheduling = True
    person = await customer(db)
    (dish,) = await open_dishes(owner_engine, limit=1)
    await service.add_to_cart(person, AddToCartInput(dish_id=dish.id, quantity=1))
    return service, person, clock, dish


async def book(service, person, at):
    preview = await service.preview_order(person, PreviewOrderInput(order_at=at))
    placed = await service.place_order(
        person, PlaceOrderInput(confirmation_id=preview.confirmation_id)
    )
    return preview, placed.order


async def due(service):
    return await jobs.advance_due_orders(
        service.db, service.secrets, service.clock, service.timeline
    )


async def tracked(service, person, order):
    return await service.track_order(person, TrackOrderInput(order_id=order.order_id))


async def changed(owner_engine, sql, **values):
    async with owner_engine.begin() as connection:
        await connection.execute(text(sql), values)


async def test_approval_books_and_places_nothing_yet(booking):
    service, person, clock, _ = booking
    at = clock() + timedelta(hours=1)
    preview, order = await book(service, person, at)

    assert preview.order_at == at
    assert preview.delivery_window.start == at + timedelta(minutes=preview.cart.eta_minutes)
    assert order.status == "SCHEDULED" and order.placed_at is None
    assert order.scheduled_for == at and order.can_cancel
    found = await tracked(service, person, order)
    assert [e.status for e in found.events] == ["SCHEDULED"]
    (listed,) = (await service.list_orders(person, ListOrdersInput())).orders
    assert listed.status == "SCHEDULED" and listed.scheduled_for == at
    assert (await service.view_cart(person, ViewCartInput())).items == []


@pytest.mark.parametrize(
    "delta", [timedelta(seconds=-1), timedelta(seconds=30), timedelta(days=7, seconds=1)]
)
async def test_a_time_outside_the_range_is_refused(booking, delta):
    service, person, clock, _ = booking
    with pytest.raises(DomainError) as refused:
        await service.preview_order(person, PreviewOrderInput(order_at=clock() + delta))
    assert refused.value.details["reason"] == "order_time_out_of_range"


async def test_a_time_without_an_offset_is_refused(booking):
    service, person, clock, _ = booking
    naive = (clock() + timedelta(hours=1)).replace(tzinfo=None)
    with pytest.raises(DomainError) as refused:
        await service.preview_order(person, PreviewOrderInput(order_at=naive))
    assert refused.value.details["reason"] == "order_time_out_of_range"


async def test_the_flag_off_refuses_a_booking(booking):
    service, person, clock, _ = booking
    service.scheduling = False
    with pytest.raises(DomainError) as refused:
        await service.preview_order(
            person, PreviewOrderInput(order_at=clock() + timedelta(hours=1))
        )
    assert refused.value.details["reason"] == "scheduling_unavailable"


async def test_opening_hours_are_judged_at_the_booked_time(booking):
    service, person, clock, _ = booking
    night = clock() + timedelta(hours=14)  # 03:00 in India.
    with pytest.raises(DomainError) as refused:
        await service.preview_order(person, PreviewOrderInput(order_at=night))
    assert refused.value.code == "RESTAURANT_CLOSED"

    clock.advance(hours=14)  # Closed now, open at lunch.
    with pytest.raises(DomainError):
        await service.preview_order(person, PreviewOrderInput())
    _, order = await book(service, person, clock() + timedelta(hours=10))
    assert order.status == "SCHEDULED"


async def test_an_approval_used_after_its_time_is_stale(booking):
    service, person, clock, _ = booking
    preview = await service.preview_order(
        person, PreviewOrderInput(order_at=clock() + timedelta(minutes=2))
    )
    clock.advance(minutes=3)
    with pytest.raises(DomainError) as refused:
        await service.place_order(person, PlaceOrderInput(confirmation_id=preview.confirmation_id))
    assert refused.value.code == "STALE_PREVIEW"


async def test_a_booking_can_be_cancelled_and_is_then_never_placed(booking):
    service, person, clock, _ = booking
    _, order = await book(service, person, clock() + timedelta(hours=1))
    await service.cancel_order(
        person, CancelOrderInput(order_id=order.order_id, idempotency_key="cancel-booking-1")
    )
    clock.advance(hours=1)
    await due(service)
    found = await tracked(service, person, order)
    assert found.order.status == "CANCELLED" and found.order.placed_at is None


async def test_it_is_placed_once_at_its_time(booking):
    service, person, clock, _ = booking
    _, order = await book(service, person, clock() + timedelta(hours=1))
    await due(service)
    assert (await tracked(service, person, order)).order.status == "SCHEDULED"

    clock.advance(hours=1)
    await due(service)
    await due(service)
    found = await tracked(service, person, order)
    assert found.order.status == "PLACED" and found.order.placed_at == clock()
    assert found.order.scheduled_for is None
    assert [e.status for e in found.events] == ["SCHEDULED", "PLACED"]

    clock.advance(minutes=20)  # Then the normal timeline.
    assert (await tracked(service, person, order)).order.status == "DELIVERED"


CHANGES = {
    "price_changed": (
        "UPDATE twiggy.dishes SET price_paise = price_paise + 100 WHERE id = :d",
        "UPDATE twiggy.dishes SET price_paise = price_paise - 100 WHERE id = :d",
    ),
    "dish_unavailable": (
        "UPDATE twiggy.dishes SET available = false WHERE id = :d",
        "UPDATE twiggy.dishes SET available = true WHERE id = :d",
    ),
    "restaurant_closed": (
        "UPDATE twiggy.restaurants SET is_open = false WHERE id = :r",
        "UPDATE twiggy.restaurants SET is_open = true WHERE id = :r",
    ),
    "address_changed": (
        "UPDATE twiggy.addresses SET label = 'Office' WHERE actor_id = :a",
        "SELECT 1",
    ),
}


@pytest.mark.parametrize("reason", list(CHANGES))
async def test_a_change_after_approval_is_not_placed(booking, owner_engine, reason):
    service, person, clock, dish = booking
    _, order = await book(service, person, clock() + timedelta(hours=1))
    values = {"d": dish.id, "r": dish.restaurant_id, "a": person.actor_id}
    change, undo = CHANGES[reason]
    used = {k: v for k, v in values.items() if f":{k}" in change}
    await changed(owner_engine, change, **used)
    try:
        clock.advance(hours=1)
        await due(service)
        await due(service)
    finally:
        await changed(owner_engine, undo, **{k: v for k, v in used.items() if f":{k}" in undo})

    found = await tracked(service, person, order)
    assert found.order.status == "ACTION_REQUIRED" and found.order.placed_at is None
    assert found.order.can_cancel and found.order.scheduled_for is not None
    assert [(e.status, e.reason) for e in found.events] == [
        ("SCHEDULED", None),
        ("ACTION_REQUIRED", reason),
    ]


async def test_an_allergy_added_after_approval_blocks_it(booking, owner_engine):
    service, person, clock, dish = booking
    _, order = await book(service, person, clock() + timedelta(hours=1))
    await changed(
        owner_engine,
        "UPDATE twiggy.profiles SET allergens = ARRAY['dairy','egg','gluten','peanut',"
        "'shellfish','soy','tree_nut'] WHERE actor_id = :a",
        a=person.actor_id,
    )
    clock.advance(hours=1)
    await due(service)
    found = await tracked(service, person, order)
    assert found.order.status == "ACTION_REQUIRED"
    assert found.events[-1].reason in ("allergen_blocked", "diet_blocked")


async def test_a_worker_that_is_too_late_does_not_place(booking):
    service, person, clock, _ = booking
    _, order = await book(service, person, clock() + timedelta(hours=1))
    clock.advance(hours=1, minutes=31)
    await due(service)
    found = await tracked(service, person, order)
    assert found.order.status == "ACTION_REQUIRED" and found.events[-1].reason == "missed"


async def test_the_schedule_lists_only_orders_not_yet_placed(booking):
    service, person, clock, dish = booking
    _, order = await book(service, person, clock() + timedelta(hours=1))
    await service.add_to_cart(person, AddToCartInput(dish_id=dish.id, quantity=1))
    now = await service.preview_order(person, PreviewOrderInput())
    await service.place_order(person, PlaceOrderInput(confirmation_id=now.confirmation_id))

    assert len((await service.list_orders(person, ListOrdersInput())).orders) == 2
    booked = (await service.list_orders(person, ListOrdersInput(scheduled=True))).orders
    assert [o.order_id for o in booked] == [order.order_id]

    clock.advance(hours=1)
    await due(service)
    assert (await service.list_orders(person, ListOrdersInput(scheduled=True))).orders == []
