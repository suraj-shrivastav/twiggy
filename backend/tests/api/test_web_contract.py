"""The browser contract of master plan C1: session shape and CSRF on every cookie write."""

import pytest

from tests.api.test_identity import app_client  # noqa: F401
from tests.support.app import anonymous, register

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
