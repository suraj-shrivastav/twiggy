"""Request authentication, origin and CSRF checks."""

import hmac
from typing import Annotated

from fastapi import Depends, Request

from app.commerce.service import Commerce
from app.core.auth import SESSION_COOKIE, WebSession, load_session
from app.core.contracts import ErrorCode
from app.core.crypto import digest
from app.core.errors import DomainError

CSRF_COOKIE = "twiggy_csrf"


def require_origin(request: Request) -> None:
    """Browsers send Origin on every write; only our own origins may write."""
    origin = request.headers.get("origin", "")
    settings = request.app.state.settings
    if origin.rstrip("/") not in {
        settings.app_base_url.rstrip("/"),
        settings.api_base_url.rstrip("/"),
    }:
        raise DomainError(ErrorCode.CSRF_FAILED)


def anonymous_csrf(request: Request, nonce: str) -> str:
    return digest(request.app.state.secrets.csrf, f"anonymous:{nonce}")


def _require_token(request: Request, *expected: str) -> None:
    supplied = request.headers.get("x-csrf-token", "").encode()
    if not any(hmac.compare_digest(supplied, value.encode()) for value in expected):
        raise DomainError(ErrorCode.CSRF_FAILED)


async def pre_login_write(request: Request) -> None:
    """Signup, login and recovery: the pre-login nonce, or the current session's token."""
    require_origin(request)
    expected = []
    if nonce := request.cookies.get(CSRF_COOKIE):
        expected.append(anonymous_csrf(request, nonce))
    if session := await load_session(request.app, request.cookies.get(SESSION_COOKIE)):
        expected.append(session.csrf_token)
    _require_token(request, *expected)


async def web_session(request: Request) -> WebSession:
    session = await load_session(request.app, request.cookies.get(SESSION_COOKIE))
    if session is None:
        raise DomainError(ErrorCode.UNAUTHENTICATED)
    return session


async def writing_session(
    request: Request, session: Annotated[WebSession, Depends(web_session)]
) -> WebSession:
    require_origin(request)
    _require_token(request, session.csrf_token)
    return session


def commerce_of(request: Request) -> Commerce:
    service: Commerce = request.app.state.commerce
    return service


Session = Annotated[WebSession, Depends(web_session)]
WritingSession = Annotated[WebSession, Depends(writing_session)]
