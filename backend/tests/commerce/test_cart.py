import asyncio

import pytest

from app.core.contracts import (
    AddToCartInput,
    City,
    Constraints,
    Diet,
    DishFilters,
    GetMenuInput,
    ItemInput,
    SearchRestaurantsInput,
    UpdateCartInput,
    ViewCartInput,
)
from app.core.errors import DomainError
from app.core.tokens import issue_delegated, resolve_bearer
from tests.support.commerce import (
    Clock,
    commerce,
    customer,
    has_allergen,
    open_dishes,
    rows,
    signed_in,
)


async def refused(code, awaitable):
    with pytest.raises(DomainError) as error:
        await awaitable
    assert error.value.code == code, error.value.envelope()
    return error.value.details


def add(dish_id, quantity=1, **extra):
    return AddToCartInput(dish_id=dish_id, quantity=quantity, **extra)


def update(cart, items, **extra):
    return UpdateCartInput(
        items=[ItemInput(dish_id=d, quantity=q) for d, q in items],
        expected_cart_version=cart.cart_version,
        **extra,
    )


async def test_search_applies_every_dish_filter_to_the_same_dish(db, owner_engine):
    shop = commerce(db)
    me = await customer(db, diet=Diet.VEG, allergens=["peanut"])
    query = SearchRestaurantsInput(
        filters=DishFilters(max_price_paise=25000, max_eta_minutes=45, max_spice_level=3), limit=50
    )
    found = await shop.search_restaurants(me, query)
    assert found.restaurants
    for match in found.restaurants:
        assert match.restaurant.city == City.PUNE and match.restaurant.is_open
        assert 1 <= len(match.matching_dishes) <= 3
        for dish in match.matching_dishes:
            assert dish.price_paise <= 25000 and dish.eta_minutes <= 45 and dish.spice_level <= 3
            assert dish.veg_type == "veg" and "peanut" not in dish.allergens
    ratings = [m.restaurant.rating for m in found.restaurants]
    assert ratings == sorted(ratings, reverse=True)
    events = await rows(
        owner_engine,
        "SELECT result_count, is_eval, surface FROM twiggy.analytics_events "
        "WHERE actor_id = :a AND event_type = 'search'",
        a=me.actor_id,
    )
    assert [tuple(e) for e in events] == [(len(found.restaurants), True, "mcp")]


async def test_search_pages_are_stable_and_cursors_belong_to_one_query(db):
    shop = commerce(db)
    me, other = await customer(db), await customer(db)
    everything = await shop.search_restaurants(me, SearchRestaurantsInput(limit=50))
    paged, cursor = [], None
    while True:
        page = await shop.search_restaurants(me, SearchRestaurantsInput(limit=3, cursor=cursor))
        paged += [m.restaurant.restaurant_id for m in page.restaurants]
        cursor = page.next_cursor
        if not cursor:
            break
    assert paged == [m.restaurant.restaurant_id for m in everything.restaurants]
    first = await shop.search_restaurants(me, SearchRestaurantsInput(limit=3))
    reused = SearchRestaurantsInput(limit=3, cursor=first.next_cursor)
    await refused("INVALID_ARGUMENT", shop.search_restaurants(other, reused))
    changed = SearchRestaurantsInput(limit=3, cursor=first.next_cursor, min_rating=4.0)
    await refused("INVALID_ARGUMENT", shop.search_restaurants(me, changed))


async def test_menu_marks_blocked_dishes_and_shows_a_closed_restaurant(db, owner_engine):
    shop = commerce(db)
    me = await customer(db, allergens=["dairy"])
    closed = (await rows(owner_engine, "SELECT id FROM twiggy.restaurants WHERE NOT is_open"))[0].id
    menu = await shop.get_menu(me, GetMenuInput(restaurant_id=closed, limit=50))
    assert menu.restaurant.is_open is False and len(menu.dishes) == 25
    blocked = [d for d in menu.dishes if "dairy" in d.allergens]
    assert blocked and all(d.availability == "RESTRICTED" for d in blocked)
    await refused("NOT_FOUND", shop.get_menu(me, GetMenuInput(restaurant_id="R999")))


async def test_add_increments_and_totals_are_computed_by_the_server(db, owner_engine):
    shop, me = commerce(db), await customer(db)
    dish = (await open_dishes(owner_engine))[0]
    first = await shop.add_to_cart(me, add(dish.id, 2))
    second = await shop.add_to_cart(me, add(dish.id, 1))
    assert second.cart_version == first.cart_version + 1
    assert [(i.dish_id, i.quantity) for i in second.items] == [(dish.id, 3)]
    assert second.total_paise == second.subtotal_paise == 3 * dish.price_paise
    assert second.fees_paise == 0 and second.blockers == [] and second.eta_minutes


async def test_cart_is_private_to_its_owner(db, owner_engine):
    shop = commerce(db)
    alice, bob = await customer(db), await customer(db)
    dish = (await open_dishes(owner_engine))[0]
    cart = await shop.add_to_cart(alice, add(dish.id))
    assert (await shop.view_cart(bob, ViewCartInput())).items == []
    await refused("NOT_FOUND", shop.view_cart(bob, ViewCartInput(cart_id=cart.cart_id)))
    await refused("NOT_FOUND", shop.add_to_cart(bob, add(dish.id, cart_id=cart.cart_id)))


async def test_blocked_dishes_cannot_be_added(db, owner_engine):
    shop = commerce(db)
    me = await customer(db, diet=Diet.VEG, allergens=["peanut"])
    peanut = (await open_dishes(owner_engine, where=has_allergen("peanut")))[0]
    meat = (await open_dishes(owner_engine, where="d.veg_type = 'nonveg'"))[0]
    with pytest.raises(DomainError) as error:
        await shop.add_to_cart(me, add(peanut.id))
    assert error.value.code in {"ALLERGEN_BLOCKED", "DIET_BLOCKED"}
    await refused("DIET_BLOCKED", shop.add_to_cart(me, add(meat.id)))
    await refused("NOT_FOUND", shop.add_to_cart(me, add("D9999")))
    assert (await shop.view_cart(me, ViewCartInput())).items == []


async def test_budget_caps_the_whole_cart_and_tools_can_only_tighten_it(db, owner_engine):
    shop = commerce(db)
    dish = (await open_dishes(owner_engine))[0]
    me = await customer(db, budget=dish.price_paise * 2)
    cart = await shop.add_to_cart(me, add(dish.id, 2))
    assert cart.max_total_paise == dish.price_paise * 2
    details = await refused("BUDGET_EXCEEDED", shop.add_to_cart(me, add(dish.id)))
    assert details == {
        "max_total_paise": dish.price_paise * 2,
        "proposed_total_paise": dish.price_paise * 3,
    }
    looser = add(dish.id, constraints=Constraints(max_total_paise=dish.price_paise * 9))
    await refused("CONSTRAINT_WEAKENING", shop.add_to_cart(me, looser))
    assert (await shop.view_cart(me, ViewCartInput())).cart_version == cart.cart_version


async def test_rejected_write_saves_neither_constraints_nor_items(db, owner_engine):
    shop, me = commerce(db), await customer(db)
    dairy = (await open_dishes(owner_engine, where=has_allergen("dairy")))[0]
    cart = await shop.add_to_cart(me, add(dairy.id))
    write = add(dairy.id, constraints=Constraints(excluded_allergens=["milk"]))
    await refused("ALLERGEN_BLOCKED", shop.add_to_cart(me, write))
    assert await shop.view_cart(me, ViewCartInput()) == cart


async def test_verified_constraint_survives_and_blocked_lines_can_only_shrink(db, owner_engine):
    shop, me = commerce(db), await customer(db)
    dairy = (await open_dishes(owner_engine, where=has_allergen("dairy")))[0]
    cart = await shop.add_to_cart(me, add(dairy.id, 2))
    bound = await shop.bind_constraints(
        await signed_in(owner_engine, me),
        cart.cart_id,
        cart.cart_version,
        Constraints(excluded_allergens=["milk"]),
    )
    assert bound.cart_version == cart.cart_version + 1
    assert bound.blockers == ["ALLERGEN_BLOCKED"]
    await refused("ALLERGEN_BLOCKED", shop.add_to_cart(me, add(dairy.id)))
    fewer = await shop.update_cart(me, update(bound, [(dairy.id, 1)]))
    assert fewer.blockers == ["ALLERGEN_BLOCKED"]
    emptied = await shop.update_cart(me, update(fewer, []))
    assert emptied.items == [] and emptied.constraints.excluded_allergens == ["dairy"]
    assert emptied.restaurant_id is None and emptied.blockers == []


async def test_discard_starts_a_fresh_draft_from_the_profile(db, owner_engine):
    shop, me = commerce(db), await customer(db)
    cart = await shop.view_cart(me, ViewCartInput())
    web = await signed_in(owner_engine, me)
    bound = await shop.bind_constraints(
        web, cart.cart_id, cart.cart_version, Constraints(max_eta_minutes=30)
    )
    fresh = await shop.discard_cart(web, bound.cart_id, bound.cart_version)
    assert fresh.cart_id != bound.cart_id and fresh.constraints.max_eta_minutes is None
    stale = add((await open_dishes(owner_engine))[0].id, cart_id=bound.cart_id)
    await refused("CART_CONFLICT", shop.add_to_cart(me, stale))


@pytest.mark.parametrize("bearer", ["evaluator", "delegated"])
async def test_a_bearer_token_cannot_use_a_first_party_action(db, owner_engine, bearer):
    shop, me = commerce(db), await customer(db, budget=10_000)
    if bearer == "delegated":
        web = await signed_in(owner_engine, me)
        secrets = shop.secrets
        me = await resolve_bearer(db, secrets, await issue_delegated(db, secrets, web, 600))
    cart = await shop.view_cart(me, ViewCartInput())
    ident, version = cart.cart_id, cart.cart_version
    tighter = Constraints(max_eta_minutes=30)
    await refused("UNAUTHENTICATED", shop.approve_budget(me, ident, version, 90_000))
    await refused("UNAUTHENTICATED", shop.bind_constraints(me, ident, version, tighter))
    await refused("UNAUTHENTICATED", shop.discard_cart(me, ident, version))
    assert await shop.view_cart(me, ViewCartInput()) == cart


async def test_only_the_approval_button_raises_the_cap(db, owner_engine):
    shop, me = commerce(db), await signed_in(owner_engine, await customer(db, budget=10_000))
    cart = await shop.view_cart(me, ViewCartInput())
    raised = await shop.approve_budget(me, cart.cart_id, cart.cart_version, 90_000)
    assert raised.max_total_paise == 90_000 and raised.cart_version == cart.cart_version + 1
    await refused("CART_CONFLICT", shop.approve_budget(me, cart.cart_id, cart.cart_version, 95_000))


async def test_one_restaurant_per_cart_unless_replacement_is_explicit(db, owner_engine):
    shop, me = commerce(db), await customer(db)
    dishes = await open_dishes(owner_engine, limit=200)
    one = dishes[0]
    other = next(d for d in dishes if d.restaurant_id != one.restaurant_id)
    cart = await shop.add_to_cart(me, add(one.id))
    details = await refused("CART_RESTAURANT_CONFLICT", shop.add_to_cart(me, add(other.id)))
    assert details == {
        "current_restaurant_id": one.restaurant_id,
        "requested_restaurant_id": other.restaurant_id,
    }
    replaced = await shop.add_to_cart(me, add(other.id, replace_cart=True))
    assert replaced.restaurant_id == other.restaurant_id and len(replaced.items) == 1
    assert replaced.cart_version == cart.cart_version + 1


async def test_competing_edits_one_wins_and_stale_one_conflicts(db, owner_engine):
    shop, me = commerce(db), await customer(db)
    dish = (await open_dishes(owner_engine))[0]
    cart = await shop.add_to_cart(me, add(dish.id))
    results = await asyncio.gather(
        shop.update_cart(me, update(cart, [(dish.id, 2)])),
        shop.update_cart(me, update(cart, [(dish.id, 3)])),
        return_exceptions=True,
    )
    codes = [r.code for r in results if isinstance(r, DomainError)]
    assert codes == ["CART_CONFLICT"]


async def test_keyed_retry_applies_once_and_changed_payload_conflicts(db, owner_engine):
    shop, me = commerce(db), await customer(db)
    dish = (await open_dishes(owner_engine))[0]
    write = add(dish.id, idempotency_key="key-1")
    first, again = await asyncio.gather(shop.add_to_cart(me, write), shop.add_to_cart(me, write))
    assert first == again and first.items[0].quantity == 1
    await refused(
        "IDEMPOTENCY_CONFLICT", shop.add_to_cart(me, add(dish.id, 2, idempotency_key="key-1"))
    )


async def test_closed_hours_block_new_items(db, owner_engine):
    clock = Clock()
    clock.advance(hours=13)  # 02:00 in India
    shop, me = commerce(db, clock), await customer(db)
    dish = (await open_dishes(owner_engine))[0]
    await refused("RESTAURANT_CLOSED", shop.add_to_cart(me, add(dish.id)))


async def test_search_finds_a_dish_by_the_words_of_its_name(db):
    shop = commerce(db)
    me = await customer(db)
    everything = await shop.search_restaurants(me, SearchRestaurantsInput(limit=50))
    name = everything.restaurants[0].matching_dishes[0].name.split(" (")[0]
    words = name.casefold().split()

    asked = " ".join(reversed(words)) + "s"  # Another order and a plural still match.
    found = await shop.search_restaurants(me, SearchRestaurantsInput(dish_name=asked, limit=50))
    assert found.restaurants
    for match in found.restaurants:
        for dish in match.matching_dishes:
            assert all(word in dish.name.casefold() for word in words)
    nothing = await shop.search_restaurants(me, SearchRestaurantsInput(dish_name="zzqx"))
    assert nothing.restaurants == []


async def test_search_finds_a_restaurant_by_part_of_its_name_and_cuisine(db):
    shop = commerce(db)
    me = await customer(db)
    everything = await shop.search_restaurants(me, SearchRestaurantsInput(limit=50))
    target = everything.restaurants[0].restaurant

    named = await shop.search_restaurants(
        me, SearchRestaurantsInput(restaurant_name=target.name.upper(), limit=50)
    )
    assert target.restaurant_id in [m.restaurant.restaurant_id for m in named.restaurants]
    assert all(target.name.casefold() in m.restaurant.name.casefold() for m in named.restaurants)

    part = target.cuisine.split()[-1].lower()  # "indian" finds North Indian and South Indian.
    by_cuisine = await shop.search_restaurants(me, SearchRestaurantsInput(cuisine=part, limit=50))
    expected = [m for m in everything.restaurants if part in m.restaurant.cuisine.casefold()]
    assert [m.restaurant.restaurant_id for m in by_cuisine.restaurants] == [
        m.restaurant.restaurant_id for m in expected
    ]
