"""Chat turns that save, use and forget what a person usually orders and likes."""

from datetime import timedelta

import pytest

from app.core.contracts import AddToCartInput, PreviewOrderInput
from app.core.errors import DomainError, ErrorCode
from app.core.tokens import Principal
from tests.commerce.test_checkout import place
from tests.genie.support import chatting, payloads, told
from tests.support.commerce import open_dishes, rows

pytestmark = pytest.mark.usefixtures("seeded")


def said(events):
    return "".join(p["text"] for p in payloads(events, "text_delta"))


async def person(owner_engine):
    """The chat user: the account that signed in last."""
    (row,) = await rows(
        owner_engine,
        "SELECT s.id, s.actor_id, a.kind FROM twiggy.web_sessions s "
        "JOIN twiggy.actors a ON a.id = s.actor_id ORDER BY s.created_at DESC LIMIT 1",
    )
    return Principal(row.actor_id, row.kind, session_id=row.id)


async def test_a_dislike_is_saved_and_then_said_back(database_urls, owner_engine):
    async with chatting(database_urls[1], owner_engine, enable_preference_memory=True) as c:
        c.llm.then("Theek hai.")
        events = await c.send(
            "mujhe mushroom pasand nahi", read={"language": "hinglish", "dislikes": ["mushroom"]}
        )
        assert "yaad rahega ki aapko mushroom pasand nahi" in said(events)
        saved = (await c.http.get("/api/memory")).json()["preferences"]
        assert saved == [{"term": "mushroom", "kind": "dislike"}]
        assert '"dislikes": ["mushroom"]' in c.llm.seen[0][1]["content"]


async def test_a_save_that_fails_is_not_said_and_the_turn_goes_on(
    database_urls, owner_engine, monkeypatch
):
    async with chatting(database_urls[1], owner_engine, enable_preference_memory=True) as c:

        async def broken(*_):
            raise DomainError(ErrorCode.TEMPORARILY_UNAVAILABLE)

        monkeypatch.setattr(c.app.state.commerce, "remember", broken)
        c.llm.then("Sure.")
        events = await c.send("I love paneer", read={"likes": ["paneer"]})
        assert "remember" not in said(events) and said(events).endswith("Sure.")


async def test_with_the_switch_off_nothing_is_read_or_saved(database_urls, owner_engine):
    async with chatting(database_urls[1], owner_engine) as c:
        c.llm.then("Sure.")
        events = await c.send("I love paneer", read={"likes": ["paneer"]})
        assert "remember" not in said(events)
        assert '"memory"' not in c.llm.seen[0][1]["content"]


async def test_the_card_of_the_usual_dish_says_how_often_it_was_ordered(
    database_urls, owner_engine
):
    dish, other = await open_dishes(owner_engine, limit=2)
    async with chatting(database_urls[1], owner_engine, enable_preference_memory=True) as c:
        shop, me = c.app.state.commerce, await person(owner_engine)
        now = shop.clock.at
        for back in (2, 1):
            shop.clock.at = now - timedelta(days=back)
            await shop.add_to_cart(me, AddToCartInput(dish_id=dish.id, quantity=1))
            await shop.place_order(me, place(await shop.preview_order(me, PreviewOrderInput())))
        shop.clock.at = now

        c.llm.then(
            [
                ("get_menu", {"restaurant_id": dish.restaurant_id}),
                ("get_menu", {"restaurant_id": other.restaurant_id}),
            ],
            [("show_recommendations", {"dish_ids": [other.id, dish.id], "liked": []})],
            "Yeh lijiye.",
        )
        events = await c.send("kuch mangwa do", read={"language": "hinglish"})
    (shown,) = payloads(events, "recommendations")
    assert [card["dish"]["dish_id"] for card in shown["cards"]] == [other.id, dish.id]
    assert shown["cards"][1]["reason"] == "Aapne yeh 2 baar order kiya hai."
    assert shown["cards"][0]["reason"] == "Aapki request se match karta hai."
    assert '"usual"' in c.llm.seen[0][1]["content"]


async def test_arguments_of_the_wrong_shape_are_refused_and_the_turn_goes_on(
    database_urls, owner_engine
):
    async with chatting(database_urls[1], owner_engine, enable_preference_memory=True) as c:
        c.llm.then(
            [("search_restaurants", {})],
            [("show_recommendations", {"dish_ids": [], "liked": ["paneer"]})],
            "Here you go.",
        )
        events = await c.send("suggest dinner")
    assert told(c.llm.seen[-1])[-1]["error"]["code"] == "INVALID_ARGUMENT"
    assert payloads(events, "done")


async def test_a_taste_is_forgotten_only_when_the_person_asks_and_only_if_saved(
    database_urls, owner_engine
):
    async with chatting(database_urls[1], owner_engine, enable_preference_memory=True) as c:
        c.llm.then("Ok.")
        await c.send("mujhe mushroom pasand nahi", read={"dislikes": ["mushroom"]})

        c.llm.then([("forget_preference", {"term": "mushroom"})], "Still there.")
        await c.send("suggest lunch")
        assert told(c.llm.seen[-1])[-1]["error"]["code"] == "NOT_REQUESTED"

        c.llm.then(
            [("forget_preference", {"term": "fungus"})],
            [("forget_preference", {"term": "mushroom"})],
            "Forgotten.",
        )
        await c.send("forget that I dislike mushroom", read={"wants_forget": True})
        results = told(c.llm.seen[-1])
        assert results[-2]["error"]["code"] == "NOT_FOUND"
        assert results[-1] == {"forgotten": "mushroom"}
        assert (await c.http.get("/api/memory")).json()["preferences"] == []
