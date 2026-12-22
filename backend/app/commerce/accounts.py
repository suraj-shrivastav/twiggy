"""Create a synthetic customer: actor, profile, serviceable address, empty draft and token."""

import uuid
from dataclasses import dataclass

from sqlalchemy import text

from app.commerce.policy import normalize_allergens
from app.commerce.profile import ensure_personal_cart, write_address, write_profile
from app.core.contracts import City, Diet
from app.core.crypto import Secrets
from app.core.tokens import insert_token
from app.db.gate import gate
from app.db.session import Database, Role, assume


@dataclass(frozen=True, repr=False)
class Evaluator:
    actor_id: uuid.UUID
    token: str


async def create_evaluator(
    db: Database,
    secrets: Secrets,
    city: City,
    diet: Diet,
    allergens: list[str],
    budget_paise: int,
    ttl_seconds: int,
) -> Evaluator:
    """Everything is created in one transaction, or nothing is."""
    labels = normalize_allergens(allergens)
    async with db.transaction(Role.IDENTITY) as tx:
        await gate(tx)
        actor = (
            await tx.execute(
                text(
                    "INSERT INTO twiggy.actors (kind, expires_at) "
                    "VALUES ('evaluator', now() + make_interval(secs => :ttl)) RETURNING id"
                ),
                {"ttl": ttl_seconds},
            )
        ).scalar_one()
        await assume(tx, Role.ACTOR, actor)
        await write_profile(tx, actor, city, diet, labels, budget_paise)
        await write_address(
            tx,
            secrets,
            actor,
            city,
            "Evaluation address",
            f"Synthetic delivery point, central {city.value}",
            None,
            source="synthetic",
        )
        await ensure_personal_cart(tx, actor)
        await assume(tx, Role.IDENTITY, None)
        _, raw, _ = await insert_token(tx, secrets, actor, "eval", ttl_seconds)
    return Evaluator(actor, raw)
