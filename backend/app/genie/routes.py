"""The browser's chat: POST a turn and read its stream, or GET what became of it."""

import asyncio
import os
import uuid
from collections.abc import AsyncIterator
from typing import Literal

import httpx
import httpx2
from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.api.deps import Session, WritingSession
from app.connectors.llm import LlmClient
from app.core.chat_contracts import (
    ApprovalAction,
    CartUpdated,
    Done,
    OrderUpdated,
    StreamError,
    TextDelta,
    TurnRequest,
    TurnStatus,
)
from app.core.contracts import ErrorBody, ViewCartInput
from app.core.settings import Settings
from app.core.telemetry import trace_id_var, warning
from app.core.tokens import Principal
from app.core.turns import Turn
from app.genie.controller import Emit, Genie, TurnRun, approves, status_parts
from app.genie.events import KEEPALIVE, TurnStream
from app.genie.tool_client import http_connect

router = APIRouter(prefix="/api/chat", tags=["chat"])
_DEFAULT_MCP_URL = "http://localhost:8000/mcp"


def build(app: FastAPI, settings: Settings, pool: httpx2.AsyncBaseTransport) -> Genie:
    llm = None
    if settings.llm_api_key and settings.llm_base_url and settings.llm_model:
        llm = LlmClient(
            settings.llm_base_url,
            settings.llm_api_key.get_secret_value(),
            settings.llm_model,
            httpx.AsyncClient(timeout=45),
            settings.llm_reasoning_effort,
        )
        if settings.llm_input_usd_per_mtok is None or settings.llm_output_usd_per_mtok is None:
            # A call of unknown cost counts as a fixed guess, which stops the chat early.
            warning("llm_prices_missing", cap_usd=settings.llm_spend_cap_usd)
    url = settings.mcp_server_url
    if url == _DEFAULT_MCP_URL:  # Unset: call ourselves on the port the host gave us.
        url = f"http://127.0.0.1:{os.environ.get('PORT', '8000')}/mcp"
    return Genie(app, settings, llm, http_connect(url, pool))


@router.post("/turns", response_class=StreamingResponse)
async def turns(body: TurnRequest, request: Request, session: WritingSession) -> StreamingResponse:
    genie: Genie = request.app.state.genie
    confirming = approves(body)
    declining = isinstance(body.action, ApprovalAction) and not confirming
    turn = await genie.store().claim(
        session.principal,
        body,
        trace_id_var.get() or "unknown",
        retire=not confirming,
        token_ttl=None if declining else genie.settings.mcp_delegated_token_ttl_seconds,
    )
    stream = TurnStream(turn.turn_id, turn.conversation_id)
    queue: asyncio.Queue[bytes | None] = asyncio.Queue()

    sent = 0

    async def emit(kind: str, payload: BaseModel) -> None:
        nonlocal sent
        queue.put_nowait(stream.frame(kind, payload))
        sent += 1

    async def work() -> None:
        try:
            if turn.fresh:
                await TurnRun(genie, session.principal, turn, body, emit, lambda: sent).run()
            else:
                await _replay(genie, session.principal, turn, emit)
        finally:
            queue.put_nowait(None)

    # A dropped connection must not cancel a turn that may be writing.
    task = asyncio.create_task(work())
    genie.running.add(task)
    task.add_done_callback(genie.running.discard)

    async def frames() -> AsyncIterator[bytes]:
        while True:
            try:
                frame = await asyncio.wait_for(queue.get(), genie.settings.sse_keepalive_seconds)
            except TimeoutError:
                yield KEEPALIVE
                continue
            if frame is None:
                return
            yield frame

    return StreamingResponse(
        frames(),
        media_type="text/event-stream",
        headers={"cache-control": "no-store", "x-accel-buffering": "no"},
    )


async def _replay(genie: Genie, principal: Principal, turn: Turn, emit: Emit) -> None:
    """A repeated turn shows the stored outcome. Nothing runs again."""
    result = turn.result or {}
    if turn.state == "pending":
        busy = ErrorBody(code="TEMPORARILY_UNAVAILABLE", message="This turn is still running.")
        await emit("error", StreamError(error=busy, recoverable=True))
        await emit("done", Done(state="failed"))
        return
    if result.get("text"):
        await emit("text_delta", TextDelta(text=result["text"]))
    if result.get("cart_changed"):
        cart = await genie.commerce.view_cart(principal, ViewCartInput())
        await emit("cart_updated", CartUpdated(cart=cart))
    _, order, review = await status_parts(genie, principal, turn)
    if order:
        await emit("order_updated", OrderUpdated(order=order))
    if review:
        await emit("review_required", review)
    if error := result.get("error"):
        await emit("error", StreamError(error=ErrorBody(**error), recoverable=True))
    await emit("done", Done(state="completed" if turn.state == "completed" else "failed"))


@router.get("/turns/{turn_id}")
async def status(turn_id: uuid.UUID, request: Request, session: Session) -> TurnStatus:
    genie: Genie = request.app.state.genie
    turn = await genie.store().status(session.principal, turn_id)
    cart, order, review = await status_parts(genie, session.principal, turn)
    result = turn.result or {}
    state: Literal["pending", "completed", "failed"] = "failed"
    if turn.state in ("pending", "completed"):
        state = "pending" if turn.state == "pending" else "completed"
    recovery: Literal["pending", "resolved", "fresh_review_required"] = "resolved"
    if state == "pending":
        recovery = "pending"
    elif (result.get("review") and not review) or (state == "failed" and not order):
        recovery = "fresh_review_required"
    error = result.get("error")
    return TurnStatus(
        turn_id=turn.turn_id,
        conversation_id=turn.conversation_id,
        state=state,
        last_seq=turn.last_seq,
        cart=cart,
        order=order,
        review=review,
        error=ErrorBody(**error) if error else None,
        recovery=recovery,
    )
