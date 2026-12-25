"""The model reads the person's words into fixed fields. Code checks and applies them."""

from datetime import UTC, datetime, timedelta, timezone
from typing import Any

import pytest

from app.connectors.llm import Completion, LlmError, ToolCall, Usage
from app.core.contracts import Constraints
from app.genie.reading import READ_TOOL, SYSTEM, Reading, read
from app.genie.replies import said_time


class Reader:
    """Answers each call with the next queued arguments of the read tool."""

    def __init__(self, *answers: Any) -> None:
        self.answers = list(answers)
        self.asked: list[dict[str, Any]] = []

    async def __call__(self, messages, tools, tool_choice) -> Completion:
        self.asked.append({"messages": messages, "tools": tools, "tool_choice": tool_choice})
        answer = self.answers.pop(0)
        calls = [] if answer is None else [ToolCall("c1", "read_message", answer)]
        return Completion("", calls, Usage(10, 5, 0.0001))


async def test_the_fields_become_limits_the_code_can_enforce() -> None:
    reader = Reader(
        {
            "wants_cart_change": True,
            "excluded_allergens": ["peanut", "dairy"],
            "diet": "veg",
            "budget_rupees": 300,
            "budget_exclusive": True,
            "max_eta_minutes": 30,
            "portions": 2,
        }
    )
    reading = await read(reader, "दो प्लेट, मूंगफली और दूध नहीं, 300 से कम", None)

    assert reading.wants_cart_change and not reading.wants_cancel
    assert reading.limits() == Constraints(
        diet="veg", excluded_allergens=["dairy", "peanut"], max_eta_minutes=30
    )
    assert reading.cap_paise() == 29_999 and reading.budget() == (30_000, True)
    assert reading.portions == 2


async def test_the_model_must_answer_with_the_read_tool_and_sees_genies_question() -> None:
    reader = Reader({})
    reading = await read(reader, "large", "Which size do you want?")

    assert reading == Reading()
    assert reading.limits() == Constraints() and reading.cap_paise() is None
    (asked,) = reader.asked
    assert asked["tools"] == [READ_TOOL]
    assert asked["tool_choice"] == {"type": "function", "function": {"name": "read_message"}}
    assert [m["role"] for m in asked["messages"]] == ["system", "assistant", "user"]
    assert asked["messages"][-1]["content"] == "large"


async def test_empty_values_count_as_not_said() -> None:
    reader = Reader({"diet": None, "budget_rupees": "null", "unlisted_allergy": "", "portions": 0})
    assert await read(reader, "hello", None) == Reading()


async def test_a_budget_that_is_up_to_an_amount_includes_it() -> None:
    reading = await read(Reader({"budget_rupees": 299.5}), "up to 299.50", None)
    assert reading.cap_paise() == 29_950 and reading.budget() == (29_950, False)


@pytest.mark.parametrize(
    "bad", [{"excluded_allergens": ["sesame"]}, {"diet": "keto"}, {"budget_rupees": -5}, None]
)
async def test_an_answer_that_does_not_fit_is_asked_again_once_then_fails(bad) -> None:
    assert await read(Reader(bad, {"diet": "jain"}), "jain food", None) == Reading(diet="jain")
    with pytest.raises(LlmError):
        await read(Reader(bad, bad), "jain food", None)


IST = timezone(timedelta(hours=5, minutes=30))
NOW = datetime(2026, 12, 24, 13, 0, tzinfo=IST)  # A Thursday.


async def test_the_reader_has_no_field_for_a_time() -> None:
    # The person sets the order time on the review. Words never set it.
    reader = Reader({"wants_cart_change": True})
    reading = await read(reader, "kal raat 8 baje order karo", None)

    assert not {"timing", "order_at"} & set(type(reading).model_fields)
    fields = reader.asked[0]["tools"][0]["function"]["parameters"]["properties"]
    assert not {"timing", "order_at"} & set(fields)
    assert [m["role"] for m in reader.asked[0]["messages"]] == ["system", "user"]


def test_the_time_is_said_in_india_time() -> None:
    assert said_time(datetime(2026, 12, 25, 14, 30, tzinfo=UTC)) == "Friday 25 December, 8:00 pm"
    assert said_time(datetime(2026, 12, 25, 0, 5, tzinfo=IST)) == "Friday 25 December, 12:05 am"


async def test_the_language_and_an_address_question_are_read() -> None:
    reader = Reader({"language": "hinglish", "asks_address": True})
    reading = await read(reader, "mera order kahan aayega?", None)

    assert reading.language == "hinglish" and reading.asks_address
    assert not reading.wants_cart_change
    properties = READ_TOOL["function"]["parameters"]["properties"]
    assert properties["language"]["enum"] == ["en", "hinglish"]
    assert properties["asks_address"] == {"type": "boolean"}


async def test_a_message_too_short_to_tell_names_no_language() -> None:
    reading = await read(Reader({}), "2", "How many?")
    assert reading.language is None and not reading.asks_address


def test_a_long_list_of_tastes_is_trimmed_and_the_rest_of_the_message_is_kept() -> None:
    read = Reading.model_validate(
        {"likes": [f"dish {n}" for n in range(8)] + ["x" * 41], "wants_cart_change": True}
    )
    assert read.likes == [f"dish {n}" for n in range(5)] and read.wants_cart_change


async def test_asking_for_no_price_limit_is_read() -> None:
    reading = await read(Reader({"lifts_budget": True}), "no price cap", None)

    assert reading.lifts_budget and reading.budget() is None
    assert READ_TOOL["function"]["parameters"]["properties"]["lifts_budget"] == {"type": "boolean"}


async def test_a_vague_request_and_a_reference_to_something_earlier_are_read() -> None:
    reader = Reader({"vague_food_request": True}, {"refers_back": True, "wants_cart_change": True})
    vague = await read(reader, "something nice", None)
    back = await read(reader, "make it two", None)

    assert vague.vague_food_request and not vague.refers_back
    assert back.refers_back and back.wants_cart_change and not back.vague_food_request
    properties = READ_TOOL["function"]["parameters"]["properties"]
    assert properties["vague_food_request"] == {"type": "boolean"}
    assert properties["refers_back"] == {"type": "boolean"}


async def test_a_reading_sets_neither_unless_the_reader_says_so() -> None:
    reading = await read(Reader({"wants_cart_change": True}), "add a masala dosa", None)
    assert not reading.vague_food_request and not reading.refers_back
    assert not Reading().vague_food_request and not Reading().refers_back


def test_the_instructions_describe_both_facts_and_what_sets_neither() -> None:
    lines = SYSTEM.replace("\n  ", " ").split("\n- ")

    def line(start: str) -> str:
        return next(text for text in lines if text.startswith(start))

    assert '"something nice"' in line("vague_food_request:")
    assert '"make it two"' in line("refers_back:")
    for phrase in (
        "hi",
        "where is my order",
        "what's in my cart",
        "order the same as last time",
        "no price limit",
    ):
        assert f'"{phrase}"' in line("Set neither")
