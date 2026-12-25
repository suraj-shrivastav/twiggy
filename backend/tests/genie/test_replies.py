"""The sentences the code writes itself, in the language the person writes in."""

import string
from datetime import datetime, timedelta, timezone

import pytest

from app.core.contracts import Cart, Constraints
from app.genie.replies import LANGUAGES, LINES, noted_line, review_line, said_time, say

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
    for key in ("ask_time", "unknown_allergy"):
        assert all(say(key, language, food="x").endswith("?") for language in LANGUAGES)


def test_genie_writes_english_or_roman_hinglish_only() -> None:
    # Hindi in any script is answered in Roman letters, which every screen and the voice read.
    assert LANGUAGES == ("en", "hinglish")
    assert all(text.isascii() or "₹" in text for line in LINES.values() for text in line.values())


def test_the_time_question_says_what_is_needed_whichever_part_is_missing() -> None:
    assert "morning or evening" in say("ask_time") and "day" in say("ask_time")
    assert "subah ya shaam" in say("ask_time", "hinglish")


def test_a_noted_time_is_a_fact_and_not_a_promise_to_order() -> None:
    said = noted_line(Constraints(), None, AT)
    assert said == f"Noted: order time {said_time(AT)}."
    assert noted_line(Constraints(), None, AT, "hinglish") == (
        f"Note kar liya: order ka time {said_time(AT)}."
    )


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
    assert noted_line(limits, budget, AT, "hinglish") == (
        "Note kar liya: peanut nahi, tree nut nahi, sirf veg, total ₹300 se kam, "
        "30 minute ke andar, order ka time Friday 25 December, 8:00 pm."
    )
    assert noted_line(Constraints(), None, None, "hinglish") is None


def test_the_review_line_names_every_dish_its_count_and_the_total() -> None:
    one = cart(("Dal Makhani", 1), total=22_800)
    three = cart(("Masala Dosa (Large)", 2), ("Rasmalai", 1), ("Idli Sambar", 3), total=45_650)

    assert review_line(one) == (
        'Your order is 1 Dal Makhani, total ₹228. Say "confirm" or tap Approve to place it.'
    )
    assert review_line(three) == (
        "Your order is 2 Masala Dosa (Large), 1 Rasmalai and 3 Idli Sambar, total ₹456.50. "
        'Say "confirm" or tap Approve to place it.'
    )
    assert review_line(one, AT) == (
        "Your order is 1 Dal Makhani, total ₹228, to be placed on Friday 25 December, 8:00 pm. "
        'Say "confirm" or tap Approve to schedule it.'
    )
    assert review_line(three, None, "hinglish") == (
        "Aapka order hai 2 Masala Dosa (Large), 1 Rasmalai aur 3 Idli Sambar, total ₹456.50. "
        'Place karne ke liye "confirm" boliye ya Approve dabaiye.'
    )


def test_what_is_remembered_is_said_back_in_the_persons_language() -> None:
    said = noted_line(Constraints(), None, likes=["paneer"], dislikes=["mushroom"])
    assert said == (
        "Noted: I will remember you like paneer, I will remember you do not like mushroom."
    )
    assert noted_line(Constraints(), None, None, "hinglish", dislikes=["mushroom"]) == (
        "Note kar liya: yaad rahega ki aapko mushroom pasand nahi."
    )
