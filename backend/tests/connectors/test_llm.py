"""The chat connector against a fake OpenAI-compatible endpoint."""

import json
from typing import Any

import httpx
import pytest

from app.connectors.llm import LlmClient, LlmError, ToolCall, Usage

MESSAGES = [{"role": "user", "content": "something spicy"}]
TOOLS = [{"type": "function", "function": {"name": "get_menu", "parameters": {}}}]


def chunk(delta: dict[str, Any] | None = None, finish: str | None = None, **extra: Any) -> str:
    choices = [] if delta is None else [{"index": 0, "delta": delta, "finish_reason": finish}]
    return f"data: {json.dumps({'choices': choices, **extra})}\n\n"


def sse(*chunks: str, done: bool = True) -> bytes:
    return "".join([": keepalive\n\n", *chunks, "data: [DONE]\n\n" if done else ""]).encode()


class Endpoint:
    """Answers each request with the next queued status and body."""

    def __init__(self, *replies: tuple[int, bytes] | Exception) -> None:
        self.replies = list(replies)
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return httpx.Response(reply[0], content=reply[1])


def client(
    endpoint: Endpoint, base: str = "https://llm.test/v1", key: str = "k1", model: str = "m1"
) -> LlmClient:
    return LlmClient(base, key, model, httpx.AsyncClient(transport=httpx.MockTransport(endpoint)))


async def complete(llm: LlmClient, heard: list[str] | None = None) -> Any:
    async def on_text(text: str) -> None:
        if heard is not None:
            heard.append(text)

    return await llm.complete(MESSAGES, TOOLS, on_text=on_text, max_output_tokens=500)


async def test_text_arrives_as_it_streams_with_usage() -> None:
    endpoint = Endpoint(
        (
            200,
            sse(
                chunk({"content": "Two "}),
                chunk({"content": "options."}, "stop"),
                chunk(usage={"prompt_tokens": 11, "completion_tokens": 4, "cost": 0.0002}),
            ),
        )
    )
    heard: list[str] = []
    result = await complete(client(endpoint), heard)

    assert heard == ["Two ", "options."]
    assert result.text == "Two options."
    assert result.tool_calls == []
    assert result.usage == Usage(input_tokens=11, output_tokens=4, cost_usd=0.0002)

    sent = endpoint.requests[0]
    assert str(sent.url) == "https://llm.test/v1/chat/completions"
    assert sent.headers["authorization"] == "Bearer k1"
    body = json.loads(sent.content)
    assert body["model"] == "m1"
    assert body["stream"] is True
    assert body["max_tokens"] == 500
    assert body["stream_options"] == {"include_usage": True}
    assert body["tools"] == TOOLS


async def test_tool_call_fragments_are_joined_by_index() -> None:
    def part(index: int, arguments: str, **head: str) -> str:
        call: dict[str, Any] = {"index": index, "function": {"arguments": arguments}}
        if head:
            call["id"] = head["call_id"]
            call["function"]["name"] = head["name"]
        return chunk({"tool_calls": [call]})

    endpoint = Endpoint(
        (
            200,
            sse(
                part(0, '{"restaur', call_id="a", name="get_menu"),
                part(1, "", call_id="b", name="view_cart"),
                part(0, 'ant_id": "R001"}'),
                chunk({}, "tool_calls"),
            ),
        )
    )
    result = await complete(client(endpoint))

    assert result.tool_calls == [
        ToolCall("a", "get_menu", {"restaurant_id": "R001"}),
        ToolCall("b", "view_cart", {}),
    ]
    assert result.usage is None  # Unknown, not zero.


@pytest.mark.parametrize(
    ("body", "reason"),
    [
        (sse(chunk({"content": "half"}), done=False), "interrupted"),
        (sse(chunk({"content": "half"}, "length")), "truncated"),
        (
            sse(
                chunk({"tool_calls": [{"index": 0, "id": "a", "function": {"name": "get_menu"}}]}),
                chunk({"tool_calls": [{"index": 0, "function": {"arguments": "[1]"}}]}),
                chunk({}, "tool_calls"),
            ),
            "invalid_tool_call",
        ),
        (sse(chunk(error={"message": "boom"})), "provider"),
        (b"data: not json\n\n", "provider"),
    ],
)
async def test_an_unusable_stream_is_an_error_and_is_not_retried(body: bytes, reason: str) -> None:
    endpoint = Endpoint((200, body))
    with pytest.raises(LlmError) as raised:
        await complete(client(endpoint))
    assert raised.value.reason == reason
    assert len(endpoint.requests) == 1


@pytest.mark.parametrize("first", [(429, b""), (503, b""), httpx.ConnectError("down")])
async def test_one_retry_before_anything_streams(first: tuple[int, bytes] | Exception) -> None:
    endpoint = Endpoint(first, (200, sse(chunk({"content": "ok"}, "stop"))))
    assert (await complete(client(endpoint))).text == "ok"
    assert len(endpoint.requests) == 2


async def test_it_gives_up_after_the_retry() -> None:
    endpoint = Endpoint((503, b""), (503, b""))
    with pytest.raises(LlmError) as raised:
        await complete(client(endpoint))
    assert raised.value.reason == "unavailable"


async def test_a_refusal_is_not_retried_and_shows_no_body_or_key() -> None:
    endpoint = Endpoint((401, b'{"error": "bad key k1"}'))
    with pytest.raises(LlmError) as raised:
        await complete(client(endpoint))
    assert raised.value.reason == "refused"
    assert "k1" not in str(raised.value)
    assert len(endpoint.requests) == 1


async def test_root_key_and_model_are_only_configuration() -> None:
    endpoint = Endpoint((200, sse(chunk({"content": "ok"}, "stop"))))
    await complete(client(endpoint, "https://other.test/api/", "k2", "m2"))
    sent = endpoint.requests[0]
    assert str(sent.url) == "https://other.test/api/chat/completions"
    assert sent.headers["authorization"] == "Bearer k2"
    assert json.loads(sent.content)["model"] == "m2"


async def test_a_forced_tool_is_named_in_the_request() -> None:
    endpoint = Endpoint((200, sse(chunk({"content": "ok"}, "stop"))))
    forced = {"type": "function", "function": {"name": "get_menu"}}

    async def quiet(text: str) -> None:
        pass

    await client(endpoint).complete(
        MESSAGES, TOOLS, on_text=quiet, max_output_tokens=50, tool_choice=forced
    )
    await complete(client(second := Endpoint((200, sse(chunk({"content": "ok"}, "stop"))))))

    assert json.loads(endpoint.requests[0].content)["tool_choice"] == forced
    assert "tool_choice" not in json.loads(second.requests[0].content)


async def test_the_reasoning_setting_is_sent_only_when_configured() -> None:
    plain = Endpoint((200, sse(chunk({"content": "ok"}, "stop"))))
    await complete(client(plain))
    assert "reasoning_effort" not in json.loads(plain.requests[0].content)

    quiet = Endpoint((200, sse(chunk({"content": "ok"}, "stop"))))
    http = httpx.AsyncClient(transport=httpx.MockTransport(quiet))
    await complete(LlmClient("https://llm.test/v1", "k1", "m1", http, reasoning_effort="none"))
    assert json.loads(quiet.requests[0].content)["reasoning_effort"] == "none"
