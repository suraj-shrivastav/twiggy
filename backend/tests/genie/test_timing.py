"""A turn reports where its time went, in one telemetry event."""

import asyncio
from time import monotonic

import pytest

from tests.genie.support import ORDER, chatting, payloads
from tests.support.app import logged

pytestmark = pytest.mark.usefixtures("seeded")
READING, ROUND = 0.06, 0.04  # Seconds the stand-in model takes for a reading and for a round.


def slowed(llm):
    """The scripted model, taking a known time for each call."""
    complete = llm.complete

    async def slow(messages, tools, **options):
        await asyncio.sleep(READING if options.get("tool_choice") else ROUND)
        return await complete(messages, tools, **options)

    llm.complete = slow


async def timed(c, *send, **options):
    """One turn: its `turn_timing` event and the seconds the test itself measured."""
    with logged() as lines:
        started = monotonic()
        events = await c.send(*send, **options)
        seconds = monotonic() - started
    (timing,) = [line.fields for line in lines if line.getMessage() == "turn_timing"]
    return timing, seconds, events


async def test_the_parts_of_a_turn_follow_one_another_and_add_up_to_it(database_urls, owner_engine):
    async with chatting(database_urls[1], owner_engine) as c:
        slowed(c.llm)
        c.llm.then([("search_restaurants", {})], [("view_cart", {})], "Here you are.")

        timing, seconds, events = await timed(c, "something to eat", read=ORDER)

    assert payloads(events, "error") == []
    rounds, calls = timing["model_ms"], timing["tool_ms"]
    assert len(rounds) == 3 and len(calls) == 2
    assert all(each >= ROUND * 1000 for each in rounds)
    parts = timing["before_model_ms"] + sum(rounds) + sum(calls) + timing["rest_ms"]
    assert parts == pytest.approx(timing["total_ms"], abs=len(rounds) + len(calls) + 2)
    assert timing["rest_ms"] >= 0
    # The event is written when the turn ends, so the test's own time is a little longer.
    assert timing["total_ms"] <= seconds * 1000 and timing["total_ms"] >= seconds * 1000 - 150
    # Information, not parts of the sum: both lie inside the time before the first round.
    assert READING * 1000 <= timing["reader_ms"] <= timing["before_model_ms"]
    assert 0 < timing["setup_ms"] <= timing["before_model_ms"]


async def test_a_turn_that_never_reaches_the_model_has_no_round(database_urls, owner_engine):
    async with chatting(database_urls[1], owner_engine) as c:
        slowed(c.llm)

        timing, _, events = await timed(c, "no kiwi in my food", read={"unlisted_allergy": "kiwi"})

    assert payloads(events, "error") == []
    assert timing["model_ms"] == [] and timing["tool_ms"] == []
    assert timing["before_model_ms"] == timing["total_ms"] and timing["rest_ms"] == 0
    assert timing["reader_ms"] >= READING * 1000 and timing["setup_ms"] == 0


async def test_a_failed_turn_still_reports_its_time(database_urls, owner_engine):
    async with chatting(database_urls[1], owner_engine) as c:
        c.llm.then(RuntimeError("the model broke"))

        timing, _, events = await timed(c, "something to eat", read=ORDER)

    assert len(payloads(events, "error")) == 1
    assert len(timing["model_ms"]) == 1 and timing["total_ms"] >= timing["before_model_ms"]
