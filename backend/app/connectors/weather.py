"""The weather of a city now, from Open-Meteo's forecast API. Only the city's coordinates
are sent: nothing about a person or an address."""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

import httpx
from pydantic import AwareDatetime

from app.core.contracts import City, Strict
from app.core.telemetry import event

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


def _reading(body: Any) -> Weather:
    """Raises on any answer that is not in the documented shape."""
    now = body["current"]
    temperature = now["temperature_2m"]
    condition = _BY_CODE[now["weather_code"]]
    if not isinstance(temperature, int | float) or not isinstance(now["time"], int):
        raise TypeError
    if condition in ("clear", "cloudy"):
        if temperature >= HOT_FROM_C:
            condition = "hot"
        elif temperature <= COLD_UP_TO_C:
            condition = "cold"
    return Weather(condition=condition, temperature_c=temperature, observed_at=now["time"])


class WeatherService:
    """`clock` is this service's own and is the real time in the app. A reading is never
    judged against the clock that orders run on, which a test or an eval may pin."""

    def __init__(
        self,
        base_url: str,
        http: httpx.AsyncClient | None = None,
        clock: Callable[[], datetime] = _now,
    ) -> None:
        self.url = base_url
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
        reason = "unreachable"
        status: dict[str, int] = {}  # Empty when no answer came at all.
        for _ in range(ATTEMPTS):
            try:
                response = await self.http.get(self.url, params=params)
            except httpx.HTTPError:
                continue
            if response.status_code in _RETRYABLE:
                status = {"status": response.status_code}
                continue
            if response.status_code != 200:
                reason = "refused"
                break
            try:
                return _reading(response.json())
            except (ValueError, LookupError, TypeError):
                reason = "malformed"
                break
        # One safe word. The provider's own words are not kept.
        event("weather_unavailable", city=city.value, reason=reason, **status)
        return None

    async def close(self) -> None:
        await self.http.aclose()
