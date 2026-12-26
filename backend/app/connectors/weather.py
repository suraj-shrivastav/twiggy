"""The weather of a city now, from Open-Meteo's forecast API, or from OpenWeather when that
gives nothing and a key is set. Only the city's coordinates are sent: nothing about a person
or an address."""

import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

import httpx
from pydantic import AwareDatetime

from app.core.contracts import City, Strict
from app.core.telemetry import event

# OpenWeather takes its key in the address, and the HTTP client logs every address it asks.
logging.getLogger("httpx").setLevel(logging.WARNING)

Condition = Literal["clear", "cloudy", "rain", "storm", "fog", "hot", "cold"]


class Weather(Strict):
    condition: Condition
    temperature_c: float
    observed_at: AwareDatetime


# The centre of each city. A weather grid cell is wider than a neighbourhood.
COORDINATES: dict[City, tuple[float, float]] = {
    City.BENGALURU: (12.9716, 77.5946),
    City.MUMBAI: (19.076, 72.8777),
    City.DELHI: (28.6139, 77.209),
    City.HYDERABAD: (17.385, 78.4867),
    City.CHENNAI: (13.0827, 80.2707),
    City.PUNE: (18.5204, 73.8567),
}
# WMO weather codes as Open-Meteo documents them. A code that is not here is not understood.
_CODES: dict[Condition, tuple[int, ...]] = {
    "clear": (0, 1),
    "cloudy": (2, 3),
    "fog": (45, 48),
    "rain": (51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82),
    "cold": (71, 73, 75, 77, 85, 86),  # Snow.
    "storm": (95, 96, 97, 99),
}
_BY_CODE: dict[int, Condition] = {code: sky for sky, codes in _CODES.items() for code in codes}
# OpenWeather's condition ids, by their hundred. 7xx is the air: mist and fog, or haze and dust.
_GROUPS: dict[int, Condition] = {2: "storm", 3: "rain", 5: "rain", 6: "cold"}
OPEN_WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"
# Under a plain sky the temperature says more than the sky does.
HOT_FROM_C = 35.0
COLD_UP_TO_C = 15.0

TIMEOUT_SECONDS = 2  # A chat turn waits for this.
ATTEMPTS = 2
_RETRYABLE = frozenset({408, 429, 500, 502, 503, 504})
KEPT = timedelta(minutes=15)  # The provider's own step. At most four requests a city an hour.
# After a failure, so that an outage costs one wait a minute and not one in every turn.
RETRY_AFTER = timedelta(minutes=1)
FRESH = timedelta(minutes=30)  # An older reading is not the weather now.


def _now() -> datetime:
    return datetime.now(UTC)


def _weather(condition: Condition, temperature: object, observed: object) -> Weather:
    if not isinstance(temperature, int | float) or not isinstance(observed, int):
        raise TypeError
    if condition in ("clear", "cloudy"):
        if temperature >= HOT_FROM_C:
            condition = "hot"
        elif temperature <= COLD_UP_TO_C:
            condition = "cold"
    return Weather(condition=condition, temperature_c=temperature, observed_at=observed)


def _open_weather_reading(body: Any) -> Weather:
    sky = body["weather"][0]["id"]
    if sky in (701, 741):
        condition: Condition = "fog"
    elif sky == 800:
        condition = "clear"
    elif sky // 100 in (7, 8):
        condition = "cloudy"
    else:
        condition = _GROUPS[sky // 100] if 200 <= sky < 700 else _BY_CODE[-1]
    return _weather(condition, body["main"]["temp"], body["dt"])


def _reading(body: Any) -> Weather:
    """Raises on any answer that is not in the documented shape."""
    now = body["current"]
    temperature = now["temperature_2m"]
    return _weather(_BY_CODE[now["weather_code"]], temperature, now["time"])


class WeatherService:
    """`clock` is this service's own and is the real time in the app. A reading is never
    judged against the clock that orders run on, which a test or an eval may pin."""

    def __init__(
        self,
        base_url: str,
        http: httpx.AsyncClient | None = None,
        clock: Callable[[], datetime] = _now,
        fallback_key: str | None = None,
    ) -> None:
        self.url = base_url
        self.fallback_key = fallback_key
        self.http = http or httpx.AsyncClient(timeout=TIMEOUT_SECONDS)
        self.clock = clock
        # Per city: until when the answer stands, and the answer. None is a failure.
        self._kept: dict[City, tuple[datetime, Weather | None]] = {}

    async def current(self, city: City) -> Weather | None:
        """The weather in the city now. None when it is not known or older than 30 minutes."""
        now = self.clock()
        kept = self._kept.get(city)
        if kept is None or now >= kept[0]:
            reading = await self._ask(city)
            if reading is None and self.fallback_key:
                reading = await self._ask_fallback(city, self.fallback_key)
            kept = self._kept[city] = (now + (KEPT if reading else RETRY_AFTER), reading)
        reading = kept[1]
        if reading and now - reading.observed_at > FRESH:
            return None
        return reading

    async def _ask(self, city: City) -> Weather | None:
        latitude, longitude = COORDINATES[city]
        params: dict[str, str | float] = {
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m,weather_code",
            "timeformat": "unixtime",
        }
        return await self._get(city, self.url, params, _reading, {})

    async def _ask_fallback(self, city: City, key: str) -> Weather | None:
        latitude, longitude = COORDINATES[city]
        params: dict[str, str | float] = {
            "lat": latitude,
            "lon": longitude,
            "units": "metric",
            "appid": key,
        }
        named = {"provider": "openweather"}
        return await self._get(city, OPEN_WEATHER_URL, params, _open_weather_reading, named)

    async def _get(
        self,
        city: City,
        url: str,
        params: dict[str, str | float],
        read: Callable[[Any], Weather],
        named: dict[str, str],
    ) -> Weather | None:
        reason = "unreachable"
        status: dict[str, int] = {}  # Empty when no answer came at all.
        for _ in range(ATTEMPTS):
            try:
                response = await self.http.get(url, params=params)
            except httpx.HTTPError:
                continue
            if response.status_code in _RETRYABLE:
                status = {"status": response.status_code}
                continue
            if response.status_code != 200:
                reason = "refused"
                break
            try:
                return read(response.json())
            except (ValueError, LookupError, TypeError):
                reason = "malformed"
                break
        # One safe word. The provider's own words are not kept.
        event("weather_unavailable", city=city.value, reason=reason, **status, **named)
        return None

    async def close(self) -> None:
        await self.http.aclose()
