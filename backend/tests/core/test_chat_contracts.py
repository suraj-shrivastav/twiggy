import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.chat_contracts import EVENT_PAYLOADS, StreamEvent, TurnRequest

SAMPLES = Path(__file__).parent / "fixtures" / "chat_events.json"
ID = "00000000-0000-4000-8000-000000000001"


def test_turn_takes_exactly_one_of_text_or_action():
    for extra in ({}, {"text": "hi", "action": {"kind": "approve"}}):
        with pytest.raises(ValidationError):
            TurnRequest(turn_id=ID, **extra)


def test_approval_reference_and_step_travel_together():
    with pytest.raises(ValidationError):
        TurnRequest(turn_id=ID, text="yes", display_ref="ref")


def test_every_event_type_has_a_valid_sample_without_approval_credentials():
    raw = SAMPLES.read_text()
    events = [StreamEvent.model_validate(e) for e in json.loads(raw)]
    assert {e.type for e in events} == set(EVENT_PAYLOADS)
    assert [e.seq for e in events] == list(range(1, len(events) + 1))
    assert "confirmation_id" not in raw and "high_value_challenge" not in raw
