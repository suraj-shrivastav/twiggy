"""The sentences the code writes itself, in the language the person writes in."""

import string
from datetime import datetime, timedelta, timezone
from typing import get_args

import pytest

from app.connectors.weather import Condition
from app.core.contracts import Cart, Constraints, Meal
from app.genie.replies import LANGUAGES, LINES, celsius, noted_line, review_line, say

IST = timezone(timedelta(hours=5, minutes=30))
AT = datetime(2026, 12, 25, 20, 0, tzinfo=IST)


def fields(line: str) -> set[str]:
    return {name for _, name, _, _ in string.Formatter().parse(line) if name}


def cart(*items: tuple[str, int], total: int) -> Cart:
    return Cart.model_validate(
        {
            "cart_id": "c1",
            "cart_version": 2,
            "restaurant_id": "R001",
            "items": [
                {
                    "dish_id": f"D{n}",
                    "name": name,
                    "quantity": quantity,
                    "unit_price_paise": 100,
                    "line_total_paise": 100 * quantity,
                }
                for n, (name, quantity) in enumerate(items)
            ],
            "subtotal_paise": total,
            "fees_paise": 0,
            "total_paise": total,
            "eta_minutes": 30,
            "constraints": {},
            "max_total_paise": 500_000,
            "blockers": [],
        }
    )


@pytest.mark.parametrize("key", sorted(LINES))
def test_every_line_exists_in_each_language_with_the_same_values(key) -> None:
    line = LINES[key]
    assert set(line) == set(LANGUAGES)
    assert all(line[language].strip() for language in LANGUAGES)
    assert len({frozenset(fields(line[language])) for language in LANGUAGES}) == 1


def test_a_question_stays_a_question_in_each_language() -> None:
    # The answer to a question asked by code is read together with what came before.
    for key in ("unknown_allergy", "ask_what", "ask_which"):
        assert all(say(key, language, food="x").endswith("?") for language in LANGUAGES)


def test_genie_writes_english_or_roman_hinglish_only() -> None:
    # Hindi in any script is answered in Roman letters, which every screen and the voice read.
    assert LANGUAGES == ("en", "hinglish")
    assert all(text.isascii() or "₹" in text for line in LINES.values() for text in line.values())


def test_a_cap_that_chat_cannot_lift_is_said_with_the_way_to_change_it() -> None:
    assert say("cap_stays", amount="₹249.99") == (
        "Your order cap is ₹249.99. To change it, tell me the new amount or set it under "
        "Manage draft."
    )


def test_the_limits_are_said_back_in_the_persons_language() -> None:
    limits = Constraints(diet="veg", excluded_allergens=["peanut", "tree_nut"], max_eta_minutes=30)
    budget = (30_000, True)

    assert noted_line(limits, budget) == (
        "Noted: no peanut, no tree nut, veg only, total under ₹300, within 30 minutes."
    )
    assert noted_line(limits, budget, "hinglish") == (
        "Note kar liya: peanut nahi, tree nut nahi, sirf veg, total ₹300 se kam, "
        "30 minute ke andar."
    )
    assert noted_line(Constraints(), None, "hinglish") is None


def test_the_review_line_names_every_dish_its_count_and_the_total() -> None:
    one = cart(("Dal Makhani", 1), total=22_800)
    three = cart(("Masala Dosa (Large)", 2), ("Rasmalai", 1), ("Idli Sambar", 3), total=45_650)

    assert review_line(one) == (
        "Your order is 1 Dal Makhani, total ₹228, to be placed now. "
        'Say "confirm" or press Confirm order in your cart.'
    )
    assert review_line(three) == (
        "Your order is 2 Masala Dosa (Large), 1 Rasmalai and 3 Idli Sambar, total "
        "₹456.50, to be placed now. "
        'Say "confirm" or press Confirm order in your cart.'
    )
    assert review_line(one, AT) == (
        "Your order is 1 Dal Makhani, total ₹228, to be placed on Friday 25 December, 8:00 pm. "
        'Say "confirm" or press Schedule order in your cart.'
    )
    assert review_line(three, None, "hinglish") == (
        "Aapka order hai 2 Masala Dosa (Large), 1 Rasmalai aur 3 Idli Sambar, total "
        '₹456.50, abhi place hoga. Place karne ke liye "confirm" boliye ya cart mein '
        "Confirm order dabaiye."
    )
    assert review_line(one, AT, "hinglish") == (
        "Aapka order hai 1 Dal Makhani, total ₹228, Friday 25 December, 8:00 pm ko place hoga. "
        'Schedule karne ke liye "confirm" boliye ya cart mein Schedule order dabaiye.'
    )


def test_what_is_remembered_is_said_back_in_the_persons_language() -> None:
    said = noted_line(Constraints(), None, likes=["paneer"], dislikes=["mushroom"])
    assert said == (
        "Noted: I will remember you like paneer, I will remember you do not like mushroom."
    )
    assert noted_line(Constraints(), None, "hinglish", dislikes=["mushroom"]) == (
        "Note kar liya: yaad rahega ki aapko mushroom pasand nahi."
    )


def test_a_card_can_say_every_weather_condition_and_every_meal_time() -> None:
    weather = {"city": "Pune", "temperature": celsius(22.4)}
    assert say("why_weather_rain", **weather) == "Raining in Pune, 22°C."
    assert say("why_weather_hot", "hinglish", **weather) == "Pune mein garmi hai, 22°C."
    for language in LANGUAGES:
        said = [say(f"why_weather_{c}", language, **weather) for c in get_args(Condition)]
        assert len(set(said)) == 7 and all("Pune" in line and "22°C" in line for line in said)
        assert len({say("why_time", language, meal=meal.value) for meal in Meal}) == len(Meal)
    assert say("why_time", meal="breakfast") == "It is breakfast time."
    assert say("why_time", "hinglish", meal="snack") == "Abhi snack ka time hai."


def test_a_temperature_is_said_in_whole_degrees() -> None:
    assert [celsius(t) for t in (22.4, 22.6, 30.0, -0.4, -3.5)] == [
        "22°C",
        "23°C",
        "30°C",
        "0°C",
        "-4°C",
    ]
