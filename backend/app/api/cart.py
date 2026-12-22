"""The signed-in cart. Web writes always name the cart and the version they saw."""

from fastapi import APIRouter, Request

from app.api.deps import Session, WritingSession, commerce_of
from app.core.contracts import (
    AddToCartInput,
    Cart,
    Id,
    Key,
    Paise,
    Strict,
    UpdateCartInput,
    Version,
    ViewCartInput,
)

router = APIRouter(prefix="/api/cart", tags=["cart"])


class WebAddInput(AddToCartInput):
    cart_id: Id
    expected_cart_version: Version


class WebUpdateInput(UpdateCartInput):
    cart_id: Id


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
async def view(request: Request, session: Session, cart_id: str | None = None) -> Cart:
    query = ViewCartInput(cart_id=cart_id)
    return await commerce_of(request).view_cart(session.principal, query)


@router.post("/items")
async def add(body: WebAddInput, request: Request, session: WritingSession) -> Cart:
    write = AddToCartInput(**body.model_dump(exclude={"expected_cart_version"}))
    return await commerce_of(request).add_to_cart(
        session.principal, write, surface="web", expected_version=body.expected_cart_version
    )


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
