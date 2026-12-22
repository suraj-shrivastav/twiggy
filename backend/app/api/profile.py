"""The signed-in customer's profile, address and external MCP credentials."""

import json
import uuid
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, FastAPI, Request, Response
from pydantic import Field, StringConstraints, model_validator
from sqlalchemy import text

from app.api.deps import Session, WritingSession
from app.commerce.policy import normalize_allergens
from app.commerce.profile import (
    archive_other_city_address,
    ensure_personal_cart,
    write_address,
    write_profile,
)
from app.core.contracts import Aliases, Allergen, City, Diet, ErrorCode, Paise, Strict
from app.core.errors import DomainError
from app.core.tokens import gated, issue_external, list_external, revoke_external
from app.db.session import Role

router = APIRouter(prefix="/api", tags=["profile"])


def _text(limit: int) -> Any:
    """Delivery text must say something; surrounding space is not part of it."""
    return StringConstraints(strip_whitespace=True, min_length=1, max_length=limit)


class AddressInput(Strict):
    label: Annotated[str, _text(64)]
    detail: Annotated[str, _text(500)]
    lat: Annotated[float, Field(ge=-90, le=90)] | None = None
    lng: Annotated[float, Field(ge=-180, le=180)] | None = None

    @model_validator(mode="after")
    def both_or_neither(self) -> "AddressInput":
        if (self.lat is None) != (self.lng is None):
            raise ValueError("latitude and longitude go together")
        return self


class ProfileInput(Strict):
    city: City
    diet: Diet
    allergens: Aliases
    default_budget_paise: Paise
    address: AddressInput | None = None


class AddressView(Strict):
    label: str
    detail: str
    location_source: str


class ProfileView(Strict):
    city: City
    diet: Diet
    allergens: list[Allergen]
    default_budget_paise: int
    address: AddressView | None


class TokenView(Strict):
    id: uuid.UUID
    created_at: datetime
    expires_at: datetime


class TokenList(Strict):
    tokens: list[TokenView]


class IssuedToken(Strict):
    id: uuid.UUID
    token: str
    expires_at: datetime


class Nothing(Strict):
    pass


async def read_profile(app: FastAPI, actor: uuid.UUID) -> ProfileView | None:
    async with app.state.db.transaction(Role.ACTOR, actor) as tx:
        row = (
            await tx.execute(
                text(
                    "SELECT city, diet, allergens, default_budget_paise FROM twiggy.profiles "
                    "WHERE actor_id = :a"
                ),
                {"a": actor},
            )
        ).first()
        if row is None:
            return None
        address = (
            await tx.execute(
                text(
                    "SELECT label, address_detail, location_source FROM twiggy.addresses "
                    "WHERE actor_id = :a AND is_default AND archived_at IS NULL"
                ),
                {"a": actor},
            )
        ).first()
    view = None
    if address:
        detail = json.loads(app.state.secrets.unseal(address.address_detail))["detail"]
        view = AddressView(
            label=address.label, detail=detail, location_source=address.location_source
        )
    return ProfileView(
        city=row.city,
        diet=row.diet,
        allergens=row.allergens,
        default_budget_paise=row.default_budget_paise,
        address=view,
    )


@router.get("/profile")
async def get_profile(request: Request, session: Session) -> ProfileView:
    profile = await read_profile(request.app, session.principal.actor_id)
    if profile is None:
        raise DomainError(ErrorCode.NOT_FOUND)
    return profile


@router.put("/profile")
async def put_profile(body: ProfileInput, request: Request, session: WritingSession) -> ProfileView:
    actor = session.principal.actor_id
    allergens = normalize_allergens(body.allergens)
    async with gated(request.app.state.db, session.principal, Role.ACTOR) as tx:
        await write_profile(tx, actor, body.city, body.diet, allergens, body.default_budget_paise)
        await archive_other_city_address(tx, actor, body.city)
        if body.address:
            point = None
            if body.address.lat is not None and body.address.lng is not None:
                point = (body.address.lat, body.address.lng)
            await write_address(
                tx,
                request.app.state.secrets,
                actor,
                body.city,
                body.address.label,
                body.address.detail,
                point,
            )
        await ensure_personal_cart(tx, actor)
    profile = await read_profile(request.app, actor)
    assert profile
    return profile


@router.get("/mcp-tokens")
async def tokens(request: Request, session: Session) -> TokenList:
    rows = await list_external(request.app.state.db, session.principal)
    return TokenList(tokens=[TokenView.model_validate(row) for row in rows])


@router.post("/mcp-tokens", status_code=201)
async def issue(request: Request, session: WritingSession, _: Nothing) -> IssuedToken:
    """The raw token appears in this response and nowhere else."""
    state = request.app.state
    token_id, raw, expires_at = await issue_external(
        state.db, state.secrets, session.principal, state.settings.mcp_external_token_ttl_seconds
    )
    return IssuedToken(id=token_id, token=raw, expires_at=expires_at)


@router.delete("/mcp-tokens/{token_id}", status_code=204)
async def revoke(token_id: uuid.UUID, request: Request, session: WritingSession) -> Response:
    await revoke_external(request.app.state.db, session.principal, token_id)
    return Response(status_code=204)
