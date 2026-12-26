"""The Open-Meteo adapter, against a fake transport and a clock the test moves. No live call."""

import logging
from datetime import UTC, datetime, timedelta

import httpx
import pytest

from app.connectors.weather import COORDINATES, Weather, WeatherService
from app.core.contracts import City
from app.core.telemetry import configure_logging
from tests.support.app import logged
from tests.support.commerce import Clock

NOW = datetime(2026, 7, 14, 9, 5, tzinfo=UTC)
URL = "https://weather.test/v1/forecast"


def answer(code: int = 61, temperature: float = 22.4, at: datetime = NOW) -> dict[str, object]:
    """The provider's answer in its documented shape, with the time in Unix seconds."""
    return {
        "latitude": 18.5,
        "longitude": 73.875,
        "utc_offset_seconds": 0,
        "current_units": {"time": "unixtime", "temperature_2m": "°C", "weather_code": "wmo code"},
        "current": {
            "time": int(at.timestamp()),
            "interval": 900,
            "temperature_2m": temperature,
            "weather_code": code,
        },
    }


class Provider:
    """Plays one scripted answer per request and keeps what was asked."""

    def __init__(self, *answers: object) -> None:
        self.answers = list(answers)
        self.seen: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.seen.append(request)
        step = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(step, Exception):
            raise step
        if isinstance(step, httpx.Response):
            return step
        return httpx.Response(200, json=step)


def service(provider: Provider, clock: Clock | None = None) -> WeatherService:
    client = httpx.AsyncClient(transport=httpx.MockTransport(provider))
    return WeatherService(URL, client, clock or Clock(NOW))


async def test_a_good_answer_is_normalised_and_only_the_city_coordinates_are_sent():
    provider = Provider(answer())
    reading = await service(provider).current(City.PUNE)
    assert reading == Weather(condition="rain", temperature_c=22.4, observed_at=NOW)
    [request] = provider.seen
    assert request.method == "GET" and request.url.path == "/v1/forecast"
    latitude, longitude = COORDINATES[City.PUNE]
    assert dict(request.url.params) == {
        "latitude": str(latitude),
        "longitude": str(longitude),
        "current": "temperature_2m,weather_code",
        "timeformat": "unixtime",
    }
    assert "authorization" not in request.headers and "cookie" not in request.headers


def test_every_city_has_its_own_coordinates_inside_india():
    assert set(COORDINATES) == set(City)
    assert len(set(COORDINATES.values())) == len(City)
    assert all(8 < lat < 36 and 68 < lng < 90 for lat, lng in COORDINATES.values())


@pytest.mark.parametrize(
    ("code", "temperature", "condition"),
    [
        (0, 27.0, "clear"),
        (1, 27.0, "clear"),
        (2, 27.0, "cloudy"),
        (3, 27.0, "cloudy"),
        (45, 27.0, "fog"),
        (48, 9.0, "fog"),
        (51, 27.0, "rain"),
        (57, 27.0, "rain"),
        (65, 38.0, "rain"),
        (67, 27.0, "rain"),
        (82, 27.0, "rain"),
        (95, 27.0, "storm"),
        (96, 27.0, "storm"),
        (97, 27.0, "storm"),
        (99, 38.0, "storm"),
        (71, -1.0, "cold"),
        (86, -1.0, "cold"),
        # A plain sky says less than the heat or the cold.
        (0, 35.0, "hot"),
        (3, 41.5, "hot"),
        (1, 15.0, "cold"),
        (2, 8.0, "cold"),
        (0, 34.9, "clear"),
        (3, 15.1, "cloudy"),
    ],
)
async def test_the_weather_code_and_the_temperature_give_one_of_seven_conditions(
    code, temperature, condition
):
    reading = await service(Provider(answer(code, temperature))).current(City.DELHI)
    assert reading is not None and reading.condition == condition
    assert reading.temperature_c == temperature


def current(**changed: object) -> dict[str, object]:
    """A 200 answer whose `current` part has these values changed. None takes one out."""
    now = {"time": int(NOW.timestamp()), "temperature_2m": 22.4, "weather_code": 61} | changed
    return {"current": {k: v for k, v in now.items() if v is not None}}


@pytest.mark.parametrize(
    "bad",
    [
        httpx.Response(400, json={"error": True, "reason": "secret provider words"}),
        httpx.Response(200, content=b"not json"),
        httpx.Response(200, json=[]),
        httpx.Response(200, json={"current": None}),
        httpx.Response(200, json={"error": True, "reason": "no"}),
        current(time=None),
        current(temperature_2m=None),
        current(weather_code=None),
        current(time="2026-07-14T09:05"),
        current(temperature_2m="22.4"),
        current(weather_code="61"),
        current(weather_code=4),  # Not a code the provider documents.
    ],
)
async def test_a_refused_or_malformed_answer_gives_none_and_is_not_asked_again(bad):
    provider = Provider(bad)
    assert await service(provider).current(City.PUNE) is None
    assert len(provider.seen) == 1


@pytest.mark.parametrize(
    "failure",
    [
        httpx.ReadTimeout("slow"),
        httpx.ConnectError("down"),
        httpx.Response(503, json={"error": True}),
        httpx.Response(429, json={"error": True}),
    ],
)
async def test_a_slow_or_failed_answer_is_asked_for_once_more_and_then_gives_none(failure):
    provider = Provider(failure)
    assert await service(provider).current(City.PUNE) is None
    assert len(provider.seen) == 2


async def test_one_failure_is_retried_and_the_second_answer_is_used():
    provider = Provider(httpx.ReadTimeout("slow"), answer())
    reading = await service(provider).current(City.PUNE)
    assert reading is not None and reading.condition == "rain"
    assert len(provider.seen) == 2


def test_the_default_client_gives_up_after_two_seconds():
    assert WeatherService(URL).http.timeout == httpx.Timeout(2)


async def test_a_reading_is_kept_fifteen_minutes_for_its_city():
    provider, clock = Provider(answer(), answer(0, 30.0)), Clock(NOW)
    weather = service(provider, clock)
    first = await weather.current(City.PUNE)
    clock.advance(minutes=14, seconds=59)
    assert await weather.current(City.PUNE) == first
    assert len(provider.seen) == 1

    clock.advance(seconds=1)
    later = await weather.current(City.PUNE)
    assert later is not None and later.condition == "clear"
    assert len(provider.seen) == 2


async def test_each_city_is_asked_for_itself():
    provider = Provider(answer())
    weather = service(provider)
    await weather.current(City.PUNE)
    await weather.current(City.MUMBAI)
    await weather.current(City.PUNE)
    asked = [(r.url.params["latitude"], r.url.params["longitude"]) for r in provider.seen]
    assert asked == [tuple(map(str, COORDINATES[c])) for c in (City.PUNE, City.MUMBAI)]


async def test_a_reading_older_than_thirty_minutes_is_not_returned():
    old = Provider(answer(at=NOW - timedelta(minutes=30, seconds=1)))
    assert await service(old).current(City.PUNE) is None
    edge = Provider(answer(at=NOW - timedelta(minutes=30)))
    assert await service(edge).current(City.PUNE) is not None


async def test_a_kept_reading_is_not_returned_once_it_is_older_than_thirty_minutes():
    provider, clock = Provider(answer(at=NOW - timedelta(minutes=20))), Clock(NOW)
    weather = service(provider, clock)
    assert await weather.current(City.PUNE) is not None
    clock.advance(minutes=11)
    assert await weather.current(City.PUNE) is None
    assert len(provider.seen) == 1


async def test_a_failure_is_remembered_for_one_minute_so_an_outage_is_not_asked_every_time():
    down = httpx.ConnectError("down")
    provider, clock = Provider(down, down, answer()), Clock(NOW)
    weather = service(provider, clock)
    assert await weather.current(City.PUNE) is None
    clock.advance(seconds=59)
    assert await weather.current(City.PUNE) is None
    assert len(provider.seen) == 2  # The first call and its one retry.

    clock.advance(seconds=1)
    assert await weather.current(City.PUNE) is not None
    assert len(provider.seen) == 3


@pytest.mark.parametrize(
    ("bad", "reason"),
    [
        (httpx.Response(400, json={"error": True, "reason": "secret provider words"}), "refused"),
        (httpx.Response(200, json={"secret provider words": 1}), "malformed"),
        (httpx.ReadTimeout("secret provider words"), "unreachable"),
    ],
)
async def test_a_failure_is_reported_in_one_safe_word(bad, reason, caplog):
    caplog.set_level(logging.INFO, logger="twiggy")
    with logged() as lines:
        assert await service(Provider(bad)).current(City.PUNE) is None
    [line] = [x for x in lines if x.getMessage() == "weather_unavailable"]
    assert line.fields == {"city": "Pune", "reason": reason}


async def test_a_turned_away_request_is_reported_with_its_status(caplog):
    """A rate limit and a dead network need different repairs."""
    caplog.set_level(logging.INFO, logger="twiggy")
    busy = httpx.Response(429, json={"error": True, "reason": "secret provider words"})
    with logged() as lines:
        assert await service(Provider(busy)).current(City.PUNE) is None
    [line] = [x for x in lines if x.getMessage() == "weather_unavailable"]
    assert line.fields == {"city": "Pune", "reason": "unreachable", "status": 429}


BUSY = httpx.Response(429, json={"error": True})


def open_weather(sky: int = 500, temperature: float = 22.4, at: datetime = NOW) -> object:
    return httpx.Response(
        200,
        json={"weather": [{"id": sky}], "main": {"temp": temperature}, "dt": int(at.timestamp())},
    )


def with_fallback(first: Provider, second: Provider, key: str = "secret-key") -> WeatherService:
    def route(request: httpx.Request) -> httpx.Response:
        return (second if request.url.host == "api.openweathermap.org" else first)(request)

    http = httpx.AsyncClient(transport=httpx.MockTransport(route))
    return WeatherService(URL, http, Clock(NOW), fallback_key=key)


async def test_a_refused_first_provider_is_answered_by_the_second():
    first, second = Provider(BUSY), Provider(open_weather())
    reading = await with_fallback(first, second).current(City.PUNE)

    assert reading == Weather(condition="rain", temperature_c=22.4, observed_at=NOW)
    sent = dict(second.seen[0].url.params)
    assert sent == {"lat": "18.5204", "lon": "73.8567", "units": "metric", "appid": "secret-key"}


async def test_the_second_provider_is_not_asked_while_the_first_answers():
    first, second = Provider(httpx.Response(200, json=answer())), Provider(open_weather())
    assert await with_fallback(first, second).current(City.PUNE)
    assert not second.seen


async def test_without_a_key_there_is_no_second_provider():
    first, second = Provider(BUSY), Provider(open_weather())
    assert await with_fallback(first, second, key="").current(City.PUNE) is None
    assert not second.seen


@pytest.mark.parametrize(
    ("sky", "temperature", "condition"),
    [
        (211, 25.0, "storm"),
        (300, 25.0, "rain"),
        (502, 25.0, "rain"),
        (601, 1.0, "cold"),
        (701, 25.0, "fog"),
        (741, 25.0, "fog"),
        (721, 25.0, "cloudy"),  # Haze, common in Indian cities.
        (800, 25.0, "clear"),
        (803, 25.0, "cloudy"),
        (800, 35.0, "hot"),
        (804, 15.0, "cold"),
    ],
)
async def test_the_second_providers_codes_give_the_same_conditions(sky, temperature, condition):
    second = Provider(open_weather(sky, temperature))
    reading = await with_fallback(Provider(BUSY), second).current(City.PUNE)
    assert reading and reading.condition == condition


@pytest.mark.parametrize(
    "bad",
    [
        httpx.Response(401, json={"message": "secret provider words"}),
        httpx.Response(200, json={"weather": []}),
        open_weather(sky=999),
    ],
)
async def test_both_failing_gives_none_and_the_key_is_never_logged(bad, caplog):
    caplog.set_level(logging.DEBUG)
    with logged() as lines:
        assert await with_fallback(Provider(BUSY), Provider(bad)).current(City.PUNE) is None

    assert [x.fields.get("provider") for x in lines if x.getMessage() == "weather_unavailable"] == [
        None,
        "openweather",
    ]
    assert "secret-key" not in str([x.fields for x in lines]) + caplog.text


async def test_the_web_clients_own_request_log_does_not_carry_the_key(caplog):
    configure_logging("DEBUG")
    caplog.set_level(logging.NOTSET)  # Only the levels the app set decide what is logged.
    await with_fallback(Provider(BUSY), Provider(open_weather())).current(City.PUNE)
    assert "secret-key" not in caplog.text
