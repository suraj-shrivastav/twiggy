"""Bearer credentials: issue, resolve on every request, revoke and clean up.

Only keyed digests are stored. A raw token is returned once and never logged.
"""

import secrets as random
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.core.contracts import ErrorCode
from app.core.crypto import Secrets, digest
from app.core.errors import DomainError
from app.db.gate import gate
from app.db.session import Database, Role, assume

PREFIX = "tg_"
DELEGATED_TTL_SECONDS = 600


@dataclass(frozen=True)
class Principal:
    """A verified identity. Only authentication code constructs one."""

    actor_id: uuid.UUID
    kind: str
    session_id: uuid.UUID | None = None
    token_id: uuid.UUID | None = None


async def insert_token(
    tx: AsyncConnection,
    secrets: Secrets,
    actor_id: uuid.UUID,
    kind: str,
    ttl_seconds: int,
    session_id: uuid.UUID | None = None,
) -> tuple[uuid.UUID, str, datetime]:
    """Requires the identity role. A delegated token never outlives its session."""
    raw = PREFIX + random.token_urlsafe(32)
    row = (
        await tx.execute(
            text(
                "INSERT INTO twiggy.mcp_tokens "
                "(actor_id, session_id, kind, token_digest, expires_at) "
                "VALUES (:actor, :session, :kind, :digest, least("
                " now() + make_interval(secs => :ttl),"
                " (SELECT expires_at FROM twiggy.web_sessions WHERE id = :session))) "
                "RETURNING id, expires_at"
            ),
            {
                "actor": actor_id,
                "session": session_id,
                "kind": kind,
                "digest": digest(secrets.token, raw),
                "ttl": ttl_seconds,
            },
        )
    ).one()
    return row.id, raw, row.expires_at


async def resolve_bearer(db: Database, secrets: Secrets, raw: str) -> Principal:
    """The one resolver for HTTP and MCP. Missing, expired or revoked all look alike."""
    row = None
    if raw.startswith(PREFIX) and len(raw) <= 128:
        async with db.transaction(Role.IDENTITY) as tx:
            row = (
                await tx.execute(
                    text(
                        "SELECT t.id, t.actor_id, t.kind, t.session_id FROM twiggy.mcp_tokens t "
                        "JOIN twiggy.actors a ON a.id = t.actor_id "
                        "LEFT JOIN twiggy.web_sessions s ON s.id = t.session_id "
                        "WHERE t.token_digest = :digest AND t.revoked_at IS NULL "
                        "AND t.expires_at > now() AND a.disabled_at IS NULL "
                        "AND (a.expires_at IS NULL OR a.expires_at > now()) "
                        "AND (t.session_id IS NULL OR "
                        "     (s.revoked_at IS NULL AND s.expires_at > now()))"
                    ),
                    {"digest": digest(secrets.token, raw)},
                )
            ).first()
    if row is None:
        raise DomainError(ErrorCode.UNAUTHENTICATED)
    return Principal(row.actor_id, row.kind, row.session_id, row.id)


async def require_live(tx: AsyncConnection, principal: Principal) -> None:
    """Re-verify the credential under the commerce gate, so a revocation or logout that
    committed first wins. Requires the identity role.

    Expiry is compared with clock_timestamp(): now() is the start of the transaction, which
    can be before a long wait for the gate."""
    if principal.token_id is not None:
        query = (
            "SELECT 1 FROM twiggy.mcp_tokens t JOIN twiggy.actors a ON a.id = t.actor_id "
            "LEFT JOIN twiggy.web_sessions s ON s.id = t.session_id "
            "WHERE t.id = :credential AND t.actor_id = :actor AND t.revoked_at IS NULL "
            "AND t.expires_at > clock_timestamp() AND a.disabled_at IS NULL "
            "AND (a.expires_at IS NULL OR a.expires_at > clock_timestamp()) "
            "AND (t.session_id IS NULL OR "
            "     (s.revoked_at IS NULL AND s.expires_at > clock_timestamp()))"
        )
    else:
        query = (
            "SELECT 1 FROM twiggy.web_sessions s JOIN twiggy.actors a ON a.id = s.actor_id "
            "WHERE s.id = :credential AND s.actor_id = :actor AND s.revoked_at IS NULL "
            "AND s.expires_at > clock_timestamp() AND a.disabled_at IS NULL "
            "AND (a.expires_at IS NULL OR a.expires_at > clock_timestamp())"
        )
    values = {
        "credential": principal.token_id or principal.session_id,
        "actor": principal.actor_id,
    }
    if not (await tx.execute(text(query), values)).first():
        raise DomainError(ErrorCode.UNAUTHENTICATED)


@asynccontextmanager
async def gated(db: Database, principal: Principal, role: Role) -> AsyncIterator[AsyncConnection]:
    """One gated transaction in `role`, entered only if the credential is still live."""
    async with db.transaction(Role.IDENTITY) as tx:
        await gate(tx, principal.actor_id)
        await require_live(tx, principal)
        await assume(tx, role, principal.actor_id)
        yield tx


def _web_only(principal: Principal) -> None:
    """Only the browser's own session manages tokens. A bearer never creates another."""
    if principal.token_id is not None or principal.session_id is None:
        raise DomainError(ErrorCode.UNAUTHENTICATED)


async def issue_delegated(
    db: Database, secrets: Secrets, principal: Principal, ttl_seconds: int
) -> str:
    """Server-only bearer for Genie, bounded by the live web session."""
    _web_only(principal)
    async with db.transaction(Role.IDENTITY) as tx:
        live = await tx.execute(
            text(
                "SELECT 1 FROM twiggy.web_sessions "
                "WHERE id = :s AND actor_id = :a AND revoked_at IS NULL AND expires_at > now()"
            ),
            {"s": principal.session_id, "a": principal.actor_id},
        )
        if not live.first():
            raise DomainError(ErrorCode.UNAUTHENTICATED)
        _, raw, _ = await insert_token(
            tx,
            secrets,
            principal.actor_id,
            "delegated",
            min(ttl_seconds, DELEGATED_TTL_SECONDS),
            principal.session_id,
        )
    return raw


async def issue_external(
    db: Database, secrets: Secrets, principal: Principal, ttl_seconds: int
) -> tuple[uuid.UUID, str, datetime]:
    _web_only(principal)
    async with gated(db, principal, Role.IDENTITY) as tx:
        return await insert_token(tx, secrets, principal.actor_id, "external", ttl_seconds)


async def list_external(db: Database, principal: Principal) -> list[dict[str, object]]:
    async with db.transaction(Role.IDENTITY) as tx:
        rows = await tx.execute(
            text(
                "SELECT id, created_at, expires_at, revoked_at FROM twiggy.mcp_tokens "
                "WHERE actor_id = :a AND kind = 'external' "
                "AND expires_at > now() ORDER BY created_at DESC, id LIMIT 50"
            ),
            {"a": principal.actor_id},
        )
        return [dict(row._mapping) for row in rows]


async def revoke_external(
    db: Database, principal: Principal, token_id: uuid.UUID
) -> dict[str, object]:
    """Revoking twice reports the first revocation."""
    _web_only(principal)
    async with gated(db, principal, Role.IDENTITY) as tx:
        row = (
            await tx.execute(
                text(
                    "UPDATE twiggy.mcp_tokens SET revoked_at = coalesce(revoked_at, now()) "
                    "WHERE id = :t AND actor_id = :a AND kind = 'external' "
                    "RETURNING id, created_at, expires_at, revoked_at"
                ),
                {"t": token_id, "a": principal.actor_id},
            )
        ).first()
    if row is None:
        raise DomainError(ErrorCode.NOT_FOUND)
    return dict(row._mapping)


async def cleanup_expired(db: Database) -> None:
    """Drop dead credentials and disable expired evaluators. History stays."""
    async with db.transaction(Role.IDENTITY) as tx:
        await tx.execute(text("DELETE FROM twiggy.mcp_tokens WHERE expires_at <= now()"))
        await tx.execute(
            text(
                "DELETE FROM twiggy.web_sessions "
                "WHERE expires_at <= now() OR revoked_at IS NOT NULL"
            )
        )
        await tx.execute(
            text(
                "UPDATE twiggy.actors SET disabled_at = now() "
                "WHERE kind = 'evaluator' AND disabled_at IS NULL AND expires_at <= now()"
            )
        )
