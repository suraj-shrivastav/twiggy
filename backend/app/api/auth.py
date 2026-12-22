"""Signup, verification, login, recovery and logout through built-in Supabase Auth."""

import base64
import hashlib
import json
import secrets as random
from typing import Annotated

from cryptography.exceptions import InvalidTag
from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import Field

from app.api.deps import WritingSession, require_origin
from app.core.auth import SESSION_COOKIE, create_session, load_session, revoke_session
from app.core.contracts import ErrorCode, Strict
from app.core.errors import DomainError
from app.core.supabase import AuthError, ProviderSession

router = APIRouter(prefix="/api", tags=["auth"])
PKCE_COOKIE = "twiggy_pkce"

Email = Annotated[str, Field(min_length=3, max_length=254, pattern=r"^[^@\s]+@[^@\s]+$")]
Password = Annotated[str, Field(min_length=8, max_length=72)]


class Credentials(Strict):
    email: Email
    password: Password


class RecoverInput(Strict):
    email: Email


class ResetInput(Strict):
    password: Password


class SessionState(Strict):
    signed_in: bool
    profile_complete: bool
    csrf_token: str | None
    features: dict[str, bool]


def _cookie(request: Request, response: Response, name: str, value: str, age: int) -> None:
    response.set_cookie(
        name,
        value,
        max_age=age,
        path="/",
        httponly=True,
        samesite="lax",
        secure=request.app.state.settings.api_base_url.startswith("https://"),
    )


def _start_pkce(request: Request, response: Response, flow: str) -> str:
    """Bind the emailed link to this browser and return the S256 challenge."""
    verifier = random.token_urlsafe(48)
    sealed = request.app.state.secrets.seal(json.dumps([verifier, flow]).encode())
    _cookie(request, response, PKCE_COOKIE, base64.urlsafe_b64encode(sealed).decode(), 3600)
    hashed = hashlib.sha256(verifier.encode()).digest()
    return base64.urlsafe_b64encode(hashed).decode().rstrip("=")


async def _sign_in(
    request: Request,
    response: Response,
    provider_session: ProviderSession,
    recovery: bool = False,
) -> None:
    state = request.app.state
    ttl = state.settings.web_session_ttl_seconds
    cookie = await create_session(state.db, state.secrets, provider_session, ttl, recovery)
    _cookie(request, response, SESSION_COOKIE, cookie, ttl)


@router.post("/auth/signup", status_code=202, dependencies=[Depends(require_origin)])
async def signup(body: Credentials, request: Request, response: Response) -> dict[str, str]:
    """The answer is the same whether or not the account already exists."""
    challenge = _start_pkce(request, response, "signup")
    redirect = request.app.state.settings.supabase_auth_redirect_url
    try:
        await request.app.state.auth_provider.signup(body.email, body.password, redirect, challenge)
    except AuthError as error:
        raise DomainError(ErrorCode.INVALID_ARGUMENT) from error
    return {"status": "verification_sent"}


@router.post("/auth/login", dependencies=[Depends(require_origin)])
async def login(body: Credentials, request: Request, response: Response) -> dict[str, str]:
    try:
        provider_session = await request.app.state.auth_provider.login(body.email, body.password)
    except AuthError as error:
        raise DomainError(ErrorCode.UNAUTHENTICATED) from error
    await _sign_in(request, response, provider_session)
    return {"status": "signed_in"}


@router.post("/auth/recover", status_code=202, dependencies=[Depends(require_origin)])
async def recover(body: RecoverInput, request: Request, response: Response) -> dict[str, str]:
    challenge = _start_pkce(request, response, "recovery")
    redirect = request.app.state.settings.supabase_auth_redirect_url
    try:
        await request.app.state.auth_provider.recover(body.email, redirect, challenge)
    except AuthError:
        pass  # Never reveal whether the account exists.
    return {"status": "recovery_sent"}


@router.get("/auth/callback")
async def callback(request: Request, code: str = "") -> RedirectResponse:
    """Exchange the one-time code, then redirect so the code leaves the address bar."""
    base = request.app.state.settings.app_base_url.rstrip("/")
    try:
        sealed = base64.urlsafe_b64decode(request.cookies.get(PKCE_COOKIE, ""))
        verifier, flow = json.loads(request.app.state.secrets.unseal(sealed))
        provider_session = await request.app.state.auth_provider.exchange(code[:512], verifier)
    except (AuthError, ValueError, IndexError, InvalidTag):
        # Verified in another browser, or a used or expired link: sign in normally.
        return RedirectResponse(f"{base}/?auth=sign_in", status_code=303)
    target = f"{base}/?auth={'reset' if flow == 'recovery' else 'verified'}"
    response = RedirectResponse(target, status_code=303)
    await _sign_in(request, response, provider_session, recovery=flow == "recovery")
    response.delete_cookie(PKCE_COOKIE, path="/")
    return response


@router.post("/auth/reset", status_code=204)
async def reset(body: ResetInput, request: Request, session: WritingSession) -> Response:
    """Only a session opened from a recovery link may set a new password, once."""
    if not session.recovery:
        raise DomainError(ErrorCode.UNAUTHENTICATED)
    try:
        await request.app.state.auth_provider.update_password(session.access_token, body.password)
    except AuthError as error:
        raise DomainError(ErrorCode.INVALID_ARGUMENT) from error
    assert session.principal.session_id
    await revoke_session(request.app.state.db, session.principal.session_id)
    response = Response(status_code=204)
    response.delete_cookie(SESSION_COOKIE, path="/")
    return response


@router.post("/auth/logout", status_code=204)
async def logout(request: Request, session: WritingSession) -> Response:
    assert session.principal.session_id
    await revoke_session(request.app.state.db, session.principal.session_id)
    try:
        await request.app.state.auth_provider.logout(session.access_token)
    except (AuthError, DomainError):
        pass  # The local session is already revoked.
    response = Response(status_code=204)
    response.delete_cookie(SESSION_COOKIE, path="/")
    return response


@router.get("/session")
async def session_state(request: Request) -> SessionState:
    session = await load_session(request.app, request.cookies.get(SESSION_COOKIE))
    if session is None:
        return SessionState(signed_in=False, profile_complete=False, csrf_token=None, features={})
    from app.api.profile import read_profile

    profile = await read_profile(request.app, session.principal.actor_id)
    return SessionState(
        signed_in=True,
        profile_complete=profile is not None,
        csrf_token=session.csrf_token,
        features={},
    )
