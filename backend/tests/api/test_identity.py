import asyncio
from datetime import timedelta

import pytest
from sqlalchemy import text

from app.core.errors import DomainError
from app.core.tokens import issue_delegated, resolve_bearer
from tests.support.app import anonymous, register, running_app

EVAL_BODY = {"diet": "veg", "allergens": ["peanuts"], "city": "Pune", "budget": 500}
PROFILE = {
    "city": "Pune",
    "diet": "veg",
    "allergens": ["moongphali", "Milk"],
    "default_budget_paise": 50000,
    "address": {
        "label": "Home",
        "street": "12 Test Lane",
        "locality": "Baner",
        "city": "Pune",
    },
}


async def scalar(engine, sql, **params):
    async with engine.connect() as connection:
        return (await connection.execute(text(sql), params)).scalar_one()


@pytest.fixture
async def app_client(database_urls, seeded, owner_engine):
    async with owner_engine.begin() as connection:
        await connection.execute(text("DELETE FROM twiggy.eval_rate_hits"))
    async with running_app(database_urls[1], owner_engine) as pair:
        yield pair


async def test_eval_token_creates_a_distinct_principal_with_profile_address_and_cart(
    app_client, owner_engine
):
    app, client = app_client
    tokens = []
    for _ in range(2):
        response = await client.post("/api/eval/token", json=EVAL_BODY)
        assert response.status_code == 200
        assert set(response.json()) == {"token"}
        tokens.append(response.json()["token"])
    first, second = [await resolve_bearer(app.state.db, app.state.secrets, t) for t in tokens]
    assert first.actor_id != second.actor_id
    row = await scalar(
        owner_engine,
        "SELECT (p.city, p.allergens::text, p.default_budget_paise, a.location_source, c.kind, "
        "c.state, round(extract(epoch FROM t.expires_at - t.created_at)))::text "
        "FROM twiggy.profiles p JOIN twiggy.addresses a USING (actor_id) "
        "JOIN twiggy.carts c ON c.owner_id = p.actor_id "
        "JOIN twiggy.mcp_tokens t USING (actor_id) WHERE p.actor_id = :a",
        a=first.actor_id,
    )
    assert row == "(Pune,{peanut},50000,synthetic,personal,active,86400)"
    stored = await scalar(
        owner_engine, "SELECT string_agg(token_digest, ',') FROM twiggy.mcp_tokens"
    )
    assert tokens[0] not in stored


async def test_unknown_allergen_returns_422_and_creates_nothing(app_client, owner_engine):
    _, client = app_client
    before = await scalar(owner_engine, "SELECT count(*) FROM twiggy.actors")
    response = await client.post("/api/eval/token", json=EVAL_BODY | {"allergens": ["xyz"]})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "UNKNOWN_ALLERGEN"
    assert response.json()["error"]["details"] == {"field": "allergens", "value": "xyz"}
    assert await scalar(owner_engine, "SELECT count(*) FROM twiggy.actors") == before


@pytest.mark.parametrize(
    "change",
    [
        {"budget": True},
        {"budget": -1},
        {"budget": 1.234},
        {"budget": 10**11},
        {"budget": "500"},
        {"city": "Goa"},
        {"diet": "vegan"},
        {"extra": 1},
    ],
)
async def test_invalid_eval_input_is_rejected_without_creating_anything(
    app_client, owner_engine, change
):
    _, client = app_client
    before = await scalar(owner_engine, "SELECT count(*) FROM twiggy.actors")
    response = await client.post("/api/eval/token", json=EVAL_BODY | change)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_ARGUMENT"
    assert await scalar(owner_engine, "SELECT count(*) FROM twiggy.actors") == before


async def test_rupees_convert_once_to_paise(app_client, owner_engine):
    app, client = app_client
    token = (await client.post("/api/eval/token", json=EVAL_BODY | {"budget": 299.99})).json()
    principal = await resolve_bearer(app.state.db, app.state.secrets, token["token"])
    assert (
        await scalar(
            owner_engine,
            "SELECT default_budget_paise FROM twiggy.profiles WHERE actor_id = :a",
            a=principal.actor_id,
        )
        == 29999
    )


async def test_per_minute_limit_counts_every_attempt_and_ignores_forwarding_headers(
    database_urls, owner_engine, app_client
):
    async with running_app(
        database_urls[1], owner_engine, client_ip="198.51.100.9", eval_token_limit_per_minute=3
    ) as (_, client):
        responses = await asyncio.gather(
            *[
                client.post(
                    "/api/eval/token",
                    json=EVAL_BODY | {"allergens": ["xyz"]},
                    headers={"x-forwarded-for": f"10.0.0.{i}", "fly-client-ip": f"10.1.0.{i}"},
                )
                for i in range(6)
            ]
        )
    codes = sorted(r.status_code for r in responses)
    assert codes == [422, 422, 422, 429, 429, 429]
    blocked = next(r for r in responses if r.status_code == 429)
    assert 1 <= int(blocked.headers["retry-after"]) <= 60
    assert blocked.json()["error"]["code"] == "RATE_LIMITED"


async def test_oversized_body_is_refused(app_client):
    _, client = app_client
    response = await client.post("/api/eval/token", json=EVAL_BODY | {"allergens": ["x" * 70_000]})
    assert response.status_code == 413


async def test_signup_login_profile_and_session(app_client, owner_engine):
    app, client = app_client
    assert (await client.get("/api/session")).json()["authenticated"] is False
    csrf = await register(app, client)
    state = (await client.get("/api/session")).json()
    assert state["authenticated"] is True and state["profile_complete"] is False
    assert (await client.get("/api/profile")).status_code == 404

    saved = await client.put("/api/profile", json=PROFILE, headers=csrf)
    assert saved.status_code == 200, saved.text
    body = (await client.get("/api/profile")).json()
    assert body["allergens"] == ["dairy", "peanut"]
    assert body["address"] == PROFILE["address"] | {"revision": 1, "serviceable": True}
    assert (await client.get("/api/session")).json()["profile_complete"] is True
    stored = await scalar(
        owner_engine,
        "SELECT bool_or(address_detail LIKE '%Test Lane%'::bytea) FROM twiggy.addresses",
    )
    assert stored is False


async def test_session_cookie_is_http_only_and_stored_only_as_a_digest(app_client, owner_engine):
    app, client = app_client
    await register(app, client)
    body = {"email": "cookie@example.test", "password": "correct horse battery"}
    headers = await anonymous(client)
    await client.post("/api/auth/signup", json=body, headers=headers)
    response = await client.post("/api/auth/login", json=body, headers=headers)
    header = response.headers["set-cookie"].lower()
    assert "httponly" in header and "samesite=lax" in header
    stored = await scalar(
        owner_engine, "SELECT string_agg(cookie_digest, ',') FROM twiggy.web_sessions"
    )
    assert client.cookies["twiggy_session"] not in stored


async def test_cookie_writes_need_csrf_and_an_allowed_origin(app_client):
    app, client = app_client
    csrf = await register(app, client)
    assert (await client.put("/api/profile", json=PROFILE)).status_code == 403
    wrong = await client.put("/api/profile", json=PROFILE, headers={"x-csrf-token": "nope"})
    assert wrong.json()["error"]["code"] == "CSRF_FAILED"
    foreign = await client.put(
        "/api/profile", json=PROFILE, headers=csrf | {"origin": "https://evil.test"}
    )
    assert foreign.status_code == 403
    login = await client.post(
        "/api/auth/login",
        json={"email": "a@example.test", "password": "whatever password"},
        headers={"origin": "https://evil.test"},
    )
    assert login.status_code == 403


async def test_wrong_password_and_unknown_account_look_identical(app_client):
    app, client = app_client
    await register(app, client, "known@example.test")
    headers = await anonymous(client)
    known = await client.post(
        "/api/auth/login",
        json={"email": "known@example.test", "password": "wrong password"},
        headers=headers,
    )
    unknown = await client.post(
        "/api/auth/login",
        json={"email": "nobody@example.test", "password": "wrong password"},
        headers=headers,
    )
    assert known.status_code == unknown.status_code == 401
    assert known.json() == unknown.json()


async def test_logout_revokes_the_session_and_its_delegated_bearer(app_client):
    app, client = app_client
    csrf = await register(app, client)
    cookie = client.cookies["twiggy_session"]
    from app.core.auth import load_session

    session = await load_session(app, cookie)
    bearer = await issue_delegated(app.state.db, app.state.secrets, session.principal, 600)
    assert (await resolve_bearer(app.state.db, app.state.secrets, bearer)).actor_id
    assert (await client.post("/api/auth/logout", headers=csrf, json={})).status_code == 200
    client.cookies.set("twiggy_session", cookie)
    assert (await client.get("/api/session")).json()["authenticated"] is False
    with pytest.raises(DomainError):
        await resolve_bearer(app.state.db, app.state.secrets, bearer)


async def test_expired_provider_session_is_refreshed_and_a_revoked_one_ends(app_client):
    app, client = app_client
    provider = app.state.auth_provider
    provider.expires_in = 1
    await register(app, client, "refresh@example.test")
    assert (await client.get("/api/session")).json()["authenticated"] is True
    assert provider.refreshes >= 1
    provider.signed_out.append("refresh@example.test")
    assert (await client.get("/api/session")).json()["authenticated"] is False


async def test_email_link_callback_signs_in_and_recovery_can_reset(app_client):
    app, client = app_client
    email = "verify@example.test"
    body = {"email": email, "password": "correct horse battery"}
    await client.post("/api/auth/signup", json=body, headers=await anonymous(client))
    done = await client.get(f"/api/auth/callback?code=code-{email}")
    assert done.status_code == 303
    assert "code" not in done.headers["location"]
    assert (await client.get("/api/session")).json()["authenticated"] is True
    csrf = {"x-csrf-token": (await client.get("/api/session")).json()["csrf_token"]}
    refused = await client.post(
        "/api/auth/reset", json={"password": "another long password"}, headers=csrf
    )
    assert refused.status_code == 401, "a normal session cannot reset the password"

    recovered = await client.post(
        "/api/auth/recover", json={"email": email}, headers=await anonymous(client)
    )
    assert recovered.status_code == 202
    await client.get(f"/api/auth/callback?code=recover-{email}")
    csrf = {"x-csrf-token": (await client.get("/api/session")).json()["csrf_token"]}
    reset = await client.post(
        "/api/auth/reset", json={"password": "another long password"}, headers=csrf
    )
    assert reset.status_code == 204


async def test_owner_issues_lists_and_revokes_external_tokens_others_cannot(app_client):
    app, client = app_client
    csrf = await register(app, client, "owner@example.test")
    await client.put("/api/profile", json=PROFILE, headers=csrf)
    issued = (await client.post("/api/mcp-tokens", headers=csrf, json={})).json()
    listed = (await client.get("/api/mcp-tokens")).json()["tokens"]
    assert [t["id"] for t in listed] == [issued["id"]]
    assert "token" not in listed[0]
    principal = await resolve_bearer(app.state.db, app.state.secrets, issued["token"])
    assert principal.kind == "external"

    client.cookies.clear()
    other = await register(app, client, "intruder@example.test")
    stolen = await client.delete(f"/api/mcp-tokens/{issued['id']}", headers=other)
    missing = await client.delete(
        "/api/mcp-tokens/00000000-0000-0000-0000-000000000000", headers=other
    )
    assert stolen.status_code == missing.status_code == 404
    assert stolen.json() == missing.json()
    assert (await client.get("/api/mcp-tokens")).json()["tokens"] == []

    client.cookies.clear()
    body = {"email": "owner@example.test", "password": "correct horse battery"}
    await client.post("/api/auth/login", json=body, headers=await anonymous(client))
    csrf = {"x-csrf-token": (await client.get("/api/session")).json()["csrf_token"]}
    assert (await client.delete(f"/api/mcp-tokens/{issued['id']}", headers=csrf)).status_code == 200
    with pytest.raises(DomainError):
        await resolve_bearer(app.state.db, app.state.secrets, issued["token"])


async def test_an_external_token_lasts_thirty_days_by_default(app_client, owner_engine):
    app, client = app_client
    csrf = await register(app, client, "month@example.test")
    await client.put("/api/profile", json=PROFILE, headers=csrf)
    issued = (await client.post("/api/mcp-tokens", headers=csrf, json={})).json()

    lifetime = await scalar(
        owner_engine,
        "SELECT extract(epoch FROM expires_at - created_at)::int "
        "FROM twiggy.mcp_tokens WHERE id = :t",
        t=issued["id"],
    )

    assert lifetime == 30 * 24 * 60 * 60


async def test_expired_or_garbage_bearers_are_rejected(app_client, owner_engine):
    app, client = app_client
    token = (await client.post("/api/eval/token", json=EVAL_BODY)).json()["token"]
    principal = await resolve_bearer(app.state.db, app.state.secrets, token)
    async with owner_engine.begin() as connection:
        await connection.execute(
            text(
                "UPDATE twiggy.mcp_tokens "
                "SET expires_at = now() - CAST(:d AS interval) WHERE actor_id = :a"
            ),
            {"d": timedelta(seconds=1), "a": principal.actor_id},
        )
    for bad in (token, "tg_nothing", "", "x" * 5000):
        with pytest.raises(DomainError) as refused:
            await resolve_bearer(app.state.db, app.state.secrets, bad)
        assert refused.value.code == "UNAUTHENTICATED"


async def test_readiness_reports_database_and_migration(app_client):
    _, client = app_client
    response = await client.get("/api/health/ready")
    assert response.json() == {"status": "ok", "checks": {"database": "ok", "schema": "ok"}}


@pytest.mark.parametrize(("applied", "schema"), [("9999", "ok"), ("0001", "outdated")])
async def test_readiness_accepts_a_database_ahead_of_the_code(
    app_client, owner_engine, applied, schema
):
    _, client = app_client
    async with owner_engine.begin() as tx:
        before = (
            await tx.execute(text("SELECT version_num FROM twiggy.alembic_version"))
        ).scalar_one()
        await tx.execute(text("UPDATE twiggy.alembic_version SET version_num = :v"), {"v": applied})
    try:
        checks = (await client.get("/api/health/ready")).json()["checks"]
    finally:
        async with owner_engine.begin() as tx:
            await tx.execute(
                text("UPDATE twiggy.alembic_version SET version_num = :v"), {"v": before}
            )
    assert checks["schema"] == schema


async def test_cleanup_removes_expired_synthetic_credentials_but_keeps_history(
    app_client, owner_engine
):
    from app.core.tokens import cleanup_expired

    app, client = app_client
    token = (await client.post("/api/eval/token", json=EVAL_BODY)).json()["token"]
    actor = (await resolve_bearer(app.state.db, app.state.secrets, token)).actor_id
    async with owner_engine.begin() as connection:
        await connection.execute(
            text("UPDATE twiggy.actors SET expires_at = now() - interval '1 s' WHERE id = :a"),
            {"a": actor},
        )
        await connection.execute(
            text(
                "UPDATE twiggy.mcp_tokens SET expires_at = now() - interval '1 s' "
                "WHERE actor_id = :a"
            ),
            {"a": actor},
        )
    await cleanup_expired(app.state.db)
    counts = await scalar(
        owner_engine,
        "SELECT ((SELECT count(*) FROM twiggy.mcp_tokens WHERE actor_id = :a), "
        "(SELECT count(*) FROM twiggy.actors WHERE id = :a AND disabled_at IS NOT NULL), "
        "(SELECT count(*) FROM twiggy.carts WHERE owner_id = :a))::text",
        a=actor,
    )
    assert counts == "(0,1,1)"


@pytest.mark.parametrize("field", ["label", "street", "locality"])
async def test_blank_address_text_is_rejected_and_keeps_the_saved_address(app_client, field):
    app, client = app_client
    csrf = await register(app, client)
    assert (await client.put("/api/profile", json=PROFILE, headers=csrf)).status_code == 200
    blank = PROFILE | {"address": PROFILE["address"] | {field: "   "}}
    assert (await client.put("/api/profile", json=blank, headers=csrf)).status_code == 422
    saved = (await client.get("/api/profile")).json()["address"]
    assert saved["label"] == "Home" and saved["street"] == "12 Test Lane"


@pytest.mark.parametrize(
    "budget", ["1.000000000000000000000000000001", "0.0049999999999999999999999999999"]
)
async def test_a_fraction_of_a_paisa_is_never_rounded_away(app_client, owner_engine, budget):
    _, client = app_client
    before = await scalar(owner_engine, "SELECT count(*) FROM twiggy.actors")
    body = f'{{"diet":"veg","allergens":[],"city":"Pune","budget":{budget}}}'
    response = await client.post(
        "/api/eval/token", content=body, headers={"content-type": "application/json"}
    )
    assert response.status_code == 422
    assert await scalar(owner_engine, "SELECT count(*) FROM twiggy.actors") == before


async def test_trailing_zeros_are_still_whole_paise(app_client):
    _, client = app_client
    body = '{"diet":"veg","allergens":[],"city":"Pune","budget":299.990000}'
    response = await client.post(
        "/api/eval/token", content=body, headers={"content-type": "application/json"}
    )
    assert response.status_code == 200
