"""What a person's placed orders say about them. Calculated when read, never stored."""

import uuid
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from statistics import median_low
from zoneinfo import ZoneInfo

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.core.contracts import DishHabit, Habits, Meal, MealHabit

INDIA = ZoneInfo("Asia/Kolkata")
REPEATS = 2  # Fewer orders than this is not a habit.
ORDERS_READ = 200


@dataclass(frozen=True)
class Line:
    order_id: str
    placed_at: datetime
    total_paise: int
    restaurant_name: str
    dish_id: str
    dish_name: str
    quantity: int


def meal_at(at: datetime) -> Meal:
    hour = at.astimezone(INDIA).hour
    if 5 <= hour < 11:
        return Meal.BREAKFAST
    if 11 <= hour < 16:
        return Meal.LUNCH
    if 16 <= hour < 19:
        return Meal.SNACK
    return Meal.DINNER


def calculate(lines: Sequence[Line]) -> Habits:
    orders: dict[str, list[Line]] = defaultdict(list)
    for one in sorted(lines, key=lambda x: x.placed_at, reverse=True):  # Newest first.
        orders[one.order_id].append(one)
    by_meal: dict[Meal, list[list[Line]]] = defaultdict(list)
    ever: Counter[str] = Counter()  # Orders that held the dish, at any time of day.
    for items in orders.values():
        by_meal[meal_at(items[0].placed_at)].append(items)
        ever.update({x.dish_id for x in items})
    return Habits(
        orders_counted=len(orders),
        meals=[_meal(meal, by_meal[meal], ever) for meal in Meal if meal in by_meal],
    )


def _held(items: list[Line]) -> dict[str, int]:
    """Dish to quantity in one order, in the order of its lines."""
    held: dict[str, int] = {}
    for one in items:
        held[one.dish_id] = held.get(one.dish_id, 0) + one.quantity
    return held


def _meal(meal: Meal, orders: list[list[Line]], ever: Counter[str]) -> MealHabit:
    """`orders` is newest first, so every "first of equals" below is the latest."""
    baskets = [_held(items) for items in orders]
    times = Counter(dish_id for held in baskets for dish_id in held)  # Decides the usual.
    newest: dict[str, Line] = {}
    for items in orders:
        for one in items:
            newest.setdefault(one.dish_id, one)

    def habit(dish_id: str, quantity: int) -> DishHabit:
        one = newest[dish_id]
        return DishHabit(
            dish_id=dish_id,
            name=one.dish_name,
            restaurant_name=one.restaurant_name,
            quantity=quantity,
            times=ever[dish_id],  # What is said: "ordered N times" has no meal in it.
        )

    most = max(newest, key=lambda dish_id: times[dish_id])
    usual: list[DishHabit] = []
    if times[most] >= REPEATS:
        # An order is from one restaurant, so what was ordered with the top dish is too.
        with_it = [held for held in baskets if most in held]
        together = Counter(dish_id for held in with_it for dish_id in held)
        usual = [
            # The quantity ordered most often.
            habit(
                dish_id, Counter(h[dish_id] for h in with_it if dish_id in h).most_common(1)[0][0]
            )
            for dish_id in sorted(together, key=lambda x: -together[x])
            if together[dish_id] >= REPEATS
        ]
    return MealHabit(
        meal=meal,
        orders=len(orders),
        usual=usual,
        last=[habit(dish_id, amount) for dish_id, amount in baskets[0].items()],
        usual_spend_paise=(
            median_low(x[0].total_paise for x in orders) if len(orders) >= REPEATS else None
        ),
    )


_PLACED = text(
    "WITH recent AS ("
    "SELECT id, restaurant_id, placed_at FROM twiggy.orders "
    "WHERE owner_id = :a AND placed_at IS NOT NULL "
    "AND status NOT IN ('CANCELLED','ACTION_REQUIRED') "
    "ORDER BY placed_at DESC LIMIT :most) "
    "SELECT o.id AS order_id, o.placed_at, rv.total_paise, r.name AS restaurant_name, "
    "i.dish_id, i.dish_name, i.quantity "
    "FROM recent o "
    "JOIN twiggy.restaurants r ON r.id = o.restaurant_id AND r.city = :city "
    "JOIN LATERAL (SELECT revision, total_paise FROM twiggy.order_revisions "
    "WHERE order_id = o.id ORDER BY revision DESC LIMIT 1) rv ON true "
    "JOIN twiggy.order_items i ON i.order_id = o.id AND i.revision = rv.revision "
    "ORDER BY o.placed_at DESC, o.id, i.line_no"
)


async def load(tx: AsyncConnection, actor: uuid.UUID, city: str) -> list[Line]:
    rows = await tx.execute(_PLACED, {"a": actor, "city": city, "most": ORDERS_READ})
    return [Line(**{**r._mapping, "order_id": str(r.order_id)}) for r in rows]
