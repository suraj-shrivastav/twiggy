"""What code, not the model, reads from the person's own words."""

import pytest

from app.genie.intent import (
    asks_for_change,
    budget_cap_paise,
    is_affirmative,
    stated_limits,
    stated_quantity,
    stated_step,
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


@pytest.mark.parametrize(
    ("words", "allergen"),
    [
        ("moongphali mat daalna", "peanut"),
        ("mujhe doodh se allergy hai", "dairy"),
        ("kaju ke bina order karo", "tree_nut"),
        ("bina anda wala mangwao", "egg"),
        ("jheenga nahi chahiye", "shellfish"),
        ("moongphali bilkul nahi", "peanut"),
        ("peanut wali koi cheez mat dena", "peanut"),
    ],
)
def test_hinglish_allergy(words, allergen):
    limits, unknown = stated_limits(words)
    assert limits.excluded_allergens == [allergen] and unknown is None


def test_every_allergen_in_a_negated_clause_is_excluded():
    limits, _ = stated_limits("moongphali aur kaju nahi")
    assert limits.excluded_allergens == ["peanut", "tree_nut"]


def test_a_negation_stays_in_its_clause():
    limits, _ = stated_limits("doodh chalega lekin moongphali nahi")
    assert limits.excluded_allergens == ["peanut"]


@pytest.mark.parametrize(
    ("words", "unknown"),
    [("mujhe baingan se allergy hai", "baingan"), ("nut nahi chahiye", "nut")],
)
def test_hinglish_unknown_allergy_asks(words, unknown):
    assert stated_limits(words)[1] == unknown


def test_hinglish_no_false_allergy():
    limits, unknown = stated_limits("mujhe biryani nahi chahiye")
    assert limits.excluded_allergens is None and unknown is None


def test_hinglish_diet_and_eta():
    assert stated_limits("shakahari khana")[0].diet == "veg"
    assert stated_limits("30 minute mein chahiye")[0].max_eta_minutes == 30


@pytest.mark.parametrize(
    ("words", "paise"),
    [
        ("300 ke andar", 30000),
        ("₹300 tak", 30000),
        ("300 rupaye se kam", 29999),
        ("30 minute ke andar", None),
    ],
)
def test_hinglish_budget(words, paise):
    assert budget_cap_paise(words) == paise


@pytest.mark.parametrize(
    ("words", "count"),
    [
        ("do plate momos", 2),
        ("teen plate biryani", 3),
        ("order kar do", None),
        ("300 ke andar kuch batao", None),
    ],
)
def test_hinglish_quantity(words, count):
    assert stated_quantity(words) == count


@pytest.mark.parametrize(
    "words", ["ek biryani mangwao", "order kar do", "paneer hata do", "cancel karo"]
)
def test_hinglish_change(words):
    assert asks_for_change(words)


@pytest.mark.parametrize("words", ["kuch accha batao", "order mat karna"])
def test_hinglish_read_only(words):
    assert not asks_for_change(words)


@pytest.mark.parametrize("words", ["haan", "Haan ji.", "haanji", "haan kar do!"])
def test_hinglish_approval(words):
    assert is_affirmative(words)


@pytest.mark.parametrize("words", ["haan ji lekin do plate", "haan ji?", "haan kar do kya?"])
def test_hinglish_approval_is_standalone(words):
    assert not is_affirmative(words)


@pytest.mark.parametrize(
    ("words", "step"),
    [
        ("add 2 more", 2),
        ("two more please", 2),
        ("one more", 1),
        ("add another one", 1),
        ("another", 1),
        ("+2", 2),
        ("plus 3", 3),
        ("increase it by 2", 2),
        ("increase the quantity", 1),
        ("ek aur", 1),
        ("do aur kar do", 2),
        ("one less", -1),
        ("reduce by 2", -2),
        ("2 fewer", -2),
        ("ek kam kar do", -1),
        ("make it two", None),  # A total, not a step.
        ("order two biryanis", None),
        ("more spicy please", None),
        ("anything more under ₹300", None),
        ("add 2 more and then one less", None),  # Two steps: ask.
        ("remove the dosa", None),
    ],
)
def test_a_step_up_or_down_is_read_from_the_words(words, step):
    assert stated_step(words) == step
