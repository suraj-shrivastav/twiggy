"""The signed-in customer's profile, address and external MCP credentials."""

import uuid
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, FastAPI, Query, Request
from pydantic import StringConstraints, model_validator
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.api.deps import Session, WritingSession
from app.commerce.geo import haversine_km
from app.commerce.policy import SERVICE_RADIUS_KM, normalize_allergens
from app.commerce.profile import (
    archive_other_city_address,
    ensure_personal_cart,
    read_street,
    write_address,
    write_profile,
)
from app.commerce.service import Commerce
from app.core.contracts import Aliases, Allergen, City, Diet, ErrorCode, Memory, Paise, Strict
from app.core.crypto import Secrets
from app.core.errors import DomainError
from app.core.tokens import gated, issue_external, list_external, revoke_external
from app.db.session import Role

router = APIRouter(prefix="/api", tags=["profile"])


def _text(limit: int) -> Any:
    """Delivery text must say something; surrounding space is not part of it."""
    return StringConstraints(strip_whitespace=True, min_length=1, max_length=limit)


class AddressInput(Strict):
    """The browser says where, in words. The server alone decides the coordinates."""

    label: Annotated[str, _text(64)]
    street: Annotated[str, _text(200)]
    locality: Annotated[str, _text(100)]
    city: City


class ProfileInput(Strict):
    city: City
    diet: Diet
    allergens: Aliases
    default_budget_paise: Paise
    address: AddressInput | None = None

    @model_validator(mode="after")
    def address_is_in_the_profile_city(self) -> "ProfileInput":
        if self.address and self.address.city != self.city:
            raise ValueError("the delivery address must be in the profile city")
        return self


class AddressView(Strict):
    label: str
    street: str
    locality: str
    city: City
    revision: int
    serviceable: bool


class ProfileView(Strict):
    city: City
    diet: Diet
    allergens: list[Allergen]
    default_budget_paise: int
    revision: int
    address: AddressView | None


class TokenView(Strict):
    id: uuid.UUID
    created_at: datetime
    expires_at: datetime
    revoked_at: datetime | None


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
        return await profile_view(tx, app.state.secrets, actor)


async def has_profile(app: FastAPI, actor: uuid.UUID) -> bool:
    """Whether the person has saved a profile. The session state needs no more than this."""
    async with app.state.db.transaction(Role.ACTOR, actor) as tx:
        found = await tx.execute(
            text("SELECT 1 FROM twiggy.profiles WHERE actor_id = :a"), {"a": actor}
        )
        return found.first() is not None


async def profile_view(
    tx: AsyncConnection, secrets: Secrets, actor: uuid.UUID
) -> ProfileView | None:
    # The profile and its default address in one statement. An address counts only with
    # its city, so the two are joined before they are joined to the profile.
    row = (
        await tx.execute(
            text(
                "SELECT p.city, p.diet, p.allergens, p.default_budget_paise, p.version, "
                "a.label, a.city AS address_city, a.address_detail, a.lat, a.lng, "
                "a.version AS address_version, c.anchor_lat, c.anchor_lng "
                "FROM twiggy.profiles p LEFT JOIN "
                "(twiggy.addresses a JOIN twiggy.cities c ON c.name = a.city) "
                "ON a.actor_id = p.actor_id AND a.is_default AND a.archived_at IS NULL "
                "WHERE p.actor_id = :a"
            ),
            {"a": actor},
        )
    ).first()
    if row is None:
        return None
    view = None
    if row.address_version is not None:
        street, locality = read_street(secrets, row.address_detail)
        distance = haversine_km(row.lat, row.lng, row.anchor_lat, row.anchor_lng)
        view = AddressView(
            label=row.label,
            street=street,
            locality=locality,
            city=row.address_city,
            revision=row.address_version,
            serviceable=distance <= SERVICE_RADIUS_KM,
        )
    return ProfileView(
        city=row.city,
        diet=row.diet,
        allergens=row.allergens,
        default_budget_paise=row.default_budget_paise,
        revision=row.version,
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
            await write_address(
                tx,
                request.app.state.secrets,
                actor,
                body.city,
                body.address.label,
                body.address.street,
                body.address.locality,
            )
        await ensure_personal_cart(tx, actor)
        profile = await profile_view(tx, request.app.state.secrets, actor)
    assert profile
    return profile


def _memory_on(request: Request) -> Commerce:
    if not request.app.state.settings.enable_preference_memory:
        raise DomainError(ErrorCode.NOT_FOUND)
    commerce: Commerce = request.app.state.commerce
    return commerce


@router.get("/memory")
async def get_memory(request: Request, session: Session) -> Memory:
    return await _memory_on(request).memory(session.principal)


@router.delete("/preferences")
async def forget_preference(
    term: Annotated[str, Query(min_length=1, max_length=40)],
    request: Request,
    session: WritingSession,
) -> Memory:
    commerce = _memory_on(request)
    await commerce.forget(session.principal, term)
    return await commerce.memory(session.principal)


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


@router.delete("/mcp-tokens/{token_id}")
async def revoke(token_id: uuid.UUID, request: Request, session: WritingSession) -> TokenView:
    row = await revoke_external(request.app.state.db, session.principal, token_id)
    return TokenView.model_validate(row)
