"""Protocol smoke check against a running Twiggy: python evals/smoke.py [base URL].

Creates two synthetic customers through the public evaluator route. Prints no token.
"""

import asyncio
import sys

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

PROFILE = {"diet": "veg", "allergens": [], "city": "Pune", "budget": 500}


async def check(base: str) -> None:
    mcp_url = f"{base}/mcp"
    async with httpx2.AsyncClient(timeout=60) as http:
        anonymous = await http.post(mcp_url, json={})
        assert anonymous.status_code == 401, f"anonymous call got {anonymous.status_code}"
        print("anonymous: 401")
        for mode in ("legacy", "auto"):
            response = await http.post(f"{base}/api/eval/token", json=PROFILE)
            response.raise_for_status()
            headers = {"authorization": f"Bearer {response.json()['token']}"}
            async with httpx2.AsyncClient(headers=headers, timeout=60) as authed:
                transport = streamable_http_client(mcp_url, http_client=authed)
                async with Client(transport, mode=mode) as client:
                    tools = sorted(t.name for t in (await client.list_tools()).tools)
                    print(f"{mode}: protocol {client.protocol_version}, tools {tools}")


if __name__ == "__main__":
    asyncio.run(check((sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000").rstrip("/")))
