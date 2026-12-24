from app.core.contracts import (
    AddToCartInput,
    CancelOrderInput,
    Meal,
    Preference,
    PreferenceKind,
    PreviewOrderInput,
)
from tests.commerce.test_checkout import place
from tests.support.commerce import Clock, commerce, customer, open_dishes


async def order(shop, me, dish):
    await shop.add_to_cart(me, AddToCartInput(dish_id=dish.id, quantity=1))
    preview = await shop.preview_order(me, PreviewOrderInput())
    return (await shop.place_order(me, place(preview))).order


async def test_memory_counts_placed_orders_of_this_person_only(db, owner_engine):
    shop = commerce(db, Clock())
    me, other = await customer(db, budget=50_000_000), await customer(db, budget=50_000_000)
    dish = (await open_dishes(owner_engine))[0]
    await order(shop, me, dish)
    shop.clock.advance(days=1)
    await order(shop, me, dish)
    memory = await shop.memory(me)
    (lunch,) = memory.habits.meals
    assert memory.meal_now is Meal.LUNCH  # The test clock.
    assert (lunch.meal, lunch.usual[0].dish_id, lunch.usual[0].times) == (Meal.LUNCH, dish.id, 2)
    assert (await shop.memory(other)).habits.orders_counted == 0


async def test_a_cancelled_order_does_not_count(db, owner_engine):
    shop = commerce(db, Clock())
    me = await customer(db, budget=50_000_000)
    placed = await order(shop, me, (await open_dishes(owner_engine))[0])
    await shop.cancel_order(me, CancelOrderInput(order_id=placed.order_id))
    assert (await shop.memory(me)).habits.orders_counted == 0


async def test_likes_are_saved_changed_and_forgotten(db):
    shop = commerce(db)
    me = await customer(db)
    await shop.remember(me, ["Paneer"], ["mushroom"])
    await shop.remember(me, ["mushroom"], [])  # A changed mind replaces the old kind.
    assert sorted((await shop.memory(me)).preferences, key=lambda p: p.term) == [
        Preference(term="mushroom", kind=PreferenceKind.LIKE),
        Preference(term="paneer", kind=PreferenceKind.LIKE),
    ]
    await shop.forget(me, "Mushroom")
    assert [p.term for p in (await shop.memory(me)).preferences] == ["paneer"]


async def test_saved_terms_are_capped(db):
    shop = commerce(db)
    me = await customer(db)
    for n in range(32):
        await shop.remember(me, [f"dish {n}"], [])
    kept = [p.term for p in (await shop.memory(me)).preferences]
    assert len(kept) == 30 and "dish 0" not in kept and "dish 31" in kept
