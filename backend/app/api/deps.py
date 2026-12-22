"""Request authentication, origin and CSRF checks."""

import hmac
from typing import Annotated

from fastapi import Depends, Request

from app.commerce.service import Commerce
from app.core.auth import SESSION_COOKIE, WebSession, load_session
from app.core.contracts import ErrorCode
from app.core.errors import DomainError


def require_origin(request: Request) -> None:
    """Browsers send Origin on cross-site writes; only our own origins may write."""
    origin = request.headers.get("origin")
    settings = request.app.state.settings
    if origin and origin.rstrip("/") not in {
        settings.app_base_url.rstrip("/"),
        settings.api_base_url.rstrip("/"),
    }:
        raise DomainError(ErrorCode.CSRF_FAILED)


async def web_session(request: Request) -> WebSession:
    session = await load_session(request.app, request.cookies.get(SESSION_COOKIE))
    if session is None:
        raise DomainError(ErrorCode.UNAUTHENTICATED)
    return session


async def writing_session(
    request: Request, session: Annotated[WebSession, Depends(web_session)]
) -> WebSession:
    require_origin(request)
    supplied = request.headers.get("x-csrf-token", "")
    if not hmac.compare_digest(supplied.encode(), session.csrf_token.encode()):
        raise DomainError(ErrorCode.CSRF_FAILED)
    return session


def commerce_of(request: Request) -> Commerce:
    service: Commerce = request.app.state.commerce
    return service


Session = Annotated[WebSession, Depends(web_session)]
WritingSession = Annotated[WebSession, Depends(writing_session)]
