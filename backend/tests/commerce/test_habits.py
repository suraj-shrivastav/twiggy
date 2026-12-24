from datetime import UTC, datetime, timedelta

from app.commerce import habits
from app.commerce.habits import Line
from app.core.contracts import Meal

LUNCH = datetime(2026, 12, 20, 7, 30, tzinfo=UTC)  # 13:00 in India
DINNER = datetime(2026, 12, 20, 14, 30, tzinfo=UTC)  # 20:00 in India


def line(order, at, dish="D1", name="Paneer Tikka", total=30_000, quantity=1):
    return Line(
        order_id=order,
        placed_at=at,
        total_paise=total,
        restaurant_name="Spice Hub",
        dish_id=dish,
        dish_name=name,
        quantity=quantity,
    )


def ids(dishes):
    return [d.dish_id for d in dishes]


def test_meal_times_follow_india_time():
    def at(hour, minute):
        return datetime(2026, 12, 20, hour, minute, tzinfo=UTC)

    assert habits.meal_at(at(23, 30)) is Meal.BREAKFAST  # 05:00
    assert habits.meal_at(at(5, 30)) is Meal.LUNCH  # 11:00
    assert habits.meal_at(at(10, 30)) is Meal.SNACK  # 16:00
    assert habits.meal_at(at(13, 30)) is Meal.DINNER  # 19:00
    assert habits.meal_at(at(23, 29)) is Meal.DINNER  # 04:59


def test_one_order_is_not_a_habit_but_is_the_last_order():
    (lunch,) = habits.calculate([line("a", LUNCH)]).meals
    assert lunch.usual == [] and lunch.usual_spend_paise is None
    assert ids(lunch.last) == ["D1"]


def test_the_usual_is_the_most_ordered_dish_of_that_meal():
    found = habits.calculate(
        [
            line("a", LUNCH, total=20_000),
            line("b", LUNCH + timedelta(days=1), total=30_000),
            line("c", LUNCH + timedelta(days=2), dish="D2", name="Dal", total=90_000),
            line("d", DINNER, dish="D3", name="Biryani"),
        ]
    )
    lunch = next(m for m in found.meals if m.meal is Meal.LUNCH)
    assert [(d.dish_id, d.times) for d in lunch.usual] == [("D1", 2)]
    assert ids(lunch.last) == ["D2"]
    assert lunch.usual_spend_paise == 30_000  # The median, so one feast does not move it.
    assert next(m for m in found.meals if m.meal is Meal.DINNER).usual == []
    assert found.orders_counted == 4


def test_the_usual_is_the_top_dish_and_what_is_repeated_with_it_in_the_usual_quantity():
    def order(name, day, *others):
        at = LUNCH + timedelta(days=day)
        return [line(name, at), *(line(name, at, dish=d, name=d, quantity=q) for d, q in others)]

    found = habits.calculate(
        [
            *order("a", 0, ("D2", 2)),
            *order("b", 1, ("D2", 2)),
            *order("c", 2, ("D2", 1), ("D3", 1)),  # D3 once: not part of the usual.
        ]
    )
    (lunch,) = found.meals
    assert [(d.dish_id, d.quantity) for d in lunch.usual] == [("D1", 1), ("D2", 2)]
    assert [(d.dish_id, d.quantity) for d in lunch.last] == [("D1", 1), ("D2", 1), ("D3", 1)]


def test_a_repeated_dish_never_ordered_with_the_top_dish_is_not_in_the_usual():
    lines = [line(n, LUNCH + timedelta(days=i)) for i, n in enumerate("abc")]
    lines += [
        line(n, LUNCH + timedelta(days=5 + i), dish="D9", name="Idli") for i, n in enumerate("de")
    ]
    assert ids(habits.calculate(lines).meals[0].usual) == ["D1"]


def test_the_count_of_a_dish_covers_every_meal_time():
    found = habits.calculate(
        [
            line("a", LUNCH),
            line("b", LUNCH + timedelta(days=1)),
            line("c", DINNER),
        ]
    )
    lunch = next(m for m in found.meals if m.meal is Meal.LUNCH)
    assert lunch.usual[0].times == 3  # Two lunches decide the usual; the dinner is counted too.
    assert next(m for m in found.meals if m.meal is Meal.DINNER).usual == []


def test_a_tie_goes_to_the_dish_ordered_latest():
    lines = [
        line("a", LUNCH),
        line("b", LUNCH + timedelta(days=1)),
        line("c", LUNCH + timedelta(days=2), dish="D2", name="Dal"),
        line("d", LUNCH + timedelta(days=3), dish="D2", name="Dal"),
    ]
    assert ids(habits.calculate(lines).meals[0].usual) == ["D2"]


def test_a_dish_counts_once_per_order_and_its_lines_add_up():
    (lunch,) = habits.calculate([line("a", LUNCH), line("a", LUNCH)]).meals
    assert lunch.usual == [] and lunch.last[0].quantity == 2


def test_no_orders_gives_empty_habits():
    found = habits.calculate([])
    assert found.orders_counted == 0 and found.meals == []
