"""How a person's memory reaches one turn. It informs suggestions and never removes one."""

from typing import Any

from app.core.contracts import DishHabit, MealHabit, Memory, PreferenceKind


def _terms(memory: Memory, kind: PreferenceKind) -> list[str]:
    return [p.term for p in memory.preferences if p.kind is kind]


def _order(dishes: list[DishHabit]) -> dict[str, Any]:
    """Names only, never dish IDs: each dish must be found again in today's catalogue."""
    return {
        "restaurant_name": dishes[0].restaurant_name,
        "dishes": [{"dish_name": d.name, "quantity": d.quantity} for d in dishes],
    }


def habit_now(memory: Memory) -> MealHabit | None:
    """What the person ordered before at this time of day."""
    return next((m for m in memory.habits.meals if m.meal is memory.meal_now), None)


def for_model(memory: Memory) -> dict[str, Any]:
    told: dict[str, Any] = {"meal_now": memory.meal_now.value}
    habit = habit_now(memory)
    if habit:
        if habit.usual:
            told["usual"] = _order(habit.usual)
        else:
            told["last_order"] = _order(habit.last)
        if habit.usual_spend_paise:
            told["usual_spend_paise"] = habit.usual_spend_paise
    if likes := _terms(memory, PreferenceKind.LIKE):
        told["likes"] = likes
    if dislikes := _terms(memory, PreferenceKind.DISLIKE):
        told["dislikes"] = dislikes
    return told


def reason(memory: Memory | None, dish_id: str, liked: str | None) -> tuple[str, dict[str, Any]]:
    """The line on a card and its values. Only what the database confirms is said."""
    if memory is None:
        return "why_match", {}
    usual = (d for m in memory.habits.meals for d in m.usual)
    times = max((d.times for d in usual if d.dish_id == dish_id), default=0)
    if times:
        return "why_usual", {"times": times}
    if liked and liked.strip().lower() in _terms(memory, PreferenceKind.LIKE):
        return "why_like", {"term": liked.strip().lower()}
    return "why_match", {}
