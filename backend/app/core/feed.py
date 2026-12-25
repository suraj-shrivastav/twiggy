"""Which of a person's orders changed, told to that person's open pages.

It lives in memory, so it serves one process, as the order simulator does. It carries
order ids only: each page reads the order itself, as the signed-in person.
"""

import asyncio
import uuid
from collections.abc import Iterator
from contextlib import contextmanager


class Feed:
    def __init__(self) -> None:
        self._pages: dict[uuid.UUID, set[asyncio.Queue[str]]] = {}

    @contextmanager
    def subscribe(self, actor_id: uuid.UUID) -> Iterator[asyncio.Queue[str]]:
        """The ids published for this person from now until the block ends."""
        changed: asyncio.Queue[str] = asyncio.Queue()
        self._pages.setdefault(actor_id, set()).add(changed)
        try:
            yield changed
        finally:
            pages = self._pages[actor_id]
            pages.discard(changed)
            if not pages:
                del self._pages[actor_id]

    def publish(self, actor_id: uuid.UUID, order_id: str) -> None:
        """Call after the commit, never inside the transaction."""
        for changed in self._pages.get(actor_id, ()):
            changed.put_nowait(order_id)

    def listening(self, actor_id: uuid.UUID) -> int:
        return len(self._pages.get(actor_id, ()))
