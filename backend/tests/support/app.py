"""A real application on the disposable database, with only Supabase Auth replaced."""

import asyncio
import logging
import uuid
from contextlib import asynccontextmanager, contextmanager

import httpx

from app.core.settings import Settings
from app.core.supabase import AuthError, ProviderSession
from app.main import create_app

ORIGIN = "http://localhost:3000"
SECRET = "test-only-secret-value-0123456789abcdef"


class FakeAuth:
    """Behaves like Supabase Auth at the boundary: accounts, codes, refresh, logout."""

    def __init__(self, owner_engine):
        self.owner_engine = owner_engine
        self.users: dict[str, tuple[uuid.UUID, str]] = {}
        self.codes: dict[str, str] = {}
        self.signed_out: list[str] = []
        self.refreshes = 0
        self.used: set[str] = set()
        self.refresh_started = asyncio.Event()
        self.expires_in = 3600

    async def _user(self, email, password):
        from sqlalchemy import text

        user_id = uuid.uuid4()
        async with self.owner_engine.begin() as connection:
            await connection.execute(text("INSERT INTO auth.users VALUES (:i)"), {"i": user_id})
        self.users[email] = (user_id, password)
        return user_id

    def _session(self, email):
        return ProviderSession(
            user_id=self.users[email][0],
            access_token=f"access-{uuid.uuid4().hex}",
            refresh_token=f"refresh-{email}#{uuid.uuid4().hex}",
            expires_in=self.expires_in,
        )

    async def signup(self, email, password, redirect_to, challenge):
        if email not in self.users:
            await self._user(email, password)
        self.codes[f"code-{email}"] = email

    async def login(self, email, password):
        if self.users.get(email, (None, None))[1] != password:
            raise AuthError("invalid credentials")
        return self._session(email)

    async def recover(self, email, redirect_to, challenge):
        if email in self.users:
            self.codes[f"recover-{email}"] = email

    async def exchange(self, code, verifier):
        email = self.codes.pop(code, None)
        if not email or not verifier:
            raise AuthError("invalid code")
        return self._session(email)

    async def refresh(self, refresh_token):
        """A refresh token works once, and the provider takes a moment to answer."""
        self.refreshes += 1
        email = refresh_token.removeprefix("refresh-").split("#")[0]
        used = refresh_token in self.used
        self.used.add(refresh_token)
        self.refresh_started.set()
        await asyncio.sleep(0.05)
        if used or email in self.signed_out:
            raise AuthError("revoked")
        return self._session(email)

    async def update_password(self, access_token, password):
        for email, (user_id, _) in self.users.items():
            self.users[email] = (user_id, password)

    async def logout(self, access_token):
        self.signed_out.append(access_token)


def settings_for(database_url, **overrides):
    values = {
        "database_url": database_url,
        "session_secret": SECRET,
        "csrf_secret": SECRET + "c",
        "token_digest_secret": SECRET + "t",
        "data_encryption_key": SECRET + "e",
        "rate_limit_ip_secret": SECRET + "r",
        "app_base_url": ORIGIN,
    } | overrides
    return Settings(_env_file=None, **values)


@asynccontextmanager
async def running_app(database_url, owner_engine, client_ip="203.0.113.7", **overrides):
    app = create_app(settings_for(database_url, **overrides))
    app.state.auth_provider = FakeAuth(owner_engine)
    transport = httpx.ASGITransport(app=app, client=(client_ip, 4242))
    try:
        async with httpx.AsyncClient(
            transport=transport, base_url="http://localhost:8000", headers={"origin": ORIGIN}
        ) as client:
            yield app, client
    finally:
        await app.state.db.dispose()


@contextmanager
def logged():
    """The telemetry lines written meanwhile, oldest first."""
    records: list[logging.LogRecord] = []

    def keep(record: logging.LogRecord) -> bool:
        records.append(record)
        return True

    # A filter, not a handler: starting an app replaces the logger's handlers.
    logger = logging.getLogger("twiggy")
    logger.addFilter(keep)
    try:
        yield records
    finally:
        logger.removeFilter(keep)


async def anonymous(client):
    """The CSRF header a browser sends before it is signed in."""
    return {"x-csrf-token": (await client.get("/api/session")).json()["csrf_token"]}


async def register(app, client, email=None):
    """Sign up, verify the emailed code and log in. Returns the CSRF header."""
    email = email or f"{uuid.uuid4().hex[:8]}@example.test"
    body = {"email": email, "password": "correct horse battery"}
    headers = await anonymous(client)
    assert (await client.post("/api/auth/signup", json=body, headers=headers)).status_code == 202
    assert (await client.post("/api/auth/login", json=body, headers=headers)).status_code == 200
    state = (await client.get("/api/session")).json()
    return {"x-csrf-token": state["csrf_token"]}
