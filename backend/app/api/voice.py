"""Turns one short recording into text. Nothing is stored: the person edits it, then sends."""

from collections import deque
from math import ceil
from time import monotonic

from fastapi import APIRouter, Request

from app.api.deps import WritingSession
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
    audio = await _audio(request)
    try:
        text = await state.transcriber.transcribe(audio, content_type)
    except SpeechError as error:
        event("transcription_failed")
        raise DomainError(ErrorCode.TEMPORARILY_UNAVAILABLE) from error
    return Transcript(text=text[:4096])
