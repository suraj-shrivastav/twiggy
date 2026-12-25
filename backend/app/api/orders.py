"""Signed-in order history, tracking and cancellation."""

import asyncio
from collections.abc import AsyncIterator
from datetime import datetime, timedelta

from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import StreamingResponse
from pydantic import ValidationError

from app.api.deps import Session, WritingSession, commerce_of
from app.commerce.orders import ENDED
from app.commerce.service import Commerce
from app.core.auth import SESSION_COOKIE, load_session
from app.core.contracts import (
    CancelOrderInput,
    CancelOrderResult,
    ErrorCode,
    Key,
    ListOrdersInput,
    ListOrdersResult,
    Order,
    OrderSnapshot,
    OrderStatus,
    Strict,
    TrackOrderInput,
    TrackOrderResult,
)
from app.core.errors import DomainError
from app.core.tokens import Principal
from app.genie.events import KEEPALIVE

router = APIRouter(prefix="/api/orders", tags=["orders"])

RECENT = timedelta(minutes=30)  # An order that ended this lately is still sent to a new page.


class CancelBody(Strict):
    idempotency_key: Key


@router.get("")
async def history(
    request: Request,
    session: Session,
    cursor: str | None = None,
    limit: int = 10,
    scheduled: bool = False,
) -> ListOrdersResult:
    try:
        query = ListOrdersInput(cursor=cursor, limit=limit, scheduled=scheduled)
    except ValidationError as error:
        raise DomainError(ErrorCode.INVALID_ARGUMENT) from error
    return await commerce_of(request).list_orders(session.principal, query)


def _frame(order: Order, at: datetime) -> bytes:
    snapshot = OrderSnapshot(order=order, verified_at=at)
    return f"event: order_snapshot\ndata: {snapshot.model_dump_json()}\n\n".encode()


async def snapshots(app: FastAPI, cookie: str, principal: Principal) -> AsyncIterator[bytes]:
    """One open page's order snapshots, until its session ends (prd.md, "Live streamed updates").

    First each order in progress or just ended, then an order when it changes, and each order
    in progress again at every interval, changed or not.
    """
    commerce: Commerce = app.state.commerce
    settings = app.state.settings
    every = timedelta(seconds=settings.live_tracking_interval_seconds)
    last: dict[str, OrderStatus] = {}
    # Listen before the first read, so a change made during it is not missed.
    with commerce.feed.subscribe(principal.actor_id) as changed:
        now = commerce.clock()
        for order in await commerce.live_orders(principal, now - RECENT):
            last[order.order_id] = order.status
            yield _frame(order, now)
        again = now + every
        while True:
            wanted: list[str] = []
            try:
                wait = settings.sse_keepalive_seconds
                wanted.append(await asyncio.wait_for(changed.get(), wait))
            except TimeoutError:
                pass
            if await load_session(app, cookie) is None:
                return
            now = commerce.clock()
            active: list[str] = []
            if now >= again:
                active = [o for o, status in last.items() if status not in ENDED]
                again = now + every
            quiet = True
            for order_id in dict.fromkeys(wanted + active):
                query = TrackOrderInput(order_id=order_id)
                order = (await commerce.track_order(principal, query)).order
                if order_id not in active and last.get(order_id) == order.status:
                    continue  # The echo of a read made here: the page has this status.
                last[order_id] = order.status
                quiet = False
                yield _frame(order, now)
            if quiet:
                yield KEEPALIVE  # A comment line, so a proxy keeps the connection.


@router.get("/events", response_class=StreamingResponse)
async def events(request: Request, session: Session) -> StreamingResponse:
    """Declared before /{order_id}, so "events" is never read as an order id."""
    if not request.app.state.settings.enable_live_tracking:
        raise DomainError(ErrorCode.NOT_FOUND)
    return StreamingResponse(
        snapshots(request.app, request.cookies[SESSION_COOKIE], session.principal),
        media_type="text/event-stream",
        headers={"cache-control": "no-store", "x-accel-buffering": "no"},
    )


@router.get("/{order_id}")
async def track(order_id: str, request: Request, session: Session) -> TrackOrderResult:
    try:
        query = TrackOrderInput(order_id=order_id)
    except ValidationError as error:
        raise DomainError(ErrorCode.NOT_FOUND) from error
    return await commerce_of(request).track_order(session.principal, query)


@router.post("/{order_id}/cancel")
async def cancel(
    order_id: str, body: CancelBody, request: Request, session: WritingSession
) -> CancelOrderResult:
    try:
        query = CancelOrderInput(order_id=order_id, idempotency_key=body.idempotency_key)
    except ValidationError as error:
        raise DomainError(ErrorCode.NOT_FOUND) from error
    return await commerce_of(request).cancel_order(session.principal, query, surface="web")
