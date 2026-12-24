"""The real app, the real MCP client over HTTP, and a scripted model."""

import json
import uuid
from contextlib import asynccontextmanager
from typing import Any

import httpx2
import pytest

from app.connectors.llm import Completion, ToolCall, Usage
from app.genie.controller import TurnRun
from app.genie.tool_client import http_connect
from tests.support.app import register, running_app
from tests.support.commerce import Clock

PROFILE = {
    "city": "Pune",
    "diet": "nonveg",
    "allergens": [],
    "default_budget_paise": 500_000,
    "address": {"label": "Home", "street": "12 Test Road", "locality": "Kothrud", "city": "Pune"},
}


class ScriptedLlm:
    """Plays one scripted step per model call. A step may read what the model was told."""

    def __init__(self) -> None:
        self.steps: list[Any] = []
        self.seen: list[list[dict[str, Any]]] = []
        self.tools: list[str] = []
        self.reading: Any = {}  # What the model reads from the next message.
        self.read: list[list[dict[str, Any]]] = []

    def then(self, *steps: Any) -> None:
        self.steps.extend(steps)

    async def complete(self, messages, tools, *, on_text, max_output_tokens, tool_choice=None):
        if tool_choice:
            self.read.append([dict(m) for m in messages])
            if isinstance(self.reading, Exception):
                raise self.reading
            return Completion("", [ToolCall("read_1", "read_message", self.reading)], None)
        self.seen.append([dict(m) for m in messages])
        self.tools = [t["function"]["name"] for t in tools]
        step = self.steps.pop(0)
        if callable(step):
            step = step(messages)
        if isinstance(step, Exception):
            raise step
        usage = Usage(100, 20, 0.001)
        if isinstance(step, str):
            await on_text(step)
            return Completion(step, [], usage)
        # A tuple is a reply with both text and tool calls.
        text, step = step if isinstance(step, tuple) else ("", step)
        calls = [ToolCall(f"call_{uuid.uuid4().hex[:8]}", name, args) for name, args in step]
        if text:
            await on_text(text)
        return Completion(text, calls, usage)


def told(messages) -> list[dict[str, Any]]:
    """The tool results the model has been given, oldest first."""
    return [json.loads(m["content"]) for m in messages if m["role"] == "tool"]


ORDER = {"wants_cart_change": True}

REAL_OFFERED = TurnRun._offered


@pytest.fixture
def searched_earlier(monkeypatch):
    """For tests about something else: their scripted dish IDs count as already searched."""
    monkeypatch.setattr(TurnRun, "_offered", lambda self, dish_id: True)


class Chat:
    def __init__(self, app, http, headers, llm) -> None:
        self.app, self.http, self.headers, self.llm = app, http, headers, llm
        self.conversation: str | None = None

    async def send(
        self, text: str | None = None, read: Any = None, **body: Any
    ) -> list[dict[str, Any]]:
        """One turn. `read` is what the model reads from the words. Returns the stream events."""
        self.llm.reading = read or {}
        body = {"turn_id": str(uuid.uuid4()), **body}
        if text is not None:
            body["text"] = text
        if self.conversation:
            body.setdefault("conversation_id", self.conversation)
        response = await self.http.post("/api/chat/turns", json=body, headers=self.headers)
        assert response.status_code == 200, response.text
        events = [
            json.loads(line.removeprefix("data: "))
            for line in response.text.splitlines()
            if line.startswith("data: ")
        ]
        assert [e["seq"] for e in events] == list(range(1, len(events) + 1))
        assert [e["type"] for e in events].count("done") == 1 and events[-1]["type"] == "done"
        self.conversation = events[0]["conversation_id"]
        return events

    async def cart(self) -> dict[str, Any]:
        return (await self.http.get("/api/cart")).json()

    async def orders(self) -> list[dict[str, Any]]:
        return (await self.http.get("/api/orders")).json()["orders"]


def payloads(events, kind: str) -> list[dict[str, Any]]:
    return [e["payload"] for e in events if e["type"] == kind]


@asynccontextmanager
async def chatting(database_url, owner_engine, profile=None, **settings):
    async with running_app(database_url, owner_engine, **settings) as (app, http):
        app.state.commerce.clock = Clock()
        llm = ScriptedLlm()

        app.state.genie.llm = llm
        app.state.genie.connect = http_connect(
            "http://localhost:8000/mcp", httpx2.ASGITransport(app=app)
        )
        async with app.state.mcp.lifespan():
            headers = await register(app, http)
            saved = await http.put("/api/profile", json=profile or PROFILE, headers=headers)
            assert saved.status_code == 200, saved.text
            yield Chat(app, http, headers, llm)
