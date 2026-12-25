"""Signed-in read of the weather in a city now, as Genie's suggestions use it."""

from fastapi import APIRouter, Request

from app.api.deps import Session
from app.connectors.weather import Weather, WeatherService
from app.core.contracts import City, ErrorCode, Strict
from app.core.errors import DomainError

router = APIRouter(prefix="/api/weather", tags=["weather"])


class CityWeather(Strict):
    """`weather` is None when there is no fresh reading. That is an answer, not an error:
    suggestions then stay as they are without the weather."""

    city: City
    weather: Weather | None


@router.get("")
async def current(city: City, request: Request, _: Session) -> CityWeather:
    service: WeatherService | None = request.app.state.weather
    if service is None:
        raise DomainError(ErrorCode.NOT_FOUND)
    return CityWeather(city=city, weather=await service.current(city))
