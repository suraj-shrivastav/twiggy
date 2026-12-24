"""Whole chat turns: constraints, carts, approval and placement (PRD sections 2 and 5)."""

import pytest

from app.connectors.llm import LlmError
from tests.genie.support import chatting, payloads, told
from tests.support.commerce import has_allergen, open_dishes


@pytest.fixture
def chat(database_urls, seeded, owner_engine):
    return lambda **options: chatting(database_urls[1], owner_engine, **options)


async def cheap(owner_engine, where="true"):
    return (await open_dishes(owner_engine, where=where, limit=1))[0]


def adds(dish_id, quantity=1):
    return [("change_cart", {"set": [{"dish_id": dish_id, "quantity": quantity}]})]


REVIEW = [("request_review", {})]


async def reviewed(c, dish_id):
    """Order one dish and get to the visible review. Returns the prompt."""
    c.llm.then(adds(dish_id), REVIEW)
    events = await c.send("order this dish for me")
    (prompt,) = payloads(events, "review_required")
    return prompt


def approve(prompt):
    return {
        "action": {"kind": "approve"},
        "display_ref": prompt["display_ref"],
        "step": prompt["step"],
    }


async def test_a_recommendation_reads_only_and_carries_the_stated_limits(chat, owner_engine):
    async with chat() as c:
        c.llm.then(
            [("search_restaurants", {})],
            adds("D0001"),  # Refused: nothing was ordered.
            "Here are some ideas.",
        )
        events = await c.send("suggest something without peanuts")

        searched, refused = told(c.llm.seen[-1])
        assert searched["restaurants"]
        for match in searched["restaurants"]:
            assert all("peanut" not in d["allergens"] for d in match["matching_dishes"])
        assert "error" in refused
        cart = await c.cart()
        assert cart["items"] == [] and cart["constraints"]["excluded_allergens"] in (None, [])
        assert payloads(events, "cart_updated") == []
        assert payloads(events, "text_delta") == [{"text": "Here are some ideas."}]
        assert payloads(events, "done") == [{"state": "completed"}]
        assert "place_order" not in c.llm.tools


async def test_ordering_saves_the_stated_limits_before_the_add_even_if_it_fails(chat, owner_engine):
    peanut = await cheap(owner_engine, has_allergen("peanut"))
    async with chat() as c:
        c.llm.then(adds(peanut.id), "That dish has peanuts, so I did not add it.")
        events = await c.send("add that dish, no peanuts, under ₹800")

        cart = await c.cart()
        assert cart["items"] == []
        assert cart["constraints"]["excluded_allergens"] == ["peanut"]
        assert cart["max_total_paise"] == 79_999
        assert payloads(events, "tool_finished")[-1]["outcome"] == "failed"
        assert told(c.llm.seen[-1])[-1]["error"]["code"] == "ALLERGEN_BLOCKED"


async def test_an_unrecognized_allergy_asks_and_changes_nothing(chat):
    async with chat() as c:
        events = await c.send("order dinner, I am allergic to xyz")

        assert "xyz" in payloads(events, "text_delta")[0]["text"]
        assert c.llm.seen == []
        assert (await c.cart())["cart_version"] == 1


async def test_the_typed_quantity_wins_over_the_model(chat, owner_engine):
    dish = await cheap(owner_engine)
    async with chat() as c:
        c.llm.then(adds(dish.id), "Added.")
        await c.send("order one of those")
        c.llm.then(adds(dish.id, 7), "Now two.")
        events = await c.send("make it two")

        (updated,) = payloads(events, "cart_updated")
        assert [(i["dish_id"], i["quantity"]) for i in updated["cart"]["items"]] == [(dish.id, 2)]


async def test_the_next_turn_still_knows_which_dishes_were_shown(chat, owner_engine):
    async with chat() as c:
        c.llm.then(
            [("search_restaurants", {})],
            lambda messages: [
                (
                    "show_recommendations",
                    {
                        "dish_ids": [
                            told(messages)[0]["restaurants"][0]["matching_dishes"][0]["dish_id"]
                        ]
                    },
                )
            ],
            "One idea.",
        )
        (shown,) = payloads(await c.send("suggest dinner"), "recommendations")
        c.llm.then("Which quantity?")
        await c.send("order the first one")

        assert shown["cards"][0]["dish"]["dish_id"] in str(c.llm.seen[-1])


async def test_an_answer_already_written_beside_its_cards_is_not_written_twice(chat):
    async with chat() as c:

        def cards(messages):
            dish = told(messages)[0]["restaurants"][0]["matching_dishes"][0]["dish_id"]
            return "Here is one idea.", [("show_recommendations", {"dish_ids": [dish]})]

        c.llm.then([("search_restaurants", {})], cards, "Here it is again.")
        events = await c.send("suggest dinner")

        said = "".join(p["text"] for p in payloads(events, "text_delta"))
        assert said == "Here is one idea."
        assert len(payloads(events, "recommendations")) == 1


async def test_the_reply_after_a_review_is_written_by_code(chat, owner_engine):
    dish = await cheap(owner_engine)
    async with chat() as c:
        c.llm.then(adds(dish.id), REVIEW, "Placed already!")
        events = await c.send("order this")

        said = "".join(t["text"] for t in payloads(events, "text_delta"))
        assert said == "Please check the review and confirm it to place the order."
        assert len(c.llm.seen) == 2


async def test_a_typed_yes_on_the_visible_review_places_one_order(chat, owner_engine):
    dish = await cheap(owner_engine)
    async with chat() as c:
        prompt = await reviewed(c, dish.id)
        assert prompt["step"] == "review"
        assert prompt["address"]["street"] == "12 Test Road"
        assert await c.orders() == []

        events = await c.send("Yes!", display_ref=prompt["display_ref"], step="review")

        (placed,) = payloads(events, "order_updated")
        assert [o["order_id"] for o in await c.orders()] == [placed["order"]["order_id"]]
        assert "12 Test Road" not in str(c.llm.seen)
        assert "confirmation_id" not in str(c.llm.seen)

        again = await c.send(**approve(prompt))
        assert payloads(again, "error")[0]["error"]["code"] == "STALE_PREVIEW"
        assert len(await c.orders()) == 1


@pytest.mark.parametrize("reply", ["yes, but make it two", "ok", "sounds good"])
async def test_anything_but_an_exact_yes_retires_the_review(chat, owner_engine, reply):
    dish = await cheap(owner_engine)
    async with chat() as c:
        prompt = await reviewed(c, dish.id)
        c.llm.then("Sure.")
        await c.send(reply, display_ref=prompt["display_ref"], step="review")

        events = await c.send(**approve(prompt))
        assert payloads(events, "error")[0]["error"]["code"] == "STALE_PREVIEW"
        assert await c.orders() == []


async def test_a_yes_with_no_visible_review_reaches_no_order(chat, owner_engine):
    dish = await cheap(owner_engine)
    async with chat() as c:
        await reviewed(c, dish.id)
        c.llm.then(REVIEW, "Here it is again.")
        await c.send("yes")
        assert await c.orders() == []


async def test_above_two_thousand_a_second_separate_yes_is_needed(chat, owner_engine):
    dish = await cheap(owner_engine)
    quantity = 200_001 // dish.price_paise + 1
    async with chat() as c:
        c.llm.then(adds(dish.id, quantity), REVIEW)
        (first,) = payloads(
            await c.send(f"order {quantity} of these, budget is ₹50000"), "review_required"
        )

        events = await c.send(**approve(first))
        (second,) = payloads(events, "review_required")
        assert second["step"] == "high_value"
        assert second["display_ref"] != first["display_ref"]
        assert await c.orders() == []

        events = await c.send(**approve(second))
        assert payloads(events, "order_updated")
        assert len(await c.orders()) == 1


async def test_a_repeated_turn_runs_once_and_status_shows_it(chat, owner_engine):
    dish = await cheap(owner_engine)
    async with chat() as c:
        turn = "11111111-1111-4111-8111-111111111111"
        c.llm.then(adds(dish.id), "Added.")
        await c.send("order this", turn_id=turn)
        calls = len(c.llm.seen)

        c.conversation = None  # The retry is byte for byte the first request.
        replay = await c.send("order this", turn_id=turn)
        assert len(c.llm.seen) == calls
        assert payloads(replay, "text_delta") == [{"text": "Added."}]
        assert (await c.cart())["items"][0]["quantity"] == 1

        status = (await c.http.get(f"/api/chat/turns/{turn}")).json()
        assert status["state"] == "completed" and status["recovery"] == "resolved"
        assert status["cart"]["items"][0]["dish_id"] == dish.id


async def test_a_provider_failure_keeps_what_was_committed(chat, owner_engine):
    dish = await cheap(owner_engine)
    async with chat() as c:
        c.llm.then(adds(dish.id), LlmError("unavailable"))
        events = await c.send("order this")

        assert payloads(events, "cart_updated")
        assert payloads(events, "error")[0]["recoverable"] is True
        assert payloads(events, "done") == [{"state": "failed"}]
        assert (await c.cart())["items"]


async def test_chat_needs_a_session_and_the_csrf_token(chat):
    async with chat() as c:
        body = {"turn_id": "22222222-2222-4222-8222-222222222222", "text": "hi"}
        assert (await c.http.post("/api/chat/turns", json=body)).status_code == 403
        c.http.cookies.clear()
        response = await c.http.post("/api/chat/turns", json=body, headers=c.headers)
        assert response.status_code == 401


async def test_arguments_in_the_wrong_shape_are_put_right_before_the_tool_runs(chat):
    async with chat() as c:
        loose = {"max_price_paise": "30000", "cursor": "None", "limit": "5", "dish_name": ""}
        c.llm.then([("search_restaurants", loose)], "Here.")
        await c.send("suggest something")

        (searched,) = told(c.llm.seen[-1])
        assert 0 < len(searched["restaurants"]) <= 5
        for match in searched["restaurants"]:
            assert all(d["price_paise"] <= 30000 for d in match["matching_dishes"])


async def test_an_empty_search_says_so_and_brings_alternatives_within_the_limits(chat):
    async with chat() as c:
        picked = []

        def recommend(messages):
            (searched,) = told(messages)
            assert searched["restaurants"] == [] and "not available" in searched["note"]
            dish = searched["alternatives"][0]["matching_dishes"][0]
            assert dish["price_paise"] <= 20000
            picked.append(dish["dish_id"])
            return [("show_recommendations", {"dish_ids": picked})]

        asked = {"dish_name": "zzqx", "filters": {"max_price_paise": 20000}}
        c.llm.then([("search_restaurants", asked)], recommend, "It is not available.")
        events = await c.send("suggest a zzqx")

        (shown,) = payloads(events, "recommendations")
        assert [card["dish"]["dish_id"] for card in shown["cards"]] == picked


async def test_a_search_that_no_limit_can_meet_says_which_and_offers_nothing(chat):
    async with chat() as c:
        c.llm.then([("search_restaurants", {"filters": {"max_price_paise": 1}})], "Nothing.")
        await c.send("suggest something")

        (searched,) = told(c.llm.seen[-1])
        assert searched["restaurants"] == [] and "alternatives" not in searched
        assert "Do not search again" in searched["note"]


async def test_the_model_is_told_the_price_that_fits_the_budget_for_several_portions(chat):
    async with chat() as c:
        c.llm.then("Here.", "Here.")
        await c.send("chicken biryani for two")
        state = c.llm.seen[-1][1]["content"]
        assert '"portions_asked": 2' in state
        assert '"price_each_to_fit_budget_paise": 250000' in state
        await c.send("something nice")
        assert "portions_asked" not in c.llm.seen[-1][1]["content"]
