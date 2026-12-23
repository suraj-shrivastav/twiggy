"""Streamable HTTP at /mcp. Every request proves its own bearer; no session carries identity."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from mcp.server.lowlevel import Server
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import Receive, Scope, Send

from app.core.contracts import ErrorCode
from app.core.errors import DomainError
from app.core.settings import Settings
from app.core.tokens import Principal, resolve_bearer
from app.mcp_server.tools import handlers

PRINCIPAL = "twiggy.principal"
INSTRUCTIONS = (
    "Food ordering with simulated delivery. Money is integer paise. Show the preview to the "
    "person and wait for their explicit approval before place_order. Ask before replacing a "
    "cart that has another restaurant's dishes."
)


class McpEndpoint:
    """An ASGI app. Its lifespan must run for the life of the application."""

    def __init__(self, state: Any, settings: Settings) -> None:
        self.state = state
        allowed = [*settings.mcp_allowed_origins.split(","), settings.app_base_url]
        allowed.append(settings.api_base_url)
        self.origins = {origin.strip().rstrip("/") for origin in allowed}
        server = Server(
            "twiggy-genie", version="0.1.0", instructions=INSTRUCTIONS, **handlers(state, PRINCIPAL)
        )
        # Stateless: nothing to hijack and nothing lost on restart. Both protocol eras work.
        self.manager = StreamableHTTPSessionManager(app=server, stateless=True, json_response=True)

    @asynccontextmanager
    async def lifespan(self) -> AsyncIterator[None]:
        async with self.manager.run():
            yield

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        headers = Headers(scope=scope)
        origin = headers.get("origin")
        if origin and origin.rstrip("/") not in self.origins:
            await _refuse(DomainError(ErrorCode.CSRF_FAILED), scope, receive, send)
            return
        try:
            principal = await self._principal(headers.get("authorization", ""))
        except DomainError as error:
            await _refuse(error, scope, receive, send)
            return
        await self.manager.handle_request({**scope, PRINCIPAL: principal}, receive, send)

    async def _principal(self, authorization: str) -> Principal:
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer":
            raise DomainError(ErrorCode.UNAUTHENTICATED)
        return await resolve_bearer(self.state.db, self.state.secrets, token.strip())


async def _refuse(error: DomainError, scope: Scope, receive: Receive, send: Send) -> None:
    headers = {"WWW-Authenticate": "Bearer"} if error.status == 401 else None
    response = JSONResponse(error.envelope(), status_code=error.status, headers=headers)
    await response(scope, receive, send)
