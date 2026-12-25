"""Searches for similar dish names run together and keep their order."""

import asyncio

import pytest

from app.genie.controller import side_by_side
from app.genie.tool_client import ToolError


async def test_the_searches_overlap_and_answer_in_the_order_asked():
    running = 0
    most = 0

    async def call(query):
        nonlocal running, most
        running += 1
        most = max(most, running)
        await asyncio.sleep(0.05 if query["dish_name"] == "first" else 0.01)
        running -= 1
        return {"restaurants": [query["dish_name"]]}

    queries = [{"dish_name": name} for name in ("first", "second", "third")]
    found = await side_by_side(call, queries)

    assert most == 3
    assert [f["restaurants"] for f in found] == [["first"], ["second"], ["third"]]


async def test_no_names_means_no_search():
    async def call(query):
        raise AssertionError("no search was asked for")

    assert await side_by_side(call, []) == []


async def test_a_failed_search_stops_the_others_and_is_the_error_raised():
    stopped = []

    async def call(query):
        if query["dish_name"] == "second":
            raise ToolError("TEMPORARILY_UNAVAILABLE", {})
        try:
            await asyncio.sleep(30)
        except asyncio.CancelledError:
            stopped.append(query["dish_name"])
            raise
        return {"restaurants": []}

    queries = [{"dish_name": name} for name in ("first", "second", "third")]
    with pytest.raises(ToolError):
        await side_by_side(call, queries)
    assert stopped == ["first", "third"]
