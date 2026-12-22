"""The browser contract of master plan C1: session shape and CSRF on every cookie write."""

import pytest

from tests.api.test_identity import PROFILE, app_client  # noqa: F401
from tests.support.app import anonymous, register
from tests.support.commerce import Clock, open_dishes

BODY = {"email": "contract@example.test", "password": "correct horse battery"}
ANONYMOUS_WRITES = [
    ("/api/auth/signup", BODY),
    ("/api/auth/login", BODY),
    ("/api/auth/recover", {"email": BODY["email"]}),
]


async def test_an_anonymous_session_offers_a_pre_login_csrf_nonce(app_client):  # noqa: F811
    _, client = app_client
    response = await client.get("/api/session")
    state = response.json()
    assert state == {
        "authenticated": False,
        "actor_id": None,
        "profile_complete": False,
        "csrf_token": state["csrf_token"],
        "features": {},
    }
    assert state["csrf_token"]
    assert "httponly" in response.headers["set-cookie"].lower()
    assert (await client.get("/api/session")).json()["csrf_token"] == state["csrf_token"]


@pytest.mark.parametrize(("path", "body"), ANONYMOUS_WRITES)
async def test_pre_login_writes_need_the_nonce_and_an_origin(app_client, path, body):  # noqa: F811
    _, client = app_client
    headers = await anonymous(client)
    assert (await client.post(path, json=body)).status_code == 403
    wrong = await client.post(path, json=body, headers={"x-csrf-token": "nope"})
    assert wrong.json()["error"]["code"] == "CSRF_FAILED"
    del client.headers["origin"]
    assert (await client.post(path, json=body, headers=headers)).status_code == 403


async def test_signup_login_and_logout_return_the_planned_shapes(app_client):  # noqa: F811
    _, client = app_client
    headers = await anonymous(client)
    signed_up = await client.post("/api/auth/signup", json=BODY, headers=headers)
    assert signed_up.status_code == 202
    assert signed_up.json() == {"verification_required": True}

    login = await client.post("/api/auth/login", json=BODY, headers=headers)
    assert login.status_code == 200, login.text
    session = login.json()
    assert session["authenticated"] is True and session["actor_id"]
    assert session == (await client.get("/api/session")).json()

    out = await client.post(
        "/api/auth/logout", headers={"x-csrf-token": session["csrf_token"]}, json={}
    )
    assert out.status_code == 200
    assert out.json()["authenticated"] is False and out.json()["actor_id"] is None
    again = await client.post("/api/auth/login", json=BODY, headers=await anonymous(client))
    assert again.status_code == 200


async def test_a_signed_in_browser_can_switch_account_with_its_session_token(app_client):  # noqa: F811
    app, client = app_client
    session_headers = await register(app, client)
    first = (await client.get("/api/session")).json()["actor_id"]
    other = {"email": "other-account@example.test", "password": BODY["password"]}
    signup = await client.post("/api/auth/signup", json=other, headers=session_headers)
    assert signup.status_code == 202
    switched = await client.post("/api/auth/login", json=other, headers=session_headers)
    assert switched.status_code == 200
    assert switched.json()["actor_id"] != first


async def test_profile_uses_the_planned_address_and_reports_revisions(app_client):  # noqa: F811
    app, client = app_client
    csrf = await register(app, client)
    saved = await client.put("/api/profile", json=PROFILE, headers=csrf)
    assert saved.status_code == 200, saved.text
    body = saved.json()
    assert body["revision"] == 1
    assert body["address"] == PROFILE["address"] | {"revision": 1, "serviceable": True}

    again = await client.put("/api/profile", json=PROFILE, headers=csrf)
    assert again.json()["revision"] == 2 and again.json()["address"]["revision"] == 2


@pytest.mark.parametrize(
    "change",
    [{"city": "Mumbai"}, {"lat": 18.5, "lng": 73.8}, {"detail": "old shape"}],
)
async def test_profile_refuses_another_city_or_client_chosen_precision(app_client, change):  # noqa: F811
    app, client = app_client
    csrf = await register(app, client)
    body = PROFILE | {"address": PROFILE["address"] | change}
    assert (await client.put("/api/profile", json=body, headers=csrf)).status_code == 422


async def test_token_list_and_delete_report_revocation(app_client):  # noqa: F811
    app, client = app_client
    csrf = await register(app, client)
    issued = (await client.post("/api/mcp-tokens", headers=csrf, json={})).json()
    listed = (await client.get("/api/mcp-tokens")).json()["tokens"]
    assert listed[0]["revoked_at"] is None

    url = f"/api/mcp-tokens/{issued['id']}"
    deleted = await client.delete(url, headers=csrf)
    assert deleted.status_code == 200
    assert deleted.json()["id"] == issued["id"] and deleted.json()["revoked_at"]
    assert (await client.delete(url, headers=csrf)).json() == deleted.json()
    assert (await client.get("/api/mcp-tokens")).json()["tokens"] == [deleted.json()]


async def _draft(app, client, owner_engine):
    """A signed-in customer with an empty cart and one dish that is open now."""
    app.state.commerce.clock = Clock()
    csrf = await register(app, client)
    profile = PROFILE | {"diet": "nonveg", "allergens": [], "default_budget_paise": 500_000}
    await client.put("/api/profile", json=profile, headers=csrf)
    cart = (await client.get("/api/cart")).json()
    dish = (await open_dishes(owner_engine))[0]
    body = {"cart_id": cart["cart_id"], "dish_id": dish.id, "quantity": 1}
    return csrf, cart, body


def _precondition(csrf, version, key="add-1"):
    return csrf | {"if-match": f'"{version}"', "idempotency-key": key}


async def test_adding_needs_a_quoted_version_and_a_key(app_client, owner_engine):  # noqa: F811
    app, client = app_client
    csrf, cart, body = await _draft(app, client, owner_engine)
    for headers in (
        csrf | {"idempotency-key": "add-1"},
        csrf | {"if-match": '"1"'},
        csrf | {"if-match": "1", "idempotency-key": "add-1"},
    ):
        refused = await client.post("/api/cart/items", json=body, headers=headers)
        assert refused.status_code == 422, refused.text
    assert (await client.get("/api/cart")).json()["items"] == []


async def test_a_stale_if_match_is_412_and_a_retry_replays(app_client, owner_engine):  # noqa: F811
    app, client = app_client
    csrf, cart, body = await _draft(app, client, owner_engine)
    version = cart["cart_version"]
    headers = _precondition(csrf, version)
    first = await client.post("/api/cart/items", json=body, headers=headers)
    assert first.status_code == 200, first.text
    retry = await client.post("/api/cart/items", json=body, headers=headers)
    assert retry.json() == first.json()

    stale = await client.post(
        "/api/cart/items", json=body, headers=_precondition(csrf, version, "add-2")
    )
    assert stale.status_code == 412 and stale.json()["error"]["code"] == "CART_CONFLICT"
    changed = await client.post("/api/cart/items", json=body | {"quantity": 2}, headers=headers)
    assert changed.status_code == 409
    assert changed.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"


async def test_editing_and_cancelling_need_a_logical_key(app_client, owner_engine):  # noqa: F811
    app, client = app_client
    csrf, cart, _ = await _draft(app, client, owner_engine)
    edit = {"cart_id": cart["cart_id"], "expected_cart_version": cart["cart_version"], "items": []}
    assert (await client.put("/api/cart", json=edit, headers=csrf)).status_code == 422
    cancel = await client.post(
        "/api/orders/00000000-0000-0000-0000-000000000000/cancel", json={}, headers=csrf
    )
    assert cancel.status_code == 422
