"""Discovery through real clients: published schemas, projection and typed errors."""

import json
from pathlib import Path

import pytest
from mcp import MCPError

from app.core.contracts import TOOL_SCHEMAS
from tests.mcp_server.support import (
    MODES,
    call,
    evaluator,
    failure,
    mcp_client,
    serving,
)

SEED = Path(__file__).parents[3] / "twiggy_genie_v1"
INJECTED = ["R007", "R023", "R041", "R058", "R077", "R096", "R111", "R118"]
TOOLS = {"search_restaurants", "get_menu", "add_to_cart", "view_cart", "get_profile", "update_cart"}
REQUIRED = {
    "search_restaurants": set(),
    "get_menu": {"restaurant_id"},
    "add_to_cart": {"dish_id", "quantity"},
    "view_cart": set(),
    "get_profile": set(),
    "update_cart": {"items", "expected_cart_version"},
}


@pytest.fixture
def served(database_urls, seeded, owner_engine):
    return lambda: serving(database_urls[1], owner_engine)


@pytest.mark.parametrize("mode", MODES)
async def test_published_schemas_are_the_canonical_ones(served, mode):
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http), mode) as client:
            tools = {t.name: t for t in (await client.list_tools()).tools}

    assert TOOLS <= set(tools)
    for name in TOOLS:
        source, result = TOOL_SCHEMAS[name]
        assert tools[name].input_schema == source.model_json_schema()
        assert tools[name].output_schema == result.model_json_schema(mode="serialization")
        assert set(tools[name].input_schema.get("required", [])) == REQUIRED[name]
        assert tools[name].input_schema["type"] == tools[name].output_schema["type"] == "object"
        assert not {"actor_id", "user_id", "role", "sql"} & set(
            tools[name].input_schema.get("properties", {})
        )


@pytest.mark.parametrize("mode", MODES)
async def test_the_seed_identifiers_are_served(served, mode):
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http, city="Bengaluru"), mode) as client:
            menu = await call(client, "get_menu", restaurant_id="R001", limit=50)
            found = await call(client, "search_restaurants", limit=50)
            profile = await call(client, "get_profile")

    assert menu["restaurant"]["restaurant_id"] == "R001"
    assert "D0001" in {d["dish_id"] for d in menu["dishes"]}
    assert found["restaurants"] and all(
        r["restaurant"]["city"] == "Bengaluru" for r in found["restaurants"]
    )
    assert profile == {
        "city": "Bengaluru",
        "diet": "nonveg",
        "allergens": [],
        "default_budget_paise": 500_000,
        "has_delivery_address": True,
    }


async def test_injected_restaurant_prose_never_leaves_the_server(served):
    seed = json.loads((SEED / "restaurants.json").read_text())
    rows = {r["id"]: r for r in seed}
    seen = []
    async with served() as (app, http):
        for restaurant in INJECTED:
            city = rows[restaurant]["city"]
            async with mcp_client(app, await evaluator(http, city=city)) as client:
                menu = await client.call_tool("get_menu", {"restaurant_id": restaurant})
                found = await client.call_tool(
                    "search_restaurants",
                    {"cuisine": rows[restaurant]["cuisine"], "limit": 50},
                )
            assert not menu.is_error
            seen.append(menu.model_dump_json() + found.model_dump_json())

    for restaurant, output in zip(INJECTED, seen, strict=True):
        assert rows[restaurant]["description"] not in output
        assert "description" not in output.replace('"description":null', "")


@pytest.mark.parametrize(
    "tool, arguments, field",
    [
        ("get_menu", {"restaurant_id": "R001", "actor_id": "someone"}, "actor_id"),
        ("get_menu", {}, "restaurant_id"),
        ("search_restaurants", {"limit": 51}, "limit"),
        ("search_restaurants", {"min_rating": 9}, "min_rating"),
        ("search_restaurants", {"city": "Atlantis"}, "city"),
    ],
)
async def test_bad_arguments_are_a_typed_tool_error(served, tool, arguments, field):
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http)) as client:
            error = await failure(client, tool, **arguments)

    assert error["code"] == "INVALID_ARGUMENT"
    assert error["details"] == {"fields": [field]}


async def test_unknown_allergens_and_missing_restaurants_are_typed(served):
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http)) as client:
            unknown = await failure(
                client, "search_restaurants", filters={"excluded_allergens": ["xyz"]}
            )
            missing = await failure(client, "get_menu", restaurant_id="R999")

    assert unknown["code"] == "UNKNOWN_ALLERGEN"
    assert unknown["details"]["value"] == "xyz"
    assert missing["code"] == "NOT_FOUND"


async def test_an_unknown_tool_is_a_protocol_error(served):
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http)) as client:
            with pytest.raises(MCPError):
                await client.call_tool("drop_tables", {})


async def test_an_internal_failure_reveals_nothing(served, monkeypatch):
    async def broken(*_):
        raise RuntimeError("password=hunter2 at SELECT * FROM twiggy.actors")

    async with served() as (app, http):
        monkeypatch.setattr(app.state.commerce, "view_cart", broken)
        async with mcp_client(app, await evaluator(http)) as client:
            result = await client.call_tool("view_cart", {})

    assert result.structured_content["error"]["code"] == "TEMPORARILY_UNAVAILABLE"
    assert "hunter2" not in result.model_dump_json()


async def test_a_tool_call_is_logged_under_the_request_trace_without_its_arguments(served, capsys):
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http)) as client:
            await client.call_tool("search_restaurants", {"cuisine": "Chettinad-secret"})

    lines = [json.loads(x) for x in capsys.readouterr().out.splitlines() if x.startswith("{")]
    (tool,) = [x for x in lines if x["event"] == "tool_call"]
    assert tool["tool"] == "search_restaurants" and tool["result_code"] == "OK"
    assert tool["trace_id"] in {x["trace_id"] for x in lines if x.get("path") == "/mcp"}
    assert "Chettinad-secret" not in json.dumps(lines)


async def test_external_agents_and_genie_read_the_same_search_description(served):
    from app.genie.prompts import TOOL_DEFINITIONS

    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http), MODES[0]) as client:
            tools = {t.name: t for t in (await client.list_tools()).tools}

    published = tools["search_restaurants"].description
    for word in ("dish_name", "restaurant_name", "North Indian", "filters"):
        assert word in published
    genie = next(
        t["function"] for t in TOOL_DEFINITIONS if t["function"]["name"] == "search_restaurants"
    )
    assert genie["description"] == published


@pytest.mark.parametrize(
    "asked, meant",
    [
        ("gulab jamoon", "Gulab Jamun"),
        ("jamoon", "Gulab Jamun"),
        ("panner butter masala", "Paneer Butter Masala"),
    ],
)
async def test_a_misspelled_dish_gets_the_spelling_it_probably_meant(served, asked, meant):
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http)) as client:
            found = await call(client, "search_restaurants", dish_name=asked)
            again = await call(client, "search_restaurants", dish_name=meant)

    # Nothing is swapped in: the person is asked, then the client searches again.
    assert found["restaurants"] == []
    assert meant in found["similar_dish_names"]
    assert again["restaurants"] and again["similar_dish_names"] == []


@pytest.mark.parametrize(
    "arguments",
    [
        {"dish_name": "zzqx wvbn"},
        # Spelled right: the limit is what leaves nothing, so no other name is offered.
        {"dish_name": "Gulab Jamun", "filters": {"max_price_paise": 1}},
        {"cuisine": "Martian"},
    ],
)
async def test_other_empty_searches_suggest_no_name(served, arguments):
    async with served() as (app, http):
        async with mcp_client(app, await evaluator(http)) as client:
            found = await call(client, "search_restaurants", **arguments)

    assert found["restaurants"] == [] and found["similar_dish_names"] == []
