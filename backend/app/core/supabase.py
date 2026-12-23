"""Built-in Supabase Auth over HTTPS with the publishable key only."""

import re
import uuid
from dataclasses import dataclass
from typing import Any, Protocol

import httpx

from app.core.contracts import ErrorCode
from app.core.errors import DomainError
from app.core.telemetry import event

_CODE = re.compile(r"[a-z0-9_]{1,64}")


class AuthError(Exception):
    """The provider refused the credential or request."""


@dataclass(frozen=True, repr=False)
class ProviderSession:
    user_id: uuid.UUID
    access_token: str
    refresh_token: str
    expires_in: int


class AuthProvider(Protocol):
    async def signup(self, email: str, password: str, redirect_to: str, challenge: str) -> None: ...
    async def login(self, email: str, password: str) -> ProviderSession: ...
    async def recover(self, email: str, redirect_to: str, challenge: str) -> None: ...
    async def exchange(self, code: str, verifier: str) -> ProviderSession: ...
    async def refresh(self, refresh_token: str) -> ProviderSession: ...
    async def update_password(self, access_token: str, password: str) -> None: ...
    async def logout(self, access_token: str) -> None: ...


def _refusal_code(response: httpx.Response) -> str:
    """The provider's own short code. Anything else might echo what the user typed."""
    try:
        code = response.json().get("error_code")
    except (ValueError, AttributeError):
        return "unknown"
    return code if isinstance(code, str) and _CODE.fullmatch(code) else "unknown"


class SupabaseAuth:
    def __init__(self, url: str, publishable_key: str) -> None:
        self.base = url.rstrip("/") + "/auth/v1"
        self.key = publishable_key
        # One client for the app, so calls reuse the open TLS connection.
        self.http = httpx.AsyncClient(timeout=10)

    async def close(self) -> None:
        await self.http.aclose()

    async def _call(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
        access_token: str | None = None,
        params: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        headers = {"apikey": self.key}
        if access_token:
            headers["Authorization"] = f"Bearer {access_token}"
        try:
            response = await self.http.request(
                method, self.base + path, json=body, headers=headers, params=params
            )
        except httpx.HTTPError as error:
            raise DomainError(ErrorCode.TEMPORARILY_UNAVAILABLE) from error
        if response.status_code == 429:
            raise DomainError(ErrorCode.RATE_LIMITED, retry_after_seconds=60)
        if response.status_code >= 500:
            raise DomainError(ErrorCode.TEMPORARILY_UNAVAILABLE)
        if response.status_code >= 400:
            event(
                "auth_provider_refused",
                status_code=response.status_code,
                error_code=_refusal_code(response),
            )
            raise AuthError(str(response.status_code))
        data: dict[str, Any] = response.json() if response.content else {}
        return data

    @staticmethod
    def _session(data: dict[str, Any]) -> ProviderSession:
        return ProviderSession(
            user_id=uuid.UUID(data["user"]["id"]),
            access_token=data["access_token"],
            refresh_token=data["refresh_token"],
            expires_in=int(data.get("expires_in", 3600)),
        )

    async def signup(self, email: str, password: str, redirect_to: str, challenge: str) -> None:
        await self._call(
            "POST",
            "/signup",
            {
                "email": email,
                "password": password,
                "code_challenge": challenge,
                "code_challenge_method": "s256",
            },
            params={"redirect_to": redirect_to},
        )

    async def login(self, email: str, password: str) -> ProviderSession:
        body = {"email": email, "password": password}
        return self._session(
            await self._call("POST", "/token", body, params={"grant_type": "password"})
        )

    async def recover(self, email: str, redirect_to: str, challenge: str) -> None:
        await self._call(
            "POST",
            "/recover",
            {"email": email, "code_challenge": challenge, "code_challenge_method": "s256"},
            params={"redirect_to": redirect_to},
        )

    async def exchange(self, code: str, verifier: str) -> ProviderSession:
        body = {"auth_code": code, "code_verifier": verifier}
        return self._session(
            await self._call("POST", "/token", body, params={"grant_type": "pkce"})
        )

    async def refresh(self, refresh_token: str) -> ProviderSession:
        body = {"refresh_token": refresh_token}
        return self._session(
            await self._call("POST", "/token", body, params={"grant_type": "refresh_token"})
        )

    async def update_password(self, access_token: str, password: str) -> None:
        await self._call("PUT", "/user", {"password": password}, access_token=access_token)

    async def logout(self, access_token: str) -> None:
        await self._call("POST", "/logout", access_token=access_token, params={"scope": "local"})
