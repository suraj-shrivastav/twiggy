"""Expired replay material is erased. The key stays, so it can never act twice."""

from sqlalchemy import text

from app.core.contracts import AddToCartInput, PlaceOrderInput, PreviewOrderInput
from app.core.jobs import clear_expired_replays
from tests.commerce.test_cart import refused
from tests.support.commerce import commerce, customer, open_dishes, rows


async def test_expired_results_are_cleared_and_placements_kept(db, owner_engine):
    shop, me = commerce(db), await customer(db)
    dish = (await open_dishes(owner_engine))[0]
    write = AddToCartInput(dish_id=dish.id, quantity=1, idempotency_key="add")
    await shop.add_to_cart(me, write)
    preview = await shop.preview_order(me, PreviewOrderInput())
    order = PlaceOrderInput(confirmation_id=preview.confirmation_id, idempotency_key="place")
    placed = await shop.place_order(me, order)
    async with owner_engine.begin() as connection:
        await connection.execute(
            text(
                "UPDATE twiggy.idempotency_results SET expires_at = now() - interval '1 minute' "
                "WHERE actor_id = :a AND expires_at IS NOT NULL"
            ),
            {"a": me.actor_id},
        )

    await clear_expired_replays(db)

    kept = await rows(
        owner_engine,
        "SELECT operation, result IS NULL AS cleared FROM twiggy.idempotency_results "
        "WHERE actor_id = :a ORDER BY operation",
        a=me.actor_id,
    )
    assert [tuple(row) for row in kept] == [("add_to_cart", True), ("place_order", False)]
    await refused("IDEMPOTENCY_EXPIRED", shop.add_to_cart(me, write))
    assert (await shop.place_order(me, order)).order == placed.order
