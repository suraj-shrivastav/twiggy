"""AI clients are optional, independent, and validated only when a key enables them."""

import pytest
from pydantic import ValidationError

from app.main import create_app
from tests.support.app import logged, settings_for

URL = "postgresql+asyncpg://unused@localhost/unused"
LLM = {"llm_base_url": "https://llm.test/api/v1", "llm_api_key": "k", "llm_model": "m"}
TTS = {
    "tts_base_url": "https://tts.test/v1",
    "tts_api_key": "k",
    "tts_model": "m",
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
        TTS | {"tts_model": None},
        EMBEDDING | {"embedding_model_revision": None},
        EMBEDDING | {"embedding_dimensions": None},
    ],
)
def test_a_keyed_but_incomplete_or_insecure_client_stops_startup(values):
    with pytest.raises(ValidationError):
        settings_for(URL, **values)


def warned(**values) -> list[str]:
    with logged() as lines:
        create_app(settings_for(URL, **values))
    return [line.getMessage() for line in lines if line.levelname == "WARNING"]


def test_a_model_without_both_list_prices_is_warned_about_once_at_startup():
    # Without them a call of unknown cost counts as US$0.01 and the chat stops early.
    assert warned(**LLM) == ["llm_prices_missing"]
    assert warned(**LLM, llm_input_usd_per_mtok=0.2) == ["llm_prices_missing"]
    assert warned(**LLM, llm_output_usd_per_mtok=0.8) == ["llm_prices_missing"]


def test_a_priced_model_and_an_app_without_a_model_start_without_a_warning():
    assert warned(**LLM, llm_input_usd_per_mtok=0.2, llm_output_usd_per_mtok=0.8) == []
    assert warned() == []


@pytest.mark.parametrize(
    "values",
    [
        {"llm_input_usd_per_mtok": -1},
        {"llm_output_usd_per_mtok": -0.1},
        {"llm_spend_cap_usd": 0},
    ],
)
def test_a_price_below_zero_or_a_cap_of_nothing_stops_startup(values):
    with pytest.raises(ValidationError):
        settings_for(URL, **values)
