"""Turns one short recording into text, and one reply into sound. Nothing is stored."""

import asyncio
import uuid
from collections import deque
from collections.abc import AsyncIterator
from math import ceil
from secrets import token_urlsafe
from time import monotonic
from typing import Annotated, Any

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from pydantic import StringConstraints

from app.api.deps import Session, WritingSession
from app.connectors.speech import SpeechError
from app.core.contracts import ErrorCode, Strict
from app.core.errors import DomainError
from app.core.limits import VOICE_PATH
from app.core.telemetry import event

router = APIRouter(tags=["voice"])
# The server does not decode audio. The browser stops at 60 seconds; this bounds the rest.
MAX_AUDIO_BYTES = 10 * 1024 * 1024
CALLS_PER_MINUTE = 20


class Transcript(Strict):
    text: str


def _count(calls: deque[float], now: float) -> None:
    """One process serves the app, so the count lives in memory."""
    while calls and calls[0] <= now - 60:
        calls.popleft()
    if len(calls) >= CALLS_PER_MINUTE:
        wait = max(1, ceil(calls[0] + 60 - now))
        raise DomainError(ErrorCode.RATE_LIMITED, retry_after_seconds=wait)
    calls.append(now)


async def _audio(request: Request) -> bytes:
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_AUDIO_BYTES:
            raise DomainError(ErrorCode.INVALID_ARGUMENT, fields=["audio"])
    if not body:
        raise DomainError(ErrorCode.INVALID_ARGUMENT, fields=["audio"])
    return bytes(body)


@router.post(
    VOICE_PATH,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {"audio/*": {"schema": {"type": "string", "format": "binary"}}},
        }
    },
)
async def transcribe(request: Request, session: WritingSession) -> Transcript:
    state = request.app.state
    if state.transcriber is None:
        raise DomainError(ErrorCode.NOT_FOUND)
    content_type = request.headers.get("content-type", "")
    if not content_type.startswith("audio/"):
        raise DomainError(ErrorCode.INVALID_ARGUMENT, fields=["content-type"])
    _count(state.voice_calls[session.principal.actor_id], monotonic())
    audio, hints = await asyncio.gather(_audio(request), _hints(request, session))
    try:
        text = await state.transcriber.transcribe(audio, content_type, hints)
    except SpeechError as error:
        event("transcription_failed")
        raise DomainError(ErrorCode.TEMPORARILY_UNAVAILABLE) from error
    return Transcript(text=text[:4096])


async def _hints(request: Request, session: WritingSession) -> list[str]:
    """Dish names of the person's city, so the listener hears food words right. Without
    them the recording is still read."""
    commerce = request.app.state.commerce
    if commerce is None:
        return []
    try:
        return list(await commerce.spoken_hints(session.principal))
    except Exception as error:
        event("speech_hints_failed", reason=type(error).__name__)
        return []


SPEECH_PATH = "/api/voice/speech"
# The page plays a reply at once. Words nobody played are dropped after this long.
SPEECH_WAIT_SECONDS = 60
SPEECH_WAITING = 500


class Said(Strict):
    # The provider reads at most 2,000 characters in one call.
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class Speech(Strict):
    speech_id: str


def _speaker(request: Request) -> Any:
    if request.app.state.speaker is None:
        raise DomainError(ErrorCode.NOT_FOUND)
    return request.app.state.speaker


@router.post(SPEECH_PATH)
async def say(body: Said, request: Request, session: WritingSession) -> Speech:
    """Takes Genie's reply to read aloud. The words travel in a body, never in an address,
    and stay in memory until the page plays them once."""
    _speaker(request)
    state, now = request.app.state, monotonic()
    _count(state.voice_calls[session.principal.actor_id], now)
    waiting: dict[str, tuple[uuid.UUID, str, float]] = state.speech_waiting
    for old in [key for key, (_, _, until) in waiting.items() if until <= now]:
        del waiting[old]
    while len(waiting) >= SPEECH_WAITING:
        del waiting[next(iter(waiting))]
    speech_id = token_urlsafe(24)
    waiting[speech_id] = (session.principal.actor_id, body.text, now + SPEECH_WAIT_SECONDS)
    return Speech(speech_id=speech_id)


@router.get(
    SPEECH_PATH + "/{speech_id}",
    response_class=StreamingResponse,
    responses={
        200: {"content": {"audio/mpeg": {"schema": {"type": "string", "format": "binary"}}}}
    },
)
async def play(speech_id: str, request: Request, session: Session) -> StreamingResponse:
    """The sound of one reply, sent on as the provider makes it. On any error the reply
    stays on screen, unread."""
    speaker = _speaker(request)
    waiting = request.app.state.speech_waiting
    actor, text, until = waiting.get(speech_id, (None, "", 0.0))
    if actor != session.principal.actor_id:
        raise DomainError(ErrorCode.NOT_FOUND)
    del waiting[speech_id]
    if until <= monotonic():
        raise DomainError(ErrorCode.NOT_FOUND)
    sound = speaker.stream(text)
    try:  # The first part decides between sound and an error the page can act on.
        first = await anext(sound)
    except (SpeechError, StopAsyncIteration) as error:
        event("speech_failed")
        raise DomainError(ErrorCode.TEMPORARILY_UNAVAILABLE) from error

    async def parts() -> AsyncIterator[bytes]:
        yield first
        try:
            async for part in sound:
                yield part
        except SpeechError:  # The headers are sent. The sound just ends early.
            event("speech_failed")

    return StreamingResponse(
        parts(), media_type="audio/mpeg", headers={"Cache-Control": "no-store"}
    )
