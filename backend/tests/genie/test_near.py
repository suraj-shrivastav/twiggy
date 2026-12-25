"""Searches for similar dish names run together and keep their order."""

import asyncio

from app.genie.controller import side_by_side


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
