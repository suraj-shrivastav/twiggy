"""AI clients are optional, independent, and validated only when a key enables them."""

import pytest
from pydantic import ValidationError

from tests.support.app import settings_for

URL = "postgresql+asyncpg://unused@localhost/unused"
LLM = {"llm_base_url": "https://llm.test/api/v1", "llm_api_key": "k", "llm_model": "m"}
TTS = {
    "tts_base_url": "https://tts.test/v1",
    "tts_api_key": "k",
    "tts_model": "m",
    "tts_voice": "v",
}
EMBEDDING = {
    "embedding_provider": "p",
    "embedding_base_url": "https://e.test/v1",
    "embedding_api_key": "k",
    "embedding_model": "m",
    "embedding_model_revision": "r",
    "embedding_dimensions": 8,
}


def test_no_keys_means_every_client_is_off_even_with_urls_present():
    settings = settings_for(URL, llm_base_url="https://llm.test/v1", llm_model="m")
    assert settings.enabled_providers() == set()


def test_complete_clients_are_enabled_independently():
    assert settings_for(URL, **LLM).enabled_providers() == {"llm"}
    assert settings_for(URL, **LLM, **TTS, **EMBEDDING).enabled_providers() == {
        "llm",
        "tts",
        "embedding",
    }


@pytest.mark.parametrize(
    "values",
    [
        LLM | {"llm_base_url": "http://llm.test/v1"},
        LLM | {"llm_base_url": None},
        LLM | {"llm_model": None},
        TTS | {"tts_voice": None},
        EMBEDDING | {"embedding_model_revision": None},
        EMBEDDING | {"embedding_dimensions": None},
    ],
)
def test_a_keyed_but_incomplete_or_insecure_client_stops_startup(values):
    with pytest.raises(ValidationError):
        settings_for(URL, **values)
