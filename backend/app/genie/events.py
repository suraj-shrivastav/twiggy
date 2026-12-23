"""Server-sent events for one chat turn (master plan C2). Payload shapes live in core."""

from typing import Any
from uuid import UUID

from app.core.chat_contracts import StreamEvent

KEEPALIVE = b": keepalive\n\n"  # A comment: no state and no sequence number.


class TurnStream:
    """Numbers and validates one turn's events. `done` is the last one."""

    def __init__(self, turn_id: UUID, conversation_id: UUID) -> None:
        self.turn_id = turn_id
        self.conversation_id = conversation_id
        self.seq = 0
        self.closed = False

    def frame(self, kind: str, payload: Any) -> bytes:
        if self.closed:
            raise RuntimeError("the turn already sent done")
        event = StreamEvent.model_validate(
            {
                "turn_id": self.turn_id,
                "conversation_id": self.conversation_id,
                "seq": self.seq + 1,
                "type": kind,
                "payload": payload,
            }
        )
        self.seq += 1
        self.closed = kind == "done"
        return f"id: {self.seq}\ndata: {event.model_dump_json()}\n\n".encode()
