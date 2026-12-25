"""The typed commerce interface used by HTTP and, later, MCP.

Every call takes a principal verified by authentication. Method names match tool names.
"""

import uuid
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncConnection

from app.commerce import cart as carts
from app.commerce import (
    catalogue,
    checkout,
    data,
    events,
    habits,
    orders,
    preferences,
    ranking,
    similar,
)
from app.commerce.idempotency import Retry
from app.commerce.scheduling import check_time
from app.core.contracts import (
    AddToCartInput,
    CancelOrderInput,
    CancelOrderResult,
    Cart,
    Constraints,
    DishFilters,
    ErrorCode,
    GetMenuInput,
    GetMenuResult,
    ListOrdersInput,
    ListOrdersResult,
    Memory,
    Order,
    PlaceOrderInput,
    PlaceOrderResult,
    Preference,
    PreferenceKind,
    PreviewOrderInput,
    PreviewOrderResult,
    ProfileSummary,
    SearchRestaurantsInput,
    SearchRestaurantsResult,
    TrackOrderInput,
    TrackOrderResult,
    UpdateCartInput,
    ViewCartInput,
)
from app.core.crypto import Secrets
from app.core.errors import DomainError
from app.core.feed import Feed
from app.core.intents import intent
from app.core.tokens import Principal, gated
from app.core.turns import require_planned
from app.db.session import Database, Role


def utc_now() -> datetime:
    return datetime.now(UTC)


def _first_party(principal: Principal) -> None:
    """The browser's own session. No bearer, not even Genie's delegated one."""
    if principal.token_id is not None or principal.session_id is None:
        raise DomainError(ErrorCode.UNAUTHENTICATED)


class Commerce:
    def __init__(
        self,
        db: Database,
        secrets: Secrets,
        clock: Callable[[], datetime] = utc_now,
        environment: str = "development",
        timeline: orders.Timeline | None = None,
        scheduling: bool = False,
        feed: Feed | None = None,
    ) -> None:
        self.scheduling = scheduling
        self.feed = feed or Feed()  # Told of each order change, after its commit.
        self.timeline = timeline or orders.Timeline()
        self.db = db
        self.secrets = secrets
        self.clock = clock
        self.environment = environment

    @asynccontextmanager
    async def _write(self, principal: Principal) -> AsyncIterator[AsyncConnection]:
        """One gated transaction. Invalidating reviews needs the checkout role."""
        async with gated(self.db, principal, Role.CHECKOUT) as tx:
            yield tx

    async def _replayed[Result: BaseModel](
        self, tx: AsyncConnection, principal: Principal, retry: Retry[Result]
    ) -> Result | None:
        """The stored result of a repeated request. A new one from a chat token must have
        been planned by a running turn."""
        if stored := await retry.stored(tx):
            return stored
        await require_planned(tx, self.secrets, principal, retry.operation, retry.values)
        return None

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

    async def memory(self, principal: Principal) -> Memory:
        actor = principal.actor_id
        async with self.db.transaction(Role.ACTOR, actor, snapshot=True) as tx:
            customer = await data.load_customer(tx, actor)
            lines = await habits.load(tx, actor, customer.city)
            said = await preferences.listed(tx, actor)
        return Memory(
            meal_now=habits.meal_at(self.clock()),
            habits=habits.calculate(lines),
            preferences=said,
        )

    async def remember(self, principal: Principal, likes: list[str], dislikes: list[str]) -> None:
        said = [Preference(term=t, kind=PreferenceKind.LIKE) for t in likes]
        said += [Preference(term=t, kind=PreferenceKind.DISLIKE) for t in dislikes]
        async with gated(self.db, principal, Role.ACTOR) as tx:
            await preferences.save(tx, principal.actor_id, said)

    async def forget(self, principal: Principal, term: str) -> None:
        async with gated(self.db, principal, Role.ACTOR) as tx:
            await preferences.forget(tx, principal.actor_id, term)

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

    async def similar_dish_names(
        self, principal: Principal, vector: list[float], model_revision: str
    ) -> list[str]:
        async with self.db.transaction(Role.CHECKOUT, principal.actor_id) as tx:
            return await similar.close_names(tx, vector, model_revision)

    async def spoken_hints(self, principal: Principal) -> list[str]:
        """Dish names of the person's city, for the speech reader."""
        async with self.db.transaction(Role.ACTOR, principal.actor_id) as tx:
            customer = await data.load_customer(tx, principal.actor_id)
            return await similar.city_dish_names(tx, customer.city)

    async def get_menu(self, principal: Principal, query: GetMenuInput) -> GetMenuResult:
        async with self.db.transaction(Role.ACTOR, principal.actor_id) as tx:
            customer = await data.load_customer(tx, principal.actor_id)
            return await catalogue.menu(tx, self.secrets, customer, query, self.clock())

    async def view_cart(self, principal: Principal, query: ViewCartInput) -> Cart:
        async with self.db.transaction(Role.ACTOR, principal.actor_id) as tx:
            customer = await data.load_customer(tx, principal.actor_id)
            draft = await carts.find_draft(tx, principal.actor_id, query.cart_id)
            if draft is not None:
                return (await carts.quote(tx, customer, draft, self.clock())).cart
        async with self._write(principal) as tx:  # No draft yet: creating one is a write.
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
            operation, key, request = intent(write)
            request["expected_cart_version"] = expected_version
            retry = Retry(self.secrets, principal.actor_id, operation, key, request, Cart)
            if stored := await self._replayed(tx, principal, retry):
                return stored
            customer = await data.load_customer(tx, principal.actor_id)
            draft = await carts.load_draft(tx, principal.actor_id, write.cart_id)
            if expected_version is not None and expected_version != draft.version:
                raise DomainError(ErrorCode.CART_CONFLICT)
            # One read for the dish and the lines the draft has: apply needs them all.
            known = data.Known()
            found = await known.dish_rows(tx, sorted({write.dish_id, *draft.lines}))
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
                tx, customer, draft, lines, changes, write.replace_cart, self.clock(), known=known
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
            retry = Retry(self.secrets, principal.actor_id, *intent(write), Cart)
            if stored := await self._replayed(tx, principal, retry):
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
            grown = sorted(d for d, q in lines.items() if q > draft.lines.get(d, 0))
            kind = "swap" if set(draft.lines) - set(lines) else "add"
            for dish_id in grown:
                await events.record(
                    tx,
                    principal,
                    self.environment,
                    surface,
                    kind,
                    dish_id=dish_id,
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
        _first_party(principal)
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
        _first_party(principal)
        async with self._write(principal) as tx:
            request: dict[str, object] = {
                "cart_id": cart_id,
                "version": expected_version,
                "cap": new_cap_paise,
            }
            retry = Retry(self.secrets, principal.actor_id, "approve_budget", key, request, Cart)
            if stored := await self._replayed(tx, principal, retry):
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
        _first_party(principal)
        async with self._write(principal) as tx:
            request: dict[str, object] = {"cart_id": cart_id, "version": expected_version}
            retry = Retry(self.secrets, principal.actor_id, "discard_cart", key, request, Cart)
            if stored := await self._replayed(tx, principal, retry):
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
        filters: DishFilters | None = None,
        quantity: int = 1,
        cart_id: str | None = None,
    ) -> ranking.Ranking:
        """Private: reorders a shortlist by what could be added to the draft right now."""
        async with self.db.transaction(Role.CHECKOUT, principal.actor_id, snapshot=True) as tx:
            customer = await data.load_customer(tx, principal.actor_id)
            draft = await carts.find_draft(tx, principal.actor_id, cart_id)
            return await ranking.rank(
                tx,
                customer,
                draft,
                shortlist,
                query_vector,
                model_revision,
                self.clock(),
                filters or DishFilters(),
                quantity,
            )

    async def preview_order(
        self, principal: Principal, request: PreviewOrderInput, surface: str = "mcp"
    ) -> PreviewOrderResult:
        if request.order_at is not None:
            if not self.scheduling:
                raise DomainError(ErrorCode.INVALID_ARGUMENT, reason="scheduling_unavailable")
            check_time(request.order_at, self.clock())
        async with self._write(principal) as tx:
            retry = Retry(self.secrets, principal.actor_id, *intent(request), PreviewOrderResult)
            if stored := await self._replayed(tx, principal, retry):
                return stored
            customer = await data.load_customer(tx, principal.actor_id)
            draft = await carts.load_draft(tx, principal.actor_id, request.cart_id)
            result = await checkout.preview(
                tx, self.secrets, customer, draft, self.clock(), request.order_at
            )
            await events.record(
                tx, principal, self.environment, surface, "preview", cart_id=draft.cart_id
            )
            return await retry.save(tx, result)

    async def place_order(
        self, principal: Principal, request: PlaceOrderInput, surface: str = "mcp"
    ) -> PlaceOrderResult:
        async with self._write(principal) as tx:
            retry = Retry(self.secrets, principal.actor_id, *intent(request), PlaceOrderResult)
            if stored := await self._replayed(tx, principal, retry):
                return stored
            customer = await data.load_customer(tx, principal.actor_id)
            result = await checkout.place(
                tx, self.secrets, customer, request, self.timeline, self.clock()
            )
            if result.order is None:
                return await retry.save(tx, result)
            order_id = uuid.UUID(result.order.order_id)
            await events.record(
                tx,
                principal,
                self.environment,
                surface,
                "order",
                operation_id=order_id,
                order_id=order_id,
            )
            placed = await retry.save(tx, result, expires=False)
        self.feed.publish(principal.actor_id, str(order_id))
        return placed

    async def track_order(self, principal: Principal, request: TrackOrderInput) -> TrackOrderResult:
        async with self.db.transaction(Role.ACTOR, principal.actor_id, snapshot=True) as tx:
            row = await orders.order_row(tx, principal.actor_id, request.order_id)
            if not orders.is_due(row, self.clock()):
                return await self._tracked(tx, row)
        async with self._write(principal) as tx:
            row = await self._current_order(tx, principal, request.order_id)
            tracked = await self._tracked(tx, row)
        self.feed.publish(principal.actor_id, tracked.order.order_id)
        return tracked

    async def live_orders(self, principal: Principal, since: datetime) -> list[Order]:
        """Orders that have not ended, and those that ended at or after `since`, oldest first.

        For a page that opens its order stream, so it publishes nothing.
        """
        now = self.clock()
        async with self.db.transaction(Role.ACTOR, principal.actor_id, snapshot=True) as tx:
            rows = await orders.live(tx, principal.actor_id, since)
            due = [row.id for row in rows if orders.is_due(row, now)]
            if not due:
                return [await orders.view(tx, row, self.timeline, now) for row in rows]
        async with self._write(principal) as tx:
            for order_id in due:
                await self._current_order(tx, principal, str(order_id))
            rows = await orders.live(tx, principal.actor_id, since)
            return [await orders.view(tx, row, self.timeline, now) for row in rows]

    async def cancel_order(
        self, principal: Principal, request: CancelOrderInput, surface: str = "mcp"
    ) -> CancelOrderResult:
        async with self._write(principal) as tx:
            retry = Retry(self.secrets, principal.actor_id, *intent(request), CancelOrderResult)
            if stored := await self._replayed(tx, principal, retry):
                return stored
            row = await self._current_order(tx, principal, request.order_id)
            await orders.cancel(tx, row, self.timeline, self.clock())
            row = await orders.order_row(tx, principal.actor_id, request.order_id)
            view = await orders.view(tx, row, self.timeline, self.clock())
            cancelled = await retry.save(tx, CancelOrderResult(order=view))
        self.feed.publish(principal.actor_id, view.order_id)
        return cancelled

    async def list_orders(self, principal: Principal, request: ListOrdersInput) -> ListOrdersResult:
        cursor = catalogue.Cursor(self.secrets, "orders", principal.actor_id)
        position = cursor.read(request.cursor)
        after = None
        if position:
            after = (datetime.fromisoformat(str(position[0])), uuid.UUID(str(position[1])))
        async with self.db.transaction(Role.ACTOR, principal.actor_id) as tx:
            found = await orders.summaries(
                tx, principal.actor_id, after, request.limit, request.scheduled
            )
            due = await orders.due_among(tx, [ident for _, _, ident in found], self.clock())
        if due:
            async with self._write(principal) as tx:
                for order_id in due:
                    await self._current_order(tx, principal, str(order_id))
                found = await orders.summaries(
                    tx, principal.actor_id, after, request.limit, request.scheduled
                )
            for order_id in due:
                self.feed.publish(principal.actor_id, str(order_id))
        page = found[: request.limit]
        next_cursor = None
        if len(found) > request.limit:
            next_cursor = cursor.write(page[-1][1].isoformat(), str(page[-1][2]))
        return ListOrdersResult(orders=[s for s, _, _ in page], next_cursor=next_cursor)

    async def _tracked(self, tx: AsyncConnection, row: Any) -> TrackOrderResult:
        return TrackOrderResult(
            order=await orders.view(tx, row, self.timeline, self.clock()),
            events=await orders.events_of(tx, row.id),
        )

    async def _current_order(self, tx: AsyncConnection, principal: Principal, order_id: str) -> Any:
        """The order after every due simulated step has been applied."""
        row = await orders.order_row(tx, principal.actor_id, order_id)
        if await orders.reconcile(tx, row, self.timeline, self.clock()):
            row = await orders.order_row(tx, principal.actor_id, order_id)
        return row
