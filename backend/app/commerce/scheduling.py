"""Bookings: when one may be made, and whether a due one is still what was approved.

Nobody is present when a booking is placed, so it is placed only as approved. Any
difference leaves it unplaced with the reason, for the person to see.
"""

import json
import uuid
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.commerce import cart as carts
from app.commerce import data, orders
from app.commerce.profile import read_street
from app.core.contracts import Constraints, ErrorCode, OrderStatus
from app.core.crypto import Secrets
from app.core.errors import DomainError

EARLIEST = timedelta(minutes=1)
LATEST = timedelta(days=7)
MISSED = timedelta(minutes=30)  # A worker this late does not place the order.


def check_time(at: datetime, now: datetime) -> None:
    if at.tzinfo is None or not now + EARLIEST <= at <= now + LATEST:
        raise DomainError(ErrorCode.INVALID_ARGUMENT, reason="order_time_out_of_range")


def destination(secrets: Secrets, address: data.Address) -> dict[str, Any]:
    """The delivery point as the person approves it."""
    street, locality = read_street(secrets, address.address_detail)
    return {
        "label": address.label,
        "street": street,
        "locality": locality,
        "city": address.city,
        "lat": address.lat,
        "lng": address.lng,
    }


async def _approved(
    tx: AsyncConnection, secrets: Secrets, row: Any
) -> tuple[carts.Draft, Any, Any]:
    """The booking as a cart draft, so one quote applies every rule again."""
    revision = (
        await tx.execute(
            text(
                "SELECT * FROM twiggy.order_revisions WHERE order_id = :o "
                "ORDER BY revision DESC LIMIT 1"
            ),
            {"o": row.id},
        )
    ).one()
    items = (
        await tx.execute(
            text(
                "SELECT dish_id, quantity, unit_price_paise, membership_id "
                "FROM twiggy.order_items WHERE order_id = :o AND revision = :r ORDER BY line_no"
            ),
            {"o": row.id, "r": revision.revision},
        )
    ).all()
    limits = Constraints.model_validate_json(secrets.unseal(revision.constraints))
    draft = carts.Draft(
        cart_id=row.cart_id,
        membership_id=items[0].membership_id,
        version=0,
        restaurant_id=row.restaurant_id,
        max_total_paise=revision.total_paise,  # Never more than was approved.
        diet=limits.diet,
        excluded=frozenset(limits.excluded_allergens or []),  # type: ignore[arg-type]
        max_eta_minutes=limits.max_eta_minutes,
        lines={item.dish_id: item.quantity for item in items},
    )
    return draft, revision, items


async def mismatch(tx: AsyncConnection, secrets: Secrets, row: Any, now: datetime) -> str | None:
    """None when the booking can be placed now exactly as it was approved."""
    draft, revision, items = await _approved(tx, secrets, row)
    if now > revision.dispatch_at + MISSED:
        return "missed"
    customer = await data.load_customer(tx, row.owner_id)
    approved = json.loads(secrets.unseal(revision.destination))
    if customer.address is None or approved != destination(secrets, customer.address):
        return "address_changed"
    cart = (await carts.quote(tx, customer, draft, now)).cart
    prices = {item.dish_id: item.unit_price_paise for item in items}
    if any(line.unit_price_paise != prices[line.dish_id] for line in cart.items):
        return "price_changed"
    if cart.blockers:
        return cart.blockers[0].value.lower()
    return None


async def dispatch(
    tx: AsyncConnection,
    secrets: Secrets,
    order_id: uuid.UUID,
    timeline: orders.Timeline,
    now: datetime,
) -> int:
    """Place one due booking, or mark why not. Hold the owner's gate: it happens once."""
    row = (
        await tx.execute(
            text(
                "SELECT * FROM twiggy.orders WHERE id = :o AND status = 'SCHEDULED' "
                "AND next_action_at <= :now"
            ),
            {"o": order_id, "now": now},
        )
    ).first()
    if row is None:  # Cancelled or already placed.
        return 0
    reason = await mismatch(tx, secrets, row, now)
    status = OrderStatus.ACTION_REQUIRED if reason else OrderStatus.PLACED
    await orders.add_event(tx, row.id, status, now, reason)
    await tx.execute(
        text(
            "UPDATE twiggy.orders SET status = :s, placed_at = :placed, next_action_at = :next, "
            "updated_at = :now WHERE id = :o"
        ),
        {
            "s": status.value,
            "placed": None if reason else now,
            "next": None if reason else now + timedelta(minutes=timeline.accepted),
            "now": now,
            "o": row.id,
        },
    )
    return 1
