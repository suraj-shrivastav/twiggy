"""POST /api/eval/token: a fresh synthetic customer for each valid request (PRD section 4)."""

import json
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Request
from pydantic import ValidationError

from app.commerce.accounts import create_evaluator
from app.core.contracts import MAX_PAISE, Aliases, City, Diet, ErrorCode, Strict
from app.core.crypto import digest
from app.core.errors import DomainError
from app.core.limiter import admit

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
    rupees = Decimal(budget)
    # Comparisons are exact; arithmetic would round a long fraction away first.
    if not 0 <= rupees <= Decimal(MAX_PAISE).scaleb(-2):
        raise DomainError(ErrorCode.INVALID_ARGUMENT, field="budget")
    whole = rupees.quantize(Decimal("0.01"))
    if whole != rupees:
        raise DomainError(ErrorCode.INVALID_ARGUMENT, field="budget")
    return int(whole.scaleb(2))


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
    created = await create_evaluator(
        state.db,
        state.secrets,
        body.city,
        body.diet,
        body.allergens,
        paise,
        settings.eval_token_ttl_seconds,
    )
    return EvalTokenResult(token=created.token)
