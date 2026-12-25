"""Genie's MCP client: the same /mcp that external assistants use, as this turn's user."""

from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from typing import Any

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from mcp.types import DiscoverResult

Connect = Callable[[str], AbstractAsyncContextManager[Client]]
MAX_CALLS = 32  # Per turn, scans and writes included.


class ToolError(Exception):
    """A typed tool failure, safe to show to the model."""

    def __init__(self, code: str, body: dict[str, Any]) -> None:
        super().__init__(code)
        self.code = code
        self.body = body


# How long an unused connection to /mcp is kept. Below the shortest time any server here
# keeps an idle one (uvicorn's default of 5 s; the host's is longer), so this side closes
# first and a turn never writes to a connection the server is closing.
KEEPALIVE_SECONDS = 3


def open_pool() -> httpx2.AsyncHTTPTransport:
    """The connections to /mcp, for the life of the app. They carry no identity:
    every request brings its own bearer."""
    return httpx2.AsyncHTTPTransport(limits=httpx2.Limits(keepalive_expiry=KEEPALIVE_SECONDS))


class _Lent(httpx2.AsyncBaseTransport):
    """The app's connections, lent to one turn's client. Closing that client closes none."""

    def __init__(self, pool: httpx2.AsyncBaseTransport) -> None:
        self.pool = pool

    async def handle_async_request(self, request: httpx2.Request) -> httpx2.Response:
        return await self.pool.handle_async_request(request)


def http_connect(url: str, pool: httpx2.AsyncBaseTransport) -> Connect:
    """`pool` carries the requests and belongs to the caller: the app's connections, or in
    tests a transport that reaches the app in process. Everything else is the same code."""
    # The server is this same process, so what it answered once holds until a restart.
    known: tuple[str, DiscoverResult] | None = None

    @asynccontextmanager
    async def connect(token: str) -> AsyncIterator[Client]:
        nonlocal known
        headers = {"authorization": f"Bearer {token}"}
        # The turn's own client: its bearer and its cookies end with it.
        async with httpx2.AsyncClient(headers=headers, timeout=30, transport=_Lent(pool)) as http:
            stream = streamable_http_client(url, http_client=http)
            if known is None:
                client = Client(stream, mode="auto", validate_tool_results=False)
            else:
                client = Client(
                    stream, mode=known[0], prior_discover=known[1], validate_tool_results=False
                )
            async with client:
                discovered = client.session.discover_result
                if known is None and discovered is not None:
                    known = (client.protocol_version, discovered)
                yield client

    return connect


class Tools:
    def __init__(self, client: Client) -> None:
        self.client = client
        self.calls = 0

    async def call(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if self.calls >= MAX_CALLS:
            raise ToolError("LIMIT", {"error": {"code": "LIMIT", "message": "Too many calls."}})
        self.calls += 1
        result = await self.client.call_tool(name, arguments)
        content: dict[str, Any] = result.structured_content or {}
        if result.is_error:
            raise ToolError(content.get("error", {}).get("code", "UNKNOWN"), content)
        return content
