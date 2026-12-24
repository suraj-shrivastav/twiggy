from app.core.contracts import (
    DishHabit,
    Habits,
    Meal,
    MealHabit,
    Memory,
    Preference,
    PreferenceKind,
)
from app.genie import taste

USUAL = [
    DishHabit(dish_id="D2", name="Dal Makhani", restaurant_name="Spice Hub", quantity=1, times=3),
    DishHabit(dish_id="D3", name="Butter Roti", restaurant_name="Spice Hub", quantity=2, times=2),
]
LAST = [DishHabit(dish_id="D9", name="Idli", restaurant_name="Tiffin", quantity=1, times=1)]
SAID = [
    Preference(term="mushroom", kind=PreferenceKind.DISLIKE),
    Preference(term="paneer", kind=PreferenceKind.LIKE),
]


def memory(usual=USUAL, preferences=SAID, now=Meal.LUNCH):
    lunch = MealHabit(
        meal=Meal.LUNCH,
        orders=3,
        usual=usual,
        last=LAST,
        usual_spend_paise=30_000 if usual else None,
    )
    return Memory(
        meal_now=now, habits=Habits(orders_counted=3, meals=[lunch]), preferences=list(preferences)
    )


def test_the_model_is_told_the_usual_order_of_this_meal_time_by_name_only():
    assert taste.for_model(memory()) == {
        "meal_now": "lunch",
        "usual": {
            "restaurant_name": "Spice Hub",
            "dishes": [
                {"dish_name": "Dal Makhani", "quantity": 1},
                {"dish_name": "Butter Roti", "quantity": 2},
            ],
        },
        "usual_spend_paise": 30_000,
        "likes": ["paneer"],
        "dislikes": ["mushroom"],
    }


def test_without_a_repeat_the_model_is_told_the_last_order():
    assert taste.for_model(memory(usual=[], preferences=[])) == {
        "meal_now": "lunch",
        "last_order": {
            "restaurant_name": "Tiffin",
            "dishes": [{"dish_name": "Idli", "quantity": 1}],
        },
    }


def test_at_a_meal_time_without_orders_the_model_is_told_no_habit():
    assert taste.for_model(memory(preferences=[], now=Meal.DINNER)) == {"meal_now": "dinner"}


def test_the_reason_is_only_what_code_can_check():
    assert taste.reason(memory(), "D2", None) == ("why_usual", {"times": 3})
    assert taste.reason(memory(), "D3", None) == ("why_usual", {"times": 2})
    assert taste.reason(memory(), "D5", "paneer") == ("why_like", {"term": "paneer"})
    assert taste.reason(memory(), "D5", "truffle") == ("why_match", {})  # Not a saved like.
    assert taste.reason(memory(), "D5", "mushroom") == ("why_match", {})  # A dislike.
    assert taste.reason(None, "D2", "paneer") == ("why_match", {})
