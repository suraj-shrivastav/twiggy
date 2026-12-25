"""An empty search says which limit blocks the request, from searches and not from a guess."""

import json

import pytest

from tests.genie.support import ORDER, chatting, payloads, told
from tests.support.commerce import rows

pytestmark = pytest.mark.usefixtures("seeded")

OPEN = (
    "FROM twiggy.dishes d JOIN twiggy.restaurants r ON r.id = d.restaurant_id "
    "WHERE r.city = 'Pune' AND r.is_open AND r.opens_at = '10:00' AND d.available"
)


@pytest.fixture
def chat(database_urls, owner_engine):
    return lambda **options: chatting(database_urls[1], owner_engine, **options)


@pytest.fixture
async def sold(owner_engine):
    """A dish name of the open Pune restaurants, its lowest price there, and the IDs by
    name and price, to try a dish that a note only named."""
    listed = await rows(owner_engine, f"SELECT d.id, d.name, d.price_paise {OPEN}")
    name = sorted(row.name for row in listed)[0]
    low = min(row.price_paise for row in listed if name in row.name)
    ids: dict[tuple[str, int], list[str]] = {}
    for row in listed:
        ids.setdefault((row.name, row.price_paise), []).append(row.id)
    return name, low, ids


def watched(c, monkeypatch):
    """Every search the app makes for this chat, as the arguments that reached commerce."""
    made: list[dict] = []
    real = c.app.state.commerce.search_restaurants

    async def recorded(principal, query, *rest, **more):
        made.append(query.model_dump(mode="json", exclude_none=True, exclude={"limit"}))
        return await real(principal, query, *rest, **more)

    monkeypatch.setattr(c.app.state.commerce, "search_restaurants", recorded)
    return made


async def searched(c, arguments, words="suggest something", read=None):
    """One search by the model that comes back empty. Returns what the model was told."""
    c.llm.then([("search_restaurants", arguments)], "Sorry.")
    events = await c.send(words, read=read)
    (result,) = told(c.llm.seen[-1])
    assert result["restaurants"] == [] and payloads(events, "recommendations") == []
    # Search is ordered by rating, so neither can be known.
    assert not {"cheapest", "fastest"} & set(json.dumps(result).lower().split())
    return result


async def test_a_price_limit_that_blocks_is_named_with_what_was_found_beyond_it(chat, sold):
    name, low, ids = sold
    async with chat() as c:
        asked = {"dish_name": name, "filters": {"max_price_paise": low - 1}}
        result = await searched(c, asked)

        (block,) = result["blocked_by"]
        found = block["closest_found"]
        assert block["limit"] == "price" and name in found["dish_name"]
        assert found["price_paise"] >= low and (found["dish_name"], found["price_paise"]) in ids
        assert "dish_id" not in found
        assert "the closest I found" in result["note"] and "Do not search again" in result["note"]

        # Named in words only: it is no card, and it cannot be added.
        mine = ids[found["dish_name"], found["price_paise"]]
        c.llm.then(
            [("show_recommendations", {"dish_ids": mine})],
            [("change_cart", {"changes": [{"dish_id": mine[0], "action": "add", "quantity": 1}]})],
            "It costs more than you asked.",
        )
        events = await c.send("add it anyway", read=ORDER)
        shown, added = told(c.llm.seen[-1])[-2:]
        assert shown == {"shown": []} and added["error"]["code"] == "UNKNOWN_DISH"
        assert payloads(events, "recommendations") == [] and (await c.cart())["items"] == []


async def test_a_time_limit_that_blocks_is_named_with_the_time_found(chat, sold):
    name, _, _ = sold
    async with chat() as c:
        result = await searched(c, {"dish_name": name, "filters": {"max_eta_minutes": 1}})

        (block,) = result["blocked_by"]
        assert block["limit"] == "delivery time" and block["closest_found"]["eta_minutes"] > 1


async def test_of_two_limits_only_the_one_that_blocks_is_named(chat, sold):
    name, low, _ = sold
    async with chat() as c:
        both = {"max_price_paise": low - 1, "max_eta_minutes": 600}
        result = await searched(c, {"dish_name": name, "filters": both})

        assert [block["limit"] for block in result["blocked_by"]] == ["price"]


async def test_when_no_single_limit_explains_it_none_is_named(chat, sold, monkeypatch):
    name, low, _ = sold
    async with chat() as c:
        made = watched(c, monkeypatch)
        both = {"max_price_paise": low - 1, "max_eta_minutes": 1}
        result = await searched(c, {"dish_name": name, "filters": both})

        assert "blocked_by" not in result and "No single limit" in result["note"]
        assert len(made) <= 1 + 5 + 1


async def test_limits_with_no_dish_named_are_explained_the_same_way(chat):
    async with chat() as c:
        result = await searched(c, {"filters": {"max_price_paise": 1}})

        (block,) = result["blocked_by"]
        assert block["limit"] == "price" and block["closest_found"]["price_paise"] > 1
        assert "alternatives" not in result


async def test_diet_and_allergens_are_never_relaxed_to_explain_an_empty_search(
    chat, owner_engine, monkeypatch
):
    (meat,) = await rows(
        owner_engine,
        f"SELECT d.name {OPEN} GROUP BY d.name HAVING bool_and(d.veg_type = 'nonveg') "
        "ORDER BY d.name LIMIT 1",
    )
    async with chat() as c:
        made = watched(c, monkeypatch)
        result = await searched(
            c,
            {"dish_name": meat.name, "filters": {"max_price_paise": 100_000}},
            words="veg only, no peanuts",
            read={"diet": "veg", "excluded_allergens": ["peanut"]},
        )

        assert len(made) > 1
        for query in made:
            assert query["filters"]["diet"] == "veg"
            assert query["filters"]["excluded_allergens"] == ["peanut"]
        # The dish exists only with meat, so no price or time is the reason.
        assert "blocked_by" not in result
        assert "fits the person's diet and allergies" in result["note"]
        assert all(
            dish["veg_type"] == "veg" and "peanut" not in dish["allergens"]
            for match in result["alternatives"]
            for dish in match["matching_dishes"]
        )


async def test_a_word_that_is_no_dish_and_no_cuisine_blames_no_limit(chat):
    async with chat() as c:
        result = await searched(c, {"dish_name": "zzqx", "filters": {"max_price_paise": 20_000}})

        assert "blocked_by" not in result and result["alternatives"]
        assert "No dish_name 'zzqx' is open now" in result["note"]
        assert "city" not in result["note"]  # An empty search cannot prove what a city has.


async def test_a_dish_word_that_is_a_cuisine_is_searched_as_that_cuisine(chat, monkeypatch):
    async with chat() as c:
        made = watched(c, monkeypatch)
        dear = await searched(c, {"dish_name": "dessert", "filters": {"max_price_paise": 1}})

        assert {"cuisine": "dessert"} in made  # With no price, time or spice limit.
        (block,) = dear["blocked_by"]
        assert block["limit"] == "price" and block["closest_found"]["price_paise"] > 1

        # Within the limits, the dishes of that cuisine are offered and no limit is blamed.
        c.conversation = None
        fine = await searched(c, {"dish_name": "dessert", "filters": {"max_price_paise": 100_000}})
        assert "blocked_by" not in fine
        assert {m["restaurant"]["cuisine"] for m in fine["alternatives"]} == {"Desserts"}


async def test_at_most_five_searches_explain_an_empty_one(chat, monkeypatch):
    async with chat() as c:
        made = watched(c, monkeypatch)
        limits = {"max_price_paise": 1, "max_eta_minutes": 1, "min_spice_level": 5}
        await searched(c, {"dish_name": "dessert", "filters": limits})

        # The model's search, five to explain it, and the one for dishes within the limits.
        assert len(made) == 1 + 5 + 1


async def test_a_search_that_finds_something_makes_no_other_search(chat, sold, monkeypatch):
    name, _, _ = sold
    async with chat() as c:
        made = watched(c, monkeypatch)
        c.llm.then([("search_restaurants", {"dish_name": name})], "Here.")
        await c.send("suggest something")

        assert told(c.llm.seen[-1])[0]["restaurants"] and len(made) == 1
