"""Owner-scoped history, the simulated timeline and cancellation."""

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.core.contracts import (
    CartLine,
    ErrorCode,
    Order,
    OrderedDish,
    OrderEvent,
    OrderStatus,
    OrderSummary,
    Window,
)
from app.core.errors import DomainError

CANCELLABLE = (OrderStatus.PLACED, OrderStatus.ACCEPTED)
BOOKED = (OrderStatus.SCHEDULED, OrderStatus.ACTION_REQUIRED)
ENDED = (OrderStatus.DELIVERED, OrderStatus.CANCELLED)


@dataclass(frozen=True)
class Timeline:
    """Minutes after placement at which each simulated step happens."""

    accepted: int = 2
    preparing: int = 5
    out_for_delivery: int = 10
    delivered: int = 16

    @property
    def steps(self) -> list[tuple[OrderStatus, int]]:
        return [
            (OrderStatus.PLACED, 0),
            (OrderStatus.ACCEPTED, self.accepted),
            (OrderStatus.PREPARING, self.preparing),
            (OrderStatus.OUT_FOR_DELIVERY, self.out_for_delivery),
            (OrderStatus.DELIVERED, self.delivered),
        ]

    def cancellable(self, status: str, placed_at: datetime | None, now: datetime) -> bool:
        if status in BOOKED:  # Nothing has been placed yet.
            return True
        if status not in CANCELLABLE or placed_at is None:
            return False
        return now < placed_at + timedelta(minutes=self.preparing)


async def add_event(
    tx: AsyncConnection,
    order_id: uuid.UUID,
    status: OrderStatus,
    at: datetime,
    reason: str | None = None,
) -> None:
    await tx.execute(
        text(
            "INSERT INTO twiggy.order_events (order_id, seq, status, at, reason_code) VALUES "
            "(:o, (SELECT coalesce(max(seq), 0) + 1 FROM twiggy.order_events "
            "WHERE order_id = :o), :s, :at, :reason)"
        ),
        {"o": order_id, "s": status.value, "at": at, "reason": reason},
    )


async def reconcile(tx: AsyncConnection, order: Any, timeline: Timeline, now: datetime) -> bool:
    """Apply every step that is due. Hold the commerce gate so each happens once.

    True when the order changed, so the caller knows its row is out of date.
    """
    steps = timeline.steps
    statuses = [status for status, _ in steps]
    if order.status not in statuses or order.placed_at is None:
        return False
    index = statuses.index(OrderStatus(order.status))
    reached = None
    for status, minutes in steps[index + 1 :]:
        at = order.placed_at + timedelta(minutes=minutes)
        if at > now:
            break
        await add_event(tx, order.id, status, at)
        reached = (status, at)
        index += 1
    if reached is None:
        return False
    following = None
    if index + 1 < len(steps):
        following = order.placed_at + timedelta(minutes=steps[index + 1][1])
    await tx.execute(
        text(
            "UPDATE twiggy.orders SET status = :s, updated_at = :at, next_action_at = :next "
            "WHERE id = :o"
        ),
        {"s": reached[0].value, "at": reached[1], "next": following, "o": order.id},
    )
    return True


def _parse_id(order_id: str) -> uuid.UUID:
    try:
        return uuid.UUID(order_id)
    except ValueError:
        raise DomainError(ErrorCode.NOT_FOUND) from None


async def order_row(tx: AsyncConnection, owner: uuid.UUID, order_id: str) -> Any:
    row = (
        await tx.execute(
            text("SELECT * FROM twiggy.orders WHERE id = :o AND owner_id = :a"),
            {"o": _parse_id(order_id), "a": owner},
        )
    ).first()
    if row is None:
        raise DomainError(ErrorCode.NOT_FOUND)
    return row


def is_due(row: Any, now: datetime) -> bool:
    return row.next_action_at is not None and row.next_action_at <= now


async def live(tx: AsyncConnection, owner: uuid.UUID, since: datetime) -> list[Any]:
    """The person's orders that have not ended, and those that ended at or after `since`."""
    found = await tx.execute(
        text(
            "SELECT * FROM twiggy.orders WHERE owner_id = :a AND "
            "(status <> ALL(:ended) OR updated_at >= :since) ORDER BY created_at, id"
        ),
        {"a": owner, "ended": [status.value for status in ENDED], "since": since},
    )
    return list(found)


async def due_among(
    tx: AsyncConnection, order_ids: list[uuid.UUID], now: datetime
) -> list[uuid.UUID]:
    """Which of these orders have a simulated step waiting. Terminal orders have none."""
    if not order_ids:
        return []
    found = await tx.execute(
        text("SELECT id FROM twiggy.orders WHERE id = ANY(:ids) AND next_action_at <= :now"),
        {"ids": order_ids, "now": now},
    )
    return [row.id for row in found]


async def view(tx: AsyncConnection, row: Any, timeline: Timeline, now: datetime) -> Order:
    revision = (
        await tx.execute(
            text(
                "SELECT revision, total_paise, window_start, window_end, dispatch_at "
                "FROM twiggy.order_revisions WHERE order_id = :o ORDER BY revision DESC LIMIT 1"
            ),
            {"o": row.id},
        )
    ).one()
    items = await tx.execute(
        text(
            "SELECT dish_id, dish_name, quantity, unit_price_paise, line_total_paise "
            "FROM twiggy.order_items WHERE order_id = :o AND revision = :r ORDER BY line_no"
        ),
        {"o": row.id, "r": revision.revision},
    )
    window = None
    if revision.window_start and revision.window_end:
        window = Window(start=revision.window_start, end=revision.window_end)
    return Order(
        order_id=str(row.id),
        restaurant_id=row.restaurant_id,
        items=[
            CartLine(
                dish_id=i.dish_id,
                name=i.dish_name,
                quantity=i.quantity,
                unit_price_paise=i.unit_price_paise,
                line_total_paise=i.line_total_paise,
            )
            for i in items
        ],
        total_paise=revision.total_paise,
        status=OrderStatus(row.status),
        created_at=row.created_at,
        updated_at=row.updated_at,
        placed_at=row.placed_at,
        delivery_window=window,
        can_cancel=timeline.cancellable(row.status, row.placed_at, now),
        scheduled_for=revision.dispatch_at if row.status in BOOKED else None,
    )


async def events_of(tx: AsyncConnection, order_id: uuid.UUID) -> list[OrderEvent]:
    rows = await tx.execute(
        text(
            "SELECT status, at, reason_code FROM twiggy.order_events "
            "WHERE order_id = :o ORDER BY seq"
        ),
        {"o": order_id},
    )
    return [OrderEvent(status=OrderStatus(r.status), at=r.at, reason=r.reason_code) for r in rows]


async def cancel(tx: AsyncConnection, row: Any, timeline: Timeline, now: datetime) -> None:
    """The row must already be reconciled. Cancelling twice is not an error."""
    if row.status == OrderStatus.CANCELLED:
        return
    if not timeline.cancellable(row.status, row.placed_at, now):
        raise DomainError(ErrorCode.CANCELLATION_NOT_ALLOWED)
    await add_event(tx, row.id, OrderStatus.CANCELLED, now)
    await tx.execute(
        text(
            "UPDATE twiggy.orders SET status = 'CANCELLED', updated_at = :now, "
            "next_action_at = NULL WHERE id = :o"
        ),
        {"now": now, "o": row.id},
    )


async def summaries(
    tx: AsyncConnection,
    owner: uuid.UUID,
    after: tuple[datetime, uuid.UUID] | None,
    limit: int,
    booked: bool = False,
) -> list[tuple[OrderSummary, datetime, uuid.UUID]]:
    """Newest first. One row more than asked tells the caller there is another page."""
    values: dict[str, object] = {"a": owner, "n": limit + 1}
    where = "o.owner_id = :a"
    if booked:
        where += " AND o.status IN ('SCHEDULED','ACTION_REQUIRED')"
    if after:
        where += " AND (o.created_at, o.id) < (:at, :id)"
        values |= {"at": after[0], "id": after[1]}
    rows = await tx.execute(
        text(
            "SELECT o.id, o.status, o.placed_at, o.created_at, o.restaurant_id, "  # noqa: S608
            "v.restaurant_name, v.total_paise, v.revision, v.dispatch_at, "
            "(SELECT json_agg(json_build_object('dish_id', i.dish_id, 'quantity', i.quantity) "
            " ORDER BY i.line_no) FROM twiggy.order_items i "
            " WHERE i.order_id = o.id AND i.revision = v.revision) AS items "
            "FROM twiggy.orders o JOIN LATERAL (SELECT * FROM twiggy.order_revisions r "
            "WHERE r.order_id = o.id ORDER BY r.revision DESC LIMIT 1) v ON true "
            f"WHERE {where} ORDER BY o.created_at DESC, o.id DESC LIMIT :n"
        ),
        values,
    )
    return [
        (
            OrderSummary(
                order_id=str(r.id),
                status=OrderStatus(r.status),
                placed_at=r.placed_at,
                scheduled_for=r.dispatch_at if r.status in BOOKED else None,
                restaurant_id=r.restaurant_id,
                restaurant_name=r.restaurant_name,
                items=[OrderedDish(**item) for item in r.items],
                total_paise=r.total_paise,
            ),
            r.created_at,
            r.id,
        )
        for r in rows
    ]
