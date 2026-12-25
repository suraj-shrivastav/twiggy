"""A report's cost is what the calls cost, and it says how that is known."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run import cost_summary, priced

from app.connectors.llm import Usage
from app.core.settings import Settings


def settings(**prices):
    return Settings(_env_file=None, **prices)


LISTED = settings(llm_input_usd_per_mtok=0.2, llm_output_usd_per_mtok=0.8)


def test_a_call_is_priced_as_the_app_prices_it():
    call = priced(Usage(4000, 200), LISTED)
    assert call == {"input": 4000, "output": 200, "cost": 0.00096, "basis": "list price"}
    assert priced(Usage(4000, 200, 0.5), LISTED)["basis"] == "provider"


def test_a_call_without_prices_or_without_usage_has_no_cost():
    assert priced(Usage(4000, 200), settings()) == {
        "input": 4000,
        "output": 200,
        "cost": None,
        "basis": "unknown",
    }
    assert priced(None, LISTED) == {"input": None, "output": None, "cost": None, "basis": "unknown"}


def test_the_report_adds_up_the_calls_and_names_the_basis():
    calls = [priced(Usage(4000, 200), LISTED), priced(Usage(1000, 100), LISTED)]
    assert cost_summary(calls, cases=2) == {
        "cost_usd_total": 0.0012,
        "cost_usd_per_case": 0.00062,
        "cost_basis": "list price",
        "model_calls_with_unknown_cost": 0,
    }


def test_a_report_with_no_known_cost_says_unknown_and_not_zero():
    calls = [priced(Usage(4000, 200), settings()), priced(None, settings())]
    assert cost_summary(calls, cases=1) == {
        "cost_usd_total": "unknown",
        "cost_usd_per_case": "unknown",
        "cost_basis": "unknown",
        "model_calls_with_unknown_cost": 2,
    }


def test_a_report_with_some_unknown_calls_counts_them_beside_the_total():
    calls = [priced(Usage(4000, 200), LISTED), priced(None, LISTED)]
    summary = cost_summary(calls, cases=1)
    assert summary["cost_usd_total"] == 0.001
    assert summary["cost_basis"] == "list price, unknown"
    assert summary["model_calls_with_unknown_cost"] == 1
