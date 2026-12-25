"""Durable chat turns and approval prompts (master plan C2).

A turn runs once. A worker holds it for a short lease. After that, whatever the worker still
tries to write is refused, and the turn's outcome is read from the writes that did commit.
A chat token writes only what a running turn planned. A prompt is answered by one later turn
that names exactly what the customer saw.
"""

import json
import secrets as random
import uuid
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Literal

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.core.chat_contracts import Step, TurnRequest
from app.core.contracts import ErrorCode
from app.core.crypto import Secrets, digest
from app.core.errors import DomainError
from app.core.intents import Write, fingerprint, intent
from app.core.tokens import DELEGATED_TTL_SECONDS, Principal, gated, insert_token
from app.db.session import Database, Role, assume

LEASE_SECONDS = 90  # A turn is bounded to 45 seconds.


@dataclass(frozen=True)
class Turn:
    turn_id: uuid.UUID
    conversation_id: uuid.UUID
    state: str
    last_seq: int
    result: dict[str, Any] | None = None
    operations: list[dict[str, Any]] = field(default_factory=list)
    fresh: bool = False  # True only for the caller that must now run the turn.
    token: str | None = field(default=None, repr=False)  # Genie's bearer for a fresh turn.


@dataclass(frozen=True)
class Prompt:
    display_ref: str
    expires_at: datetime


async def require_planned(
    tx: AsyncConnection,
    secrets: Secrets,
    principal: Principal,
    operation: str,
    values: dict[str, object],
) -> None:
    """Refuse a chat token's write unless a running turn of its session planned exactly it.

    Call under the commerce gate, which also orders turn expiry: a write either commits
    before its turn expires, or finds the turn expired. Other principals pass.
    """
    if principal.token_id is None or principal.session_id is None:
        return  # A browser session, or a bearer that no web session stands behind.
    sealed = (
        await tx.execute(
            text(
                "SELECT operation_refs FROM twiggy.chat_turns WHERE actor_id = :actor "
                "AND state = 'pending' AND lease_until > clock_timestamp()"
            ),
            {"actor": principal.actor_id},
        )
    ).scalar_one_or_none()
    planned = [] if sealed is None else json.loads(secrets.unseal(sealed))
    wanted = {
        "operation": operation,
        "key": values.get("key"),
        "request": values.get("request"),
        "session": str(principal.session_id),
    }
    if wanted not in planned:
        raise DomainError(ErrorCode.CART_CONFLICT)


class TurnStore:
    def __init__(
        self, db: Database, secrets: Secrets, clock: Callable[[], datetime] | None = None
    ) -> None:
        self.db = db
        self.secrets = secrets
        # Previews expire on the commerce clock. Leases use the database clock.
        self.clock = clock or (lambda: datetime.now(UTC))

    async def claim(
        self,
        principal: Principal,
        request: TurnRequest,
        trace_id: str,
        *,
        retire: bool = False,
        token_ttl: int | None = None,
    ) -> Turn:
        """Admit a new turn, or return the stored outcome of one already admitted.

        What a new turn needs before it starts happens in the same transaction: `retire`
        ends the authority of earlier prompts, `token_ttl` issues Genie's bearer. A repeated
        turn does neither.
        """
        # A canonical form, so that the same input always has the same digest.
        canonical = json.dumps(request.model_dump(mode="json"), sort_keys=True)
        values = {
            "actor": principal.actor_id,
            "turn": request.turn_id,
            "digest": digest(self.secrets.token, canonical),
        }
        async with self._session(principal) as tx:
            row, running = await self._known(tx, principal, request.turn_id)
            if row is not None:
                if row.input_digest != values["digest"]:
                    raise DomainError(ErrorCode.IDEMPOTENCY_CONFLICT)
                return self._turn(row)
            if running:
                raise DomainError(ErrorCode.CART_CONFLICT)
            conversation = await self._conversation(tx, principal, request.conversation_id)
            await tx.execute(
                text(
                    "INSERT INTO twiggy.chat_turns (actor_id, turn_id, conversation_id, ordinal, "
                    "input_digest, trace_id, lease_until) SELECT :actor, :turn, :conversation, "
                    "coalesce(max(ordinal), 0) + 1, :digest, :trace, "
                    "clock_timestamp() + make_interval(secs => :lease) "
                    "FROM twiggy.chat_turns WHERE conversation_id = :conversation"
                ),
                values | {"conversation": conversation, "trace": trace_id, "lease": LEASE_SECONDS},
            )
            if retire and request.conversation_id is not None:
                await self._retire(tx, conversation)
            token = None
            if token_ttl is not None:  # The gate has just verified the session.
                await assume(tx, Role.IDENTITY, principal.actor_id)
                _, token, _ = await insert_token(
                    tx,
                    self.secrets,
                    principal.actor_id,
                    "delegated",
                    min(token_ttl, DELEGATED_TTL_SECONDS),
                    principal.session_id,
                )
        return Turn(request.turn_id, conversation, "pending", 0, fresh=True, token=token)

    async def status(self, principal: Principal, turn_id: uuid.UUID) -> Turn:
        async with self._session(principal) as tx:
            row, _ = await self._known(tx, principal, turn_id)
        if row is None:
            raise DomainError(ErrorCode.NOT_FOUND)
        return self._turn(row)

    async def record(self, principal: Principal, turn: Turn, write: Write) -> None:
        """Plan a write before it is sent. A chat token can then make it, and recovery can
        look it up."""
        operation, key, request = intent(write)
        if key is None:
            raise DomainError(ErrorCode.INVALID_ARGUMENT, field="idempotency_key")
        key_digest, request_digest = fingerprint(self.secrets, key, request)
        entry = {
            "operation": operation,
            "key": key_digest,
            "request": request_digest,
            "session": str(principal.session_id),
        }
        async with self._session(principal) as tx:
            row = await self._running(tx, principal, turn)
            planned = [*self._turn(row).operations, entry]
            await tx.execute(
                text(
                    "UPDATE twiggy.chat_turns SET operation_refs = :sealed "
                    "WHERE actor_id = :actor AND turn_id = :turn"
                ),
                {"sealed": self._seal(planned), "actor": principal.actor_id, "turn": turn.turn_id},
            )

    async def finish(
        self,
        principal: Principal,
        turn: Turn,
        state: Literal["completed", "failed"],
        result: dict[str, Any] | None,
        last_seq: int,
    ) -> None:
        async with self._session(principal) as tx:
            await self._running(tx, principal, turn)
            values = {"actor": principal.actor_id, "turn": turn.turn_id}
            await tx.execute(
                text(
                    "UPDATE twiggy.chat_turns SET state = :state, safe_result = :result, "
                    "last_seq = :seq, finished_at = clock_timestamp() "
                    "WHERE actor_id = :actor AND turn_id = :turn"
                ),
                values
                | {
                    "state": state,
                    "result": None if result is None else self._seal(result),
                    "seq": last_seq,
                },
            )
            await self._close_prompts(
                tx,
                "answered_turn_id = :turn AND state = 'processing'",
                values,
                "answered" if state == "completed" else "retired",
            )

    async def offer(
        self,
        principal: Principal,
        turn: Turn,
        confirmation: str,
        step: Step,
        credentials: dict[str, str],
    ) -> Prompt:
        """Show one approval. Any earlier prompt in the conversation is retired."""
        reference = "ap_" + random.token_urlsafe(24)
        async with self._session(principal, Role.CHECKOUT) as tx:
            await self._running(tx, principal, turn)
            preview = (
                await tx.execute(
                    text(
                        "SELECT id, expires_at FROM twiggy.order_confirmations "
                        "WHERE confirmation_digest = :d AND owner_id = :actor "
                        "AND state IN ('pending','challenged') AND expires_at > :now"
                    ),
                    {
                        "d": digest(self.secrets.token, confirmation),
                        "actor": principal.actor_id,
                        "now": self.clock(),
                    },
                )
            ).first()
            if preview is None:
                raise DomainError(ErrorCode.STALE_PREVIEW)
            await self._retire(tx, turn.conversation_id)
            await tx.execute(
                text(
                    "INSERT INTO twiggy.approval_prompts (actor_id, conversation_id, "
                    "offered_turn_id, confirmation_id, step, display_ref_digest, "
                    "credential_bundle, expires_at) VALUES (:actor, :conversation, :turn, "
                    ":confirmation, :step, :ref, :bundle, :expires)"
                ),
                {
                    "actor": principal.actor_id,
                    "conversation": turn.conversation_id,
                    "turn": turn.turn_id,
                    "confirmation": preview.id,
                    "step": step,
                    "ref": digest(self.secrets.token, reference),
                    "bundle": self._seal(credentials),
                    "expires": preview.expires_at,
                },
            )
        return Prompt(reference, preview.expires_at)

    async def answer(
        self, principal: Principal, turn: Turn, display_ref: str, step: Step
    ) -> dict[str, str]:
        """Claim the visible prompt for this turn and return what placement needs."""
        async with self._session(principal) as tx:
            await self._running(tx, principal, turn)
            row = (
                await tx.execute(
                    text(
                        "UPDATE twiggy.approval_prompts SET state = 'processing', "
                        "answered_turn_id = :turn WHERE actor_id = :actor "
                        "AND conversation_id = :conversation AND display_ref_digest = :ref "
                        "AND step = :step AND state = 'active' AND offered_turn_id <> :turn "
                        "AND expires_at > :now RETURNING credential_bundle"
                    ),
                    {
                        "actor": principal.actor_id,
                        "conversation": turn.conversation_id,
                        "turn": turn.turn_id,
                        "ref": digest(self.secrets.token, display_ref),
                        "step": step,
                        "now": self.clock(),
                    },
                )
            ).first()
            if row is None:
                raise DomainError(ErrorCode.STALE_PREVIEW)
        credentials: dict[str, str] = self._unseal(row.credential_bundle)
        return credentials

    async def retire(self, principal: Principal, conversation_id: uuid.UUID) -> None:
        """An edit, a decline or a new subject ends the authority of what was shown."""
        async with self._session(principal) as tx:
            await self._retire(tx, conversation_id)

    @asynccontextmanager
    async def _session(
        self, principal: Principal, role: Role = Role.ACTOR
    ) -> AsyncIterator[AsyncConnection]:
        """Only the browser's own session runs turns. The gate orders them with every write."""
        if principal.session_id is None or principal.token_id is not None:
            raise DomainError(ErrorCode.UNAUTHENTICATED)
        async with gated(self.db, principal, role) as tx:
            yield tx

    async def _known(
        self, tx: AsyncConnection, principal: Principal, turn_id: uuid.UUID
    ) -> tuple[Any, bool]:
        """This turn's row, and whether a turn of the person is running. One read.

        Only when a pending turn's lease has lapsed is it closed first and the read repeated,
        so the row is seen as `_expire` left it.
        """
        query = text(
            "SELECT *, state = 'pending' AND lease_until <= clock_timestamp() AS lapsed "
            "FROM twiggy.chat_turns WHERE actor_id = :actor "
            "AND (turn_id = :turn OR state = 'pending')"
        )
        values = {"actor": principal.actor_id, "turn": turn_id}
        rows = (await tx.execute(query, values)).all()
        lapsed = [row for row in rows if row.lapsed]
        if lapsed:
            await self._expire(tx, principal, lapsed)
            rows = (await tx.execute(query, values)).all()
        mine = next((row for row in rows if row.turn_id == turn_id), None)
        return mine, any(row.state == "pending" for row in rows)

    async def _running(self, tx: AsyncConnection, principal: Principal, turn: Turn) -> Any:
        row = (
            await tx.execute(
                text(
                    "SELECT * FROM twiggy.chat_turns WHERE actor_id = :actor "
                    "AND turn_id = :turn AND state = 'pending' "
                    "AND lease_until > clock_timestamp()"
                ),
                {"actor": principal.actor_id, "turn": turn.turn_id},
            )
        ).first()
        if row is None:
            raise DomainError(ErrorCode.CART_CONFLICT)
        return row

    async def _expire(self, tx: AsyncConnection, principal: Principal, lapsed: list[Any]) -> None:
        """A lapsed turn is completed if any planned write committed, otherwise failed."""
        for row in lapsed:
            committed = await self._committed(tx, principal, row.operation_refs)
            result = {"recovered": True, "committed": committed}
            values = {"actor": principal.actor_id, "turn": row.turn_id}
            await tx.execute(
                text(
                    "UPDATE twiggy.chat_turns SET state = :state, safe_result = :result, "
                    "finished_at = clock_timestamp() WHERE actor_id = :actor AND turn_id = :turn"
                ),
                values
                | {
                    "state": "completed" if committed else "failed",
                    "result": self._seal(result) if committed else None,
                },
            )
            await self._close_prompts(
                tx,
                "answered_turn_id = :turn AND state = 'processing'",
                values,
                "answered" if "place_order" in committed else "retired",
            )

    async def _committed(
        self, tx: AsyncConnection, principal: Principal, sealed: bytes | None
    ) -> list[str]:
        """The planned writes whose result was stored together with their effect."""
        committed: list[str] = []
        for entry in [] if sealed is None else self._unseal(sealed):
            found = await tx.execute(
                text(
                    "SELECT 1 FROM twiggy.idempotency_results WHERE actor_id = :actor "
                    "AND operation = :operation AND key_digest = :key "
                    "AND request_digest = :request"
                ),
                {
                    "actor": principal.actor_id,
                    "operation": entry["operation"],
                    "key": entry["key"],
                    "request": entry["request"],
                },
            )
            if found.first():
                committed.append(entry["operation"])
        return committed

    async def _conversation(
        self, tx: AsyncConnection, principal: Principal, conversation_id: uuid.UUID | None
    ) -> uuid.UUID:
        if conversation_id is None:
            created = await tx.execute(
                text("INSERT INTO twiggy.conversations (actor_id) VALUES (:actor) RETURNING id"),
                {"actor": principal.actor_id},
            )
            new_id: uuid.UUID = created.scalar_one()
            return new_id
        found = await tx.execute(
            text(
                "UPDATE twiggy.conversations SET updated_at = clock_timestamp() "
                "WHERE id = :id AND actor_id = :actor AND closed_at IS NULL RETURNING id"
            ),
            {"id": conversation_id, "actor": principal.actor_id},
        )
        if found.first() is None:
            raise DomainError(ErrorCode.NOT_FOUND)
        return conversation_id

    async def _retire(self, tx: AsyncConnection, conversation_id: uuid.UUID) -> None:
        await self._close_prompts(
            tx,
            "conversation_id = :conversation AND state IN ('active','processing')",
            {"conversation": conversation_id},
        )

    async def _close_prompts(
        self,
        tx: AsyncConnection,
        where: str,
        values: dict[str, Any],
        outcome: Literal["answered", "retired"] = "retired",
    ) -> None:
        """A prompt that is over keeps no credential."""
        await tx.execute(
            text(
                "UPDATE twiggy.approval_prompts SET state = :outcome, "  # noqa: S608
                f"credential_bundle = NULL WHERE {where}"
            ),
            values | {"outcome": outcome},
        )

    def _turn(self, row: Any) -> Turn:
        return Turn(
            row.turn_id,
            row.conversation_id,
            row.state,
            row.last_seq,
            None if row.safe_result is None else self._unseal(row.safe_result),
            [] if row.operation_refs is None else self._unseal(row.operation_refs),
        )

    def _seal(self, value: object) -> bytes:
        return self.secrets.seal(json.dumps(value).encode())

    def _unseal(self, sealed: bytes) -> Any:
        return json.loads(self.secrets.unseal(sealed))
