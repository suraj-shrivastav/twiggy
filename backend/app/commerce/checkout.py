"""Five-minute confirmation, second approval above 2,000 rupees, exactly one order.

Call only inside a gated transaction with the checkout role.
"""

import hashlib
import json
import secrets as random
import uuid
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.commerce import cart as carts
from app.commerce import data, orders
from app.commerce.profile import ensure_personal_cart
from app.commerce.scheduling import destination
from app.core.contracts import (
    ErrorCode,
    OrderStatus,
    PlaceOrderInput,
    PlaceOrderResult,
    PreviewOrderResult,
    Window,
)
from app.core.crypto import Secrets, digest
from app.core.errors import DomainError

CONFIRMATION_LIFETIME = timedelta(minutes=5)
SECOND_APPROVAL_ABOVE_PAISE = 200_000
WINDOW_WIDTH = timedelta(minutes=10)


async def _facts(
    tx: AsyncConnection,
    secrets: Secrets,
    customer: data.Customer,
    draft: carts.Draft,
    now: datetime,
) -> tuple[dict[str, Any], carts.Quote]:
    """Everything the customer approves. Any later difference needs a new review."""
    if not draft.lines:
        raise DomainError(ErrorCode.EMPTY_CART)
    quote = await carts.quote(tx, customer, draft, now)
    cart = quote.cart
    if cart.blockers:
        if cart.blockers[0] is ErrorCode.BUDGET_EXCEEDED:
            raise DomainError(
                ErrorCode.BUDGET_EXCEEDED,
                max_total_paise=cart.max_total_paise,
                proposed_total_paise=cart.total_paise,
            )
        raise DomainError(cart.blockers[0])
    address = customer.address
    if address is None:
        raise DomainError(ErrorCode.INVALID_ARGUMENT, reason="address_required")
    facts = {
        "cart_id": cart.cart_id,
        "cart_version": cart.cart_version,
        "membership_id": str(draft.membership_id),
        "profile_version": customer.profile_version,
        "address_id": str(address.id),
        "address_version": address.version,
        "destination": destination(secrets, address),
        "restaurant_id": cart.restaurant_id,
        "restaurant_name": quote.restaurant.name,
        "lines": [line.model_dump(exclude={"diner_membership_id"}) for line in cart.items],
        "subtotal_paise": cart.subtotal_paise,
        "fees_paise": cart.fees_paise,
        "total_paise": cart.total_paise,
        "eta_minutes": cart.eta_minutes,
        "constraints": cart.constraints.model_dump(mode="json"),
    }
    return facts, quote


def _fingerprint(facts: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(facts, sort_keys=True).encode()).hexdigest()


def _window(now: datetime, eta: int | None) -> Window | None:
    if eta is None:
        return None
    start = now + timedelta(minutes=eta)
    return Window(start=start, end=start + WINDOW_WIDTH)


async def preview(
    tx: AsyncConnection,
    secrets: Secrets,
    customer: data.Customer,
    draft: carts.Draft,
    now: datetime,
    order_at: datetime | None = None,
) -> PreviewOrderResult:
    """With `order_at`, every fact is judged at that time, and it is approved with them."""
    facts, quote = await _facts(tx, secrets, customer, draft, order_at or now)
    if order_at is not None:
        facts["order_at"] = order_at.isoformat()
    await carts.invalidate_confirmations(tx, draft.cart_id)
    confirmation = "cf_" + random.token_urlsafe(32)
    expires_at = now + CONFIRMATION_LIFETIME
    await tx.execute(
        text(
            "INSERT INTO twiggy.order_confirmations (owner_id, cart_id, cart_version, "
            "address_id, address_version, snapshot, snapshot_digest, total_paise, "
            "confirmation_digest, state, expires_at) VALUES (:owner, :cart, :version, "
            ":address, :address_version, :snapshot, :fingerprint, :total, :digest, 'pending', "
            ":expires)"
        ),
        {
            "owner": customer.actor_id,
            "cart": draft.cart_id,
            "version": draft.version,
            "address": uuid.UUID(facts["address_id"]),
            "address_version": facts["address_version"],
            "snapshot": secrets.seal(json.dumps(facts).encode()),
            "fingerprint": _fingerprint(facts),
            "total": quote.cart.total_paise,
            "digest": digest(secrets.token, confirmation),
            "expires": expires_at,
        },
    )
    return PreviewOrderResult(
        cart=quote.cart,
        destination_label=facts["destination"]["label"],
        delivery_window=_window(order_at or now, quote.cart.eta_minutes),
        order_at=order_at,
        confirmation_id=confirmation,
        expires_at=expires_at,
        requires_second_approval=quote.cart.total_paise > SECOND_APPROVAL_ABOVE_PAISE,
    )


async def close_cart(tx: AsyncConnection, actor: uuid.UUID, cart_id: uuid.UUID) -> None:
    """The ordered draft is closed and an empty one takes its place."""
    await tx.execute(
        text(
            "UPDATE twiggy.carts SET state = 'ordered', version = version + 1, "
            "closed_at = now(), updated_at = now() WHERE id = :c"
        ),
        {"c": cart_id},
    )
    await ensure_personal_cart(tx, actor)


async def place(
    tx: AsyncConnection,
    secrets: Secrets,
    customer: data.Customer,
    request: PlaceOrderInput,
    timeline: orders.Timeline,
    now: datetime,
) -> PlaceOrderResult:
    confirmation = (
        await tx.execute(
            text(
                "SELECT * FROM twiggy.order_confirmations "
                "WHERE confirmation_digest = :d AND owner_id = :a FOR UPDATE"
            ),
            {"d": digest(secrets.token, request.confirmation_id), "a": customer.actor_id},
        )
    ).first()
    if confirmation is None:
        raise DomainError(ErrorCode.NOT_FOUND)
    if confirmation.state == "consumed":
        order_id = (
            await tx.execute(
                text("SELECT order_id FROM twiggy.order_revisions WHERE confirmation_id = :c"),
                {"c": confirmation.id},
            )
        ).scalar_one()
        raise DomainError(ErrorCode.CONFIRMATION_CONSUMED, order_id=str(order_id))
    if confirmation.state not in ("pending", "challenged"):
        raise DomainError(ErrorCode.STALE_PREVIEW)
    if now >= confirmation.expires_at:
        raise DomainError(ErrorCode.EXPIRED_CONFIRMATION)

    draft = await carts.load_draft(tx, customer.actor_id)
    if draft.cart_id != confirmation.cart_id or draft.version != confirmation.cart_version:
        raise DomainError(ErrorCode.STALE_PREVIEW)
    approved = json.loads(secrets.unseal(confirmation.snapshot))
    order_at = datetime.fromisoformat(approved["order_at"]) if "order_at" in approved else None
    if order_at is not None and order_at <= now:  # Its time has passed: review it again.
        raise DomainError(ErrorCode.STALE_PREVIEW)
    facts, quote = await _facts(tx, secrets, customer, draft, order_at or now)
    if order_at is not None:
        facts["order_at"] = approved["order_at"]
    if _fingerprint(facts) != confirmation.snapshot_digest:
        raise DomainError(ErrorCode.STALE_PREVIEW)

    # Derived, so a repeated first approval returns the same value and only a digest is kept.
    challenge = "hv_" + digest(secrets.token, f"challenge:{confirmation.id}")
    needs_second = confirmation.total_paise > SECOND_APPROVAL_ABOVE_PAISE
    supplied = request.high_value_challenge
    if supplied is not None:
        valid = (
            needs_second
            and confirmation.state == "challenged"
            and confirmation.challenge_digest == digest(secrets.token, supplied)
        )
        if not valid:
            raise DomainError(ErrorCode.INVALID_HIGH_VALUE_CHALLENGE)
    elif needs_second:
        await tx.execute(
            text(
                "UPDATE twiggy.order_confirmations SET state = 'challenged', "
                "challenge_digest = :d, challenged_at = coalesce(challenged_at, :now) "
                "WHERE id = :c"
            ),
            {"d": digest(secrets.token, challenge), "now": now, "c": confirmation.id},
        )
        return PlaceOrderResult(
            outcome="HIGH_VALUE_CONFIRMATION_REQUIRED",
            high_value_challenge=challenge,
            total_paise=confirmation.total_paise,
            expires_at=confirmation.expires_at,
        )

    consumed = await tx.execute(
        text(
            "UPDATE twiggy.order_confirmations SET state = 'consumed', consumed_at = :now "
            "WHERE id = :c AND state IN ('pending','challenged')"
        ),
        {"now": now, "c": confirmation.id},
    )
    if consumed.rowcount != 1:
        raise DomainError(ErrorCode.STALE_PREVIEW)
    order_id = await _write_order(
        tx, secrets, customer, draft, facts, confirmation.id, timeline, now, order_at
    )
    await close_cart(tx, customer.actor_id, draft.cart_id)
    row = await orders.order_row(tx, customer.actor_id, str(order_id))
    return PlaceOrderResult(outcome="PLACED", order=await orders.view(tx, row, timeline, now))


async def _write_order(
    tx: AsyncConnection,
    secrets: Secrets,
    customer: data.Customer,
    draft: carts.Draft,
    facts: dict[str, Any],
    confirmation_id: uuid.UUID,
    timeline: orders.Timeline,
    now: datetime,
    order_at: datetime | None,
) -> uuid.UUID:
    """A booking is written as SCHEDULED and is not placed: the worker does that at its time."""
    status = OrderStatus.PLACED if order_at is None else OrderStatus.SCHEDULED
    order_id: uuid.UUID = (
        await tx.execute(
            text(
                "INSERT INTO twiggy.orders (owner_id, cart_id, restaurant_id, status, "
                "created_at, updated_at, placed_at, next_action_at) VALUES "
                "(:a, :c, :r, :status, :now, :now, :placed, :next) RETURNING id"
            ),
            {
                "a": customer.actor_id,
                "c": draft.cart_id,
                "r": facts["restaurant_id"],
                "status": status.value,
                "now": now,
                "placed": now if order_at is None else None,
                "next": order_at or now + timedelta(minutes=timeline.accepted),
            },
        )
    ).scalar_one()
    window = _window(order_at or now, facts["eta_minutes"])
    await tx.execute(
        text(
            "INSERT INTO twiggy.order_revisions (order_id, revision, confirmation_id, "
            "approved_at, restaurant_name, destination, constraints, subtotal_paise, "
            "fees_paise, total_paise, eta_minutes, window_start, window_end, dispatch_at) VALUES "
            "(:o, 1, :confirmation, :now, :name, :destination, :constraints, :subtotal, "
            ":fees, :total, :eta, :start, :end, :dispatch)"
        ),
        {
            "o": order_id,
            "confirmation": confirmation_id,
            "now": now,
            "name": facts["restaurant_name"],
            "destination": secrets.seal(json.dumps(facts["destination"]).encode()),
            "constraints": secrets.seal(json.dumps(facts["constraints"]).encode()),
            "subtotal": facts["subtotal_paise"],
            "fees": facts["fees_paise"],
            "total": facts["total_paise"],
            "eta": facts["eta_minutes"],
            "start": window.start if window else None,
            "end": window.end if window else None,
            "dispatch": order_at,
        },
    )
    await tx.execute(  # All lines in one batch. A preview is never empty.
        text(
            "INSERT INTO twiggy.order_items (order_id, revision, line_no, dish_id, "
            "membership_id, dish_name, quantity, unit_price_paise, line_total_paise) "
            "VALUES (:o, 1, :n, :dish_id, :m, :name, :quantity, :unit_price_paise, "
            ":line_total_paise)"
        ),
        [
            line | {"o": order_id, "n": number, "m": draft.membership_id}
            for number, line in enumerate(facts["lines"], start=1)
        ],
    )
    await orders.add_event(tx, order_id, status, now)
    return order_id
