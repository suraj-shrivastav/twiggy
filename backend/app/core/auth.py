"""Server-managed web sessions on top of Supabase Auth.

The browser holds one opaque HttpOnly cookie. Provider tokens stay sealed in the database.
"""

import json
import secrets as random
import time
import uuid
from dataclasses import dataclass
from typing import Any

from fastapi import FastAPI
from sqlalchemy import text

from app.core.contracts import ErrorCode
from app.core.crypto import Secrets, digest
from app.core.errors import DomainError
from app.core.supabase import AuthError, AuthProvider, ProviderSession
from app.core.tokens import Principal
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


async def load_session(app: FastAPI, cookie: str | None) -> WebSession | None:
    """Verify the cookie, refreshing the provider session outside any transaction."""
    if not cookie or len(cookie) > 128:
        return None
    db: Database = app.state.db
    secrets: Secrets = app.state.secrets
    row = await _read(db, digest(secrets.session, cookie))
    if row is None:
        return None
    data = json.loads(secrets.unseal(row.provider_session))
    if data["expires_at"] - time.time() < REFRESH_MARGIN_SECONDS:
        provider: AuthProvider = app.state.auth_provider
        try:
            fresh = await provider.refresh(data["refresh"])
        except AuthError:
            # A competing request may have rotated the token first.
            latest = await _read(db, digest(secrets.session, cookie))
            if latest is None or latest.provider_session == row.provider_session:
                await revoke_session(db, row.id)
                return None
            data = json.loads(secrets.unseal(latest.provider_session))
        else:
            sealed = _sealed(secrets, fresh, data["recovery"])
            async with db.transaction(Role.IDENTITY) as tx:
                await tx.execute(
                    text(
                        "UPDATE twiggy.web_sessions SET provider_session = :new "
                        "WHERE id = :s AND provider_session = :old"
                    ),
                    {"new": sealed, "s": row.id, "old": row.provider_session},
                )
            data["access"] = fresh.access_token
    return WebSession(
        principal=Principal(row.actor_id, row.kind, session_id=row.id),
        csrf_token=csrf_for(secrets, cookie),
        recovery=data["recovery"],
        access_token=data["access"],
    )


async def revoke_all(db: Database, actor_id: uuid.UUID) -> None:
    """After a password reset no earlier session or bearer keeps working."""
    async with db.transaction(Role.IDENTITY) as tx:
        await gate(tx)
        for table in ("web_sessions", "mcp_tokens"):
            await tx.execute(
                text(
                    f"UPDATE twiggy.{table} SET revoked_at = now() "  # noqa: S608
                    "WHERE actor_id = :a AND revoked_at IS NULL"
                ),
                {"a": actor_id},
            )


async def revoke_session(db: Database, session_id: uuid.UUID) -> None:
    async with db.transaction(Role.IDENTITY) as tx:
        await gate(tx)
        await tx.execute(
            text("UPDATE twiggy.web_sessions SET revoked_at = now() WHERE id = :s"),
            {"s": session_id},
        )
