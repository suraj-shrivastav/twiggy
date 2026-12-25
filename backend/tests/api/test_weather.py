"""GET /api/weather: the reading of a supported city, or that there is none."""

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from app.connectors.weather import Weather, WeatherService
from app.core.contracts import City
from tests.support.app import register, running_app, settings_for

ON = {"enable_contextual_suggestions": True}
RAIN = Weather(
    condition="rain", temperature_c=22.4, observed_at=datetime(2026, 7, 14, 9, 0, tzinfo=UTC)
)


class FakeWeather:
    def __init__(self, reading: Weather | None = RAIN) -> None:
        self.reading = reading
        self.asked: list[City] = []

    async def current(self, city: City) -> Weather | None:
        self.asked.append(city)
        return self.reading


@pytest.fixture
async def weather(database_urls, owner_engine):
    async with running_app(database_urls[1], owner_engine, **ON) as (app, client):
        assert isinstance(app.state.weather, WeatherService)
        app.state.weather = fake = FakeWeather()
        await register(app, client)
        yield client, fake


async def test_a_signed_in_person_reads_the_weather_of_a_city(weather):
    client, fake = weather
    response = await client.get("/api/weather", params={"city": "Pune"})
    assert response.status_code == 200, response.text
    assert response.json() == {
        "city": "Pune",
        "weather": {
            "condition": "rain",
            "temperature_c": 22.4,
            "observed_at": "2026-07-14T09:00:00Z",
        },
    }
    assert fake.asked == [City.PUNE]


async def test_no_reading_is_an_answer_and_not_an_error(weather):
    client, fake = weather
    fake.reading = None
    response = await client.get("/api/weather", params={"city": "Delhi"})
    assert response.status_code == 200, response.text
    assert response.json() == {"city": "Delhi", "weather": None}


@pytest.mark.parametrize("query", [{"city": "Kolkata"}, {"city": "pune"}, {"city": ""}, {}])
async def test_a_city_that_is_not_served_is_refused_and_not_asked_for(weather, query):
    client, fake = weather
    response = await client.get("/api/weather", params=query)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_ARGUMENT"
    assert fake.asked == []


async def test_the_weather_needs_a_session(database_urls, owner_engine):
    async with running_app(database_urls[1], owner_engine, **ON) as (app, client):
        app.state.weather = fake = FakeWeather()
        response = await client.get("/api/weather", params={"city": "Pune"})
    assert response.status_code == 401 and fake.asked == []


async def test_with_the_switch_off_there_is_no_weather(database_urls, owner_engine):
    async with running_app(database_urls[1], owner_engine) as (app, client):
        assert app.state.weather is None
        await register(app, client)
        response = await client.get("/api/weather", params={"city": "Pune"})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_the_switch_is_off_unless_set_and_the_provider_address_must_be_https():
    url = "postgresql+asyncpg://unused@localhost/unused"
    assert settings_for(url).enable_contextual_suggestions is False
    assert settings_for(url).open_meteo_base_url == "https://api.open-meteo.com/v1/forecast"
    with pytest.raises(ValidationError):
        settings_for(url, **ON, open_meteo_base_url="http://api.open-meteo.com/v1/forecast")
