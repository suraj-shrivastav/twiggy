"""The Deepgram adapter, against a fake transport. No live call."""

import json

import httpx
import pytest

from app.connectors.speech import Speaker, SpeechError, Transcriber

BASE = "https://speech.test/v1"


def transcriber(handler) -> Transcriber:
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return Transcriber(BASE, "test-key", "nova-3", "multi", client)


def answer(text: str) -> dict[str, object]:
    return {"results": {"channels": [{"alternatives": [{"transcript": text}]}]}}


async def test_the_audio_is_posted_as_it_is_and_the_transcript_returned():
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=answer("do plate momos"))

    assert await transcriber(handler).transcribe(b"sound", "audio/webm") == "do plate momos"
    [request] = seen
    assert request.method == "POST" and request.url.path == "/v1/listen"
    assert dict(request.url.params) == {
        "model": "nova-3",
        "language": "multi",
        "smart_format": "true",
    }
    assert request.headers["authorization"] == "Token test-key"
    assert request.headers["content-type"] == "audio/webm"
    assert request.content == b"sound"


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(401, json={"err_msg": "secret provider words"}),
        httpx.Response(200, content=b"not json"),
        httpx.Response(200, json={"results": {"channels": []}}),
        httpx.Response(200, json={"results": None}),
        httpx.Response(200, json=answer(None)),  # type: ignore[arg-type]
    ],
)
async def test_a_bad_answer_raises_without_provider_words(response):
    with pytest.raises(SpeechError) as raised:
        await transcriber(lambda _: response).transcribe(b"sound", "audio/webm")
    assert "secret" not in str(raised.value)


async def test_a_timeout_raises_the_same_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    with pytest.raises(SpeechError):
        await transcriber(handler).transcribe(b"sound", "audio/webm")


def speaker(handler) -> Speaker:
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return Speaker(BASE, "test-key", "aura-2-thalia-en", client)


async def heard(voice: Speaker, text: str) -> bytes:
    return b"".join([chunk async for chunk in voice.stream(text)])


async def test_the_words_are_posted_and_the_sound_comes_back_as_it_arrives():
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, content=b"mp3-bytes", headers={"content-type": "audio/mpeg"})

    assert await heard(speaker(handler), "Your order is placed.") == b"mp3-bytes"
    [request] = seen
    assert request.method == "POST" and request.url.path == "/v1/speak"
    assert dict(request.url.params) == {"model": "aura-2-thalia-en", "encoding": "mp3"}
    assert request.headers["authorization"] == "Token test-key"
    assert json.loads(request.content) == {"text": "Your order is placed."}


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(413, json={"err_msg": "secret provider words"}),
        httpx.Response(200, json={"err_msg": "secret provider words"}),
    ],
)
async def test_no_sound_raises_without_provider_words(response):
    with pytest.raises(SpeechError) as raised:
        await heard(speaker(lambda _: response), "hello")
    assert "secret" not in str(raised.value)


async def test_a_slow_voice_raises_the_same_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    with pytest.raises(SpeechError):
        await heard(speaker(handler), "hello")
