"""The G1 foundation: one customer's journey over HTTP, isolation, and an access audit."""

import io
import json
import logging
import uuid

from sqlalchemy import text

from app.core.auth import load_session
from app.core.contracts import PlaceOrderInput, PreviewOrderInput
from app.core.telemetry import JsonFormatter
from tests.api.test_identity import PROFILE, app_client  # noqa: F401
from tests.support.app import register
from tests.support.commerce import Clock, open_dishes

# Everything each capability role may do. A new grant must be added here on purpose.
EXPECTED_GRANTS = {
    "twiggy_actor": {
        "actors": "S",
        "profiles": "SIU",
        "addresses": "SIU",
        "cities": "S",
        "restaurants": "S",
        "dishes": "S",
        "dish_allergens": "S",
        "carts": "SIU",
        "cart_memberships": "SIU",
        "cart_items": "SIUD",
        "idempotency_results": "SI",
        "analytics_events": "I",
        "orders": "S",
        "order_revisions": "S",
        "order_items": "S",
        "order_events": "S",
        # Updates are granted per column: see test_grants.
        "conversations": "SI",
        "chat_turns": "SI",
        "approval_prompts": "SI",
        "recommendation_sets": "SI",
        "recommendation_items": "SI",
        "preferences": "SID",
    },
    "twiggy_checkout": {
        "dish_embeddings": "S",
        "order_confirmations": "SI",  # U is per column: see test_grants.
        "orders": "I",
        "order_revisions": "I",
        "order_items": "I",
        "order_events": "I",
    },
    "twiggy_identity": {"actors": "SI", "web_sessions": "SID", "mcp_tokens": "SID"},
    "twiggy_limiter": {"eval_rate_hits": "SID"},
    "twiggy_worker": {
        "cities": "S",
        "restaurants": "S",
        "dishes": "S",
        "dish_allergens": "S",
        "orders": "S",
        "order_revisions": "S",
        "order_events": "SI",
        "idempotency_results": "S",  # U(result) only.
        "alembic_version": "S",
    },
    "twiggy_resolver": {"actors": "S"},
    "twiggy_app": {},
}


async def test_direct_table_grants_match_the_reviewed_matrix(db, owner_engine):
    async with owner_engine.connect() as connection:
        rows = await connection.execute(
            text(
                "SELECT r.rolname, c.relname, a.privilege_type FROM pg_class c "
                "JOIN pg_namespace n ON n.oid = c.relnamespace, "
                "LATERAL aclexplode(c.relacl) a JOIN pg_roles r ON r.oid = a.grantee "
                "WHERE n.nspname = 'twiggy' AND c.relkind = 'r' AND r.rolname LIKE 'twiggy%'"
            )
        )
        actual: dict[str, dict[str, set[str]]] = {}
        for role, table, privilege in rows:
            actual.setdefault(role, {}).setdefault(table, set()).add(privilege[0])
    expected = {
        role: {table: set(letters) for table, letters in tables.items()}
        for role, tables in EXPECTED_GRANTS.items()
        if tables
    }
    assert actual == expected


async def test_journey_from_signup_to_delivery_and_a_second_identity(
    app_client,  # noqa: F811
    owner_engine,
):
    app, client = app_client
    shop = app.state.commerce
    clock = shop.clock = Clock()
    log = io.StringIO()
    handler = logging.StreamHandler(log)
    handler.setFormatter(JsonFormatter())
    logging.getLogger("twiggy").addHandler(handler)

    csrf = await register(app, client, "journey@example.test")
    profile = PROFILE | {"diet": "nonveg", "allergens": [], "default_budget_paise": 500000}
    assert (await client.put("/api/profile", json=profile, headers=csrf)).status_code == 200
    me = (await load_session(app, client.cookies["twiggy_session"])).principal
    dish = (await open_dishes(owner_engine))[0]
    cart = (await client.get("/api/cart")).json()

    async def add(version):
        body = {"dish_id": dish.id, "quantity": 1, "cart_id": cart["cart_id"]}
        headers = csrf | {"if-match": f'"{version}"', "idempotency-key": str(uuid.uuid4())}
        return await client.post("/api/cart/items", json=body, headers=headers)

    added = (await add(cart["cart_version"])).json()
    again = (await add(added["cart_version"])).json()
    reloaded = (await client.get("/api/cart")).json()
    assert reloaded == again and reloaded["total_paise"] == 2 * dish.price_paise
    async with owner_engine.connect() as connection:
        stored = (
            await connection.execute(
                text(
                    "SELECT c.version, i.quantity FROM twiggy.carts c JOIN twiggy.cart_items i "
                    "ON i.cart_id = c.id WHERE c.id = :c"
                ),
                {"c": cart["cart_id"]},
            )
        ).one()
    assert tuple(stored) == (reloaded["cart_version"], 2)

    async def checkout():
        preview = await shop.preview_order(me, PreviewOrderInput(), surface="web")
        placed = await shop.place_order(
            me, PlaceOrderInput(confirmation_id=preview.confirmation_id), surface="web"
        )
        return preview, placed.order

    preview, order = await checkout()
    assert (await client.get("/api/cart")).json()["items"] == []
    receipt = (await client.get(f"/api/orders/{order.order_id}")).json()
    assert receipt["order"]["total_paise"] == preview.cart.total_paise
    clock.advance(minutes=20)
    delivered = (await client.get(f"/api/orders/{order.order_id}")).json()
    assert delivered["order"]["status"] == "DELIVERED" and len(delivered["events"]) == 5

    cart = (await client.get("/api/cart")).json()
    await add(cart["cart_version"])
    second_preview, second = await checkout()
    cancelled = await client.post(
        f"/api/orders/{second.order_id}/cancel", json={"idempotency_key": "c"}, headers=csrf
    )
    assert cancelled.json()["order"]["status"] == "CANCELLED"

    client.cookies.clear()
    other = await register(app, client, "second@example.test")
    await client.put("/api/profile", json=profile, headers=other)
    assert (await client.get("/api/orders")).json()["orders"] == []
    assert (await client.get("/api/cart")).json()["items"] == []
    assert (await client.get(f"/api/orders/{order.order_id}")).status_code == 404
    assert (await client.get(f"/api/cart?cart_id={cart['cart_id']}")).status_code == 404

    logging.getLogger("twiggy").removeHandler(handler)
    lines = log.getvalue()
    requests = [json.loads(line) for line in lines.splitlines() if "http_request" in line]
    assert requests and all(r["trace_id"] for r in requests)
    for private in (
        "journey@example.test",
        "correct horse battery",
        "12 Test Lane",
        preview.confirmation_id,
        second_preview.confirmation_id,
        client.cookies["twiggy_session"],
    ):
        assert private not in lines
