"""The frontend and MCP adapters build against these samples, so they must parse."""

import json
from pathlib import Path

import pytest

from app.core.contracts import TOOL_SCHEMAS, ErrorCode

SAMPLES = Path(__file__).resolve().parents[1] / "commerce" / "fixtures"


@pytest.mark.parametrize("tool", sorted(TOOL_SCHEMAS))
def test_every_tool_has_a_valid_output_sample(tool):
    TOOL_SCHEMAS[tool][1].model_validate_json((SAMPLES / f"{tool}.json").read_text())


def test_high_value_challenge_outcome_has_a_sample():
    sample = json.loads((SAMPLES / "place_order_challenge.json").read_text())
    result = TOOL_SCHEMAS["place_order"][1].model_validate_json(json.dumps(sample))
    assert result.outcome == "HIGH_VALUE_CONFIRMATION_REQUIRED"
    assert result.total_paise > 200_000


@pytest.mark.parametrize("code", ["CART_CONFLICT", "STALE_PREVIEW", "EXPIRED_CONFIRMATION"])
def test_recovery_errors_have_samples(code):
    error = json.loads((SAMPLES / f"error_{code.lower()}.json").read_text())["error"]
    assert ErrorCode(error["code"]).value == code
    assert error["message"]
