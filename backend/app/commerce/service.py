"""The typed commerce interface used by HTTP and, later, MCP.

Every call takes a principal verified by authentication. Method names match tool names.
"""

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncConnection

from app.commerce import cart as carts
from app.commerce import catalogue, data, events, ranking
from app.commerce.idempotency import Retry
from app.core.contracts import (
    AddToCartInput,
    Cart,
    Constraints,
    ErrorCode,
    GetMenuInput,
    GetMenuResult,
    ProfileSummary,
    SearchRestaurantsInput,
    SearchRestaurantsResult,
    UpdateCartInput,
    ViewCartInput,
)
from app.core.crypto import Secrets
from app.core.errors import DomainError
from app.core.tokens import Principal
from app.db.gate import gate
from app.db.session import Database, Role


def utc_now() -> datetime:
    return datetime.now(UTC)


class Commerce:
    def __init__(
        self,
        db: Database,
        secrets: Secrets,
        clock: Callable[[], datetime] = utc_now,
        environment: str = "development",
    ) -> None:
        self.db = db
        self.secrets = secrets
        self.clock = clock
        self.environment = environment

    @asynccontextmanager
    async def _write(self, principal: Principal) -> AsyncIterator[AsyncConnection]:
        """One gated transaction. Invalidating reviews needs the checkout role."""
        async with self.db.transaction(Role.CHECKOUT, principal.actor_id) as tx:
            await gate(tx)
            yield tx

    async def get_profile(self, principal: Principal) -> ProfileSummary:
        async with self.db.transaction(Role.ACTOR, principal.actor_id) as tx:
            customer = await data.load_customer(tx, principal.actor_id)
        return ProfileSummary(
            city=customer.city,
            diet=customer.diet,
            allergens=sorted(customer.allergens),
            default_budget_paise=customer.budget_paise,
            has_delivery_address=customer.address is not None,
        )

    async def search_restaurants(
        self, principal: Principal, query: SearchRestaurantsInput, surface: str = "mcp"
    ) -> SearchRestaurantsResult:
        async with self.db.transaction(Role.ACTOR, principal.actor_id) as tx:
            customer = await data.load_customer(tx, principal.actor_id)
            result = await catalogue.search(tx, self.secrets, customer, query, self.clock())
            await events.record(
                tx,
                principal,
                self.environment,
                surface,
                "search",
                result_count=len(result.restaurants),
            )
        return result

    async def get_menu(self, principal: Principal, query: GetMenuInput) -> GetMenuResult:
        async with self.db.transaction(Role.ACTOR, principal.actor_id) as tx:
            customer = await data.load_customer(tx, principal.actor_id)
            return await catalogue.menu(tx, self.secrets, customer, query, self.clock())

    async def view_cart(self, principal: Principal, query: ViewCartInput) -> Cart:
        async with self._write(principal) as tx:
            customer = await data.load_customer(tx, principal.actor_id)
            draft = await carts.load_draft(tx, principal.actor_id, query.cart_id)
            return (await carts.quote(tx, customer, draft, self.clock())).cart

    async def add_to_cart(
        self,
        principal: Principal,
        write: AddToCartInput,
        surface: str = "mcp",
        expected_version: int | None = None,
    ) -> Cart:
        async with self._write(principal) as tx:
            retry = Retry(
                self.secrets,
                principal.actor_id,
                "add_to_cart",
                write.idempotency_key,
                write.model_dump(mode="json", exclude={"idempotency_key"})
                | {"expected_cart_version": expected_version},
                Cart,
            )
            if stored := await retry.stored(tx):
                return stored
            customer = await data.load_customer(tx, principal.actor_id)
            draft = await carts.load_draft(tx, principal.actor_id, write.cart_id)
            if expected_version is not None and expected_version != draft.version:
                raise DomainError(ErrorCode.CART_CONFLICT)
            found = await data.dishes_by_id(tx, [write.dish_id])
            if write.dish_id not in found:
                raise DomainError(ErrorCode.NOT_FOUND)
            lines = dict(draft.lines)
            if (
                write.replace_cart
                and draft.lines
                and found[write.dish_id].restaurant_id != draft.restaurant_id
            ):
                lines = {}
            lines[write.dish_id] = lines.get(write.dish_id, 0) + write.quantity
            changes = carts.tighten(customer, draft, write.constraints)
            cart = await carts.apply(
                tx, customer, draft, lines, changes, write.replace_cart, self.clock()
            )
            await events.record(
                tx,
                principal,
                self.environment,
                surface,
                "add",
                dish_id=write.dish_id,
                cart_id=draft.cart_id,
            )
            return await retry.save(tx, cart)

    async def update_cart(
        self, principal: Principal, write: UpdateCartInput, surface: str = "mcp"
    ) -> Cart:
        async with self._write(principal) as tx:
            retry = Retry(
                self.secrets,
                principal.actor_id,
                "update_cart",
                write.idempotency_key,
                write.model_dump(mode="json", exclude={"idempotency_key"}),
                Cart,
            )
            if stored := await retry.stored(tx):
                return stored
            customer = await data.load_customer(tx, principal.actor_id)
            draft = await carts.load_draft(tx, principal.actor_id, write.cart_id)
            if write.expected_cart_version != draft.version:
                raise DomainError(ErrorCode.CART_CONFLICT)
            lines = {item.dish_id: item.quantity for item in write.items}
            if len(lines) != len(write.items):
                raise DomainError(ErrorCode.INVALID_ARGUMENT, field="items")
            changes = carts.tighten(customer, draft, write.constraints)
            cart = await carts.apply(
                tx, customer, draft, lines, changes, write.replace_cart, self.clock()
            )
            added = sorted(set(lines) - set(draft.lines))
            if added:
                await events.record(
                    tx,
                    principal,
                    self.environment,
                    surface,
                    "swap" if set(draft.lines) - set(lines) else "add",
                    dish_id=added[0],
                    cart_id=draft.cart_id,
                )
            return await retry.save(tx, cart)

    async def bind_constraints(
        self,
        principal: Principal,
        cart_id: str,
        expected_version: int,
        constraints: Constraints,
    ) -> Cart:
        """Private: constraints verified from the user's own words persist even if an
        add later fails. Lines that now conflict stay and are reported as blockers."""
        async with self._write(principal) as tx:
            customer = await data.load_customer(tx, principal.actor_id)
            draft = await carts.load_draft(tx, principal.actor_id, cart_id)
            if expected_version != draft.version:
                raise DomainError(ErrorCode.CART_CONFLICT)
            changes = carts.tighten(customer, draft, constraints)
            return await carts.apply(
                tx, customer, draft, draft.lines, changes, False, self.clock(), validate=False
            )

    async def approve_budget(
        self,
        principal: Principal,
        cart_id: str,
        expected_version: int,
        new_cap_paise: int,
        key: str | None = None,
        source: str = "button",
    ) -> Cart:
        """Private and web only: the one path that may raise a draft's cap."""
        async with self._write(principal) as tx:
            request: dict[str, object] = {
                "cart_id": cart_id,
                "version": expected_version,
                "cap": new_cap_paise,
            }
            retry = Retry(self.secrets, principal.actor_id, "approve_budget", key, request, Cart)
            if stored := await retry.stored(tx):
                return stored
            customer = await data.load_customer(tx, principal.actor_id)
            draft = await carts.load_draft(tx, principal.actor_id, cart_id)
            if expected_version != draft.version:
                raise DomainError(ErrorCode.CART_CONFLICT)
            cart = await carts.apply(
                tx,
                customer,
                draft,
                draft.lines,
                {"max_total_paise": new_cap_paise},
                False,
                self.clock(),
                cap_source=source,
                validate=False,
            )
            return await retry.save(tx, cart)

    async def discard_cart(
        self,
        principal: Principal,
        cart_id: str,
        expected_version: int,
        key: str | None = None,
    ) -> Cart:
        """Private and web only."""
        async with self._write(principal) as tx:
            request: dict[str, object] = {"cart_id": cart_id, "version": expected_version}
            retry = Retry(self.secrets, principal.actor_id, "discard_cart", key, request, Cart)
            if stored := await retry.stored(tx):
                return stored
            customer = await data.load_customer(tx, principal.actor_id)
            draft = await carts.load_draft(tx, principal.actor_id, cart_id)
            if expected_version != draft.version:
                raise DomainError(ErrorCode.CART_CONFLICT)
            await carts.start_fresh(tx, principal.actor_id, draft)
            fresh = await carts.load_draft(tx, principal.actor_id)
            return await retry.save(tx, (await carts.quote(tx, customer, fresh, self.clock())).cart)

    async def rank_candidates(
        self,
        principal: Principal,
        shortlist: list[str],
        query_vector: list[float],
        model_revision: str,
    ) -> ranking.Ranking:
        async with self.db.transaction(Role.CHECKOUT, principal.actor_id) as tx:
            customer = await data.load_customer(tx, principal.actor_id)
            return await ranking.rank(
                tx, customer, shortlist, query_vector, model_revision, self.clock()
            )
