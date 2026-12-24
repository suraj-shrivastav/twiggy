"""What code, not the model, reads from the person's own words."""

import pytest

from app.genie.intent import (
    asks_for_change,
    budget_cap_paise,
    is_affirmative,
    stated_limits,
    stated_quantity,
)


@pytest.mark.parametrize(
    "text", ["yes", "  Yes! ", "CONFIRM.", "place the order", "Place the order!!", "haan"]
)
def test_an_exact_affirmative(text: str) -> None:
    assert is_affirmative(text)


@pytest.mark.parametrize(
    "text",
    [
        "yes, but make it two",
        "yes please",
        "ok",
        "don't confirm",
        "confirm?",
        "yes yes",
        '"yes"',
        "",
    ],
)
def test_anything_else_is_not_approval(text: str) -> None:
    assert not is_affirmative(text)


@pytest.mark.parametrize(
    ("text", "paise"),
    [
        ("something spicy under ₹800", 79999),
        ("below Rs. 800 please", 79999),
        ("less than 800 rupees", 79999),
        ("lunch within ₹800", 80000),
        ("up to INR 1,200", 120000),
        ("budget is 500 rs", 50000),
        ("max ₹350.50", 35050),
        ("a dessert under 150", 14999),
        ("something spicy under 300 that arrives in 30 minutes", 29999),
        ("arrives in under 30 minutes", None),
        ("800 se kam ₹", None),
        ("under 30 minutes", None),
        ("two biryanis", None),
        ("under ₹800 or under ₹500", None),  # Two amounts: ask.
        ("not under ₹800", None),
        ('the menu says "under ₹900"', None),
    ],
)
def test_a_cap_comes_only_from_an_unambiguous_typed_amount(text: str, paise: int | None) -> None:
    assert budget_cap_paise(text) == paise


@pytest.mark.parametrize(
    ("text", "quantity"),
    [
        ("make it two", 2),
        ("make that 3 please", 3),
        ("I want 4 of those", 4),
        ("add one paneer tikka", 1),
        ("under ₹300 in 30 minutes", None),
        ("one or two", None),
        ("order 10 paneer biryanis for the office", 10),
        ("chicken biryani for two", None),  # People, not portions: ask.
        ("something nice", None),
        ("order the first one", None),
        ("add another one", None),
        ("add 2 more", None),
        ("make it one", 1),
    ],
)
def test_a_quantity_is_read_from_the_words(text: str, quantity: int | None) -> None:
    assert stated_quantity(text) == quantity


@pytest.mark.parametrize(
    ("text", "allergens", "diet", "eta"),
    [
        ("no peanuts please", ["peanut"], None, None),
        ("I am allergic to soy and eggs.", ["egg", "soy"], None, None),
        ("jain food, gluten free", ["gluten"], "jain", None),
        ("a vegetarian dinner without dairy under 350", ["dairy"], "veg", None),
        ("non veg, no onion", [], None, None),
        ("that arrives in 30 minutes", [], None, 30),
    ],
)
def test_stated_limits(text: str, allergens: list[str], diet: str | None, eta: int | None) -> None:
    limits, unknown = stated_limits(text)
    assert unknown is None
    assert (limits.excluded_allergens or []) == allergens
    assert (limits.diet, limits.max_eta_minutes) == (diet, eta)


@pytest.mark.parametrize(
    ("text", "word"),
    [("I am allergic to xyz", "xyz"), ("no nuts", "nuts"), ("I have a sesame allergy", "sesame")],
)
def test_an_unrecognized_allergy_is_reported(text: str, word: str) -> None:
    assert stated_limits(text)[1] == word


@pytest.mark.parametrize(
    ("text", "asks"),
    [
        ("order one of those", True),
        ("I want prawn curry", True),
        ("make it two", True),
        ("suggest something spicy", False),
        ("what can I get under ₹300?", False),
        ("something nice", False),
    ],
)
def test_only_an_order_or_edit_asks_for_a_change(text: str, asks: bool) -> None:
    assert asks_for_change(text) is asks


@pytest.mark.parametrize(
    ("text", "count"),
    [
        ("chicken biryani for two", 2),
        ("dinner for 4 people under 800", 4),
        ("order 10 paneer biryanis for the office", 10),
        ("something for 30 minutes from now", None),
        ("a dessert under 150", None),
        ("food for two or for three", None),
    ],
)
def test_portions_are_an_item_count_or_the_people_it_is_for(text: str, count: int | None) -> None:
    from app.genie.intent import portions

    assert portions(text) == count
