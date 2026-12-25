"""Genie's connections to /mcp outlive a turn. A turn's bearer does not."""

import httpx2
import pytest

from app.genie.tool_client import http_connect
from tests.genie.support import chatting, searched_earlier  # noqa: F401

pytestmark = pytest.mark.usefixtures("searched_earlier")


class Watched(httpx2.AsyncBaseTransport):
    """The app in process, noting each request's bearer and whether it was closed."""

    def __init__(self, app) -> None:
        self.app = httpx2.ASGITransport(app=app)
        self.bearers: list[str] = []
        self.closed = 0

    async def handle_async_request(self, request: httpx2.Request) -> httpx2.Response:
        self.bearers.append(request.headers["authorization"])
        return await self.app.handle_async_request(request)

    async def aclose(self) -> None:
        self.closed += 1


async def test_a_turn_borrows_the_connections_and_brings_its_own_bearer(
    database_urls, seeded, owner_engine
):
    async with chatting(database_urls[1], owner_engine) as c:
        pool = Watched(c.app)
        c.app.state.genie.connect = http_connect("http://localhost:8000/mcp", pool)
        turns = []
        for _ in range(2):
            before = len(pool.bearers)
            c.llm.then("Hello.")
            await c.send("hello")
            turns.append(set(pool.bearers[before:]))

    assert pool.closed == 0  # The end of a turn closes nothing another turn may be using.
    first, second = turns
    assert len(first) == len(second) == 1 and first != second
