"""Signed-in search and menu reads."""

from typing import Annotated

from fastapi import APIRouter, Query, Request
from pydantic import ValidationError

from app.api.deps import Session, commerce_of
from app.core.contracts import (
    DishFilters,
    ErrorCode,
    GetMenuInput,
    GetMenuResult,
    SearchRestaurantsInput,
    SearchRestaurantsResult,
    Strict,
)
from app.core.errors import DomainError

router = APIRouter(prefix="/api/restaurants", tags=["catalogue"])


class Filters(Strict):
    """Query strings need coercion; the strict tool models validate the result."""

    city: str | None = None
    cuisine: str | None = None
    restaurant_name: str | None = None
    dish_name: str | None = None
    min_rating: float | None = None
    diet: str | None = None
    excluded_allergens: list[str] | None = None
    max_price_paise: int | None = None
    max_eta_minutes: int | None = None
    min_spice_level: int | None = None
    max_spice_level: int | None = None
    cursor: str | None = None
    limit: int = 20


def _split(query: Filters) -> tuple[DishFilters, dict[str, object]]:
    values = query.model_dump()
    filters = {k: values.pop(k) for k in DishFilters.model_fields}
    try:
        return DishFilters.model_validate(filters), values
    except ValidationError as error:
        raise DomainError(ErrorCode.INVALID_ARGUMENT) from error


@router.get("")
async def search(
    request: Request, session: Session, query: Annotated[Filters, Query()]
) -> SearchRestaurantsResult:
    filters, values = _split(query)
    try:
        parsed = SearchRestaurantsInput.model_validate(values | {"filters": filters})
    except ValidationError as error:
        raise DomainError(ErrorCode.INVALID_ARGUMENT) from error
    return await commerce_of(request).search_restaurants(session.principal, parsed, surface="web")


@router.get("/{restaurant_id}/menu")
async def menu(
    restaurant_id: str, request: Request, session: Session, query: Annotated[Filters, Query()]
) -> GetMenuResult:
    filters, values = _split(query)
    try:
        parsed = GetMenuInput(
            restaurant_id=restaurant_id,
            filters=filters,
            cursor=query.cursor,
            limit=values["limit"],
        )
    except ValidationError as error:
        raise DomainError(ErrorCode.INVALID_ARGUMENT) from error
    return await commerce_of(request).get_menu(session.principal, parsed)
