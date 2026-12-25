"""The report names the model settings a run used, so two runs can be compared."""

import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run import model_settings


def settings(reasoning_effort):
    return SimpleNamespace(
        llm_model="m1", llm_base_url="https://llm.test/v1", llm_reasoning_effort=reasoning_effort
    )


def test_the_report_names_the_reasoning_effort_that_was_sent():
    assert model_settings(settings("none")) == {
        "model": "m1",
        "endpoint": "https://llm.test/v1",
        "reasoning_effort": "none",
    }


def test_the_report_says_when_no_reasoning_effort_was_sent():
    assert model_settings(settings(None))["reasoning_effort"] == "not sent: the provider's default"
    assert model_settings(settings(""))["reasoning_effort"] == "not sent: the provider's default"
