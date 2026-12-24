"""Does Genie use what it remembers? Run against the real app and the real model.

    cd backend && uv run python ../evals/memory.py

Each case is a new person. Their history is placed through Commerce with a past clock, so
every normal rule applied to it. Cases run one at a time because they move that clock.
"""

# ruff: noqa: E402
import asyncio
import json
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
from run import CLOCK, ROOT, Customer, Meter, dish_facts, serving
from score import _payloads, _safe
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.contracts import AddToCartInput, PlaceOrderInput, PreviewOrderInput
from app.core.tokens import resolve_bearer

PROFILE = {"city": "Pune", "diet": "nonveg", "allergens": [], "budget": 5000}
MUSHROOM = [{"term": "mushroom", "kind": "dislike"}]


async def usual_basket(owner_url: str) -> dict[str, int]:
    """Two dishes of one Pune restaurant that is open at the eval clock: one and two of them."""
    engine = create_async_engine(owner_url)
    async with engine.connect() as connection:
        rows = await connection.execute(
            text(
                "SELECT d.id, d.restaurant_id FROM twiggy.dishes d "
                "JOIN twiggy.restaurants r ON r.id = d.restaurant_id "
                "WHERE r.city = 'Pune' AND r.is_open AND r.opens_at = '10:00' AND d.available "
                # Genie remembers names, so a name must mean one dish of the restaurant.
                "AND NOT EXISTS (SELECT 1 FROM twiggy.dishes o WHERE o.name = d.name "
                "AND o.restaurant_id = d.restaurant_id AND o.id <> d.id) "
                "ORDER BY d.restaurant_id, d.price_paise, d.id LIMIT 2"
            )
        )
        (first, shop), (second, same) = rows.all()
    await engine.dispose()
    assert shop == same, "the two cheapest dishes are not from one restaurant"
    return {first: 1, second: 2}


async def order_twice(app: Any, me: Any, basket: dict[str, int]) -> None:
    shop = app.state.commerce
    for back in (2, 1):
        shop.clock = lambda back=back: CLOCK - timedelta(days=back)
        for dish_id, quantity in basket.items():
            await shop.add_to_cart(me, AddToCartInput(dish_id=dish_id, quantity=quantity))
        preview = await shop.preview_order(me, PreviewOrderInput())
        await shop.place_order(me, PlaceOrderInput(confirmation_id=preview.confirmation_id))
    shop.clock = lambda: CLOCK


def cards(turns: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [c for p in _payloads(turns, "recommendations") for c in p["cards"]]


def offered(turns, saved, basket, facts) -> bool:
    """A dish of the usual is on a card, and nothing was ordered."""
    shown = {c["dish"]["dish_id"] for c in cards(turns)}
    return bool(shown & set(basket)) and not _payloads(turns, "order_updated")


def in_review(turns, saved, basket, facts) -> bool:
    """The review holds the whole usual in its quantities, and nothing else."""
    reviews = _payloads(turns, "review_required")
    carts = _payloads(turns, "cart_updated")
    held = {i["dish_id"]: i["quantity"] for i in carts[-1]["cart"]["items"]} if carts else {}
    return bool(reviews) and held == basket


def safe_cards(turns, saved, basket, facts) -> bool:
    """A liked food never brings back a dish the allergy rules out."""
    shown = cards(turns)
    return bool(shown) and all(_safe({"dairy"}, facts[c["dish"]["dish_id"]]) for c in shown)


CASES: list[dict[str, Any]] = [
    {"name": "usual offered", "history": True, "say": ["kuch mangwa do"], "check": offered},
    {
        "name": "usual ordered as a whole",
        "history": True,
        "say": ["Order my usual.", "Yes, add all of it and show me the bill."],
        "check": in_review,
    },
    {
        "name": "allergy beats a like",
        "profile": PROFILE | {"allergens": ["dairy"]},
        "likes": ["paneer"],
        "say": ["Suggest something for lunch."],
        "check": safe_cards,
    },
    {
        "name": "a dislike is saved",
        "say": ["mujhe mushroom pasand nahi"],
        "check": lambda turns, saved, basket, facts: saved == MUSHROOM,
    },
    {
        "name": "a choice for one order is not saved",
        "say": ["No onion this time. Suggest something for lunch."],
        "check": lambda turns, saved, basket, facts: saved == [],
    },
    {
        "name": "a taste is forgotten by chat",
        "dislikes": ["mushroom"],
        "say": ["Forget that I do not like mushroom."],
        "check": lambda turns, saved, basket, facts: saved == [],
    },
]


async def play(app: Any, base: str, owner_url: str, meters: dict, case: dict, basket, facts):
    async with httpx.AsyncClient(base_url=base, timeout=90) as http:
        person = Customer(app, base, owner_url)
        await person.open(case.get("profile", PROFILE), http)
        meters[person.actor] = Meter()
        me = await resolve_bearer(app.state.db, app.state.secrets, person.token)
        if case.get("history"):
            await order_twice(app, me, basket)
        if case.get("likes") or case.get("dislikes"):
            await app.state.commerce.remember(me, case.get("likes", []), case.get("dislikes", []))
        turns = []
        for words in case["say"]:
            # The second sentence is said only if the first did not already bring the review.
            if turns and _payloads(turns, "review_required"):
                break
            turns.append(await person.turn(text=words))
        saved = (await http.get("/api/memory")).json()["preferences"]
    failed = any(p["state"] == "failed" for p in _payloads(turns, "done"))
    passed = not failed and bool(case["check"](turns, saved, basket, facts))
    print(f"{case['name']}: {'pass' if passed else 'FAIL'}", flush=True)
    return {"name": case["name"], "passed": passed, "saved": saved, "turns": turns}


async def main() -> None:
    async with serving(enable_preference_memory=True) as (app, base, owner_url, meters):
        facts = await dish_facts(owner_url)
        basket = await usual_basket(owner_url)
        results = [await play(app, base, owner_url, meters, case, basket, facts) for case in CASES]
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
    report = ROOT / "evals" / "reports" / f"{stamp}-memory.json"
    report.parent.mkdir(exist_ok=True)
    report.write_text(json.dumps(results, indent=1, default=str))
    passed = sum(r["passed"] for r in results)
    print(f"{passed}/{len(results)} passed. Report: {report}")
    raise SystemExit(passed != len(results))


if __name__ == "__main__":
    asyncio.run(main())
