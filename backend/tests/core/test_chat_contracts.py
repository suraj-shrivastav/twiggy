import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.chat_contracts import EVENT_PAYLOADS, StreamEvent, TurnRequest
from scripts.export_openapi import build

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
    assert {e.root.type for e in events} == set(EVENT_PAYLOADS)
    assert [e.root.seq for e in events] == list(range(1, len(events) + 1))
    assert "confirmation_id" not in raw and "high_value_challenge" not in raw


@pytest.mark.parametrize("kind", ["approve", "decline"])
def test_an_approval_answer_names_the_prompt_it_answers(kind):
    with pytest.raises(ValidationError):
        TurnRequest(turn_id=ID, action={"kind": kind})
    answered = TurnRequest(turn_id=ID, action={"kind": kind}, display_ref="ref", step="review")
    assert answered.display_ref == "ref"


def test_other_actions_carry_no_prompt_reference():
    action = {"kind": "review", "cart_id": "c"}
    with pytest.raises(ValidationError):
        TurnRequest(turn_id=ID, action=action, display_ref="ref", step="review")


def test_typed_text_may_answer_a_rendered_prompt():
    assert TurnRequest(turn_id=ID, text="yes", display_ref="ref", step="review").step == "review"


def test_an_event_payload_must_match_its_type():
    base = {"turn_id": ID, "conversation_id": ID, "seq": 1}
    with pytest.raises(ValidationError):
        StreamEvent.model_validate(base | {"type": "done", "payload": {"text": "hi"}})


def test_the_exported_event_ties_each_type_to_its_payload():
    components = build()["components"]["schemas"]
    mapping = components["StreamEvent"]["discriminator"]["mapping"]
    assert set(mapping) == set(EVENT_PAYLOADS)
    for name, reference in mapping.items():
        variant = components[reference.split("/")[-1]]
        payload = variant["properties"]["payload"]["$ref"].split("/")[-1]
        assert payload == EVENT_PAYLOADS[name].__name__
