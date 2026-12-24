import pytest

from tests.api.test_identity import PROFILE, app_client  # noqa: F401
from tests.support.app import register
from tests.support.commerce import open_dishes


async def test_signed_in_search_menu_add_edit_and_reload(app_client, owner_engine):  # noqa: F811
    app, client = app_client
    from tests.support.commerce import Clock

    app.state.commerce.clock = Clock()
    assert (await client.get("/api/restaurants")).status_code == 401
    csrf = await register(app, client)
    profile = PROFILE | {"diet": "nonveg", "allergens": [], "default_budget_paise": 500000}
    assert (await client.put("/api/profile", json=profile, headers=csrf)).status_code == 200

    response = await client.get("/api/restaurants?max_price_paise=30000&limit=5")
    assert response.status_code == 200, response.text
    found = response.json()
    restaurant = found["restaurants"][0]["restaurant"]["restaurant_id"]
    menu = (await client.get(f"/api/restaurants/{restaurant}/menu?limit=50")).json()
    assert len(menu["dishes"]) == 25

    dish = (await open_dishes(owner_engine))[0]
    cart = (await client.get("/api/cart")).json()
    body = {"dish_id": dish.id, "quantity": 2, "cart_id": cart["cart_id"]}
    precondition = {"if-match": f'"{cart["cart_version"]}"', "idempotency-key": "add-1"}
    assert (
        await client.post("/api/cart/items", json=body, headers=precondition)
    ).status_code == 403
    added = await client.post("/api/cart/items", json=body, headers=csrf | precondition)
    assert added.status_code == 200, added.text
    stale = await client.post(
        "/api/cart/items", json=body, headers=csrf | precondition | {"idempotency-key": "add-2"}
    )
    assert stale.json()["error"]["code"] == "CART_CONFLICT" and stale.status_code == 412

    edit = {
        "cart_id": cart["cart_id"],
        "expected_cart_version": added.json()["cart_version"],
        "items": [{"dish_id": dish.id, "quantity": 1}],
        "idempotency_key": "edit-1",
    }
    assert (await client.put("/api/cart", json=edit, headers=csrf)).status_code == 200
    reloaded = (await client.get("/api/cart")).json()
    assert reloaded["total_paise"] == dish.price_paise

    approve = {
        "cart_id": cart["cart_id"],
        "expected_cart_version": reloaded["cart_version"],
        "new_cap_paise": 600000,
        "idempotency_key": "approve-1",
    }
    approved = await client.post("/api/cart/budget-approval", json=approve, headers=csrf)
    assert approved.json()["max_total_paise"] == 600000
    discard = {
        "cart_id": cart["cart_id"],
        "expected_cart_version": approved.json()["cart_version"],
        "idempotency_key": "discard-1",
    }
    fresh = await client.post("/api/cart/discard", json=discard, headers=csrf)
    assert fresh.json()["cart_id"] != cart["cart_id"] and fresh.json()["items"] == []


async def test_orders_are_read_and_cancelled_over_http(app_client, owner_engine):  # noqa: F811
    from app.core.contracts import AddToCartInput, PlaceOrderInput, PreviewOrderInput
    from tests.support.commerce import Clock

    app, client = app_client
    shop = app.state.commerce
    shop.clock = Clock()
    csrf = await register(app, client)
    profile = PROFILE | {"diet": "nonveg", "allergens": [], "default_budget_paise": 500000}
    await client.put("/api/profile", json=profile, headers=csrf)
    from app.core.auth import load_session

    me = (await load_session(app, client.cookies["twiggy_session"])).principal
    dish = (await open_dishes(owner_engine))[0]
    await shop.add_to_cart(me, AddToCartInput(dish_id=dish.id, quantity=1), surface="web")
    preview = await shop.preview_order(me, PreviewOrderInput(), surface="web")
    placed = await shop.place_order(
        me, PlaceOrderInput(confirmation_id=preview.confirmation_id), surface="web"
    )
    order_id = placed.order.order_id

    history = (await client.get("/api/orders")).json()["orders"]
    assert [o["order_id"] for o in history] == [order_id]
    assert (await client.get("/api/orders?scheduled=true")).json()["orders"] == []
    assert (await client.get(f"/api/orders/{order_id}")).json()["events"][0]["status"] == "PLACED"
    assert (
        await client.post(f"/api/orders/{order_id}/cancel", json={"idempotency_key": "c"})
    ).status_code == 403
    cancelled = await client.post(
        f"/api/orders/{order_id}/cancel", json={"idempotency_key": "c"}, headers=csrf
    )
    assert cancelled.json()["order"]["status"] == "CANCELLED"


@pytest.mark.parametrize("cart_id", ["", "x" * 129])
async def test_a_malformed_cart_id_is_a_typed_422(app_client, cart_id):  # noqa: F811
    app, client = app_client
    await register(app, client)
    response = await client.get("/api/cart", params={"cart_id": cart_id})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_ARGUMENT"
