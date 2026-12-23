"""Chat stream framing (master plan C2, "SSE wire") on the G1 payload samples."""

import json
from pathlib import Path
from uuid import UUID

import pytest

from app.core.chat_contracts import StreamEvent
from app.genie.events import KEEPALIVE, TurnStream

SAMPLES = Path(__file__).parents[1] / "core" / "fixtures" / "chat_events.json"
WIRE = Path(__file__).parent / "fixtures" / "wire.sse"
ID = UUID("00000000-0000-4000-8000-000000000001")


def samples():
    return [(e["type"], e["payload"]) for e in json.loads(SAMPLES.read_text())]


def parse(chunks):
    """What a browser does: split on blank lines, however the bytes arrived."""
    buffer, events = b"", []
    for chunk in chunks:
        buffer += chunk
        while b"\n\n" in buffer:
            frame, buffer = buffer.split(b"\n\n", 1)
            fields = dict(line.split(b": ", 1) for line in frame.split(b"\n") if line[:1] != b":")
            if fields:
                events.append((int(fields[b"id"]), json.loads(fields[b"data"])))
    assert buffer == b""
    return events


def encoded():
    stream = TurnStream(ID, ID)
    return b"".join([KEEPALIVE] + [stream.frame(kind, payload) for kind, payload in samples()])


@pytest.mark.parametrize("size", [1, 7, 64, 100_000])
def test_frames_survive_any_fragmentation_and_count_from_one(size):
    wire = encoded()
    events = parse([wire[i : i + size] for i in range(0, len(wire), size)])

    assert [seq for seq, _ in events] == list(range(1, len(samples()) + 1))
    for seq, event in events:
        parsed = StreamEvent.model_validate(event).root
        assert (parsed.seq, parsed.turn_id) == (seq, ID)


def test_the_wire_sample_for_the_browser_is_current():
    assert encoded() == WIRE.read_bytes()


def test_text_with_newlines_stays_one_frame():
    ((_, event),) = parse([TurnStream(ID, ID).frame("text_delta", {"text": "a\n\nb"})])
    assert event["payload"] == {"text": "a\n\nb"}


def test_a_payload_that_does_not_match_its_type_is_never_sent():
    stream = TurnStream(ID, ID)
    with pytest.raises(ValueError):
        stream.frame("done", {"text": "hi"})
    assert parse([stream.frame("done", {"state": "completed"})])[0][0] == 1


def test_nothing_follows_the_terminal_event():
    stream = TurnStream(ID, ID)
    stream.frame("done", {"state": "failed"})
    with pytest.raises(RuntimeError):
        stream.frame("text_delta", {"text": "late"})
