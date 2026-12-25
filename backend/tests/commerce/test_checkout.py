import asyncio
from datetime import timedelta

import pytest
from sqlalchemy import text

from app.core.contracts import (
    AddToCartInput,
    ItemInput,
    PlaceOrderInput,
    PreviewOrderInput,
    UpdateCartInput,
    ViewCartInput,
)
from app.core.errors import DomainError
from tests.support.commerce import Clock, commerce, customer, open_dishes, rows, signed_in


async def refused(code, awaitable):
    with pytest.raises(DomainError) as error:
        await awaitable
    assert error.value.code == code, error.value.envelope()
    return error.value.details


async def filled(db, owner_engine, quantity=1, budget=50_000_000, clock=None, dish=None):
    """A customer with one dish in the cart and a preview of it."""
    shop = commerce(db, clock or Clock())
    me = await customer(db, budget=budget)
    # Pick before any repricing: the helper orders dishes by price.
    dish = dish or (await open_dishes(owner_engine))[0]
    await shop.add_to_cart(me, AddToCartInput(dish_id=dish.id, quantity=quantity))
    preview = await shop.preview_order(me, PreviewOrderInput())
    return shop, me, dish, preview


def place(preview, challenge=None, key=None):
    return PlaceOrderInput(
        confirmation_id=preview.confirmation_id,
        high_value_challenge=challenge,
        idempotency_key=key,
    )


async def order_count(owner_engine, me):
    sql = "SELECT count(*) AS n FROM twiggy.orders WHERE owner_id = :a"
    return (await rows(owner_engine, sql, a=me.actor_id))[0].n


async def test_preview_then_place_creates_one_immutable_order(db, owner_engine):
    shop, me, dish, preview = await filled(db, owner_engine, quantity=2)
    assert preview.cart.total_paise == 2 * dish.price_paise
    assert preview.requires_second_approval is False
    assert preview.destination_label == "Evaluation address"
    assert preview.expires_at - shop.clock() == timedelta(minutes=5)
    assert await order_count(owner_engine, me) == 0

    placed = await shop.place_order(me, place(preview))
    assert placed.outcome == "PLACED" and placed.order.status == "PLACED"
    assert placed.order.total_paise == 2 * dish.price_paise and placed.order.can_cancel
    assert (await shop.view_cart(me, ViewCartInput())).items == []
    events = await rows(
        owner_engine,
        "SELECT event_type FROM twiggy.analytics_events WHERE actor_id = :a "
        "AND event_type IN ('preview','order') ORDER BY occurred_at",
        a=me.actor_id,
    )
    assert [e.event_type for e in events] == ["preview", "order"]


async def test_consumed_confirmation_reports_the_existing_order_even_after_expiry(db, owner_engine):
    shop, me, _, preview = await filled(db, owner_engine)
    placed = await shop.place_order(me, place(preview))
    shop.clock.advance(minutes=30)
    details = await refused("CONFIRMATION_CONSUMED", shop.place_order(me, place(preview)))
    assert details == {"order_id": placed.order.order_id}


async def test_simultaneous_and_keyed_placements_make_exactly_one_order(db, owner_engine):
    shop, me, _, preview = await filled(db, owner_engine)
    results = await asyncio.gather(
        *[shop.place_order(me, place(preview)) for _ in range(3)], return_exceptions=True
    )
    codes = sorted(r.code for r in results if isinstance(r, DomainError))
    assert codes == ["CONFIRMATION_CONSUMED", "CONFIRMATION_CONSUMED"]
    assert await order_count(owner_engine, me) == 1

    shop, me, _, preview = await filled(db, owner_engine)
    first, again = await asyncio.gather(
        shop.place_order(me, place(preview, key="k")),
        shop.place_order(me, place(preview, key="k")),
    )
    assert first == again and await order_count(owner_engine, me) == 1
    await refused(
        "IDEMPOTENCY_CONFLICT", shop.place_order(me, place(preview, challenge="x", key="k"))
    )


@pytest.mark.parametrize("paise, challenged", [(200_000, False), (200_001, True)])
async def test_second_approval_only_above_two_thousand_rupees(
    db, owner_engine, priced, paise, challenged
):
    dish = (await open_dishes(owner_engine))[0]
    await priced(dish.id, paise)
    shop, me, _, preview = await filled(db, owner_engine, dish=dish)
    assert preview.requires_second_approval is challenged
    first = await shop.place_order(me, place(preview))
    if not challenged:
        assert first.outcome == "PLACED"
        return
    assert first.outcome == "HIGH_VALUE_CONFIRMATION_REQUIRED" and first.total_paise == paise
    assert first.expires_at == preview.expires_at
    assert await order_count(owner_engine, me) == 0
    assert await shop.place_order(me, place(preview)) == first
    await refused(
        "INVALID_HIGH_VALUE_CHALLENGE", shop.place_order(me, place(preview, challenge="nope"))
    )
    second = await shop.place_order(me, place(preview, first.high_value_challenge))
    assert second.outcome == "PLACED" and await order_count(owner_engine, me) == 1


async def test_a_challenge_cannot_be_supplied_before_it_was_issued(db, owner_engine, priced):
    dish = (await open_dishes(owner_engine))[0]
    await priced(dish.id, 300_000)
    shop, me, _, preview = await filled(db, owner_engine, dish=dish)
    assert preview.requires_second_approval
    await refused(
        "INVALID_HIGH_VALUE_CHALLENGE", shop.place_order(me, place(preview, challenge="early"))
    )
    assert await order_count(owner_engine, me) == 0


async def test_budget_must_be_raised_before_an_expensive_order(db, owner_engine, priced):
    dish = (await open_dishes(owner_engine))[0]
    shop, me = commerce(db), await customer(db, budget=50_000)
    await shop.add_to_cart(me, AddToCartInput(dish_id=dish.id, quantity=1))
    await priced(dish.id, 200_001)
    await refused("BUDGET_EXCEEDED", shop.preview_order(me, PreviewOrderInput()))
    cart = await shop.view_cart(me, ViewCartInput())
    web = await signed_in(owner_engine, me)
    await shop.approve_budget(web, cart.cart_id, cart.cart_version, 200_001)
    preview = await shop.preview_order(me, PreviewOrderInput())
    assert preview.requires_second_approval


async def test_stale_expired_superseded_and_foreign_confirmations_create_nothing(
    db, owner_engine, priced
):
    shop, me, dish, preview = await filled(db, owner_engine)
    other = await customer(db)
    await refused("NOT_FOUND", shop.place_order(other, place(preview)))

    newer = await shop.preview_order(me, PreviewOrderInput())
    await refused("STALE_PREVIEW", shop.place_order(me, place(preview)))

    cart = await shop.view_cart(me, ViewCartInput())
    await shop.update_cart(
        me,
        UpdateCartInput(
            items=[ItemInput(dish_id=dish.id, quantity=2)], expected_cart_version=cart.cart_version
        ),
    )
    await refused("STALE_PREVIEW", shop.place_order(me, place(newer)))

    priced_preview = await shop.preview_order(me, PreviewOrderInput())
    await priced(dish.id, dish.price_paise + 100)
    await refused("STALE_PREVIEW", shop.place_order(me, place(priced_preview)))

    late = await shop.preview_order(me, PreviewOrderInput())
    shop.clock.advance(minutes=5)
    await refused("EXPIRED_CONFIRMATION", shop.place_order(me, place(late)))
    assert await order_count(owner_engine, me) == 0


async def review_states(owner_engine, me):
    found = await rows(
        owner_engine,
        "SELECT state FROM twiggy.order_confirmations WHERE owner_id = :a ORDER BY created_at",
        a=me.actor_id,
    )
    return [row.state for row in found]


async def test_a_cart_change_marks_the_open_review_as_no_longer_valid(db, owner_engine):
    shop, me, dish, _ = await filled(db, owner_engine)
    assert await review_states(owner_engine, me) == ["pending"]
    cart = await shop.view_cart(me, ViewCartInput())
    await shop.update_cart(
        me,
        UpdateCartInput(
            items=[ItemInput(dish_id=dish.id, quantity=2)], expected_cart_version=cart.cart_version
        ),
    )
    assert await review_states(owner_engine, me) == ["invalidated"]

    await shop.preview_order(me, PreviewOrderInput())
    await shop.add_to_cart(me, AddToCartInput(dish_id=dish.id, quantity=1))
    assert await review_states(owner_engine, me) == ["invalidated", "invalidated"]


async def test_profile_change_and_closing_time_invalidate_a_review(db, owner_engine):
    shop, me, _, preview = await filled(db, owner_engine)
    async with owner_engine.begin() as connection:
        await connection.execute(
            text("UPDATE twiggy.profiles SET version = version + 1 WHERE actor_id = :a"),
            {"a": me.actor_id},
        )
    await refused("STALE_PREVIEW", shop.place_order(me, place(preview)))

    clock = Clock()
    clock.advance(hours=9, minutes=28)  # 22:28 in India, shortly before 23:00 closing
    shop, me, _, preview = await filled(db, owner_engine, clock=clock)
    clock.advance(minutes=4)
    shop.clock.advance(minutes=28)
    await refused("EXPIRED_CONFIRMATION", shop.place_order(me, place(preview)))


async def test_empty_cart_cannot_be_previewed(db):
    await refused("EMPTY_CART", commerce(db).preview_order(await customer(db), PreviewOrderInput()))


async def test_failed_placement_leaves_no_partial_order_or_event(db, owner_engine, monkeypatch):
    shop, me, _, preview = await filled(db, owner_engine)
    from app.commerce import checkout

    async def explode(*args, **kwargs):
        raise RuntimeError("after the order rows were written")

    monkeypatch.setattr(checkout, "close_cart", explode)
    with pytest.raises(RuntimeError):
        await shop.place_order(me, place(preview))
    monkeypatch.undo()
    assert await order_count(owner_engine, me) == 0
    events = await rows(
        owner_engine,
        "SELECT 1 FROM twiggy.analytics_events WHERE actor_id = :a AND event_type = 'order'",
        a=me.actor_id,
    )
    assert events == []
    assert (await shop.place_order(me, place(preview))).outcome == "PLACED"
