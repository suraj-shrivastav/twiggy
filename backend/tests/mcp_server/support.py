"""The real application and the real SDK client, joined in-process."""

import json
import uuid
from contextlib import asynccontextmanager

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from tests.support.app import running_app
from tests.support.commerce import Clock

MODES = ["legacy", "auto"]  # "auto" sends server/discover first.
URL = "http://localhost:8000/mcp"


@asynccontextmanager
async def serving(database_url, owner_engine):
    """The app with its MCP lifespan running and the clock fixed at lunchtime."""
    limits = {"eval_token_limit_per_minute": 10_000, "eval_token_limit_per_hour": 10_000}
    async with running_app(database_url, owner_engine, **limits) as (app, http):
        app.state.commerce.clock = Clock()
        async with app.state.mcp.lifespan():
            yield app, http


async def evaluator(http, city="Pune", diet="nonveg", allergens=(), budget=5000):
    """A fresh customer through the public evaluator route. Returns its bearer."""
    body = {"diet": diet, "allergens": list(allergens), "city": city, "budget": budget}
    response = await http.post("/api/eval/token", json=body)
    assert response.status_code == 200, response.text
    return response.json()["token"]


def bearer(token):
    return {"authorization": f"Bearer {token}"}


@asynccontextmanager
async def wire(app, headers):
    """A plain HTTP client for requests the SDK client would never send."""
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app=app), base_url="http://localhost:8000", headers=headers
    ) as http:
        yield http


@asynccontextmanager
async def mcp_client(app, token, mode="auto"):
    async with wire(app, bearer(token)) as http:
        async with Client(streamable_http_client(URL, http_client=http), mode=mode) as client:
            yield client


def initialize(version="2025-06-18"):
    return {
        "jsonrpc": "2.0",
        "id": str(uuid.uuid4()),
        "method": "initialize",
        "params": {
            "protocolVersion": version,
            "capabilities": {},
            "clientInfo": {"name": "check", "version": "1"},
        },
    }


async def call(client, tool, **arguments):
    """The structured result of a successful call, checked against its JSON fallback."""
    result = await client.call_tool(tool, arguments)
    assert not result.is_error, result.structured_content
    assert json.loads(result.content[0].text) == result.structured_content
    return result.structured_content


async def failure(client, tool, **arguments):
    """The typed error of a failed call."""
    result = await client.call_tool(tool, arguments)
    assert result.is_error, result.structured_content
    assert json.loads(result.content[0].text) == result.structured_content
    assert set(result.structured_content) == {"error"}
    return result.structured_content["error"]
