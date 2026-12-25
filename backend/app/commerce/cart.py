"""The one personal single-restaurant draft. Every write happens under the commerce gate."""

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.commerce import data
from app.commerce.eligibility import Rules, is_wider_diet, stricter_diet, violations
from app.commerce.policy import normalize_allergens
from app.commerce.profile import ensure_personal_cart
from app.core.contracts import (
    MAX_QUANTITY,
    Allergen,
    Cart,
    CartLine,
    City,
    Constraints,
    Diet,
    ErrorCode,
)
from app.core.errors import DomainError


@dataclass(frozen=True)
class Draft:
    """The stored draft: what was bound to this order, on top of the profile."""

    cart_id: uuid.UUID
    membership_id: uuid.UUID
    version: int
    restaurant_id: str | None
    max_total_paise: int | None
    diet: Diet | None
    excluded: frozenset[Allergen]
    max_eta_minutes: int | None
    lines: dict[str, int]

    def rules(self, customer: data.Customer) -> Rules:
        diet = stricter_diet(customer.diet, self.diet) if self.diet else customer.diet
        return Rules(diet, customer.allergens | self.excluded)

    def cap(self, customer: data.Customer) -> int:
        return customer.budget_paise if self.max_total_paise is None else self.max_total_paise


async def find_draft(
    tx: AsyncConnection, actor: uuid.UUID, cart_id: str | None = None
) -> Draft | None:
    """The active personal draft. A stale own ID conflicts; a foreign ID looks unknown.

    One statement, so a read without the gate still sees one consistent draft.
    """
    row = (
        await tx.execute(
            text(
                "SELECT c.id, m.id AS membership_id, c.version, c.restaurant_id, "
                "c.max_total_paise, m.draft_diet, m.excluded_allergens, m.max_eta_minutes, "
                "(SELECT json_object_agg(i.dish_id, i.quantity ORDER BY i.dish_id) "
                " FROM twiggy.cart_items i WHERE i.membership_id = m.id) AS lines "
                "FROM twiggy.carts c JOIN twiggy.cart_memberships m ON m.cart_id = c.id "
                "AND m.actor_id = c.owner_id AND m.ended_at IS NULL "
                "WHERE c.owner_id = :a AND c.kind = 'personal' AND c.state = 'active'"
            ),
            {"a": actor},
        )
    ).first()
    if row is None:
        return None
    if cart_id is not None and cart_id != str(row.id):
        await _refuse_other_cart(tx, actor, cart_id)
    return Draft(
        cart_id=row.id,
        membership_id=row.membership_id,
        version=row.version,
        restaurant_id=row.restaurant_id,
        max_total_paise=row.max_total_paise,
        diet=Diet(row.draft_diet) if row.draft_diet else None,
        excluded=frozenset(Allergen(a) for a in row.excluded_allergens),
        max_eta_minutes=row.max_eta_minutes,
        lines=row.lines or {},
    )


async def load_draft(tx: AsyncConnection, actor: uuid.UUID, cart_id: str | None = None) -> Draft:
    """The draft, created empty if there is none. Requires the gate."""
    draft = await find_draft(tx, actor, cart_id)
    if draft is None:
        await ensure_personal_cart(tx, actor)
        return await load_draft(tx, actor, cart_id)
    return draft


async def _refuse_other_cart(tx: AsyncConnection, actor: uuid.UUID, cart_id: str) -> None:
    try:
        wanted = uuid.UUID(cart_id)
    except ValueError:
        raise DomainError(ErrorCode.NOT_FOUND) from None
    owned = await tx.execute(
        text("SELECT 1 FROM twiggy.carts WHERE id = :c AND owner_id = :a"),
        {"c": wanted, "a": actor},
    )
    raise DomainError(ErrorCode.CART_CONFLICT if owned.first() else ErrorCode.NOT_FOUND)


@dataclass(frozen=True)
class Quote:
    """The draft priced and checked against current facts."""

    cart: Cart
    rows: dict[str, Any]
    restaurant: Any
    rules: Rules


async def quote(
    tx: AsyncConnection,
    customer: data.Customer,
    draft: Draft,
    now: datetime,
    known: data.Known | None = None,
) -> Quote:
    known = known or data.Known()
    rows = await known.dish_rows(tx, list(draft.lines))
    rules = draft.rules(customer)
    restaurant = None
    lines: list[CartLine] = []
    blockers: set[ErrorCode] = set()
    etas: list[int | None] = []
    if draft.restaurant_id:
        restaurant = await known.restaurant(tx, draft.restaurant_id)
    if draft.lines and restaurant:
        point = await known.point(tx, customer, City(restaurant.city))
        if not data.open_now(restaurant, now):
            blockers.add(ErrorCode.RESTAURANT_CLOSED)
        if restaurant.city != customer.city.value:
            blockers.add(ErrorCode.RESTAURANT_CLOSED)
        for dish_id, quantity in sorted(draft.lines.items()):
            row = rows[dish_id]
            blockers.update(violations(data.facts(row), rules))
            etas.append(data.dish_eta(row, restaurant, point))
            lines.append(
                CartLine(
                    dish_id=dish_id,
                    name=row.name,
                    quantity=quantity,
                    unit_price_paise=row.price_paise,
                    line_total_paise=row.price_paise * quantity,
                )
            )
    eta = None if not etas or None in etas else max(e for e in etas if e is not None)
    subtotal = sum(line.line_total_paise for line in lines)
    cap = draft.cap(customer)
    if lines and draft.max_eta_minutes is not None and (eta is None or eta > draft.max_eta_minutes):
        blockers.add(ErrorCode.ETA_EXCEEDED)
    if subtotal > cap:
        blockers.add(ErrorCode.BUDGET_EXCEEDED)
    cart = Cart(
        cart_id=str(draft.cart_id),
        cart_version=draft.version,
        restaurant_id=draft.restaurant_id,
        items=lines,
        subtotal_paise=subtotal,
        fees_paise=0,
        total_paise=subtotal,
        eta_minutes=eta,
        constraints=Constraints(
            diet=rules.diet,
            excluded_allergens=sorted(rules.excluded),
            max_eta_minutes=draft.max_eta_minutes,
            max_total_paise=cap,
        ),
        max_total_paise=cap,
        blockers=sorted(blockers),
    )
    return Quote(cart, rows, restaurant, rules)


def tighten(customer: data.Customer, draft: Draft, asked: Constraints | None) -> dict[str, Any]:
    """Merge requested constraints. Omitted fields keep prior bounds; widening is refused."""
    changes: dict[str, Any] = {}
    if asked is None:
        return changes
    bound = draft.rules(customer)
    if asked.diet is not None:
        if asked.diet != bound.diet and is_wider_diet(asked.diet, bound.diet):
            raise DomainError(ErrorCode.CONSTRAINT_WEAKENING, field="diet")
        if asked.diet != draft.diet:
            changes["diet"] = asked.diet
    extra = frozenset(normalize_allergens(asked.excluded_allergens or [], "excluded_allergens"))
    if extra - draft.excluded:
        changes["excluded"] = draft.excluded | extra
    if asked.max_eta_minutes is not None and asked.max_eta_minutes != draft.max_eta_minutes:
        if draft.max_eta_minutes is not None and asked.max_eta_minutes > draft.max_eta_minutes:
            raise DomainError(ErrorCode.CONSTRAINT_WEAKENING, field="max_eta_minutes")
        changes["max_eta_minutes"] = asked.max_eta_minutes
    if asked.max_total_paise is not None and asked.max_total_paise != draft.max_total_paise:
        if asked.max_total_paise > draft.cap(customer):
            raise DomainError(ErrorCode.CONSTRAINT_WEAKENING, field="max_total_paise")
        changes["max_total_paise"] = asked.max_total_paise
    return changes


def _with(draft: Draft, **changes: Any) -> Draft:
    return Draft(**(draft.__dict__ | changes))


async def apply(
    tx: AsyncConnection,
    customer: data.Customer,
    draft: Draft,
    lines: dict[str, int],
    constraint_changes: dict[str, Any],
    replace_cart: bool,
    now: datetime,
    cap_source: str = "tightened",
    validate: bool = True,
    known: data.Known | None = None,
) -> Cart:
    """Validate the resulting draft, then persist it, or change nothing.

    `known` holds the catalogue rows the caller has read in this transaction.
    """
    if any(q > MAX_QUANTITY for q in lines.values()):
        raise DomainError(ErrorCode.INVALID_ARGUMENT, field="quantity")
    known = known or data.Known()
    rows = await known.dish_rows(tx, list(lines))
    if len(rows) != len(lines):
        raise DomainError(ErrorCode.NOT_FOUND)
    restaurants = {row.restaurant_id for row in rows.values()}
    current = draft.restaurant_id if draft.lines else None
    foreign = restaurants - {current} if current else set(list(restaurants)[1:])
    if foreign:
        if not (replace_cart and len(restaurants) == 1):
            raise DomainError(
                ErrorCode.CART_RESTAURANT_CONFLICT,
                current_restaurant_id=current or sorted(restaurants)[0],
                requested_restaurant_id=sorted(foreign)[0],
            )
    restaurant_id = next(iter(restaurants)) if restaurants else None
    after = _with(draft, lines=lines, restaurant_id=restaurant_id, **constraint_changes)

    if validate:
        await _check(tx, customer, draft, after, bool(constraint_changes), now, known)
    if after == draft:
        return (await quote(tx, customer, draft, now, known)).cart
    return await _persist(tx, customer, after, constraint_changes, cap_source, now, known)


async def _check(
    tx: AsyncConnection,
    customer: data.Customer,
    before: Draft,
    after: Draft,
    constraints_supplied: bool,
    now: datetime,
    known: data.Known,
) -> None:
    """Removing or reducing is always allowed. Anything new or larger must be eligible."""
    grown = {d for d, q in after.lines.items() if q > before.lines.get(d, 0)}
    checked = set(after.lines) if constraints_supplied else grown
    if not checked:
        return
    result = await quote(tx, customer, after, now, known)
    for dish_id in sorted(checked):
        found = violations(data.facts(result.rows[dish_id]), result.rules)
        if found:
            raise DomainError(found[0])
    for code in (ErrorCode.RESTAURANT_CLOSED, ErrorCode.ETA_EXCEEDED):
        if code in result.cart.blockers:
            raise DomainError(code)
    total, cap = result.cart.total_paise, result.cart.max_total_paise
    if total > cap:
        previous = (await quote(tx, customer, before, now, known)).cart
        if total - cap > max(previous.total_paise - previous.max_total_paise, 0):
            raise DomainError(
                ErrorCode.BUDGET_EXCEEDED, max_total_paise=cap, proposed_total_paise=total
            )


async def invalidate_confirmations(tx: AsyncConnection, cart_id: uuid.UUID) -> None:
    await tx.execute(
        text(
            "UPDATE twiggy.order_confirmations SET state = 'invalidated' "
            "WHERE cart_id = :c AND state IN ('pending','challenged')"
        ),
        {"c": cart_id},
    )


async def _persist(
    tx: AsyncConnection,
    customer: data.Customer,
    draft: Draft,
    constraint_changes: dict[str, Any],
    cap_source: str,
    now: datetime,
    known: data.Known,
) -> Cart:
    # One statement: the old lines go, the draft's rules are saved, a review of the old
    # cart stops counting, and the cart takes its next version.
    version = (
        await tx.execute(
            text(
                "WITH gone AS ("
                "  DELETE FROM twiggy.cart_items WHERE membership_id = :m), "
                "member AS ("
                "  UPDATE twiggy.cart_memberships SET draft_diet = :diet, "
                "  excluded_allergens = :excluded, max_eta_minutes = :eta WHERE id = :m), "
                "stale AS ("
                "  UPDATE twiggy.order_confirmations SET state = 'invalidated' "
                "  WHERE cart_id = :c AND state IN ('pending','challenged')) "
                "UPDATE twiggy.carts SET restaurant_id = :r, version = version + 1, "
                "max_total_paise = :cap, updated_at = now(), "
                "cap_source = CASE WHEN :cap_changed THEN :source ELSE cap_source END "
                "WHERE id = :c RETURNING version"
            ),
            {
                "m": draft.membership_id,
                "diet": draft.diet.value if draft.diet else None,
                "excluded": sorted(a.value for a in draft.excluded),
                "eta": draft.max_eta_minutes,
                "r": draft.restaurant_id,
                "cap": draft.max_total_paise,
                "cap_changed": "max_total_paise" in constraint_changes,
                "source": cap_source,
                "c": draft.cart_id,
            },
        )
    ).scalar_one()
    if draft.lines:  # All lines in one batch.
        await tx.execute(
            text(
                "INSERT INTO twiggy.cart_items "
                "(cart_id, membership_id, restaurant_id, dish_id, quantity) "
                "VALUES (:c, :m, :r, :d, :q)"
            ),
            [
                {
                    "c": draft.cart_id,
                    "m": draft.membership_id,
                    "r": draft.restaurant_id,
                    "d": dish_id,
                    "q": quantity,
                }
                for dish_id, quantity in sorted(draft.lines.items())
            ],
        )
    return (await quote(tx, customer, _with(draft, version=version), now, known)).cart


async def start_fresh(tx: AsyncConnection, actor: uuid.UUID, draft: Draft) -> None:
    """End this draft and open an empty one that has only the profile's rules."""
    await invalidate_confirmations(tx, draft.cart_id)
    await tx.execute(
        text(
            "UPDATE twiggy.carts SET state = 'discarded', closed_at = now(), updated_at = now() "
            "WHERE id = :c"
        ),
        {"c": draft.cart_id},
    )
    await ensure_personal_cart(tx, actor)
