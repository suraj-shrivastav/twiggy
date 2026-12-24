"""Speech to text writes spoken Hindi in Devanagari. The fixed rules must still read it."""

import pytest

from app.genie.hindi import romanise
from app.genie.intent import (
    asks_for_change,
    budget_cap_paise,
    is_affirmative,
    stated_limits,
    stated_quantity,
    stated_step,
)


@pytest.mark.parametrize(
    ("heard", "read"),
    [
        ("मुझे मूंगफली से एलर्जी है", "मुझे moongphali se allergy है"),
        ("मूँगफली बिल्कुल नहीं।", "moongphali बिल्कुल nahi."),
        ("३०० रुपये के अंदर", "300 rupaye ke andar"),
        ("हाँ जी", "haan ji"),
        ("no peanuts, under ₹300", "no peanuts, under ₹300"),
    ],
)
def test_known_hindi_words_become_the_spelling_the_rules_read(heard, read):
    assert romanise(heard) == read


@pytest.mark.parametrize(
    ("heard", "allergens"),
    [
        ("मुझे मूंगफली से एलर्जी है", ["peanut"]),
        ("दूध बिल्कुल नहीं", ["dairy"]),
        ("बिना अंडे के कुछ दिखाओ", ["egg"]),
        ("काजू और बादाम मत डालना", ["tree_nut"]),
        ("पनीर टिक्का चाहिए", []),
    ],
)
def test_an_allergy_spoken_in_hindi_is_kept(heard, allergens):
    limits, unknown = stated_limits(heard)
    assert (limits.excluded_allergens or []) == allergens and unknown is None


def test_an_allergy_to_an_unknown_hindi_word_is_asked_about():
    limits, unknown = stated_limits("मुझे कटहल से एलर्जी है")
    assert unknown == "कटहल" and not limits.excluded_allergens


@pytest.mark.parametrize("heard", ["हाँ", "हां", "हाँ जी।", "हां कर दो", "कन्फर्म"])
def test_a_spoken_hindi_yes_approves(heard):
    assert is_affirmative(heard)


@pytest.mark.parametrize("heard", ["हाँ और एक डोसा", "नहीं", "हाँ?"])
def test_other_hindi_words_do_not_approve(heard):
    assert not is_affirmative(heard)


def test_budget_count_and_step_are_read_from_hindi_script():
    assert budget_cap_paise("३०० रुपये के अंदर कुछ दिखाओ") == 30_000
    assert budget_cap_paise("500 तक") == 50_000
    assert stated_quantity("दो प्लेट मोमोज") == 2
    assert stated_step("एक और") == 1
    assert stated_step("एक कम कर दो") == -1


def test_ordering_and_asking_words_are_told_apart_in_hindi_script():
    assert asks_for_change("पनीर टिक्का मंगवाओ")
    assert asks_for_change("डोसा हटा दो")
    assert not asks_for_change("कुछ मीठा दिखाओ")
