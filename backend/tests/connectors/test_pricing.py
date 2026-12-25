"""What one model call cost, and how that is known."""

import pytest

from app.connectors.llm import Usage
from app.connectors.pricing import cost_usd


def test_the_providers_own_cost_wins_over_the_list_price():
    assert cost_usd(Usage(1_000_000, 1_000_000, 0.42), 1.0, 2.0) == (0.42, "provider")


def test_a_cost_of_zero_from_the_provider_is_a_cost():
    assert cost_usd(Usage(4000, 200, 0.0), 1.0, 2.0) == (0.0, "provider")


def test_without_a_provider_cost_the_tokens_are_priced_from_the_list():
    cost, basis = cost_usd(Usage(4000, 200), 0.25, 1.5)
    assert basis == "list price"
    assert cost == pytest.approx(4000 * 0.25 / 1e6 + 200 * 1.5 / 1e6)


@pytest.mark.parametrize("prices", [(None, None), (0.25, None), (None, 1.5)])
def test_without_both_list_prices_the_cost_is_unknown_and_never_zero(prices):
    assert cost_usd(Usage(4000, 200), *prices) == (None, "unknown")


def test_a_call_that_reported_no_usage_has_an_unknown_cost():
    assert cost_usd(None, 0.25, 1.5) == (None, "unknown")
