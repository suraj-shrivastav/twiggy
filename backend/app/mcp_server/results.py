"""Tool results: structured content with the same JSON as text for older clients."""

import json
from typing import Any

from mcp_types import CallToolResult, TextContent
from pydantic import BaseModel

from app.core.contracts import PlaceOrderResult
from app.core.errors import DomainError


def _result(content: dict[str, Any], is_error: bool = False) -> CallToolResult:
    return CallToolResult(
        content=[TextContent(type="text", text=json.dumps(content))],
        structured_content=content,
        is_error=is_error,
    )


def success(result: BaseModel) -> CallToolResult:
    content = result.model_dump(mode="json")
    if isinstance(result, PlaceOrderResult):  # Fields of the other outcome are left out.
        content = {name: value for name, value in content.items() if value is not None}
    return _result(content)


def failure(error: DomainError) -> CallToolResult:
    return _result(error.envelope(), is_error=True)
