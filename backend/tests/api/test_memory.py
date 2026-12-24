"""What Genie remembers, as the browser reads it and removes from it."""

import uuid

from app.core.tokens import Principal
from tests.api.test_identity import PROFILE
from tests.support.app import register, running_app
from tests.support.commerce import signed_in

TERM = "/api/preferences?term=sweet%2Fsour"


async def test_a_person_sees_and_removes_what_is_remembered(database_urls, seeded, owner_engine):
    async with running_app(database_urls[1], owner_engine, enable_preference_memory=True) as (
        app,
        client,
    ):
        assert (await client.get("/api/memory")).status_code == 401
        csrf = await register(app, client)
        saved = await client.put("/api/profile", json=PROFILE, headers=csrf)
        assert saved.status_code == 200, saved.text
        state = (await client.get("/api/session")).json()
        assert state["features"]["memory"] is True

        memory = await client.get("/api/memory")
        assert memory.status_code == 200, memory.text
        assert memory.json()["habits"] == {"orders_counted": 0, "meals": []}
        assert memory.json()["preferences"] == [] and memory.json()["meal_now"]

        me = await signed_in(owner_engine, Principal(uuid.UUID(state["actor_id"]), "customer"))
        await app.state.commerce.remember(me, ["sweet/sour"], [])
        kept = [{"term": "sweet/sour", "kind": "like"}]
        assert (await client.get("/api/memory")).json()["preferences"] == kept

        assert (await client.delete(TERM)).status_code == 403
        assert (await client.get("/api/memory")).json()["preferences"] == kept
        removed = await client.delete(TERM, headers=csrf)
        assert removed.status_code == 200 and removed.json()["preferences"] == []


async def test_with_the_switch_off_there_is_no_memory(database_urls, seeded, owner_engine):
    async with running_app(database_urls[1], owner_engine) as (app, client):
        csrf = await register(app, client)
        await client.put("/api/profile", json=PROFILE, headers=csrf)
        assert (await client.get("/api/session")).json()["features"]["memory"] is False
        assert (await client.get("/api/memory")).status_code == 404
        assert (await client.delete(TERM, headers=csrf)).status_code == 404
