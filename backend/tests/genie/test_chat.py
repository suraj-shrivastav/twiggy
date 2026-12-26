"""Whole chat turns: constraints, carts, approval and placement (PRD sections 2 and 5)."""

from datetime import timedelta, timezone

import pytest
from sqlalchemy import text

from app.commerce.similar import DishQuery
from app.connectors.embeddings import EmbeddingError
from app.connectors.llm import Completion, LlmError, Usage
from app.core.contracts import Cart
from app.genie.controller import SEARCH_RESULTS, TurnRun
from app.genie.prompts import REPLY_IN, TOOL_DEFINITIONS
from app.genie.replies import review_line, said_time, say
from tests.genie.support import (  # noqa: F401
    ORDER,
    REAL_OFFERED,
    chatting,
    payloads,
    searched_earlier,
    told,
)
from tests.support.app import logged
from tests.support.commerce import has_allergen, open_dishes, rows

pytestmark = pytest.mark.usefixtures("searched_earlier")
IST = timezone(timedelta(hours=5, minutes=30))


@pytest.fixture
def chat(database_urls, seeded, owner_engine):
    return lambda **options: chatting(database_urls[1], owner_engine, **options)


async def cheap(owner_engine, where="true"):
    return (await open_dishes(owner_engine, where=where, limit=1))[0]


def adds(dish_id, quantity=1):
    return changes(dish_id, "set", quantity)


def changes(dish_id, action, quantity=None):
    line = {"dish_id": dish_id, "action": action} | ({"quantity": quantity} if quantity else {})
    return [("change_cart", {"changes": [line]})]


REVIEW = [("request_review", {})]


async def reviewed(c, dish_id):
    """Order one dish and get to the visible review. Returns the prompt."""
    c.llm.then(adds(dish_id), REVIEW)
    events = await c.send("order this dish for me", read=ORDER)
    (prompt,) = payloads(events, "review_required")
    return prompt


def approve(prompt):
    return {
        "action": {"kind": "approve"},
        "display_ref": prompt["display_ref"],
        "step": prompt["step"],
    }


async def test_a_recommendation_adds_nothing_but_keeps_the_stated_allergy(chat, owner_engine):
    peanut = await cheap(owner_engine, has_allergen("peanut"))
    async with chat() as c:
        c.llm.then(
            [("search_restaurants", {})],
            adds("D0001"),  # Refused: nothing was ordered.
            "Here are some ideas.",
        )
        events = await c.send(
            "suggest something veg without peanuts under ₹300",
            read={"excluded_allergens": ["peanut"], "diet": "veg", "budget_rupees": 300},
        )

        searched, refused = told(c.llm.seen[-1])
        assert searched["restaurants"]
        for match in searched["restaurants"]:
            assert all("peanut" not in d["allergens"] for d in match["matching_dishes"])
        assert "error" in refused
        cart = await c.cart()
        # The allergy outlives the question. The diet and budget of a question do not.
        assert cart["items"] == [] and cart["max_total_paise"] == 500_000
        assert cart["constraints"]["excluded_allergens"] == ["peanut"]
        assert cart["constraints"]["diet"] == "nonveg"
        assert payloads(events, "text_delta") == [
            {"text": "Noted: no peanut, veg only."},
            {"text": "\nHere are some ideas."},
        ]
        assert payloads(events, "done") == [{"state": "completed", "language": "en"}]
        assert "place_order" not in c.llm.tools

        c.llm.then(adds(peanut.id), "That dish has peanuts.")
        await c.send("order that one", read=ORDER)
        assert told(c.llm.seen[-1])[-1]["error"]["code"] == "ALLERGEN_BLOCKED"
        assert (await c.cart())["items"] == []


async def test_a_question_with_no_allergy_writes_nothing(chat):
    async with chat() as c:
        c.llm.then("Here.")
        events = await c.send("suggest veg under ₹300", read={"diet": "veg", "budget_rupees": 300})

        assert payloads(events, "cart_updated") == []
        assert (await c.cart())["cart_version"] == 1


async def test_ordering_saves_the_stated_limits_before_the_add_even_if_it_fails(chat, owner_engine):
    peanut = await cheap(owner_engine, has_allergen("peanut"))
    async with chat() as c:
        c.llm.then(adds(peanut.id), "That dish has peanuts, so I did not add it.")
        events = await c.send(
            "add that dish, no peanuts, under ₹800",
            read=ORDER
            | {"excluded_allergens": ["peanut"], "budget_rupees": 800, "budget_exclusive": True},
        )

        cart = await c.cart()
        assert cart["items"] == []
        assert cart["constraints"]["excluded_allergens"] == ["peanut"]
        assert cart["max_total_paise"] == 79_999
        assert payloads(events, "text_delta")[0] == {"text": "Noted: no peanut, total under ₹800."}
        assert payloads(events, "tool_finished")[-1]["outcome"] == "failed"
        assert told(c.llm.seen[-1])[-1]["error"]["code"] == "ALLERGEN_BLOCKED"


async def test_an_unrecognized_allergy_asks_and_changes_nothing(chat):
    async with chat() as c:
        events = await c.send(
            "order dinner, I am allergic to xyz", read=ORDER | {"unlisted_allergy": "xyz"}
        )

        assert "xyz" in payloads(events, "text_delta")[0]["text"]
        assert c.llm.seen == []
        assert (await c.cart())["cart_version"] == 1


async def test_the_model_names_the_change_and_the_app_does_the_sum(chat, owner_engine):
    dish, other = await open_dishes(owner_engine, limit=2)

    def quantities(events):
        (updated,) = payloads(events, "cart_updated")
        return {i["dish_id"]: i["quantity"] for i in updated["cart"]["items"]}

    async with chat() as c:
        c.llm.then(changes(dish.id, "add", 1), "Added.")
        assert quantities(await c.send("ek plate daal do", read=ORDER)) == {dish.id: 1}
        c.llm.then(changes(dish.id, "add", 6), "Now seven.")
        assert quantities(await c.send("छह प्लेट और डाल दो", read=ORDER)) == {dish.id: 7}
        c.llm.then(changes(dish.id, "subtract", 2), "Now five.")
        assert quantities(await c.send("a couple less", read=ORDER)) == {dish.id: 5}
        c.llm.then(changes(dish.id, "set", 2) + changes(other.id, "add", 1), "Done.")
        events = await c.send("make it two and add the other", read=ORDER)
        assert payloads(events, "cart_updated")[-1]["cart"]["items"][0]["quantity"] == 2
        assert len(payloads(events, "cart_updated")[-1]["cart"]["items"]) == 2
        c.llm.then(changes(other.id, "remove"), "Removed.")
        assert quantities(await c.send("remove the other", read=ORDER)) == {dish.id: 2}
        c.llm.then(changes(dish.id, "subtract", 5), "Removed.")
        assert quantities(await c.send("five less", read=ORDER)) == {}


@pytest.mark.parametrize(
    "line",
    [
        {"action": "double"},
        {"action": "add"},
        {"action": "set", "quantity": 0},
        {"action": "add", "quantity": "2"},
    ],
)
async def test_a_change_that_does_not_fit_the_tool_is_refused(chat, owner_engine, line):
    dish = await cheap(owner_engine)
    async with chat() as c:
        c.llm.then([("change_cart", {"changes": [{"dish_id": dish.id} | line]})], "Sorry.")
        await c.send("add it", read=ORDER)

        assert told(c.llm.seen[-1])[-1]["error"]["code"] == "INVALID_ARGUMENT"
        assert (await c.cart())["items"] == []


async def test_the_words_alone_never_allow_a_change_or_a_cancel(chat, owner_engine):
    dish = await cheap(owner_engine)
    async with chat() as c:
        c.llm.then(adds(dish.id), [("cancel_order", {"order_id": "O1"})], "I only looked.")
        await c.send("order and cancel everything")  # The reading says: nothing asked.
        c.llm.then([("cancel_order", {"order_id": "O1"})], "Not asked.")
        await c.send("add it", read=ORDER)

        codes = [r["error"]["code"] for seen in c.llm.seen for r in told(seen)]
        assert set(codes) == {"NOT_REQUESTED"} and len(codes) >= 3
        assert (await c.cart())["items"] == []


async def test_asking_to_cancel_is_enough_to_cancel(chat, owner_engine):
    dish = await cheap(owner_engine)
    async with chat() as c:
        prompt = await reviewed(c, dish.id)
        (placed,) = payloads(await c.send(**approve(prompt)), "order_updated")
        order_id = placed["order"]["order_id"]

        c.llm.then([("cancel_order", {"order_id": order_id})], "Cancelled.")
        events = await c.send("cancel that order", read={"wants_cancel": True})

        assert payloads(events, "order_updated")[0]["order"]["status"] == "CANCELLED"


async def test_a_message_that_cannot_be_read_fails_the_turn_and_changes_nothing(chat):
    async with chat() as c:
        events = await c.send("order dinner", read=LlmError("unreadable"))

        assert payloads(events, "done") == [{"state": "failed", "language": "en"}]
        assert c.llm.seen == [] and (await c.cart())["cart_version"] == 1


async def test_the_reader_sees_genies_question_but_no_tool_data(chat):
    async with chat() as c:
        c.llm.then([("search_restaurants", {})], "Which one do you want?")
        await c.send("show me dinner")
        c.llm.then("Okay.")
        await c.send("the first")

        assert [m["role"] for m in c.llm.read[0]] == ["system", "user"]
        assert [m["content"] for m in c.llm.read[1][1:]] == [
            "show me dinner",
            "Which one do you want?",
            "the first",
        ]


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
        await c.send("order the first one", read=ORDER)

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
        events = await c.send("order this", read=ORDER)

        said = "".join(t["text"] for t in payloads(events, "text_delta"))
        (review,) = payloads(events, "review_required")
        (line,) = review["cart"]["items"]
        assert said == review_line(Cart.model_validate(review["cart"]))
        assert line["name"] in said and "Placed" not in said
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
            await c.send(
                f"order {quantity} of these, budget is ₹50000",
                read=ORDER | {"budget_rupees": 50000},
            ),
            "review_required",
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
        await c.send("order this", read=ORDER, turn_id=turn)
        calls = len(c.llm.seen)

        c.conversation = None  # The retry is byte for byte the first request.
        replay = await c.send("order this", read=ORDER, turn_id=turn)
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
        events = await c.send("order this", read=ORDER)

        assert payloads(events, "cart_updated")
        assert payloads(events, "error")[0]["recoverable"] is True
        assert payloads(events, "done") == [{"state": "failed", "language": "en"}]
        assert (await c.cart())["items"]


class Unpriced:
    """A provider that counts tokens and names no cost, as some inference providers do."""

    async def complete(self, *args, **kwargs):
        return Completion("", [], Usage(4300, 180))


async def test_calls_priced_from_the_list_keep_the_chat_open_past_500_calls(chat):
    # The fault: with no cost from the provider each call counted as US$0.01, so the
    # US$5 cap was reached after about 500 calls and every turn then failed.
    async with chat(llm_input_usd_per_mtok=0.2, llm_output_usd_per_mtok=0.8) as c:
        genie = c.app.state.genie
        run = TurnRun.__new__(TurnRun)
        run.genie = genie
        for _ in range(1200):  # 600 turns: one reading and one reply each.
            await run._model(Unpriced(), [], [], 10, {"type": "function"})

        assert genie.spent_usd == pytest.approx(1200 * (4300 * 0.2 + 180 * 0.8) / 1e6)
        c.llm.then("Still here.")
        events = await c.send("hello")
        assert payloads(events, "error") == []
        assert payloads(events, "text_delta") == [{"text": "Still here."}]


async def test_a_call_of_unknown_cost_still_counts_against_the_cap(chat):
    async with chat() as c:  # No list prices, and the provider names no cost.
        run = TurnRun.__new__(TurnRun)
        run.genie = c.app.state.genie
        with logged() as lines:
            await run._model(Unpriced(), [], [], 10, {"type": "function"})

        assert c.app.state.genie.spent_usd == pytest.approx(0.01)
        (call,) = [line.fields for line in lines if line.getMessage() == "model_call"]
        assert call["cost_usd"] == pytest.approx(0.01) and call["cost_basis"] == "unknown"


async def test_at_the_cap_a_turn_fails_and_says_so_once_in_the_telemetry(chat):
    async with chat(llm_spend_cap_usd=0.0015) as c:
        c.llm.then("One.")
        assert payloads(await c.send("hello"), "error") == []  # 0.001 for the reply, and
        # 0.01 for the reading, whose cost the scripted model does not say.

        with logged() as lines:
            for _ in range(2):
                events = await c.send("hello again")
                (error,) = payloads(events, "error")
                assert error["error"]["code"] == "TEMPORARILY_UNAVAILABLE"
                assert payloads(events, "done") == [{"state": "failed", "language": "en"}]

        assert len(c.llm.seen) == 1  # The model was not called again.
        reached = [line.fields for line in lines if line.getMessage() == "spend_cap_reached"]
        assert reached == [{"cap_usd": 0.0015}]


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
        await c.send("chicken biryani for two", read={"portions": 2})
        state = c.llm.seen[-1][1]["content"]
        assert '"portions_asked": 2' in state
        assert '"price_each_to_fit_budget_paise": 250000' in state
        await c.send("something nice")
        assert "portions_asked" not in c.llm.seen[-1][1]["content"]


class FakeEmbed:
    """Every query points the same way, so the one stored vector along it is the match."""

    def __init__(self, fails: bool = False) -> None:
        self.asked: list[str] = []
        self.fails = fails

    async def embed(self, texts):
        self.asked += texts
        if self.fails:
            raise EmbeddingError
        return [[1.0, 0.0] for _ in texts]

    async def close(self) -> None:
        pass


async def stored_vectors(owner_engine, near: str) -> None:
    """Vectors for every dish: the sizes of `near` point at the query, the rest away."""
    async with owner_engine.begin() as connection:
        await connection.execute(
            text(
                "INSERT INTO twiggy.dish_embeddings (dish_id, model_revision, dimensions, "
                "input_version, input_hash, embedding) SELECT d.id, :m, 2, 'test', 'test', "
                "CAST(CASE WHEN d.id = ANY(:near) THEN '[1,0]' ELSE '[0,1]' END "
                "AS extensions.vector) FROM twiggy.dishes d ON CONFLICT DO NOTHING"
            ),
            {
                "m": f"test-{near}",
                "near": [
                    r.id
                    for r in await rows(
                        owner_engine,
                        "SELECT b.id FROM twiggy.dishes a JOIN twiggy.dishes b "
                        "ON b.name = a.name WHERE a.id = :i",
                        i=near,
                    )
                ],
            },
        )


MISSPELT = [("search_restaurants", {"dish_name": "zzqx"})]


async def test_a_loose_match_is_offered_and_not_added_until_the_person_agrees(chat, owner_engine):
    dish = await cheap(owner_engine)
    await stored_vectors(owner_engine, dish.id)
    async with chat() as c:
        embed = FakeEmbed()
        c.app.state.dish_query = DishQuery(embed, f"test-{dish.id}")

        def guess(messages):
            found = told(messages)[-1]
            assert "Ask the person" in found["note"] and found["restaurants"] == []
            return adds(found["alternatives"][0]["matching_dishes"][0]["dish_id"])

        c.llm.then(MISSPELT, guess, "Did you mean this one?")
        await c.send("order zzqx", read=ORDER)

        assert told(c.llm.seen[-1])[-1]["error"]["code"] == "ASK_FIRST"
        assert (await c.cart())["items"] == []
        assert embed.asked[0].endswith("Query: zzqx")
        offered = told(c.llm.seen[1])[-1]["alternatives"][0]["matching_dishes"][0]["dish_id"]

        c.llm.then(adds(offered), "Added.")
        await c.send("haan")
        assert [i["dish_id"] for i in (await c.cart())["items"]] == [offered]


@pytest.mark.parametrize("dish_query", [None, DishQuery(FakeEmbed(fails=True), "any")])
async def test_without_loose_search_an_unknown_name_is_just_not_found(chat, dish_query):
    async with chat() as c:
        c.app.state.dish_query = dish_query
        c.llm.then(MISSPELT, "Not available.")
        events = await c.send("order zzqx", read=ORDER)

        assert "No dish_name 'zzqx' is open now" in told(c.llm.seen[-1])[-1]["note"]
        assert payloads(events, "done") == [{"state": "completed", "language": "en"}]


async def test_only_a_dish_the_database_returned_can_be_added(chat, owner_engine, monkeypatch):
    monkeypatch.setattr(TurnRun, "_offered", REAL_OFFERED)
    dish = await cheap(owner_engine)
    async with chat() as c:
        c.llm.then(adds(dish.id), "I need to search first.")
        await c.send("order that for me", read=ORDER)

        assert told(c.llm.seen[-1])[-1]["error"]["code"] == "UNKNOWN_DISH"
        assert (await c.cart())["items"] == []

        c.llm.then([("search_restaurants", {})], "Which one?")
        await c.send("show me dinner")
        found = told(c.llm.seen[-1])[-1]["restaurants"][0]["matching_dishes"][0]["dish_id"]
        c.llm.then(adds(found), "Added.")
        await c.send("order it", read=ORDER)

        assert [i["dish_id"] for i in (await c.cart())["items"]] == [found]


async def test_the_search_stays_in_the_persons_city(chat, owner_engine):
    (elsewhere,) = await open_dishes(owner_engine, city="Mumbai", limit=1)
    async with chat() as c:
        c.llm.then(
            [("search_restaurants", {"city": "Mumbai"})],
            [("get_menu", {"restaurant_id": elsewhere.restaurant_id})],
            "Only your city.",
        )
        await c.send("suggest dinner from Mumbai")

        searched, menu = told(c.llm.seen[-1])
        assert {m["restaurant"]["city"] for m in searched["restaurants"]} == {"Pune"}
        assert menu["error"]["code"] == "OTHER_CITY"
        search = next(t for t in TOOL_DEFINITIONS if t["function"]["name"] == "search_restaurants")
        assert "city" not in search["function"]["parameters"]["properties"]


def at_time(prompt, at):
    """The button on the review that sets when the order is placed."""
    return {
        "kind": "refresh_review",
        "cart_id": prompt["cart"]["cart_id"],
        "order_at": at and at.astimezone(IST).isoformat(),
    }


async def test_a_time_chosen_on_the_review_books_the_order_and_places_nothing_yet(
    chat, owner_engine
):
    dish = await cheap(owner_engine)
    async with chat() as c:
        c.app.state.commerce.scheduling = True
        at = c.app.state.commerce.clock() + timedelta(hours=1)
        prompt = await reviewed(c, dish.id)
        assert prompt["order_at"] is None

        events = await c.send(action=at_time(prompt, at))
        (booked,) = payloads(events, "review_required")
        said = "".join(p["text"] for p in payloads(events, "text_delta"))
        assert booked["order_at"] and f"to be placed on {said_time(at)}." in said

        done = await c.send(
            action={"kind": "approve"}, display_ref=booked["display_ref"], step="review"
        )
        (order,) = payloads(done, "order_updated")
        assert order["order"]["status"] == "SCHEDULED" and order["order"]["placed_at"] is None
        assert payloads(done, "text_delta")[-1]["text"] == (
            f"Your order is scheduled for {said_time(at)}. It will be placed then."
        )


async def test_the_review_goes_back_to_now_when_the_time_is_taken_off(chat, owner_engine):
    dish = await cheap(owner_engine)
    async with chat() as c:
        c.app.state.commerce.scheduling = True
        prompt = await reviewed(c, dish.id)
        at = c.app.state.commerce.clock() + timedelta(hours=1)
        (booked,) = payloads(await c.send(action=at_time(prompt, at)), "review_required")

        (now,) = payloads(await c.send(action=at_time(booked, None)), "review_required")
        assert now["order_at"] is None


async def test_with_scheduling_off_a_chosen_time_is_refused_and_nothing_is_reviewed(
    chat, owner_engine
):
    dish = await cheap(owner_engine)
    async with chat() as c:
        prompt = await reviewed(c, dish.id)
        at = c.app.state.commerce.clock() + timedelta(hours=1)
        events = await c.send(action=at_time(prompt, at))

        assert payloads(events, "review_required") == []
        (error,) = payloads(events, "error")
        assert error["error"]["details"]["reason"] == "scheduling_unavailable"


async def test_a_chosen_time_when_the_restaurant_is_closed_says_so(chat, owner_engine):
    dish = await cheap(owner_engine)
    async with chat() as c:
        c.app.state.commerce.scheduling = True
        prompt = await reviewed(c, dish.id)
        at = c.app.state.commerce.clock() + timedelta(hours=14)  # 03:00 in India.
        events = await c.send(action=at_time(prompt, at))

        assert payloads(events, "review_required") == []
        assert payloads(events, "error")[0]["error"]["code"] == "RESTAURANT_CLOSED"


async def test_genie_sets_no_time_from_words_and_is_told_where_the_person_sets_it(
    chat, owner_engine
):
    dish = await cheap(owner_engine)
    async with chat() as c:
        c.app.state.commerce.scheduling = True
        c.llm.then(adds(dish.id), REVIEW)
        events = await c.send("order this tomorrow at 8 pm", read=ORDER)

        assert payloads(events, "review_required")[0]["order_at"] is None
        system = " ".join(c.llm.seen[0][0]["content"].split())
        assert 'press "Schedule" on the order review in their cart' in system
        assert not any(m["content"].startswith("Now: ") for m in c.llm.read[0])


async def test_the_answer_to_a_question_asked_by_code_is_read_with_what_came_before(chat):
    async with chat() as c:
        await c.send("no kiwi in my food", read={"unlisted_allergy": "kiwi"})
        c.llm.then("Okay.")
        await c.send("leave it", read={})

        assert [m["content"] for m in c.llm.read[1][1:]] == [
            "no kiwi in my food",
            say("unknown_allergy", food="kiwi"),
            "leave it",
        ]


HINGLISH = ORDER | {"language": "hinglish"}


async def test_the_lines_written_by_code_follow_the_persons_language(chat, owner_engine):
    dish = await cheap(owner_engine)
    async with chat() as c:
        c.llm.then(adds(dish.id), REVIEW)
        events = await c.send("yeh order kar do, veg hi chahiye", read=HINGLISH | {"diet": "veg"})

        said = "".join(t["text"] for t in payloads(events, "text_delta"))
        (prompt,) = payloads(events, "review_required")
        assert said.startswith("Note kar liya: sirf veg.")
        assert said.endswith(review_line(Cart.model_validate(prompt["cart"]), None, "hinglish"))
        assert payloads(events, "done") == [{"state": "completed", "language": "hinglish"}]
        assert c.llm.seen[0][-1]["content"] == REPLY_IN["hinglish"]

        # A typed yes is never read by the model: the language of the conversation is kept.
        done = await c.send("haan", display_ref=prompt["display_ref"], step="review")
        assert payloads(done, "text_delta")[-1]["text"] == "Aapka order place ho gaya hai."
        assert payloads(done, "done")[0]["language"] == "hinglish"


async def test_a_message_too_short_to_tell_keeps_the_language_of_the_conversation(chat):
    async with chat() as c:
        c.llm.then("Kitne plate chahiye?")
        await c.send("dosa chahiye", read={"language": "hinglish"})
        events = await c.send("xyz", read=ORDER | {"unlisted_allergy": "xyz"})

        assert payloads(events, "text_delta")[0]["text"] == (
            '"xyz" meri allergen list mein nahi hai. Aapka matlab kaunsa hai?'
        )


async def test_declining_a_review_answers_in_the_language_of_the_conversation(chat, owner_engine):
    dish = await cheap(owner_engine)
    async with chat() as c:
        c.llm.then(adds(dish.id), REVIEW)
        events = await c.send("yeh order kar do", read=HINGLISH)
        (prompt,) = payloads(events, "review_required")

        declined = await c.send(
            action={"kind": "decline"}, display_ref=prompt["display_ref"], step="review"
        )
        assert payloads(declined, "text_delta")[0]["text"] == (
            "Theek hai, maine order place nahi kiya."
        )


async def test_the_address_is_answered_by_code_and_never_reaches_the_model(chat):
    async with chat() as c:
        events = await c.send("where will my order go?", read={"asks_address": True})

        assert payloads(events, "text_delta")[0]["text"] == (
            "Your order goes to Home: 12 Test Road, Kothrud, Pune."
        )
        assert c.llm.seen == []

        c.llm.then("Sure.")
        await c.send("and what is good for lunch?")
        assert "12 Test Road" not in str(c.llm.seen) and "12 Test Road" not in str(c.llm.read)


async def test_an_order_that_also_asks_the_address_is_still_an_order(chat, owner_engine):
    dish = await cheap(owner_engine)
    async with chat() as c:
        c.llm.then(adds(dish.id), REVIEW)
        events = await c.send("order this to my address", read=ORDER | {"asks_address": True})

        assert len(payloads(events, "review_required")) == 1


async def test_asking_for_no_cap_is_answered_with_the_cap_and_the_turn_goes_on(chat):
    async with chat() as c:
        c.llm.then("Here are some dishes.")
        events = await c.send("show biryani, no price cap", read={"lifts_budget": True})

        said = [p["text"] for p in payloads(events, "text_delta")]
        assert said[0] == say("cap_stays", amount="₹5,000")
        assert "Here are some dishes." in "".join(said)
        assert (await c.cart())["max_total_paise"] == 500_000


async def test_a_search_brings_a_few_restaurants_and_the_model_cannot_ask_for_more(chat):
    async with chat() as c:
        c.llm.then([("search_restaurants", {"limit": 50})], "Here.")
        await c.send("what is open?")

        (found,) = told(c.llm.seen[-1])
        assert len(found["restaurants"]) == SEARCH_RESULTS == 5
        search = next(t for t in TOOL_DEFINITIONS if t["function"]["name"] == "search_restaurants")
        assert "limit" not in search["function"]["parameters"]["properties"]


async def test_the_model_is_told_last_which_language_to_answer_in(chat):
    async with chat() as c:
        c.llm.then("Kitne plate?", "How many plates?")
        await c.send("dosa chahiye", read={"language": "hinglish"})
        await c.send("order a dosa", read={"language": "en"})

        first, second = (seen[-1] for seen in c.llm.seen)
        assert first == {"role": "system", "content": REPLY_IN["hinglish"]}
        assert second == {"role": "system", "content": REPLY_IN["en"]}


async def test_a_review_read_again_takes_the_place_of_its_line_in_the_history(chat, owner_engine):
    dish = await cheap(owner_engine)
    async with chat() as c:
        prompt = await reviewed(c, dish.id)
        again = {"kind": "refresh_review", "cart_id": prompt["cart"]["cart_id"]}
        for _ in range(3):  # The page reads the review again at each change of the cart.
            await c.send(action=again)
        c.llm.then("Okay.")
        await c.send("what is in my cart")

        history = [m.get("content") or "" for m in c.llm.seen[-1]]
        assert len([said for said in history if "Your order is" in said]) == 1
        assert "order this dish for me" in history


async def test_what_a_button_did_is_in_the_history_of_the_next_message(chat, owner_engine):
    dish = await cheap(owner_engine)
    async with chat() as c:
        c.llm.then(adds(dish.id), "Added. Shall I clear it instead?")
        (changed,) = payloads(await c.send("order this dish for me", read=ORDER), "cart_updated")
        cart = changed["cart"]

        await c.send(
            action={
                "kind": "confirm_replacement",
                "offer_ref": "rp_shown",
                "cart_id": cart["cart_id"],
                "expected_cart_version": cart["cart_version"],
                "restaurant_id": dish.restaurant_id,
            }
        )
        c.llm.then("Okay.")
        await c.send("what is in my cart")

        assert [m["content"] for m in c.llm.seen[-1][2:-2]][-2:] == [
            "Added. Shall I clear it instead?",
            "I cleared the cart. Tell me what to add.",
        ]


async def test_a_limit_kept_on_the_cart_holds_for_suggestions_in_a_new_conversation(
    chat, owner_engine
):
    peanut = await cheap(owner_engine, has_allergen("peanut"))
    async with chat() as c:
        c.llm.then("Noted.")
        await c.send("I am allergic to peanuts", read={"excluded_allergens": ["peanut"]})

        c.conversation = None  # A new chat: the model sees nothing of the allergy.
        menu = {"restaurant_id": peanut.restaurant_id, "limit": 50}
        c.llm.then(
            [("search_restaurants", {})],
            [("get_menu", menu)],
            [("show_recommendations", {"dish_ids": [peanut.id]})],
            "Here are some ideas.",
        )
        events = await c.send("suggest a snack")

        searched, listed, shown = told(c.llm.seen[-1])
        found = [d for m in searched["restaurants"] for d in m["matching_dishes"]]
        assert found and all("peanut" not in d["allergens"] for d in found)
        (dish,) = [d for d in listed["dishes"] if d["dish_id"] == peanut.id]
        assert dish["availability"] == "RESTRICTED"
        assert shown == {"shown": []} and not payloads(events, "recommendations")


async def test_a_diet_kept_on_the_cart_is_not_widened_by_a_later_search(chat, owner_engine):
    veg = await cheap(owner_engine, "d.veg_type = 'veg'")
    async with chat() as c:
        c.llm.then(adds(veg.id), "Added.")
        await c.send("add this, veg only", read=ORDER | {"diet": "veg"})
        assert (await c.cart())["constraints"]["diet"] == "veg"

        c.conversation = None
        c.llm.then([("search_restaurants", {"filters": {"diet": "nonveg"}})], "Here are some.")
        await c.send("show me more", read={})

        (searched,) = told(c.llm.seen[-1])
        found = [d for m in searched["restaurants"] for d in m["matching_dishes"]]
        assert found and {d["veg_type"] for d in found} == {"veg"}
