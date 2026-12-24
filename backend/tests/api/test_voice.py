"""POST /api/voice/transcriptions: who may call it, what it accepts, what it keeps."""

import uuid

import pytest

from app.api.voice import MAX_AUDIO_BYTES
from app.connectors.speech import SpeechError
from tests.support.app import register, running_app

PATH = "/api/voice/transcriptions"
AUDIO = {"content-type": "audio/webm;codecs=opus"}
ON = {
    "enable_voice": True,
    "stt_api_key": "test-key",
    "stt_base_url": "https://speech.test/v1",
    "stt_model": "nova-3",
}


class FakeSpeech:
    def __init__(self) -> None:
        self.seen: list[tuple[bytes, str]] = []
        self.fails = False

    async def transcribe(self, audio: bytes, content_type: str) -> str:
        self.seen.append((audio, content_type))
        if self.fails:
            raise SpeechError
        return "private words"

    async def close(self) -> None:
        pass


@pytest.fixture
async def voice(database_urls, owner_engine):
    async with running_app(database_urls[1], owner_engine, **ON) as (app, client):
        app.state.transcriber = speech = FakeSpeech()
        yield app, client, speech


async def signed_in(app, client) -> dict[str, str]:
    return await register(app, client, f"{uuid.uuid4().hex[:8]}@example.test") | AUDIO


async def test_a_recording_comes_back_as_text_and_is_not_logged(voice, capsys, caplog):
    app, client, speech = voice
    headers = await signed_in(app, client)
    response = await client.post(PATH, content=b"private-audio", headers=headers)
    assert response.status_code == 200, response.text
    assert response.json() == {"text": "private words"}
    assert speech.seen == [(b"private-audio", AUDIO["content-type"])]
    output = capsys.readouterr()
    logged = output.out + output.err + caplog.text
    assert "private words" not in logged and "private-audio" not in logged
    assert (await client.get("/api/session")).json()["features"] == {"voice": True}


async def test_it_needs_a_session_and_the_csrf_token(voice):
    app, client, speech = voice
    assert (await client.post(PATH, content=b"a", headers=AUDIO)).status_code == 401
    await signed_in(app, client)
    assert (await client.post(PATH, content=b"a", headers=AUDIO)).status_code == 403
    assert speech.seen == []


async def test_only_audio_of_a_bounded_size_is_sent_on(voice):
    app, client, speech = voice
    headers = await signed_in(app, client)
    wrong = await client.post(
        PATH, content=b"{}", headers=headers | {"content-type": "application/json"}
    )
    assert wrong.status_code == 422
    assert (await client.post(PATH, content=b"", headers=headers)).status_code == 422
    huge = await client.post(PATH, content=bytes(MAX_AUDIO_BYTES + 1), headers=headers)
    assert huge.status_code == 422
    assert speech.seen == []
    # Larger than the limit every other route has.
    assert (await client.post(PATH, content=bytes(100_000), headers=headers)).status_code == 200


async def test_the_twenty_first_call_in_a_minute_waits(voice):
    app, client, speech = voice
    headers = await signed_in(app, client)
    for _ in range(20):
        assert (await client.post(PATH, content=b"a", headers=headers)).status_code == 200
    refused = await client.post(PATH, content=b"a", headers=headers)
    assert refused.status_code == 429
    assert 1 <= int(refused.headers["retry-after"]) <= 60
    assert len(speech.seen) == 20


async def test_a_provider_failure_is_a_retryable_error(voice):
    app, client, speech = voice
    speech.fails = True
    response = await client.post(PATH, content=b"a", headers=await signed_in(app, client))
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "TEMPORARILY_UNAVAILABLE"


@pytest.mark.parametrize("overrides", [{}, ON | {"enable_voice": False}, {"enable_voice": True}])
async def test_voice_is_off_without_the_flag_and_every_setting(
    database_urls, owner_engine, overrides
):
    async with running_app(database_urls[1], owner_engine, **overrides) as (app, client):
        headers = await signed_in(app, client)
        assert (await client.post(PATH, content=b"a", headers=headers)).status_code == 404
        assert (await client.get("/api/session")).json()["features"] == {"voice": False}
