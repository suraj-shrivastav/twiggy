"""Chat turns that suggest by the meal time and the weather, with the reason from data."""

import json
from datetime import UTC, datetime

import pytest

from app.connectors.weather import Weather
from app.core.contracts import City
from app.genie.prompts import SYSTEM, TOOL_DEFINITIONS
from app.genie.replies import say
from tests.api.test_weather import ON, FakeWeather
from tests.genie.support import PROFILE, chatting, payloads, told
from tests.support.commerce import has_allergen, open_dishes

pytestmark = pytest.mark.usefixtures("seeded")
RAIN = Weather(
    condition="rain", temperature_c=23.7, observed_at=datetime(2026, 7, 14, 9, 0, tzinfo=UTC)
)
BREAKFAST = datetime(2026, 12, 22, 5, 0, tzinfo=UTC)  # 10:30 in India


def state(c) -> dict:
    """What the model was told about this turn."""
    return json.loads(c.llm.seen[-1][1]["content"].removeprefix("Current state: "))


def cards(dish_ids, **why):
    """The model shows these dishes and marks some: `weather=[...]`, `time=[...]`."""
    because = [{"dish_id": d, "why": mark} for mark, marked in why.items() for d in marked]
    return [("show_recommendations", {"dish_ids": list(dish_ids), "because": because})]


def reasons(events) -> list[str]:
    (shown,) = payloads(events, "recommendations")
    return [card["reason"] for card in shown["cards"]]


async def test_with_the_switch_off_the_model_is_told_no_context_and_a_mark_says_nothing(
    database_urls, owner_engine
):
    (dish,) = await open_dishes(owner_engine, limit=1)
    async with chatting(database_urls[1], owner_engine) as c:
        assert c.app.state.weather is None
        c.llm.then(
            [("get_menu", {"restaurant_id": dish.restaurant_id})],
            cards([dish.id], weather=[dish.id]),
            "Here.",
        )
        events = await c.send("suggest something")
        assert "context" not in state(c)
    assert reasons(events) == ["Matches your request."]


async def test_with_the_switch_on_the_model_is_told_two_labels_and_no_figure(
    database_urls, owner_engine
):
    async with chatting(database_urls[1], owner_engine, **ON) as c:
        c.app.state.weather = weather = FakeWeather(RAIN)
        c.llm.then("Soup?")
        await c.send("suggest something")
        assert state(c)["context"] == {"meal": "lunch", "weather": "rain"}
        told_now = c.llm.seen[-1][1]["content"]
        assert "23.7" not in told_now and "2026-07-14" not in told_now
        assert weather.asked == [City.PUNE]  # The city of the profile, and nothing else.


async def test_a_marked_card_gets_the_reason_that_code_writes_from_the_reading(
    database_urls, owner_engine
):
    wet, timely, plain = await open_dishes(owner_engine, limit=3)
    async with chatting(database_urls[1], owner_engine, **ON) as c:
        c.app.state.weather = FakeWeather(RAIN)
        shown = cards([wet.id, timely.id, plain.id], weather=[wet.id], time=[timely.id])
        c.llm.then([("get_menu", {"restaurant_id": wet.restaurant_id})], shown, "Here.")
        events = await c.send("suggest something")
        assert reasons(events) == [
            "Raining in Pune, 24°C.",
            "It is lunch time.",
            "Matches your request.",
        ]

        c.llm.then([("get_menu", {"restaurant_id": wet.restaurant_id})], shown, "Yeh lijiye.")
        events = await c.send("kuch suggest karo", read={"language": "hinglish"})
        assert reasons(events) == [
            "Pune mein baarish ho rahi hai, 24°C.",
            "Abhi lunch ka time hai.",
            "Aapki request se match karta hai.",
        ]


async def test_the_meal_time_is_the_one_the_orders_run_on(database_urls, owner_engine):
    (dish,) = await open_dishes(owner_engine, limit=1)
    async with chatting(database_urls[1], owner_engine, **ON) as c:
        c.app.state.weather = FakeWeather(RAIN)
        c.app.state.commerce.clock.at = BREAKFAST
        c.llm.then(
            [("get_menu", {"restaurant_id": dish.restaurant_id})],
            cards([dish.id], time=[dish.id]),
            "Here.",
        )
        events = await c.send("suggest something")
        assert state(c)["context"] == {"meal": "breakfast", "weather": "rain"}
    assert reasons(events) == ["It is breakfast time."]


async def test_without_a_reading_the_weather_mark_is_dropped_and_the_card_keeps_its_reason(
    database_urls, owner_engine
):
    wet, timely = await open_dishes(owner_engine, limit=2)
    async with chatting(database_urls[1], owner_engine, **ON) as c:
        c.app.state.weather = FakeWeather(None)
        c.llm.then(
            [("get_menu", {"restaurant_id": wet.restaurant_id})],
            cards([wet.id, timely.id], weather=[wet.id], time=[timely.id]),
            "Here.",
        )
        events = await c.send("suggest something")
        # Told as not known, so that the model does not take silence for fair weather.
        assert state(c)["context"] == {"meal": "lunch", "weather": "unknown"}
    assert reasons(events) == ["Matches your request.", "It is lunch time."]


async def test_a_dish_outside_the_diet_the_allergens_or_the_price_is_no_card_whatever_the_mark(
    database_urls, owner_engine
):
    veg = "d.veg_type = 'veg' AND d.allergen_coverage = 'known'"
    (meat,) = await open_dishes(owner_engine, where="d.veg_type = 'nonveg'", limit=1)
    (nutty,) = await open_dishes(owner_engine, where=f"{veg} AND {has_allergen('peanut')}", limit=1)
    safe = f"{veg} AND NOT {has_allergen('peanut')}"
    (fits,) = await open_dishes(owner_engine, where=safe, limit=1)
    (costly,) = await open_dishes(
        owner_engine,
        where=f"{safe} AND d.restaurant_id = :shop AND d.price_paise > :price",
        limit=1,
        shop=fits.restaurant_id,
        price=fits.price_paise,
    )
    asked = [meat.id, nutty.id, costly.id, fits.id]
    async with chatting(database_urls[1], owner_engine, PROFILE | {"diet": "veg"}, **ON) as c:
        c.app.state.weather = FakeWeather(RAIN)
        within = {"filters": {"max_price_paise": fits.price_paise}}
        c.llm.then(
            [
                ("get_menu", {"restaurant_id": d.restaurant_id} | within)
                for d in (meat, nutty, fits)
            ],
            cards(asked, weather=asked),
            "Here.",
        )
        events = await c.send("suggest something", read={"excluded_allergens": ["peanut"]})
        assert told(c.llm.seen[-1])[-1] == {"shown": [fits.id]}
    (shown,) = payloads(events, "recommendations")
    assert [card["dish"]["dish_id"] for card in shown["cards"]] == [fits.id]
    assert reasons(events) == ["Raining in Pune, 24°C."]


async def test_a_mark_that_is_not_weather_or_time_is_refused_and_the_turn_goes_on(
    database_urls, owner_engine
):
    (dish,) = await open_dishes(owner_engine, limit=1)
    async with chatting(database_urls[1], owner_engine, **ON) as c:
        c.app.state.weather = FakeWeather(RAIN)
        c.llm.then(
            [("get_menu", {"restaurant_id": dish.restaurant_id})],
            cards([dish.id], mood=[dish.id]),
            "Here.",
        )
        events = await c.send("suggest something")
        assert told(c.llm.seen[-1])[-1]["error"]["code"] == "INVALID_ARGUMENT"
    assert payloads(events, "recommendations") == [] and payloads(events, "done")


def test_the_tool_offers_the_two_marks_and_no_other():
    tool = next(t for t in TOOL_DEFINITIONS if t["function"]["name"] == "show_recommendations")
    because = tool["function"]["parameters"]["properties"]["because"]
    assert because["items"]["properties"]["why"]["enum"] == ["weather", "time"]
    assert tool["function"]["parameters"]["required"] == ["dish_ids"]


async def test_with_the_switch_on_a_request_for_ideas_is_answered_and_not_asked_back(
    database_urls, owner_engine
):
    vague = {"vague_food_request": True}
    async with chatting(database_urls[1], owner_engine) as c:  # Off: Genie asks what.
        events = await c.send("suggest something for now", read=vague)
        assert payloads(events, "text_delta") == [{"text": say("ask_what")}] and c.llm.seen == []
    async with chatting(database_urls[1], owner_engine, **ON) as c:
        c.app.state.weather = FakeWeather(RAIN)
        c.llm.then("Soup?")
        events = await c.send("suggest something for now", read=vague)
        assert payloads(events, "text_delta") == [{"text": "Soup?"}]
        assert state(c)["context"] == {"meal": "lunch", "weather": "rain"}


async def test_with_the_switch_on_a_dish_that_was_never_named_is_still_asked_for(
    database_urls, owner_engine
):
    async with chatting(database_urls[1], owner_engine, **ON) as c:
        c.app.state.weather = FakeWeather(RAIN)
        events = await c.send("add that one", read={"refers_back": True})
        assert payloads(events, "text_delta") == [{"text": say("ask_which")}] and c.llm.seen == []


def test_the_model_is_told_what_to_do_when_the_weather_is_not_known():
    assert 'When "weather" is "unknown"' in SYSTEM
