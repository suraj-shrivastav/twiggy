"""Public tool schemas from PRD section 4 reject what the contract forbids."""

import pytest
from pydantic import ValidationError

from app.core.contracts import (
    TOOL_SCHEMAS,
    AddToCartInput,
    DishFilters,
    ErrorCode,
    PlaceOrderResult,
    SearchRestaurantsInput,
)
from app.core.errors import DomainError


def test_all_eight_required_tools_and_additive_reads_have_schemas():
    assert set(TOOL_SCHEMAS) == {
        "search_restaurants",
        "get_menu",
        "add_to_cart",
        "view_cart",
        "preview_order",
        "place_order",
        "track_order",
        "cancel_order",
        "get_profile",
        "list_orders",
        "update_cart",
    }


@pytest.mark.parametrize("quantity", [0, -1, True, 1.5, "2", 1001])
def test_quantity_must_be_a_bounded_positive_integer(quantity):
    with pytest.raises(ValidationError):
        AddToCartInput(dish_id="D0001", quantity=quantity)


def test_unknown_argument_is_rejected():
    with pytest.raises(ValidationError):
        AddToCartInput(dish_id="D0001", quantity=1, owner_id="someone-else")


@pytest.mark.parametrize("limit", [0, 51])
def test_page_limit_is_1_to_50(limit):
    with pytest.raises(ValidationError):
        SearchRestaurantsInput(limit=limit)


def test_spice_accepts_zero_to_five_only():
    assert DishFilters(min_spice_level=0, max_spice_level=5).min_spice_level == 0
    with pytest.raises(ValidationError):
        DishFilters(max_spice_level=6)


def test_high_value_result_requires_its_challenge_fields():
    with pytest.raises(ValidationError):
        PlaceOrderResult(outcome="HIGH_VALUE_CONFIRMATION_REQUIRED", total_paise=200001)


def test_placed_result_requires_an_order():
    with pytest.raises(ValidationError):
        PlaceOrderResult(outcome="PLACED")


def test_domain_error_envelope_carries_code_specific_details():
    error = DomainError(
        ErrorCode.BUDGET_EXCEEDED, max_total_paise=29999, proposed_total_paise=30000
    )
    assert error.envelope() == {
        "error": {
            "code": "BUDGET_EXCEEDED",
            "message": "This would exceed the order budget.",
            "details": {"max_total_paise": 29999, "proposed_total_paise": 30000},
        }
    }


def test_error_without_details_omits_the_key():
    assert "details" not in DomainError(ErrorCode.NOT_FOUND).envelope()["error"]


def test_a_refusal_with_a_known_reason_says_what_to_do():
    refused = DomainError(ErrorCode.INVALID_ARGUMENT, reason="order_time_out_of_range")
    assert refused.envelope()["error"]["message"] == (
        "Choose an order time from 1 minute to 7 days from now."
    )
    assert DomainError(ErrorCode.INVALID_ARGUMENT, reason="other").envelope()["error"][
        "message"
    ] == ("The request is not valid.")
