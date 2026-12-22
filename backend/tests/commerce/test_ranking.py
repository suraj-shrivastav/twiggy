import json

from sqlalchemy import text

from app.core.contracts import AddToCartInput, Constraints, Diet, DishFilters, ViewCartInput
from tests.support.commerce import commerce, customer, has_allergen, open_dishes, signed_in


async def embed(owner_engine, vectors):
    async with owner_engine.begin() as connection:
        await connection.execute(text("DELETE FROM twiggy.dish_embeddings"))
        for dish_id, vector in vectors.items():
            await connection.execute(
                text(
                    "INSERT INTO twiggy.dish_embeddings (dish_id, model_revision, dimensions, "
                    "input_version, input_hash, embedding) "
                    "VALUES (:d, 'test', 2, 'v1', 'h', CAST(:v AS extensions.vector))"
                ),
                {"d": dish_id, "v": json.dumps(vector)},
            )


async def test_ranking_keeps_baseline_order_without_vectors_and_never_adds_blocked_dishes(
    db, owner_engine
):
    shop, me = commerce(db), await customer(db, diet=Diet.VEG)
    veg = [d.id for d in await open_dishes(owner_engine, where="d.veg_type = 'veg'", limit=3)]
    meat = (await open_dishes(owner_engine, where="d.veg_type = 'nonveg'"))[0].id
    shortlist = [veg[0], meat, veg[1], veg[2]]
    await embed(owner_engine, {})
    plain = await shop.rank_candidates(me, shortlist, [1.0, 0.0], "test")
    assert plain.dish_ids == veg and plain.mode == "baseline"
    assert plain.fallback_reason == "missing_vectors"
    await embed(owner_engine, {veg[0]: [0, 1], veg[1]: [1, 1], veg[2]: [1, 0], meat: [1, 0]})
    ranked = await shop.rank_candidates(me, shortlist, [1.0, 0.0], "test")
    assert ranked.dish_ids == [veg[2], veg[1], veg[0]] and ranked.mode == "semantic"
    await embed(owner_engine, {})


async def ranked(shop, me, dish_ids, **criteria):
    return (await shop.rank_candidates(me, dish_ids, [1.0, 0.0], "test", **criteria)).dish_ids


async def test_ranking_counts_the_draft_total_quantity_and_cap(db, owner_engine):
    shop, me = commerce(db), await customer(db)
    dishes = await open_dishes(owner_engine, limit=50)
    first = dishes[0]
    second = next(d for d in dishes[1:] if d.restaurant_id == first.restaurant_id)
    other = next(d for d in dishes if d.restaurant_id != first.restaurant_id)
    cap = first.price_paise + second.price_paise
    cart = await shop.add_to_cart(
        me, AddToCartInput(dish_id=first.id, quantity=1, constraints={"max_total_paise": cap})
    )
    assert await ranked(shop, me, [second.id]) == [second.id]
    assert await ranked(shop, me, [second.id], quantity=2) == []
    # Another restaurant replaces the draft, so only its own price counts.
    expected = [other.id] if other.price_paise <= cart.max_total_paise else []
    assert await ranked(shop, me, [other.id]) == expected


async def test_ranking_applies_the_drafts_exclusions_and_eta(db, owner_engine):
    shop, me = commerce(db), await customer(db)
    dairy = (await open_dishes(owner_engine, where=has_allergen("dairy")))[0]
    assert await ranked(shop, me, [dairy.id]) == [dairy.id]
    web = await signed_in(owner_engine, me)
    cart = await shop.view_cart(me, ViewCartInput())
    cart = await shop.bind_constraints(
        web, cart.cart_id, cart.cart_version, Constraints(excluded_allergens=["milk"])
    )
    assert await ranked(shop, me, [dairy.id]) == []

    plain = (await open_dishes(owner_engine, where=f"NOT {has_allergen('dairy')}"))[0]
    assert await ranked(shop, me, [plain.id]) == [plain.id]
    await shop.bind_constraints(
        web, cart.cart_id, cart.cart_version, Constraints(max_eta_minutes=1)
    )
    assert await ranked(shop, me, [plain.id]) == []


async def test_ranking_applies_the_requests_filters_and_the_profile_city(db, owner_engine):
    shop, me = commerce(db), await customer(db)
    mild = (await open_dishes(owner_engine, where="d.spice_level = 0"))[0]
    elsewhere = (await open_dishes(owner_engine, city="Mumbai"))[0]
    assert await ranked(shop, me, [mild.id, elsewhere.id]) == [mild.id]
    assert await ranked(shop, me, [mild.id], filters=DishFilters(min_spice_level=1)) == []
