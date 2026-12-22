from datetime import time

import pytest

from app.commerce.eligibility import (
    DishFacts,
    Rules,
    diet_allows,
    eta_minutes,
    is_open_at,
    stricter_diet,
    violations,
)
from app.core.contracts import Allergen, Diet, ErrorCode, VegType


def dish(**changes):
    facts = {
        "veg_type": VegType.VEG,
        "jain_friendly": False,
        "allergens": frozenset(),
        "coverage": "known",
        "available": True,
        "price_paise": 20000,
        "spice_level": 2,
    }
    return DishFacts(**(facts | changes))


@pytest.mark.parametrize(
    "diet, veg_type, jain, allowed",
    [
        (Diet.VEG, VegType.VEG, False, True),
        (Diet.VEG, VegType.EGG, False, False),
        (Diet.EGGETARIAN, VegType.EGG, False, True),
        (Diet.EGGETARIAN, VegType.NONVEG, False, False),
        (Diet.NONVEG, VegType.NONVEG, False, True),
        (Diet.NONVEG, None, True, False),
        (Diet.JAIN, VegType.VEG, True, True),
        (Diet.JAIN, VegType.VEG, False, False),
        (Diet.JAIN, VegType.VEG, None, False),
    ],
)
def test_diet_matrix(diet, veg_type, jain, allowed):
    assert diet_allows(diet, veg_type, jain) is allowed


def test_stricter_diet_wins_either_way_round():
    assert stricter_diet(Diet.NONVEG, Diet.VEG) is Diet.VEG
    assert stricter_diet(Diet.JAIN, Diet.EGGETARIAN) is Diet.JAIN


@pytest.mark.parametrize(
    "facts, expected",
    [
        ({"allergens": frozenset({Allergen.PEANUT})}, [ErrorCode.ALLERGEN_BLOCKED]),
        ({"coverage": "unknown"}, [ErrorCode.ALLERGEN_BLOCKED]),
        ({"coverage": "invalid"}, [ErrorCode.ALLERGEN_BLOCKED]),
        ({"available": False}, [ErrorCode.DISH_UNAVAILABLE]),
        ({"veg_type": VegType.NONVEG}, [ErrorCode.DIET_BLOCKED]),
        ({}, []),
    ],
)
def test_violations_fail_closed(facts, expected):
    rules = Rules(diet=Diet.VEG, excluded=frozenset({Allergen.PEANUT}))
    assert violations(dish(**facts), rules) == expected


def test_unknown_coverage_is_fine_when_nothing_is_excluded():
    assert violations(dish(coverage="unknown"), Rules(diet=Diet.VEG)) == []


def test_eta_rounds_up_and_needs_distance_and_prep():
    assert eta_minutes(20, None, 0.0) == 20
    assert eta_minutes(20, None, 2.0) == 28  # 7.5 minutes of travel rounds up
    assert eta_minutes(None, 25, 0.0) == 25
    assert eta_minutes(None, None, 1.0) is None
    assert eta_minutes(20, None, None) is None


@pytest.mark.parametrize(
    "opens, closes, now, expected",
    [
        (time(10), time(23), time(10), True),
        (time(10), time(23), time(23), False),
        (time(18), time(2), time(1, 59), True),
        (time(18), time(2), time(2), False),
        (time(18), time(2), time(13), False),
        (None, None, time(13), False),
    ],
)
def test_opening_hours_include_the_overnight_window(opens, closes, now, expected):
    assert is_open_at(True, opens, closes, now) is expected
    assert is_open_at(False, opens, closes, now) is False
