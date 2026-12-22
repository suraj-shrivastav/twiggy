"""POST /api/eval/token: a fresh synthetic customer for each valid request (PRD section 4)."""

import json
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Request
from pydantic import ValidationError
from sqlalchemy import text

from app.commerce.policy import normalize_allergens
from app.commerce.profile import ensure_personal_cart, write_address, write_profile
from app.core.contracts import MAX_PAISE, Aliases, City, Diet, ErrorCode, Strict
from app.core.crypto import digest
from app.core.errors import DomainError
from app.core.limiter import admit
from app.core.tokens import insert_token
from app.db.gate import gate
from app.db.session import Role, assume

router = APIRouter(prefix="/api/eval", tags=["eval"])


class EvalTokenInput(Strict):
    diet: Diet
    allergens: Aliases
    city: City
    budget: int | Decimal


class EvalTokenResult(Strict):
    token: str


def _source(request: Request) -> str:
    """Only a header named in configuration is trusted; it is set by our own proxy."""
    header = request.app.state.settings.client_ip_header
    supplied = request.headers.get(header) if header else None
    return supplied or (request.client.host if request.client else "unknown")


def _paise(budget: Any) -> int:
    if isinstance(budget, bool) or not isinstance(budget, int | Decimal):
        raise DomainError(ErrorCode.INVALID_ARGUMENT, field="budget")
    paise = Decimal(budget) * 100
    if not 0 <= paise <= MAX_PAISE or paise != paise.to_integral_value():
        raise DomainError(ErrorCode.INVALID_ARGUMENT, field="budget")
    return int(paise)


async def _parse(request: Request) -> tuple[EvalTokenInput, int]:
    try:
        raw = json.loads(await request.body(), parse_float=Decimal)
        paise = _paise(raw["budget"])
        return EvalTokenInput.model_validate(raw), paise
    except (ValueError, KeyError, TypeError, ArithmeticError, ValidationError) as error:
        raise DomainError(ErrorCode.INVALID_ARGUMENT) from error


@router.post(
    "/token",
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "application/json": {
                    "schema": {
                        "type": "object",
                        "additionalProperties": False,
                        "required": ["diet", "allergens", "city", "budget"],
                        "properties": {
                            "diet": {"enum": [d.value for d in Diet]},
                            "allergens": {"type": "array", "items": {"type": "string"}},
                            "city": {"enum": [c.value for c in City]},
                            "budget": {"type": "number", "description": "rupees"},
                        },
                    }
                }
            },
        }
    },
)
async def token(request: Request) -> EvalTokenResult:
    state = request.app.state
    settings = state.settings
    await admit(
        state.db,
        digest(state.secrets.ip, _source(request)),
        settings.eval_token_limit_per_minute,
        settings.eval_token_limit_per_hour,
    )
    body, paise = await _parse(request)
    allergens = normalize_allergens(body.allergens)
    ttl = settings.eval_token_ttl_seconds
    async with state.db.transaction(Role.IDENTITY) as tx:
        await gate(tx)
        actor = (
            await tx.execute(
                text(
                    "INSERT INTO twiggy.actors (kind, expires_at) "
                    "VALUES ('evaluator', now() + make_interval(secs => :ttl)) RETURNING id"
                ),
                {"ttl": ttl},
            )
        ).scalar_one()
        await assume(tx, Role.ACTOR, actor)
        await write_profile(tx, actor, body.city, body.diet, allergens, paise)
        await write_address(
            tx,
            state.secrets,
            actor,
            body.city,
            "Evaluation address",
            f"Synthetic delivery point, central {body.city.value}",
            None,
            source="synthetic",
        )
        await ensure_personal_cart(tx, actor)
        await assume(tx, Role.IDENTITY, None)
        _, raw, _ = await insert_token(tx, state.secrets, actor, "eval", ttl)
    return EvalTokenResult(token=raw)
