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


def http_connect(url: str, transport: httpx2.AsyncBaseTransport | None = None) -> Connect:
    """`transport` lets tests reach the app in process. Everything else is the same code."""
    # The server is this same process, so what it answered once holds until a restart.
    known: tuple[str, DiscoverResult] | None = None

    @asynccontextmanager
    async def connect(token: str) -> AsyncIterator[Client]:
        nonlocal known
        headers = {"authorization": f"Bearer {token}"}
        async with httpx2.AsyncClient(headers=headers, timeout=30, transport=transport) as http:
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
