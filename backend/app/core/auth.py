"""Server-managed web sessions on top of Supabase Auth.

The browser holds one opaque HttpOnly cookie. Provider tokens stay sealed in the database.
"""

import asyncio
import json
import secrets as random
import time
import uuid
from dataclasses import dataclass
from typing import Any
from weakref import WeakValueDictionary

from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.core.contracts import ErrorCode
from app.core.crypto import Secrets, digest
from app.core.errors import DomainError
from app.core.supabase import AuthError, AuthProvider, ProviderSession
from app.core.tokens import Principal, gated
from app.db.gate import gate
from app.db.session import Database, Role

__all__ = ["AuthError", "ProviderSession", "WebSession", "create_session", "load_session"]

SESSION_COOKIE = "twiggy_session"
REFRESH_MARGIN_SECONDS = 60


@dataclass(frozen=True, repr=False)
class WebSession:
    principal: Principal
    csrf_token: str
    recovery: bool
    access_token: str


def _sealed(secrets: Secrets, provider: ProviderSession, recovery: bool) -> bytes:
    return secrets.seal(
        json.dumps(
            {
                "access": provider.access_token,
                "refresh": provider.refresh_token,
                "expires_at": time.time() + provider.expires_in,
                "recovery": recovery,
            }
        ).encode()
    )


def csrf_for(secrets: Secrets, cookie: str) -> str:
    return digest(secrets.csrf, cookie)


async def create_session(
    db: Database,
    secrets: Secrets,
    provider: ProviderSession,
    ttl_seconds: int,
    recovery: bool = False,
) -> str:
    """Link the verified subject to one actor and return the new cookie value."""
    cookie = random.token_urlsafe(32)
    async with db.transaction(Role.IDENTITY) as tx:
        await tx.execute(
            text(
                "INSERT INTO twiggy.actors (kind, auth_user_id) VALUES ('customer', :u) "
                "ON CONFLICT (auth_user_id) DO NOTHING"
            ),
            {"u": provider.user_id},
        )
        actor = (
            await tx.execute(
                text(
                    "SELECT id FROM twiggy.actors WHERE auth_user_id = :u AND disabled_at IS NULL"
                ),
                {"u": provider.user_id},
            )
        ).scalar_one_or_none()
        if actor is None:
            raise DomainError(ErrorCode.UNAUTHENTICATED)
        await tx.execute(
            text(
                "INSERT INTO twiggy.web_sessions "
                "(actor_id, cookie_digest, csrf_digest, provider_session, expires_at) "
                "VALUES (:a, :cookie, :csrf, :sealed, now() + make_interval(secs => :ttl))"
            ),
            {
                "a": actor,
                "cookie": digest(secrets.session, cookie),
                "csrf": digest(secrets.csrf, csrf_for(secrets, cookie)),
                "sealed": _sealed(secrets, provider, recovery),
                "ttl": ttl_seconds,
            },
        )
    return cookie


async def _read(db: Database, cookie_digest: str) -> Any:
    async with db.transaction(Role.IDENTITY) as tx:
        return (
            await tx.execute(
                text(
                    "SELECT s.id, s.actor_id, s.provider_session, a.kind "
                    "FROM twiggy.web_sessions s JOIN twiggy.actors a ON a.id = s.actor_id "
                    "WHERE s.cookie_digest = :d AND s.revoked_at IS NULL AND s.expires_at > now() "
                    "AND a.disabled_at IS NULL"
                ),
                {"d": cookie_digest},
            )
        ).first()


# One refresh per session at a time. A refresh token works once, and the single deployed
# instance makes an in-process lock enough. An entry goes away with its last waiter.
_refreshing: WeakValueDictionary[uuid.UUID, asyncio.Lock] = WeakValueDictionary()


def _due(data: dict[str, Any]) -> bool:
    return bool(data["expires_at"] - time.time() < REFRESH_MARGIN_SECONDS)


async def _refreshed(app: FastAPI, cookie_digest: str, session_id: uuid.UUID) -> Any:
    """Current provider data, rotating it if still due. None once the session is over."""
    db: Database = app.state.db
    secrets: Secrets = app.state.secrets
    lock = _refreshing.setdefault(session_id, asyncio.Lock())
    async with lock:
        row = await _read(db, cookie_digest)  # A request ahead of us may have rotated it.
        if row is None:
            return None
        data = json.loads(secrets.unseal(row.provider_session))
        if not _due(data):
            return data
        provider: AuthProvider = app.state.auth_provider
        try:
            fresh = await provider.refresh(data["refresh"])
        except AuthError:
            await revoke_session(db, row.actor_id, row.id)
            return None
        sealed = _sealed(secrets, fresh, data["recovery"])
        async with db.transaction(Role.IDENTITY) as tx:
            saved = await tx.execute(
                text(
                    "UPDATE twiggy.web_sessions SET provider_session = :new "
                    "WHERE id = :s AND revoked_at IS NULL AND expires_at > clock_timestamp()"
                ),
                {"new": sealed, "s": row.id},
            )
        if not saved.rowcount:  # Signed out while the provider was answering.
            return None
        return json.loads(secrets.unseal(sealed))


async def load_session(app: FastAPI, cookie: str | None) -> WebSession | None:
    """Verify the cookie, refreshing the provider session outside any transaction."""
    if not cookie or len(cookie) > 128:
        return None
    db: Database = app.state.db
    secrets: Secrets = app.state.secrets
    cookie_digest = digest(secrets.session, cookie)
    row = await _read(db, cookie_digest)
    if row is None:
        return None
    data = json.loads(secrets.unseal(row.provider_session))
    if _due(data):
        data = await _refreshed(app, cookie_digest, row.id)
        if data is None:
            return None
    return WebSession(
        principal=Principal(row.actor_id, row.kind, session_id=row.id),
        csrf_token=csrf_for(secrets, cookie),
        recovery=data["recovery"],
        access_token=data["access"],
    )


async def _revoke_everything(tx: AsyncConnection, actor_id: uuid.UUID) -> None:
    for table in ("web_sessions", "mcp_tokens"):
        await tx.execute(
            text(
                f"UPDATE twiggy.{table} SET revoked_at = now() "  # noqa: S608
                "WHERE actor_id = :a AND revoked_at IS NULL"
            ),
            {"a": actor_id},
        )


async def claim_password_reset(db: Database, principal: Principal) -> None:
    """Use up the recovery session, and every other credential, before the provider is asked.

    Only one request can win: a second finds its session already revoked.
    """
    async with gated(db, principal, Role.IDENTITY) as tx:
        await _revoke_everything(tx, principal.actor_id)


async def release_password_reset(db: Database, actor_id: uuid.UUID, session_id: uuid.UUID) -> None:
    """The provider certainly changed nothing, so this one recovery session may try again."""
    async with db.transaction(Role.IDENTITY) as tx:
        await gate(tx, actor_id)
        await tx.execute(
            text("UPDATE twiggy.web_sessions SET revoked_at = NULL WHERE id = :s"),
            {"s": session_id},
        )


async def revoke_all(db: Database, actor_id: uuid.UUID) -> None:
    """Also ends anything opened with the old password while it was being changed."""
    async with db.transaction(Role.IDENTITY) as tx:
        await gate(tx, actor_id)
        await _revoke_everything(tx, actor_id)


async def revoke_session(db: Database, actor_id: uuid.UUID, session_id: uuid.UUID) -> None:
    async with db.transaction(Role.IDENTITY) as tx:
        await gate(tx, actor_id)
        await tx.execute(
            text("UPDATE twiggy.web_sessions SET revoked_at = now() WHERE id = :s"),
            {"s": session_id},
        )
