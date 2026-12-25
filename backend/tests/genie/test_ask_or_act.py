"""Code asks when a message names nothing to act on. Otherwise the model runs as before."""

from datetime import timedelta

import pytest

from app.core.contracts import AddToCartInput, PreviewOrderInput
from app.genie.replies import say
from tests.commerce.test_checkout import place
from tests.genie.support import ORDER, chatting, payloads, searched_earlier, told  # noqa: F401
from tests.genie.test_chat import adds, approve, cheap, reviewed
from tests.genie.test_memory_chat import person, said
from tests.support.commerce import open_dishes

pytestmark = pytest.mark.usefixtures("seeded", "searched_earlier")

VAGUE = {"vague_food_request": True}
BACK = {"refers_back": True}


@pytest.fixture
def chat(database_urls, owner_engine):
    return lambda **options: chatting(database_urls[1], owner_engine, **options)


async def test_a_vague_request_on_an_empty_cart_is_asked_what_and_nothing_else_happens(
    chat, owner_engine
):
    dish = await cheap(owner_engine)
    async with chat() as c:
        events = await c.send("something nice", read=VAGUE)

        assert said(events) == say("ask_what")
        assert c.llm.seen == [] and payloads(events, "tool_started") == []
        assert payloads(events, "cart_updated") == [] and (await c.cart())["cart_version"] == 1

        # The answer is read with the question, reaches the model, and may change the cart.
        c.llm.then(adds(dish.id), "Added.")
        await c.send("paneer", read={})

        assert [m["content"] for m in c.llm.read[1][1:]] == [
            "something nice",
            say("ask_what"),
            "paneer",
        ]
        assert [m["content"] for m in c.llm.seen[0][2:5]] == [
            "something nice",
            say("ask_what"),
            "paneer",
        ]
        assert [i["dish_id"] for i in (await c.cart())["items"]] == [dish.id]


@pytest.mark.parametrize("read", [BACK, ORDER | BACK])
async def test_a_reference_to_nothing_is_asked_which_and_nothing_else_happens(chat, read):
    async with chat() as c:
        events = await c.send("make it two", read=read)

        assert said(events) == say("ask_which")
        assert c.llm.seen == [] and payloads(events, "tool_started") == []
        assert (await c.cart())["cart_version"] == 1


async def test_in_hinglish_both_questions_are_asked_in_hinglish(chat):
    async with chat() as c:
        what = said(await c.send("kuch accha khila do", read=VAGUE | {"language": "hinglish"}))
        c.conversation = None
        which = said(await c.send("do kar do", read=BACK | {"language": "hinglish"}))

    assert what == say("ask_what", "hinglish") and what.endswith("?")
    assert which == say("ask_which", "hinglish") and which.endswith("?")
    assert what != say("ask_what") and which != say("ask_which")


async def test_a_reference_to_a_dish_shown_in_this_conversation_reaches_the_model(chat):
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
        await c.send("suggest dinner")
        c.llm.then("Two of the first one, then.")
        events = await c.send("make it two", read=ORDER | BACK)

        assert said(events) == "Two of the first one, then."


async def test_a_reference_with_a_dish_in_the_cart_reaches_the_model(chat, owner_engine):
    dish = await cheap(owner_engine)
    async with chat() as c:
        c.llm.then(adds(dish.id), "Added.")
        await c.send("add this dish", read=ORDER)
        c.conversation = None  # The cart outlives the conversation.
        c.llm.then(adds(dish.id, 2), "Now two.")
        events = await c.send("make it two", read=ORDER | BACK)

        assert said(events) == "Now two."
        assert [i["quantity"] for i in (await c.cart())["items"]] == [2]


async def test_a_reference_by_someone_with_a_past_order_reaches_the_model(chat, owner_engine):
    dish = await cheap(owner_engine)
    async with chat() as c:
        prompt = await reviewed(c, dish.id)
        await c.send(**approve(prompt))
        assert len(await c.orders()) == 1 and (await c.cart())["items"] == []

        c.conversation = None
        c.llm.then("Your last order was one dish. Shall I add it?")
        events = await c.send("order the same again", read=ORDER | BACK)

        assert said(events) == "Your last order was one dish. Shall I add it?"
        assert payloads(events, "tool_started") == []  # The look at past orders is not shown.


async def test_a_vague_request_is_asked_only_when_no_usual_order_is_remembered(chat, owner_engine):
    (dish,) = await open_dishes(owner_engine, limit=1)
    async with chat(enable_preference_memory=True) as c:
        assert said(await c.send("kuch mangwa do", read=VAGUE)) == say("ask_what")

        shop, me = c.app.state.commerce, await person(owner_engine)
        now = shop.clock.at
        for back in (2, 1):
            shop.clock.at = now - timedelta(days=back)
            await shop.add_to_cart(me, AddToCartInput(dish_id=dish.id, quantity=1))
            await shop.place_order(me, place(await shop.preview_order(me, PreviewOrderInput())))
        shop.clock.at = now

        c.conversation = None
        c.llm.then("Your usual?")
        events = await c.send("kuch mangwa do", read=VAGUE)

        assert said(events) == "Your usual?"
        assert '"usual"' in c.llm.seen[0][1]["content"]


async def test_a_vague_request_with_a_dish_in_the_cart_reaches_the_model(chat, owner_engine):
    dish = await cheap(owner_engine)
    async with chat() as c:
        c.llm.then(adds(dish.id), "Added.")
        await c.send("add this dish", read=ORDER)
        c.llm.then("Something to go with it.")
        events = await c.send("something nice", read=VAGUE)

        assert said(events) == "Something to go with it."


@pytest.mark.parametrize("read", [VAGUE, ORDER | BACK])
async def test_an_answer_to_genies_question_is_never_asked_again(chat, read):
    async with chat() as c:
        c.llm.then("Veg or non-veg?")
        await c.send("hi")
        c.llm.then("Okay.")
        events = await c.send("anything", read=read)

        assert said(events) == "Okay."


@pytest.mark.parametrize(
    "also",
    [
        {"wants_cancel": True},
        {"excluded_allergens": ["peanut"]},
        {"lifts_budget": True},
        {"likes": ["paneer"]},
        {"diet": "veg"},
        {"budget_rupees": 300},
        {"max_eta_minutes": 30},
    ],
)
@pytest.mark.parametrize("flag", [VAGUE, BACK])
async def test_a_message_that_states_something_else_is_not_asked(chat, flag, also):
    async with chat() as c:
        c.llm.then("Okay.")
        events = await c.send("something", read=flag | also)

        assert said(events).endswith("Okay.") and len(c.llm.seen) == 1


async def test_a_vague_request_that_asks_the_address_gets_the_address(chat):
    async with chat() as c:
        events = await c.send(
            "something, and where will it go?", read=VAGUE | {"asks_address": True}
        )

        assert said(events) == say(
            "address", label="Home", street="12 Test Road", locality="Kothrud", city="Pune"
        )


async def test_a_message_with_neither_fact_reaches_the_model_on_an_empty_cart(chat):
    async with chat() as c:
        c.llm.then("Hello!")
        assert said(await c.send("hi")) == "Hello!"
