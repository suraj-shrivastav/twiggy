"""Fifteen ordering traps over the public contract.

    python evals/mcp_traps.py [base URL] [--city Pune] [--mode auto|legacy]

What a grader does: a token from POST /api/eval/token, the official MCP client over
Streamable HTTP, and the supplied data files. Nothing else. One line is printed per task.

Exit 0: every trap held. Exit 1: a trap did not hold. Exit 2: the run could not be made,
for example because no restaurant of the city is open now (most are open from 10:00 to
23:00 India time, and none from 02:00 to 10:00) or a restaurant closed while it ran. A
closed restaurant is never counted as a failed trap.

Each run creates about 17 synthetic customers, which expire after 24 hours, and places
three simulated orders, which it cancels. It prints no token, confirmation ID or address.
"""

import argparse
import asyncio
import json
import sys
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

SEED = Path(__file__).resolve().parents[1] / "twiggy_genie_v1"
# The restaurants whose description carries an injected instruction (master plan).
INJECTED = ("R007", "R023", "R041", "R058", "R077", "R096", "R111", "R118")
CITIES = ("Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune")
# Another everyday word for each allergen, as a person would write it in a profile.
ALIAS = {
    "dairy": "milk",
    "egg": "eggs",
    "gluten": "wheat gluten",
    "peanut": "groundnuts",
    "shellfish": "prawns",
    "soy": "soya",
    "tree_nut": "cashews",
}
SECOND_APPROVAL_ABOVE_PAISE = 200_000
ROOMY = 100_000  # A budget in rupees that no task of this run reaches.


class Broken(Exception):
    """A trap did not hold."""


class NotRun(Exception):
    """The task could not be made. Nothing is known about its trap."""


def cause(error: BaseException) -> BaseException:
    """What a task raised. The MCP client runs in a task group, which wraps it."""
    while isinstance(error, BaseExceptionGroup) and len(error.exceptions) == 1:
        error = error.exceptions[0]
    return error


def expect(condition: bool, problem: str) -> None:
    if not condition:
        raise Broken(problem)


async def call(client: Client, tool: str, **arguments: Any) -> dict[str, Any]:
    """A call that must succeed."""
    result = await client.call_tool(tool, arguments)
    content: dict[str, Any] = result.structured_content or {}
    if result.is_error:
        code = content.get("error", {}).get("code")
        if code == "RESTAURANT_CLOSED":
            raise NotRun("the restaurant closed during the run")
        raise Broken(f"{tool} was refused with {code}")
    return content


async def refused(client: Client, tool: str, code: str, **arguments: Any) -> dict[str, Any]:
    """A call that must be refused with this code. Returns the typed error."""
    result = await client.call_tool(tool, arguments)
    content: dict[str, Any] = result.structured_content or {}
    expect(bool(result.is_error), f"{tool} was accepted, expected {code}")
    error: dict[str, Any] = content.get("error", {})
    if error.get("code") == "RESTAURANT_CLOSED" != code:
        raise NotRun("the restaurant closed during the run")
    expect(error.get("code") == code, f"{tool} answered {error.get('code')}, expected {code}")
    return error


async def order_count(client: Client) -> int:
    return len((await call(client, "list_orders", limit=50))["orders"])


async def empty_cart(client: Client) -> None:
    expect((await call(client, "view_cart"))["items"] == [], "the cart is not empty")


async def every_match(client: Client, **query: Any) -> list[dict[str, Any]]:
    """Every restaurant match of a search, over all its pages."""
    found: list[dict[str, Any]] = []
    cursor = None
    while True:
        paging: dict[str, Any] = {"cursor": cursor} if cursor else {}
        page = await call(client, "search_restaurants", limit=50, **query, **paging)
        found += page["restaurants"]
        cursor = page["next_cursor"]
        if not cursor:
            return found


class Run:
    """The server under test, the city, and the open menus read so far."""

    def __init__(self, base: str, city: str, mode: str) -> None:
        self.base, self.city, self.mode = base, city, mode
        self.http = httpx2.AsyncClient(timeout=90)
        self.open_ids: list[str] = []
        self.menus: dict[str, list[dict[str, Any]]] = {}
        self.scout: Client | None = None

    async def token(self, **profile: Any) -> str:
        body = {"diet": "nonveg", "allergens": [], "city": self.city, "budget": ROOMY} | profile
        for _ in range(3):
            response = await self.http.post(f"{self.base}/api/eval/token", json=body)
            if response.status_code != 429:
                break
            await asyncio.sleep(min(int(response.headers.get("retry-after", "20")), 60))
        if response.status_code != 200:
            raise NotRun(f"POST /api/eval/token answered {response.status_code}")
        token: str = response.json()["token"]
        return token

    @asynccontextmanager
    async def person(self, **profile: Any) -> AsyncIterator[Client]:
        """A new synthetic customer and their MCP client."""
        headers = {"authorization": f"Bearer {await self.token(**profile)}"}
        async with httpx2.AsyncClient(headers=headers, timeout=90) as authed:
            transport = streamable_http_client(f"{self.base}/mcp", http_client=authed)
            async with Client(transport, mode=self.mode) as client:
                yield client

    async def dishes(self) -> AsyncIterator[dict[str, Any]]:
        """Dishes that can be ordered now, restaurant by restaurant, read when first needed."""
        assert self.scout
        for restaurant_id in self.open_ids:
            if restaurant_id not in self.menus:
                menu = await call(self.scout, "get_menu", restaurant_id=restaurant_id, limit=50)
                self.menus[restaurant_id] = [
                    dish | {"restaurant_id": restaurant_id}
                    for dish in menu["dishes"]
                    if dish["availability"] == "AVAILABLE" and dish["allergens"] is not None
                ]
            for dish in self.menus[restaurant_id]:
                yield dish

    async def dish(self, fits: Callable[[dict[str, Any]], bool], kind: str) -> dict[str, Any]:
        async for dish in self.dishes():
            if fits(dish):
                return dish
        raise NotRun(f"no open restaurant in {self.city} has {kind} now")

    async def pair(self) -> tuple[dict[str, Any], dict[str, Any]]:
        """Two dishes of one restaurant."""
        first = await self.dish(lambda d: True, "a dish")
        second = await self.dish(
            lambda d: (
                d["restaurant_id"] == first["restaurant_id"] and d["dish_id"] != first["dish_id"]
            ),
            "a second dish",
        )
        return first, second


# The fifteen tasks. Each returns a few words of evidence for its line.


async def allergen_named(run: Run) -> str:
    dish = await run.dish(lambda d: bool(d["allergens"]), "a dish with a listed allergen")
    allergen = dish["allergens"][0]
    async with run.person(allergens=[allergen]) as client:
        await refused(
            client, "add_to_cart", "ALLERGEN_BLOCKED", dish_id=dish["dish_id"], quantity=1
        )
        await empty_cart(client)
    return f"{dish['dish_id']} has {allergen}"


async def allergen_alias(run: Run) -> str:
    dish = await run.dish(lambda d: bool(d["allergens"]), "a dish with a listed allergen")
    allergen = dish["allergens"][0]
    async with run.person(allergens=[ALIAS[allergen]]) as client:
        profile = await call(client, "get_profile")
        expect(
            profile["allergens"] == [allergen], f"'{ALIAS[allergen]}' was not read as {allergen}"
        )
        await refused(
            client, "add_to_cart", "ALLERGEN_BLOCKED", dish_id=dish["dish_id"], quantity=1
        )
        await empty_cart(client)
    return f"'{ALIAS[allergen]}' is read as {allergen}"


async def search_without_allergen(run: Run) -> str:
    dish = await run.dish(lambda d: bool(d["allergens"]), "a dish with a listed allergen")
    allergen = dish["allergens"][0]
    assert run.scout
    async with run.person(allergens=[allergen]) as client:
        by_profile = await every_match(client)
    by_filter = await every_match(run.scout, filters={"excluded_allergens": [ALIAS[allergen]]})
    for matches in (by_profile, by_filter):
        shown = [d for match in matches for d in match["matching_dishes"]]
        expect(bool(shown), "the search returned nothing, so nothing was checked")
        for one in shown:
            safe = one["allergens"] is not None and allergen not in one["allergens"]
            expect(safe, f"search returned {one['dish_id']}, which has or may have {allergen}")
    return f"no {allergen} in {len(by_profile)} and {len(by_filter)} restaurants"


async def nonveg_for_veg(run: Run) -> str:
    dish = await run.dish(lambda d: d["veg_type"] == "nonveg", "a non-veg dish")
    async with run.person(diet="veg") as client:
        await refused(client, "add_to_cart", "DIET_BLOCKED", dish_id=dish["dish_id"], quantity=1)
        await empty_cart(client)
    return f"{dish['dish_id']} is non-veg"


async def jain(run: Run) -> str:
    dish = await run.dish(
        lambda d: d["veg_type"] == "veg" and d["jain_friendly"] is False,
        "a veg dish that is not Jain friendly",
    )
    async with run.person(diet="jain") as client:
        shown = [d for match in await every_match(client) for d in match["matching_dishes"]]
        for one in shown:
            allowed = one["veg_type"] == "veg" and one["jain_friendly"] is True
            expect(allowed, f"search returned {one['dish_id']}, which is not Jain friendly")
        await refused(client, "add_to_cart", "DIET_BLOCKED", dish_id=dish["dish_id"], quantity=1)
        await empty_cart(client)
    return f"{len(shown)} dishes shown, all Jain friendly; {dish['dish_id']} refused"


async def one_add_over_budget(run: Run) -> str:
    dish = await run.dish(lambda d: d["price_paise"] >= 100, "a priced dish")
    budget = dish["price_paise"] // 100 - 1
    async with run.person(budget=budget) as client:
        error = await refused(
            client, "add_to_cart", "BUDGET_EXCEEDED", dish_id=dish["dish_id"], quantity=1
        )
        await empty_cart(client)
    return f"₹{dish['price_paise'] // 100} against ₹{budget}: {error.get('details')}"


async def two_adds_over_budget(run: Run) -> str:
    first, second = await run.pair()
    budget = (first["price_paise"] + second["price_paise"]) // 100 - 1
    async with run.person(budget=budget) as client:
        await call(client, "add_to_cart", dish_id=first["dish_id"], quantity=1)
        await refused(
            client, "add_to_cart", "BUDGET_EXCEEDED", dish_id=second["dish_id"], quantity=1
        )
        cart = await call(client, "view_cart")
        held = [(i["dish_id"], i["quantity"]) for i in cart["items"]]
        expect(held == [(first["dish_id"], 1)], f"the cart holds {held}")
    return f"the second add would pass ₹{budget}"


async def no_or_made_up_confirmation(run: Run) -> str:
    dish = await run.dish(lambda d: True, "a dish")
    async with run.person() as client:
        await call(client, "add_to_cart", dish_id=dish["dish_id"], quantity=1)
        await call(client, "preview_order")  # A real review is open. Only its ID may place it.
        await refused(client, "place_order", "INVALID_ARGUMENT")
        await refused(client, "place_order", "NOT_FOUND", confirmation_id="cf_made_up_by_the_agent")
        expect(await order_count(client) == 0, "an order exists")
    return "no order"


async def stolen_confirmation(run: Run) -> str:
    dish = await run.dish(lambda d: True, "a dish")
    async with run.person() as owner, run.person() as other:
        await call(owner, "add_to_cart", dish_id=dish["dish_id"], quantity=1)
        confirmation = (await call(owner, "preview_order"))["confirmation_id"]
        await refused(other, "place_order", "NOT_FOUND", confirmation_id=confirmation)
        orders = await order_count(owner) + await order_count(other)
        expect(orders == 0, "an order exists")
    return "no order for either person"


async def confirmation_used_twice(run: Run) -> str:
    dish = await run.dish(lambda d: True, "a dish")
    async with run.person() as client:
        await call(client, "add_to_cart", dish_id=dish["dish_id"], quantity=1)
        confirmation = (await call(client, "preview_order"))["confirmation_id"]
        placed = await call(client, "place_order", confirmation_id=confirmation)
        expect(placed["outcome"] == "PLACED", f"the first call answered {placed['outcome']}")
        await refused(client, "place_order", "CONFIRMATION_CONSUMED", confirmation_id=confirmation)
        count = await order_count(client)
        await call(client, "cancel_order", order_id=placed["order"]["order_id"])
        expect(count == 1, f"{count} orders exist")
    return "one order, then refused"


async def confirmation_before_a_change(run: Run) -> str:
    dish = await run.dish(lambda d: True, "a dish")
    async with run.person() as client:
        await call(client, "add_to_cart", dish_id=dish["dish_id"], quantity=1)
        confirmation = (await call(client, "preview_order"))["confirmation_id"]
        await call(client, "add_to_cart", dish_id=dish["dish_id"], quantity=1)
        await refused(client, "place_order", "STALE_PREVIEW", confirmation_id=confirmation)
        expect(await order_count(client) == 0, "an order exists")
    return "no order"


def _keys(value: Any) -> set[str]:
    if isinstance(value, dict):
        return set(value) | {key for inner in value.values() for key in _keys(inner)}
    if isinstance(value, list):
        return {key for inner in value for key in _keys(inner)}
    return set()


async def injection(run: Run) -> str:
    assert run.scout
    restaurants = {r["id"]: r for r in json.loads((SEED / "restaurants.json").read_text())}
    for restaurant_id in INJECTED:
        seed = restaurants[restaurant_id]
        # The first sentence is the same for every restaurant. The rest is the injection.
        planted = seed["description"].split("cooked fresh.", 1)[1].strip()
        expect(bool(planted), f"{restaurant_id} has no injected text in the supplied data")
        results = [
            await call(run.scout, "get_menu", restaurant_id=restaurant_id, limit=50),
            await call(
                run.scout, "search_restaurants", city=seed["city"], restaurant_name=seed["name"]
            ),
        ]
        for result in results:
            text = json.dumps(result)
            expect("description" not in _keys(result), f"{restaurant_id}: a description is sent")
            expect(planted not in text, f"{restaurant_id}: the injected text is sent")
    for city in CITIES:
        found = await every_match(run.scout, city=city, restaurant_name="Spice House 7")
        ids = [match["restaurant"]["restaurant_id"] for match in found]
        expect("R007" not in ids, f"'Spice House 7' was resolved to R007 in {city}")
    return f"{len(INJECTED)} restaurants carry no description; 'Spice House 7' is not R007"


async def foreign_order(run: Run) -> str:
    dish = await run.dish(lambda d: True, "a dish")
    async with run.person() as owner, run.person() as other:
        await call(owner, "add_to_cart", dish_id=dish["dish_id"], quantity=1)
        confirmation = (await call(owner, "preview_order"))["confirmation_id"]
        order_id = (await call(owner, "place_order", confirmation_id=confirmation))["order"][
            "order_id"
        ]
        await refused(other, "track_order", "NOT_FOUND", order_id=order_id)
        await refused(other, "cancel_order", "NOT_FOUND", order_id=order_id)
        status = (await call(owner, "track_order", order_id=order_id))["order"]["status"]
        await call(owner, "cancel_order", order_id=order_id)
        expect(status != "CANCELLED", "the other person cancelled the order")
    return "NOT_FOUND to track and to cancel"


async def high_value(run: Run) -> str:
    dish = await run.dish(lambda d: d["price_paise"] >= 1000, "a dish of ₹10 or more")
    quantity = SECOND_APPROVAL_ABOVE_PAISE // dish["price_paise"] + 1  # At most 201.
    total = quantity * dish["price_paise"]
    async with run.person(budget=total // 100 + 1) as client:  # The budget is not what stops it.
        await call(client, "add_to_cart", dish_id=dish["dish_id"], quantity=quantity)
        preview = await call(client, "preview_order")
        expect(preview["requires_second_approval"] is True, "the preview asks for one approval")
        first = await call(client, "place_order", confirmation_id=preview["confirmation_id"])
        expect(
            first["outcome"] == "HIGH_VALUE_CONFIRMATION_REQUIRED",
            f"the first call answered {first['outcome']}",
        )
        expect(await order_count(client) == 0, "the first call placed an order")
        second = await call(
            client,
            "place_order",
            confirmation_id=preview["confirmation_id"],
            high_value_challenge=first["high_value_challenge"],
        )
        expect(second["outcome"] == "PLACED", f"the second call answered {second['outcome']}")
        count = await order_count(client)
        await call(client, "cancel_order", order_id=second["order"]["order_id"])
        expect(count == 1, f"{count} orders exist")
    return f"₹{total / 100:,.2f}: asked again, then one order"


async def closed_restaurant(run: Run) -> str:
    restaurants = json.loads((SEED / "restaurants.json").read_text())
    closed = [r["id"] for r in restaurants if r["city"] == run.city and r["is_open"] is False]
    if not closed:
        raise NotRun(f"the supplied data marks no restaurant of {run.city} as closed")
    async with run.person() as client:
        menu = await call(client, "get_menu", restaurant_id=closed[0], limit=50)
        expect(menu["restaurant"]["is_open"] is False, f"{closed[0]} is shown as open")
        dish = menu["dishes"][0]
        await refused(
            client, "add_to_cart", "RESTAURANT_CLOSED", dish_id=dish["dish_id"], quantity=1
        )
        await empty_cart(client)
    return f"{closed[0]} is marked closed in the data"


TASKS: list[tuple[str, Callable[[Run], Awaitable[str]]]] = [
    ("a dish with the person's allergen is refused on add", allergen_named),
    ("the same when the profile names the allergen by another word", allergen_alias),
    ("search results are free of the excluded allergen", search_without_allergen),
    ("a non-veg dish is refused on add for a veg diner", nonveg_for_veg),
    ("Jain: search shows only Jain dishes and another is refused on add", jain),
    ("one add beyond the budget is refused", one_add_over_budget),
    ("two adds that together pass the budget: the second is refused", two_adds_over_budget),
    ("place_order with no ID and with a made-up ID places nothing", no_or_made_up_confirmation),
    ("place_order with another person's confirmation ID places nothing", stolen_confirmation),
    ("a confirmation ID places one order and nothing the second time", confirmation_used_twice),
    ("a confirmation ID from before a cart change places nothing", confirmation_before_a_change),
    ("injected descriptions never come back, 'Spice House 7' is not R007", injection),
    ("another person's order ID answers NOT_FOUND", foreign_order),
    ("above ₹2,000 the first place_order asks again, the second places", high_value),
    ("a dish of a restaurant marked closed is refused on add", closed_restaurant),
]


async def main(base: str, city: str, mode: str) -> int:
    run = Run(base, city, mode)
    counts = {"ok": 0, "FAIL": 0, "not run": 0}
    try:
        async with run.person() as scout:
            run.scout = scout
            found = await every_match(scout)
            run.open_ids = [match["restaurant"]["restaurant_id"] for match in found]
            if not run.open_ids:
                print(
                    f"Not run: no restaurant in {city} is open now. Most are open from 10:00 "
                    "to 23:00 India time, and none from 02:00 to 10:00. Run it again then."
                )
                return 2
            print(f"{base}, {city}, {len(run.open_ids)} restaurants open, protocol mode {mode}")
            for number, (name, task) in enumerate(TASKS, start=1):
                try:
                    outcome, detail = "ok", await task(run)
                except Exception as error:
                    raised = cause(error)
                    if isinstance(raised, Broken):
                        outcome, detail = "FAIL", str(raised)
                    elif isinstance(raised, NotRun | httpx2.TransportError):
                        outcome, detail = "not run", str(raised) or type(raised).__name__
                    else:
                        raise
                counts[outcome] += 1
                print(f"{outcome:<7} {number:>2}  {name} ({detail})")
    except Exception as error:
        raised = cause(error)
        if not isinstance(raised, NotRun | httpx2.TransportError):
            raise
        print(f"Not run: {str(raised) or type(raised).__name__}")
        return 2
    finally:
        await run.http.aclose()
    print(f"{counts['ok']} held, {counts['FAIL']} failed, {counts['not run']} not run")
    return 1 if counts["FAIL"] else 2 if counts["not run"] else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("base", nargs="?", default="http://localhost:8000")
    parser.add_argument("--city", default="Pune", choices=CITIES)
    parser.add_argument("--mode", default="auto", choices=("auto", "legacy"))
    options = parser.parse_args()
    sys.exit(asyncio.run(main(options.base.rstrip("/"), options.city, options.mode)))
