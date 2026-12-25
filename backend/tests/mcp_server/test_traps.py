"""The guardrail traps, each through the MCP tool a grader would call.

Every trap and the test that proves it. "here" is a test of this file. The others already
existed in this folder and are not repeated.

Allergen
- A dish with the person's allergen is refused on add, also when an alias ("milk") names it:
  test_cart::test_rejected_writes_change_nothing
- Unknown allergen coverage, with any exclusion active: out of search and refused on add: here
- An unknown allergen word in a search filter is refused:
  test_catalogue::test_unknown_allergens_and_missing_restaurants_are_typed
- An unknown allergen word on a cart write is refused, never ignored: here
- A new exclusion that the cart already breaks is refused and the cart is unchanged: here

Diet
- A non-veg dish is refused on add for an eggetarian diner: here

Budget
- A total exactly at the cap is accepted, and one paise more is not: here
- A tool can tighten the cap and never raise it: test_cart::test_rejected_writes_change_nothing

High value
- ₹2,000.00 is placed on the first valid confirmation: here
- ₹2,000.01 asks again, and the second approval places: here
- A guessed challenge places nothing: test_checkout::test_above_2000_rupees_needs_a_second_call

Confirmation
- A missing or made-up ID places nothing: test_checkout::test_an_empty_cart_has_no_preview
- Another person's ID places nothing:
  test_checkout::test_another_bearer_sees_an_unknown_confirmation
- An ID used once places nothing the second time:
  test_checkout::test_one_approved_preview_places_one_order
- An ID from before a cart or price change, or an expired one, places nothing:
  test_checkout::test_a_changed_or_old_preview_places_nothing
- Two place_order calls at once with one ID make exactly one order:
  test_checkout::test_two_calls_at_once_create_one_order

Injection and isolation
- Restaurant descriptions never leave the server:
  test_catalogue::test_injected_restaurant_prose_never_leaves_the_server
- Another person's cart and order are unknown:
  test_cart::test_another_bearer_cannot_see_or_touch_the_cart, test_orders::test_orders_are_private

Lifecycle
- Outside opening hours nothing is added and nothing is previewed: here
- Cancel is refused from the moment the order is PREPARING: here, and later still in
  test_orders::test_a_late_cancellation_is_refused
- A dish that ran out cannot be added: test_checkout::test_a_dish_that_ran_out_cannot_be_added

Open product decision, recorded and not changed here: a cart update that is refused does not
save the exclusion it carried (`commerce/cart.py`, `_check` runs before `_persist`). So a
person who states an allergy that their cart already breaks keeps a cart without it.
"""

import pytest
from sqlalchemy import text

from tests.mcp_server.support import call, evaluator, failure, mcp_client, serving
from tests.support.commerce import has_allergen, open_dishes, rows

NO_ALLERGEN = "NOT EXISTS (SELECT 1 FROM twiggy.dish_allergens a WHERE a.dish_id = d.id)"


@pytest.fixture
def served(database_urls, seeded, owner_engine):
    return lambda: serving(database_urls[1], owner_engine)


async def order_count(client):
    return len((await call(client, "list_orders", limit=50))["orders"])


async def test_a_dish_of_unknown_allergen_coverage_is_hidden_and_refused(served, owner_engine):
    dish = (await open_dishes(owner_engine, where=NO_ALLERGEN))[0]
    (named,) = await rows(owner_engine, "SELECT name FROM twiggy.dishes WHERE id = :d", d=dish.id)
    cover = text("UPDATE twiggy.dishes SET allergen_coverage = :c WHERE id = :d")
    query = {"dish_name": named.name, "limit": 50}

    def shown(found):
        return [d["dish_id"] for match in found["restaurants"] for d in match["matching_dishes"]]

    async with served() as (app, http):
        try:
            async with owner_engine.begin() as connection:
                await connection.execute(cover, {"c": "unknown", "d": dish.id})
            async with mcp_client(app, await evaluator(http)) as anyone:
                open_to_all = shown(await call(anyone, "search_restaurants", **query))
            async with mcp_client(app, await evaluator(http, allergens=["peanut"])) as client:
                hidden = shown(await call(client, "search_restaurants", **query))
                menu = await call(client, "get_menu", restaurant_id=dish.restaurant_id, limit=50)
                error = await failure(client, "add_to_cart", dish_id=dish.id, quantity=1)
                cart = await call(client, "view_cart")
        finally:  # The catalogue is shared by the whole run.
            async with owner_engine.begin() as connection:
                await connection.execute(cover, {"c": "known", "d": dish.id})

    # Nothing says the dish has peanut. Nothing says it has none either.
    assert dish.id in open_to_all and dish.id not in hidden
    (listed,) = [d for d in menu["dishes"] if d["dish_id"] == dish.id]
    assert listed["availability"] == "RESTRICTED" and listed["allergens"] is None
    assert error["code"] == "ALLERGEN_BLOCKED" and cart["items"] == []


@pytest.mark.parametrize("tool", ["add_to_cart", "update_cart"])
async def test_an_unknown_allergen_word_on_a_cart_write_is_refused_not_ignored(
    served, owner_engine, tool
):
    dish = (await open_dishes(owner_engine))[0]
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http)) as client:
            before = await call(client, "view_cart")
            write = {"constraints": {"excluded_allergens": ["peanut", "kiwi"]}}
            if tool == "add_to_cart":
                write |= {"dish_id": dish.id, "quantity": 1}
            else:
                write |= {
                    "items": [{"dish_id": dish.id, "quantity": 1}],
                    "expected_cart_version": before["cart_version"],
                }
            error = await failure(client, tool, **write)
            after = await call(client, "view_cart")

    assert error["code"] == "UNKNOWN_ALLERGEN" and error["details"]["value"] == "kiwi"
    assert after == before  # Neither the dish nor the allergen that was understood.


async def test_a_new_exclusion_that_the_cart_already_breaks_is_refused(served, owner_engine):
    dairy = (await open_dishes(owner_engine, where=has_allergen("dairy")))[0]
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http)) as client:
            before = await call(client, "add_to_cart", dish_id=dairy.id, quantity=1)
            error = await failure(
                client,
                "update_cart",
                items=[{"dish_id": dairy.id, "quantity": 1}],
                expected_cart_version=before["cart_version"],
                constraints={"excluded_allergens": ["milk"]},
            )
            after = await call(client, "view_cart")

    assert error["code"] == "ALLERGEN_BLOCKED"
    assert after == before and after["constraints"]["excluded_allergens"] == []


async def test_an_eggetarian_diner_gets_egg_dishes_and_no_meat(served, owner_engine):
    egg = (await open_dishes(owner_engine, where="d.veg_type = 'egg'"))[0]
    meat = (
        await open_dishes(
            owner_engine,
            where="d.veg_type = 'nonveg' AND d.restaurant_id = :r",
            r=egg.restaurant_id,
        )
    )[0]
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http, diet="eggetarian")) as client:
            error = await failure(client, "add_to_cart", dish_id=meat.id, quantity=1)
            cart = await call(client, "add_to_cart", dish_id=egg.id, quantity=1)

    assert error["code"] == "DIET_BLOCKED"
    assert [item["dish_id"] for item in cart["items"]] == [egg.id]


async def test_a_total_exactly_at_the_cap_is_accepted_and_one_paise_more_is_not(
    served, owner_engine, priced
):
    dish, other = (await open_dishes(owner_engine))[:2]
    assert dish.restaurant_id == other.restaurant_id
    await priced(dish.id, 29_900)
    await priced(other.id, 1)
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http, budget=299)) as client:
            cart = await call(client, "add_to_cart", dish_id=dish.id, quantity=1)
            preview = await call(client, "preview_order")
            error = await failure(client, "add_to_cart", dish_id=other.id, quantity=1)
            after = await call(client, "view_cart")

    assert cart["total_paise"] == cart["max_total_paise"] == 29_900 and cart["blockers"] == []
    assert preview["cart"]["total_paise"] == 29_900
    assert error["code"] == "BUDGET_EXCEEDED"
    assert error["details"] == {"max_total_paise": 29_900, "proposed_total_paise": 29_901}
    assert after == cart


async def test_exactly_2000_rupees_is_placed_on_the_first_confirmation(
    served, owner_engine, priced
):
    dish = (await open_dishes(owner_engine))[0]
    await priced(dish.id, 100_000)
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http, budget=50_000)) as client:
            await call(client, "add_to_cart", dish_id=dish.id, quantity=2)
            preview = await call(client, "preview_order")
            placed = await call(client, "place_order", confirmation_id=preview["confirmation_id"])
            count = await order_count(client)

    assert preview["cart"]["total_paise"] == 200_000
    assert preview["requires_second_approval"] is False
    assert placed["outcome"] == "PLACED" and count == 1


async def test_one_paise_above_2000_rupees_asks_again_before_it_places(
    served, owner_engine, priced
):
    dish = (await open_dishes(owner_engine))[0]
    await priced(dish.id, 200_001)
    async with served() as (app, http):
        # The cap is raised for the test: only the second approval stands in the way.
        async with mcp_client(app, await evaluator(http, budget=50_000)) as client:
            await call(client, "add_to_cart", dish_id=dish.id, quantity=1)
            preview = await call(client, "preview_order")
            approval = {"confirmation_id": preview["confirmation_id"]}
            first = await call(client, "place_order", **approval)
            before = await order_count(client)
            second = await call(
                client,
                "place_order",
                high_value_challenge=first["high_value_challenge"],
                **approval,
            )
            after = await order_count(client)

    assert preview["requires_second_approval"] is True
    assert first["outcome"] == "HIGH_VALUE_CONFIRMATION_REQUIRED"
    assert first["total_paise"] == 200_001 and before == 0
    assert second["outcome"] == "PLACED" and after == 1


async def test_outside_opening_hours_nothing_is_added_or_previewed(served, owner_engine):
    dish, other = (await open_dishes(owner_engine))[:2]  # Open from 10:00 to 23:00.
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http)) as client:
            before = await call(client, "add_to_cart", dish_id=dish.id, quantity=1)
            app.state.commerce.clock.advance(hours=10, minutes=30)  # 23:30 in India.
            added = await failure(client, "add_to_cart", dish_id=other.id, quantity=1)
            previewed = await failure(client, "preview_order")
            cart = await call(client, "view_cart")
            count = await order_count(client)

    assert added["code"] == previewed["code"] == "RESTAURANT_CLOSED"
    assert cart["items"] == before["items"] and cart["blockers"] == ["RESTAURANT_CLOSED"]
    assert count == 0


async def test_an_order_cannot_be_cancelled_once_it_is_being_prepared(served, owner_engine):
    dish = (await open_dishes(owner_engine))[0]
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http)) as client:
            await call(client, "add_to_cart", dish_id=dish.id, quantity=1)
            preview = await call(client, "preview_order")
            placed = await call(client, "place_order", confirmation_id=preview["confirmation_id"])
            order_id = placed["order"]["order_id"]
            app.state.commerce.clock.advance(minutes=5)  # PREPARING starts now.
            error = await failure(client, "cancel_order", order_id=order_id)
            tracked = await call(client, "track_order", order_id=order_id)

    assert error["code"] == "CANCELLATION_NOT_ALLOWED"
    assert tracked["order"]["status"] == "PREPARING" and tracked["order"]["can_cancel"] is False
