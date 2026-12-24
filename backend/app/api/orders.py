"""Signed-in order history, tracking and cancellation."""

from fastapi import APIRouter, Request
from pydantic import ValidationError

from app.api.deps import Session, WritingSession, commerce_of
from app.core.contracts import (
    CancelOrderInput,
    CancelOrderResult,
    ErrorCode,
    Key,
    ListOrdersInput,
    ListOrdersResult,
    Strict,
    TrackOrderInput,
    TrackOrderResult,
)
from app.core.errors import DomainError

router = APIRouter(prefix="/api/orders", tags=["orders"])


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
