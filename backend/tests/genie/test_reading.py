"""The model reads the person's words into fixed fields. Code checks and applies them."""

from typing import Any

import pytest

from app.connectors.llm import Completion, LlmError, ToolCall, Usage
from app.core.contracts import Constraints
from app.genie.reading import READ_TOOL, Reading, noted_line, read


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
    assert reading.cap_paise() == 29_999 and reading.budget_words() == "total under ₹300"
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
    assert reading.cap_paise() == 29_950 and reading.budget_words() == "total up to ₹299.50"


@pytest.mark.parametrize(
    "bad", [{"excluded_allergens": ["sesame"]}, {"diet": "keto"}, {"budget_rupees": -5}, None]
)
async def test_an_answer_that_does_not_fit_is_asked_again_once_then_fails(bad) -> None:
    assert await read(Reader(bad, {"diet": "jain"}), "jain food", None) == Reading(diet="jain")
    with pytest.raises(LlmError):
        await read(Reader(bad, bad), "jain food", None)


def test_the_limits_are_said_back_in_fixed_words() -> None:
    limits = Constraints(diet="veg", excluded_allergens=["peanut", "tree_nut"], max_eta_minutes=30)
    assert noted_line(limits, "total under ₹300") == (
        "Noted: no peanut, no tree nut, veg only, total under ₹300, within 30 minutes."
    )
    assert noted_line(Constraints(), "total up to ₹300") == "Noted: total up to ₹300."
    assert noted_line(Constraints(), None) is None
