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
    body = {
        "dish_id": dish.id,
        "quantity": 2,
        "cart_id": cart["cart_id"],
        "expected_cart_version": cart["cart_version"],
    }
    assert (await client.post("/api/cart/items", json=body)).status_code == 403
    added = await client.post("/api/cart/items", json=body, headers=csrf)
    assert added.status_code == 200, added.text
    stale = await client.post("/api/cart/items", json=body, headers=csrf)
    assert stale.json()["error"]["code"] == "CART_CONFLICT" and stale.status_code == 409

    edit = {
        "cart_id": cart["cart_id"],
        "expected_cart_version": added.json()["cart_version"],
        "items": [{"dish_id": dish.id, "quantity": 1}],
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
