"""Committed product events. One per logical operation; no free text is ever stored."""

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.core.tokens import Principal


async def record(
    tx: AsyncConnection,
    principal: Principal,
    environment: str,
    surface: str,
    event_type: str,
    operation_id: uuid.UUID | None = None,
    **fields: Any,
) -> None:
    values = {
        "actor": principal.actor_id,
        "environment": environment,
        "surface": surface,
        "is_eval": principal.kind == "eval",
        "type": event_type,
        "operation": operation_id or uuid.uuid4(),
        "result_count": fields.get("result_count"),
        "dish": fields.get("dish_id"),
        "cart": fields.get("cart_id"),
        "order": fields.get("order_id"),
    }
    await tx.execute(
        text(
            "INSERT INTO twiggy.analytics_events (actor_id, environment, surface, is_eval, "
            "event_type, operation_id, result_count, dish_id, cart_id, order_id) VALUES "
            "(:actor, :environment, :surface, :is_eval, :type, :operation, :result_count, "
            ":dish, :cart, :order)"
        ),
        values,
    )
