"""Cart tools on the real service: isolation, rejected writes and delegated bearers."""

import pytest

from app.core.tokens import issue_delegated
from tests.mcp_server.support import (
    MODES,
    call,
    evaluator,
    failure,
    mcp_client,
    serving,
)
from tests.support.commerce import customer, has_allergen, open_dishes, rows, signed_in


@pytest.fixture
def served(database_urls, seeded, owner_engine):
    return lambda: serving(database_urls[1], owner_engine)


@pytest.fixture
async def dishes(owner_engine):
    """Two dishes of one open restaurant and one of another."""
    found = await open_dishes(owner_engine, limit=40)
    first, second = found[0], found[1]
    assert first.restaurant_id == second.restaurant_id
    other = next(d for d in found if d.restaurant_id != first.restaurant_id)
    return first, second, other


@pytest.mark.parametrize("mode", MODES)
async def test_a_bearer_fills_and_edits_its_own_cart(served, dishes, mode):
    first, second, _ = dishes
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http), mode) as client:
            empty = await call(client, "view_cart")
            added = await call(client, "add_to_cart", dish_id=first.id, quantity=1)
            again = await call(client, "add_to_cart", dish_id=first.id, quantity=1)
            swapped = await call(
                client,
                "update_cart",
                items=[{"dish_id": second.id, "quantity": 3}],
                expected_cart_version=again["cart_version"],
            )
            seen = await call(client, "view_cart")

    assert empty["items"] == []
    assert [i["quantity"] for i in added["items"]] == [1]
    assert [i["quantity"] for i in again["items"]] == [2]
    assert [(i["dish_id"], i["quantity"]) for i in swapped["items"]] == [(second.id, 3)]
    assert swapped["total_paise"] == 3 * second.price_paise
    assert seen == swapped


async def test_a_retry_key_adds_once_and_refuses_other_input(served, dishes):
    first, _, _ = dishes
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http)) as client:
            write = {"dish_id": first.id, "quantity": 1, "idempotency_key": "k-1"}
            once = await call(client, "add_to_cart", **write)
            twice = await call(client, "add_to_cart", **write)
            conflict = await failure(client, "add_to_cart", **(write | {"quantity": 2}))

    assert once == twice
    assert conflict["code"] == "IDEMPOTENCY_CONFLICT"


async def test_another_bearer_cannot_see_or_touch_the_cart(served, dishes):
    first, _, _ = dishes
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http)) as mine:
            cart = await call(mine, "add_to_cart", dish_id=first.id, quantity=1)
        async with mcp_client(app, await evaluator(http)) as theirs:
            own = await call(theirs, "view_cart")
            peek = await failure(theirs, "view_cart", cart_id=cart["cart_id"])
            poke = await failure(
                theirs, "add_to_cart", dish_id=first.id, quantity=1, cart_id=cart["cart_id"]
            )

    assert own["items"] == [] and own["cart_id"] != cart["cart_id"]
    assert (peek["code"], poke["code"]) == ("NOT_FOUND", "NOT_FOUND")


async def test_rejected_writes_change_nothing(served, dishes, owner_engine):
    first, _, other = dishes
    (nut,) = await rows(
        owner_engine,
        "SELECT d.id FROM twiggy.dishes d WHERE d.restaurant_id = :r AND "
        f"{has_allergen('dairy')} ORDER BY d.id LIMIT 1",
        r=first.restaurant_id,
    )
    async with served() as (app, http):
        token = await evaluator(http)
        async with mcp_client(app, token) as client:
            before = await call(
                client,
                "add_to_cart",
                dish_id=first.id,
                quantity=1,
                constraints={"max_total_paise": 100_000},
            )
            errors = [
                await failure(client, "add_to_cart", dish_id=other.id, quantity=1),
                await failure(client, "add_to_cart", dish_id=first.id, quantity=0),
                await failure(client, "add_to_cart", dish_id=first.id, quantity="2"),
                await failure(
                    client,
                    "add_to_cart",
                    dish_id=first.id,
                    quantity=1,
                    constraints={"max_total_paise": 500_000},
                ),
                await failure(
                    client,
                    "add_to_cart",
                    dish_id=nut.id,
                    quantity=1,
                    constraints={"excluded_allergens": ["milk"]},
                ),
                await failure(
                    client,
                    "update_cart",
                    items=[],
                    expected_cart_version=before["cart_version"] + 5,
                ),
            ]
            after = await call(client, "view_cart")

    assert after == before
    assert [e["code"] for e in errors] == [
        "CART_RESTAURANT_CONFLICT",
        "INVALID_ARGUMENT",
        "INVALID_ARGUMENT",
        "CONSTRAINT_WEAKENING",
        "ALLERGEN_BLOCKED",
        "CART_CONFLICT",
    ]
    assert errors[0]["details"] == {
        "current_restaurant_id": first.restaurant_id,
        "requested_restaurant_id": other.restaurant_id,
    }


async def test_genies_delegated_bearer_reads_but_cannot_write_unplanned(
    served, dishes, db, owner_engine
):
    first, _, _ = dishes
    async with served() as (app, _):
        web = await signed_in(owner_engine, await customer(db))
        token = await issue_delegated(db, app.state.secrets, web, 600)
        async with mcp_client(app, token) as client:
            await call(client, "get_profile")
            refused = await failure(client, "add_to_cart", dish_id=first.id, quantity=1)
            cart = await call(client, "view_cart")

    assert refused["code"] == "CART_CONFLICT"
    assert cart["items"] == []
