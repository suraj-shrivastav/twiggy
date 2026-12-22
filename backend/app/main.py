"""Composition root for the single Twiggy application."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api import health
from app.core.errors import DomainError
from app.core.settings import Settings, get_settings
from app.core.telemetry import TraceMiddleware, configure_logging


async def domain_error(_: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, DomainError)
    return JSONResponse(error.envelope(), status_code=error.status)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)
    app = FastAPI(title="Twiggy Genie", docs_url="/api/docs", openapi_url="/api/openapi.json")
    app.state.settings = settings
    app.state.readiness = None
    app.add_middleware(TraceMiddleware)
    app.add_exception_handler(DomainError, domain_error)
    app.include_router(health.router)
    if settings.enable_sse_smoke:
        app.include_router(health.smoke_router)
    return app
