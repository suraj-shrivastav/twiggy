"""The signed-in cart. Web writes always name the cart and the version they saw."""

from typing import Annotated

from fastapi import APIRouter, Header, Request

from app.api.deps import Session, WritingSession, commerce_of
from app.core.contracts import (
    AddToCartInput,
    Cart,
    Consent,
    Constraints,
    ErrorCode,
    ErrorEnvelope,
    Id,
    Key,
    Paise,
    Quantity,
    Strict,
    UpdateCartInput,
    Version,
    ViewCartInput,
)
from app.core.errors import DomainError

router = APIRouter(prefix="/api/cart", tags=["cart"])


class WebAddInput(Strict):
    """The draft version and the logical key travel in headers."""

    cart_id: Id
    dish_id: Id
    quantity: Quantity
    constraints: Constraints | None = None
    replace_cart: Consent = False


class WebUpdateInput(UpdateCartInput):
    cart_id: Id
    idempotency_key: Key


class BudgetApprovalInput(Strict):
    cart_id: Id
    expected_cart_version: Version
    new_cap_paise: Paise
    idempotency_key: Key


class DiscardInput(Strict):
    cart_id: Id
    expected_cart_version: Version
    idempotency_key: Key


@router.get("")
async def view(request: Request, session: Session, cart_id: Id | None = None) -> Cart:
    query = ViewCartInput(cart_id=cart_id)
    return await commerce_of(request).view_cart(session.principal, query)


@router.post("/items", responses={412: {"model": ErrorEnvelope}})  # Stale If-Match.
async def add(
    body: WebAddInput,
    request: Request,
    session: WritingSession,
    if_match: Annotated[str, Header(pattern=r'^"[1-9][0-9]{0,17}"$')],
    idempotency_key: Annotated[str, Header(min_length=1, max_length=128)],
) -> Cart:
    write = AddToCartInput(**body.model_dump(), idempotency_key=idempotency_key)
    try:
        return await commerce_of(request).add_to_cart(
            session.principal, write, surface="web", expected_version=int(if_match.strip('"'))
        )
    except DomainError as error:
        if error.code is ErrorCode.CART_CONFLICT:
            error.status = 412  # The If-Match precondition failed.
        raise


@router.put("")
async def update(body: WebUpdateInput, request: Request, session: WritingSession) -> Cart:
    write = UpdateCartInput(**body.model_dump())
    return await commerce_of(request).update_cart(session.principal, write, surface="web")


@router.post("/budget-approval")
async def approve(body: BudgetApprovalInput, request: Request, session: WritingSession) -> Cart:
    return await commerce_of(request).approve_budget(
        session.principal,
        body.cart_id,
        body.expected_cart_version,
        body.new_cap_paise,
        body.idempotency_key,
    )


@router.post("/discard")
async def discard(body: DiscardInput, request: Request, session: WritingSession) -> Cart:
    return await commerce_of(request).discard_cart(
        session.principal, body.cart_id, body.expected_cart_version, body.idempotency_key
    )
