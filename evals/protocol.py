"""One full order per protocol mode against a running Twiggy: python evals/protocol.py [base URL].

Each mode uses a new synthetic customer, places a simulated order and cancels it. The script
stands in for the person: it prints the preview before it approves. It prints no token,
confirmation ID or address.
"""

import asyncio
import sys
from typing import Any

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

PROFILE = {"diet": "veg", "allergens": ["peanuts"], "city": "Pune", "budget": 1500}


async def call(client: Client, tool: str, **arguments: Any) -> dict[str, Any]:
    result = await client.call_tool(tool, arguments)
    if result.is_error:
        raise RuntimeError(f"{tool}: {result.structured_content}")
    print(f"  {tool}: ok")
    return result.structured_content


async def journey(client: Client) -> None:
    found = await call(client, "search_restaurants", limit=50)
    match = next(r for r in found["restaurants"] if r["restaurant"]["is_open"])
    menu = await call(client, "get_menu", restaurant_id=match["restaurant"]["restaurant_id"])
    dish = next(d for d in menu["dishes"] if d["availability"] == "AVAILABLE")
    await call(client, "add_to_cart", dish_id=dish["dish_id"], quantity=1)
    preview = await call(client, "preview_order")
    total = preview["cart"]["total_paise"]
    print(f"  scripted approval of {dish['dish_id']}, total {total} paise")
    placed = await call(client, "place_order", confirmation_id=preview["confirmation_id"])
    assert placed["outcome"] == "PLACED"
    order_id = placed["order"]["order_id"]
    tracked = await call(client, "track_order", order_id=order_id)
    cancelled = await call(client, "cancel_order", order_id=order_id)
    print(f"  {tracked['order']['status']} then {cancelled['order']['status']}")


async def main(base: str) -> None:
    async with httpx2.AsyncClient(timeout=60) as http:
        for mode in ("legacy", "auto"):
            response = await http.post(f"{base}/api/eval/token", json=PROFILE)
            response.raise_for_status()
            headers = {"authorization": f"Bearer {response.json()['token']}"}
            async with httpx2.AsyncClient(headers=headers, timeout=60) as authed:
                transport = streamable_http_client(f"{base}/mcp", http_client=authed)
                async with Client(transport, mode=mode) as client:
                    print(f"{mode}: protocol {client.protocol_version}")
                    await journey(client)


if __name__ == "__main__":
    asyncio.run(main((sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000").rstrip("/")))
