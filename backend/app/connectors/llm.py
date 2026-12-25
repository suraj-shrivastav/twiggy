"""Streamed chat completions from any OpenAI-compatible endpoint."""

import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

import httpx

Message = dict[str, Any]
_RETRYABLE = frozenset({408, 429, 500, 502, 503, 504})


@dataclass(frozen=True)
class ToolCall:
    call_id: str
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class Usage:
    input_tokens: int
    output_tokens: int
    cost_usd: float | None = None


@dataclass(frozen=True)
class Completion:
    text: str
    tool_calls: list[ToolCall]
    usage: Usage | None  # None means the provider did not say. It is not zero.


class LlmError(Exception):
    """The reason is one safe word. Provider bodies and keys stay out."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class LlmClient:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        http: httpx.AsyncClient,
        reasoning_effort: str | None = None,
    ) -> None:
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.model = model
        # Hidden thinking is slow and counts against the output limit. The value is the
        # provider's own, for example "none". Unset sends nothing.
        self.reasoning_effort = reasoning_effort
        self.http = http
        self._headers = {"authorization": f"Bearer {api_key}"}

    async def complete(
        self,
        messages: list[Message],
        tools: list[dict[str, Any]],
        *,
        on_text: Callable[[str], Awaitable[None]],
        max_output_tokens: int,
        tool_choice: dict[str, Any] | None = None,
    ) -> Completion:
        """One model reply. Text is passed on as it arrives, tool calls only when whole."""
        body: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_output_tokens,
            "stream": True,
            "stream_options": {"include_usage": True},
        }
        if self.reasoning_effort:
            body["reasoning_effort"] = self.reasoning_effort
        if tools:
            body["tools"] = tools
        if tool_choice:
            body["tool_choice"] = tool_choice
        for attempt in (1, 2):
            started = False
            try:
                async with self.http.stream(
                    "POST", self.url, json=body, headers=self._headers
                ) as response:
                    if response.status_code != 200:
                        if response.status_code not in _RETRYABLE:
                            raise LlmError("refused")
                    else:
                        started = True
                        return await _read(response, on_text)
            except httpx.HTTPError as error:
                if started:  # Part of a reply was used. Asking again could repeat it.
                    raise LlmError("interrupted") from error
            if attempt == 2:
                break
        raise LlmError("unavailable")


async def _read(response: httpx.Response, on_text: Callable[[str], Awaitable[None]]) -> Completion:
    text: list[str] = []
    calls: dict[int, dict[str, str]] = {}
    usage: Usage | None = None
    finish: str | None = None
    async for line in response.aiter_lines():
        if not line.startswith("data:"):
            continue
        data = line.removeprefix("data:").strip()
        if data == "[DONE]":
            break
        try:
            chunk = json.loads(data)
            if "error" in chunk:
                raise LlmError("provider")
            if counted := chunk.get("usage"):
                usage = Usage(
                    counted["prompt_tokens"], counted["completion_tokens"], counted.get("cost")
                )
            for choice in chunk.get("choices") or []:
                delta = choice.get("delta") or {}
                if content := delta.get("content"):
                    text.append(content)
                    await on_text(content)
                for part in delta.get("tool_calls") or []:
                    call = calls.setdefault(part["index"], {"id": "", "name": "", "arguments": ""})
                    function = part.get("function") or {}
                    call["id"] = part.get("id") or call["id"]
                    call["name"] = function.get("name") or call["name"]
                    call["arguments"] += function.get("arguments") or ""
                finish = choice.get("finish_reason") or finish
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            raise LlmError("provider") from error
    if finish is None:
        raise LlmError("interrupted")
    if finish not in ("stop", "tool_calls"):
        raise LlmError("truncated")
    return Completion("".join(text), [_whole(calls[i]) for i in sorted(calls)], usage)


def _whole(call: dict[str, str]) -> ToolCall:
    try:
        arguments = json.loads(call["arguments"] or "{}")
    except ValueError as error:
        raise LlmError("invalid_tool_call") from error
    if not (call["id"] and call["name"] and isinstance(arguments, dict)):
        raise LlmError("invalid_tool_call")
    return ToolCall(call["id"], call["name"], arguments)
