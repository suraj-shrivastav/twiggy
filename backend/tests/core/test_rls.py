"""Isolation under the real restricted login role."""

import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.db.session import Role

FOUNDATION_TABLES = {
    "actors",
    "web_sessions",
    "mcp_tokens",
    "eval_rate_hits",
    "profiles",
    "addresses",
    "cities",
    "restaurants",
    "dishes",
    "dish_allergens",
    "dish_embeddings",
    "carts",
    "cart_memberships",
    "cart_items",
    "order_confirmations",
    "orders",
    "order_revisions",
    "order_items",
    "order_events",
    "idempotency_results",
    "analytics_events",
}
GENIE_TABLES = {
    "conversations",
    "chat_turns",
    "approval_prompts",
    "recommendation_sets",
    "recommendation_items",
    "preferences",
}


async def make_actor(db, disabled=False):
    actor = uuid.uuid4()
    async with db.transaction(Role.IDENTITY) as tx:
        await tx.execute(
            text(
                "INSERT INTO twiggy.actors (id, kind, expires_at, disabled_at) VALUES "
                "(:id, 'evaluator', now() + interval '1 day', "
                "CASE WHEN :disabled THEN now() END)"
            ),
            {"id": actor, "disabled": disabled},
        )
    return actor


async def make_profile(db, actor):
    async with db.transaction(Role.ACTOR, actor) as tx:
        await tx.execute(
            text(
                "INSERT INTO twiggy.profiles (actor_id, city, diet, allergens, "
                "default_budget_paise) VALUES (:a, 'Pune', 'veg', '{}', 50000)"
            ),
            {"a": actor},
        )


async def count_profiles(tx):
    return (await tx.execute(text("SELECT count(*) FROM twiggy.profiles"))).scalar_one()


async def test_every_table_forces_row_level_security(owner_engine, seeded):
    async with owner_engine.connect() as connection:
        rows = await connection.execute(
            text(
                "SELECT c.relname, c.relrowsecurity AND c.relforcerowsecurity FROM pg_class c "
                "JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname = 'twiggy' AND c.relkind = 'r'"
            )
        )
        tables = dict(rows.all())
    tables.pop("alembic_version", None)
    assert set(tables) == FOUNDATION_TABLES | GENIE_TABLES
    assert all(tables.values())


async def test_runtime_role_is_unprivileged_and_has_no_access_of_its_own(db, owner_engine):
    async with owner_engine.connect() as connection:
        flags = await connection.execute(
            text(
                "SELECT bool_or(rolsuper OR rolbypassrls OR rolcreaterole OR rolcreatedb) "
                "FROM pg_roles WHERE rolname LIKE 'twiggy%'"
            )
        )
        assert flags.scalar_one() is False
    with pytest.raises(DBAPIError, match="permission denied"):
        async with db.engine.begin() as tx:
            await tx.execute(text("SELECT * FROM twiggy.profiles"))


async def test_actor_sees_and_changes_only_their_own_rows(db):
    alice, bob = await make_actor(db), await make_actor(db)
    await make_profile(db, alice)
    async with db.transaction(Role.ACTOR, bob) as tx:
        assert await count_profiles(tx) == 0
        updated = await tx.execute(
            text("UPDATE twiggy.profiles SET default_budget_paise = 1 WHERE actor_id = :a"),
            {"a": alice},
        )
        assert updated.rowcount == 0


async def test_forged_owner_is_rejected(db):
    alice, bob = await make_actor(db), await make_actor(db)
    with pytest.raises(DBAPIError, match="row-level security"):
        async with db.transaction(Role.ACTOR, bob) as tx:
            await tx.execute(
                text(
                    "INSERT INTO twiggy.carts (owner_id, kind, state) "
                    "VALUES (:a, 'personal', 'active')"
                ),
                {"a": alice},
            )


@pytest.mark.parametrize("who", ["none", "unknown", "disabled"])
async def test_missing_or_disabled_identity_reads_no_customer_rows_or_menu(db, who):
    await make_profile(db, await make_actor(db))
    actor = None
    if who == "unknown":
        actor = uuid.uuid4()
    if who == "disabled":
        actor = await make_actor(db, disabled=True)
    async with db.transaction(Role.ACTOR, actor) as tx:
        assert await count_profiles(tx) == 0
        assert (await tx.execute(text("SELECT count(*) FROM twiggy.dishes"))).scalar_one() == 0


@pytest.mark.parametrize("fail", [False, True])
async def test_identity_does_not_leak_through_a_reused_connection(db, fail):
    alice = await make_actor(db)
    await make_profile(db, alice)
    try:
        async with db.transaction(Role.ACTOR, alice) as tx:
            assert await count_profiles(tx) == 1
            if fail:
                raise RuntimeError("roll back")
    except RuntimeError:
        pass
    for _ in range(4):
        async with db.engine.begin() as tx:
            state = await tx.execute(
                text("SELECT current_user, coalesce(current_setting('twiggy.actor_id', true), '')")
            )
            assert tuple(state.one()) == (db.engine.url.username.split(".")[0], "")


async def test_catalogue_is_read_only_for_actors(db):
    actor = await make_actor(db)
    with pytest.raises(DBAPIError, match="permission denied"):
        async with db.transaction(Role.ACTOR, actor) as tx:
            await tx.execute(text("UPDATE twiggy.dishes SET price_paise = 1"))


async def test_the_suite_leaves_the_shared_application_login_alone(db, owner_engine):
    """Roles are cluster-wide, so tests log in as their own role with the same grants."""
    async with db.engine.connect() as connection:
        login = (await connection.execute(text("SELECT session_user"))).scalar_one()
    assert login != "twiggy_app"
    memberships = text(
        "SELECT r.rolname, m.inherit_option, m.set_option FROM pg_auth_members m "
        "JOIN pg_roles r ON r.oid = m.roleid JOIN pg_roles u ON u.oid = m.member "
        "WHERE u.rolname = :login ORDER BY r.rolname"
    )
    async with owner_engine.connect() as connection:
        mine = (await connection.execute(memberships, {"login": login})).all()
        real = (await connection.execute(memberships, {"login": "twiggy_app"})).all()
    assert mine == real and len(real) == 5
