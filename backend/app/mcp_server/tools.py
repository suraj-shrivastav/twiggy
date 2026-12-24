"""Tool definitions and dispatch. Each tool is the commerce method of the same name."""

from time import perf_counter
from typing import Any

from mcp.server import ServerRequestContext
from mcp.shared.exceptions import MCPError
from mcp_types import (
    INVALID_PARAMS,
    CallToolRequestParams,
    CallToolResult,
    ListToolsResult,
    PaginatedRequestParams,
    Tool,
)
from pydantic import ValidationError
from sqlalchemy.exc import DBAPIError

from app.core.contracts import SEARCH_DESCRIPTION, TOOL_SCHEMAS, ErrorCode
from app.core.errors import DomainError
from app.core.telemetry import event
from app.mcp_server.results import failure, success

DESCRIPTIONS = {
    "search_restaurants": SEARCH_DESCRIPTION,
    "get_menu": "One restaurant's dishes, marked available, unavailable or restricted.",
    "add_to_cart": (
        "Add to the quantity of a dish. Set replace_cart only after the person agrees to "
        "empty a cart from another restaurant."
    ),
    "view_cart": "The current cart, its total, active constraints and blockers.",
    "get_profile": "City, diet, allergens and default budget of the signed-in person.",
    "update_cart": (
        "Replace the cart lines with exactly these, at the expected cart version. Use it to "
        "set quantities, remove or swap dishes."
    ),
    "preview_order": (
        "Price the cart and get a confirmation_id, valid for five minutes. Show the whole "
        "preview to the person and wait for their explicit approval. For a later order send "
        "order_at (ISO 8601 with an offset), from 1 minute to 7 days ahead: the order is "
        "then placed at that time, if nothing that was approved has changed. Show that time "
        "before approval."
    ),
    "place_order": (
        "Place the previewed order, only after the person approved it. Above 2,000 rupees the "
        "first call places nothing and returns a challenge: show the exact total, wait for a "
        "second approval, then call again with the challenge."
    ),
    "track_order": "Simulated delivery status and its history.",
    "cancel_order": "Cancel an order that is still eligible.",
    "list_orders": (
        "The signed-in person's orders, newest first. With scheduled=true, only orders booked "
        "for a later time that are not placed yet."
    ),
}

TOOLS = [
    Tool(
        name=name,
        description=description,
        input_schema=TOOL_SCHEMAS[name][0].model_json_schema(),
        output_schema=TOOL_SCHEMAS[name][1].model_json_schema(mode="serialization"),
    )
    for name, description in DESCRIPTIONS.items()
]


async def _run(commerce: Any, principal: Any, name: str, arguments: dict[str, Any]) -> Any:
    try:
        request = TOOL_SCHEMAS[name][0].model_validate(arguments)
    except ValidationError as error:
        fields = sorted({".".join(str(p) for p in e["loc"]) for e in error.errors()})
        raise DomainError(ErrorCode.INVALID_ARGUMENT, fields=fields[:10]) from error
    if name == "get_profile":
        return await commerce.get_profile(principal)
    return await getattr(commerce, name)(principal, request)


def handlers(state: Any, principal_key: str) -> dict[str, Any]:
    async def list_tools(
        ctx: ServerRequestContext[Any], params: PaginatedRequestParams | None
    ) -> ListToolsResult:
        return ListToolsResult(tools=TOOLS)

    async def call_tool(
        ctx: ServerRequestContext[Any], params: CallToolRequestParams
    ) -> CallToolResult:
        if params.name not in DESCRIPTIONS:
            raise MCPError(INVALID_PARAMS, "Unknown tool")
        principal = ctx.request.scope[principal_key]  # type: ignore[union-attr]
        started = perf_counter()
        code = "OK"
        try:
            result = success(
                await _run(state.commerce, principal, params.name, params.arguments or {})
            )
        except DomainError as error:
            code, result = error.code.value, failure(error)
        except Exception as error:
            # A lock timeout or an internal fault: retryable, and its details stay here.
            cause = error.orig if isinstance(error, DBAPIError) else error
            event("tool_error", tool=params.name, error_code=type(cause).__name__)
            code = ErrorCode.TEMPORARILY_UNAVAILABLE.value
            result = failure(DomainError(ErrorCode.TEMPORARILY_UNAVAILABLE))
        event(
            "tool_call",
            tool=params.name,
            result_code=code,
            duration_ms=round((perf_counter() - started) * 1000),
        )
        return result

    return {"on_list_tools": list_tools, "on_call_tool": call_tool}
