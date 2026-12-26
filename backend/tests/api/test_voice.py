"""POST /api/voice/transcriptions: who may call it, what it accepts, what it keeps."""

import uuid

import pytest

from app.api.voice import MAX_AUDIO_BYTES
from app.commerce.similar import dish_text
from app.connectors.speech import SpeechError
from tests.genie.support import PROFILE
from tests.support.app import register, running_app
from tests.support.commerce import rows

PATH = "/api/voice/transcriptions"
AUDIO = {"content-type": "audio/webm;codecs=opus"}
ON = {
    "enable_voice": True,
    "stt_api_key": "test-key",
    "stt_base_url": "https://speech.test/v1",
    "stt_model": "speech model",
}


class FakeSpeech:
    def __init__(self) -> None:
        self.seen: list[tuple[bytes, str]] = []
        self.hints: list[list[str]] = []
        self.fails = False

    async def transcribe(self, audio: bytes, content_type: str, keyterms=()) -> str:
        self.seen.append((audio, content_type))
        self.hints.append(list(keyterms))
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
    assert (await client.get("/api/session")).json()["features"] == {
        "voice": True,
        "speech": False,
        "memory": False,
        "scheduling": False,
        "tracking": False,
    }


async def test_the_dish_names_of_the_persons_city_help_the_listener(voice, seeded, owner_engine):
    app, client, speech = voice
    headers = await signed_in(app, client)
    await client.post(PATH, content=b"a", headers=headers)
    assert speech.hints == [[]]  # No profile yet: nothing to hint, and the recording is read.

    json_headers = {k: v for k, v in headers.items() if k != "content-type"}
    saved = await client.put("/api/profile", json=PROFILE, headers=json_headers)
    assert saved.status_code == 200, saved.text
    await client.post(PATH, content=b"a", headers=headers)

    names = {
        dish_text(row.name)
        for row in await rows(
            owner_engine,
            "SELECT DISTINCT d.name FROM twiggy.dishes d JOIN twiggy.restaurants r "
            "ON r.id = d.restaurant_id WHERE r.city = 'Pune' AND r.active",
        )
    }
    hinted = speech.hints[1]
    assert hinted and set(hinted) <= names and len(hinted) == len(set(hinted)) <= 50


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
        assert (await client.get("/api/session")).json()["features"] == {
            "voice": False,
            "speech": False,
            "memory": False,
            "scheduling": False,
            "tracking": False,
        }


SPEECH = "/api/voice/speech"
SPEAKS = {
    "enable_voice": True,
    "tts_api_key": "test-key",
    "tts_base_url": "https://speech.test/v1",
    "tts_model": "provider-voice",
}


class FakeVoice:
    def __init__(self) -> None:
        self.said: list[str] = []
        self.fails = False

    async def stream(self, text: str):
        self.said.append(text)
        if self.fails:
            raise SpeechError
        yield b"mp3-"
        yield b"bytes"

    async def close(self) -> None:
        pass


@pytest.fixture
async def speaking(database_urls, owner_engine):
    async with running_app(database_urls[1], owner_engine, **SPEAKS) as (app, client):
        app.state.speaker = voice = FakeVoice()
        yield app, client, voice


async def asked(client, headers, text="private reply") -> str:
    """The words go up in a body. The address that comes back plays them once."""
    response = await client.post(SPEECH, json={"text": text}, headers=headers)
    assert response.status_code == 200, response.text
    return f"{SPEECH}/{response.json()['speech_id']}"


async def test_a_reply_comes_back_as_sound_and_is_not_logged(speaking, capsys, caplog):
    app, client, voice = speaking
    url = await asked(client, await register(app, client))
    assert voice.said == []  # Nothing is bought until the page plays it.
    response = await client.get(url)

    assert response.status_code == 200, response.text
    assert response.content == b"mp3-bytes"
    assert response.headers["content-type"] == "audio/mpeg"
    assert response.headers["cache-control"] == "no-store"
    assert voice.said == ["private reply"]
    assert "private" not in url
    output = capsys.readouterr()
    assert "private reply" not in output.out + output.err + caplog.text
    # Reading replies aloud needs no microphone, so it is on without speech to text.
    assert (await client.get("/api/session")).json()["features"] == {
        "voice": False,
        "speech": True,
        "memory": False,
        "scheduling": False,
        "tracking": False,
    }


async def test_the_sound_plays_once_and_only_for_the_person_who_asked(speaking):
    app, client, voice = speaking
    url = await asked(client, await register(app, client))
    await register(app, client, "someone-else@example.test")
    assert (await client.get(url)).status_code == 404
    assert voice.said == []

    mine = await asked(client, await register(app, client, "third@example.test"))
    assert (await client.get(mine)).status_code == 200
    assert (await client.get(mine)).status_code == 404
    assert (await client.get(f"{SPEECH}/unknown")).status_code == 404


async def test_speech_needs_a_session_and_the_csrf_token(speaking):
    app, client, voice = speaking
    assert (await client.post(SPEECH, json={"text": "a"})).status_code == 401
    assert (await client.get(f"{SPEECH}/x")).status_code == 401
    await register(app, client)
    assert (await client.post(SPEECH, json={"text": "a"})).status_code == 403


@pytest.mark.parametrize("text", ["", "   ", "a" * 2001])
async def test_only_words_of_a_bounded_length_are_spoken(speaking, text):
    app, client, voice = speaking
    refused = await client.post(SPEECH, json={"text": text}, headers=await register(app, client))
    assert refused.status_code == 422 and app.state.speech_waiting == {}


async def test_speech_shares_the_voice_limit_and_a_failure_can_be_retried(speaking):
    app, client, voice = speaking
    headers = await register(app, client)
    voice.fails = True
    failed = await client.get(await asked(client, headers))
    assert failed.status_code == 503
    assert failed.json()["error"]["code"] == "TEMPORARILY_UNAVAILABLE"
    voice.fails = False
    for _ in range(19):
        assert (await client.get(await asked(client, headers))).status_code == 200
    assert (await client.post(SPEECH, json={"text": "a"}, headers=headers)).status_code == 429


async def test_words_nobody_played_are_forgotten(speaking, monkeypatch):
    app, client, voice = speaking
    url = await asked(client, await register(app, client))
    monkeypatch.setattr("app.api.voice.monotonic", lambda: 10**9)
    assert (await client.get(url)).status_code == 404
    assert app.state.speech_waiting == {} and voice.said == []


@pytest.mark.parametrize("overrides", [{}, SPEAKS | {"enable_voice": False}])
async def test_speech_is_off_without_the_flag_and_its_settings(
    database_urls, owner_engine, overrides
):
    async with running_app(database_urls[1], owner_engine, **overrides) as (app, client):
        headers = await register(app, client)
        assert (await client.post(SPEECH, json={"text": "a"}, headers=headers)).status_code == 404
        assert (await client.get(f"{SPEECH}/x")).status_code == 404
