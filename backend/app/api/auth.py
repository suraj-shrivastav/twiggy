"""Signup, verification, login, recovery and logout through built-in Supabase Auth."""

import base64
import hashlib
import json
import secrets as random
import uuid
from typing import Annotated, Literal

from cryptography.exceptions import InvalidTag
from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import Field

from app.api.deps import (
    CSRF_COOKIE,
    WritingSession,
    anonymous_csrf,
    pre_login_write,
)
from app.api.profile import read_profile
from app.core.auth import (
    SESSION_COOKIE,
    WebSession,
    claim_password_reset,
    create_session,
    load_session,
    release_password_reset,
    revoke_all,
    revoke_session,
)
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
    authenticated: bool
    actor_id: uuid.UUID | None
    profile_complete: bool
    csrf_token: str
    features: dict[str, bool]


class SignupResult(Strict):
    verification_required: bool


class Accepted(Strict):
    status: Literal["accepted"]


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


def _anonymous_state(request: Request, response: Response) -> SessionState:
    """Signed out, with the nonce a browser needs before it may sign in."""
    nonce = request.cookies.get(CSRF_COOKIE, "")
    if not 20 <= len(nonce) <= 128:
        nonce = random.token_urlsafe(32)
    _cookie(request, response, CSRF_COOKIE, nonce, 86_400)
    return SessionState(
        authenticated=False,
        actor_id=None,
        profile_complete=False,
        csrf_token=anonymous_csrf(request, nonce),
        features={},
    )


async def _state(request: Request, session: WebSession) -> SessionState:
    profile = await read_profile(request.app, session.principal.actor_id)
    return SessionState(
        authenticated=True,
        actor_id=session.principal.actor_id,
        profile_complete=profile is not None,
        csrf_token=session.csrf_token,
        features={
            "voice": request.app.state.transcriber is not None,
            "speech": request.app.state.speaker is not None,
            "memory": request.app.state.settings.enable_preference_memory,
            "scheduling": request.app.state.commerce.scheduling,
            "tracking": request.app.state.settings.enable_live_tracking,
        },
    )


async def _sign_in(
    request: Request,
    response: Response,
    provider_session: ProviderSession,
    recovery: bool = False,
) -> str:
    state = request.app.state
    ttl = state.settings.web_session_ttl_seconds
    cookie = await create_session(state.db, state.secrets, provider_session, ttl, recovery)
    _cookie(request, response, SESSION_COOKIE, cookie, ttl)
    return cookie


@router.post("/auth/signup", status_code=202, dependencies=[Depends(pre_login_write)])
async def signup(body: Credentials, request: Request, response: Response) -> SignupResult:
    """The answer is the same whether or not the account already exists."""
    challenge = _start_pkce(request, response, "signup")
    redirect = request.app.state.settings.supabase_auth_redirect_url
    try:
        await request.app.state.auth_provider.signup(body.email, body.password, redirect, challenge)
    except AuthError as error:
        raise DomainError(ErrorCode.INVALID_ARGUMENT) from error
    return SignupResult(verification_required=True)


@router.post("/auth/login", dependencies=[Depends(pre_login_write)])
async def login(body: Credentials, request: Request, response: Response) -> SessionState:
    try:
        provider_session = await request.app.state.auth_provider.login(body.email, body.password)
    except AuthError as error:
        raise DomainError(ErrorCode.UNAUTHENTICATED) from error
    cookie = await _sign_in(request, response, provider_session)
    session = await load_session(request.app, cookie)
    assert session
    return await _state(request, session)


@router.post("/auth/recover", status_code=202, dependencies=[Depends(pre_login_write)])
async def recover(body: RecoverInput, request: Request, response: Response) -> Accepted:
    challenge = _start_pkce(request, response, "recovery")
    redirect = request.app.state.settings.supabase_auth_redirect_url
    try:
        await request.app.state.auth_provider.recover(body.email, redirect, challenge)
    except AuthError:
        pass  # Never reveal whether the account exists.
    return Accepted(status="accepted")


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
    """Only a session opened from a recovery link may set a new password, once.

    If the provider's answer is lost, the session stays revoked and the password is
    never sent again: the user signs in, or asks for a new link.
    """
    if not session.recovery:
        raise DomainError(ErrorCode.UNAUTHENTICATED)
    state = request.app.state
    session_id = session.principal.session_id
    assert session_id
    await claim_password_reset(state.db, session.principal)
    try:
        await state.auth_provider.update_password(session.access_token, body.password)
    except AuthError as error:
        await release_password_reset(state.db, session.principal.actor_id, session_id)
        raise DomainError(ErrorCode.INVALID_ARGUMENT) from error
    except DomainError as error:
        if error.code is ErrorCode.RATE_LIMITED:  # Turned away before it was processed.
            await release_password_reset(state.db, session.principal.actor_id, session_id)
        raise
    await revoke_all(state.db, session.principal.actor_id)
    response = Response(status_code=204)
    response.delete_cookie(SESSION_COOKIE, path="/")
    return response


@router.post("/auth/logout")
async def logout(request: Request, response: Response, session: WritingSession) -> SessionState:
    assert session.principal.session_id
    await revoke_session(
        request.app.state.db, session.principal.actor_id, session.principal.session_id
    )
    try:
        await request.app.state.auth_provider.logout(session.access_token)
    except (AuthError, DomainError):
        pass  # The local session is already revoked.
    response.delete_cookie(SESSION_COOKIE, path="/")
    return _anonymous_state(request, response)


@router.get("/session")
async def session_state(request: Request, response: Response) -> SessionState:
    session = await load_session(request.app, request.cookies.get(SESSION_COOKIE))
    if session is None:
        return _anonymous_state(request, response)
    return await _state(request, session)
