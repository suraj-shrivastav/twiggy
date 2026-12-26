"""Composition root for the single Twiggy application."""

import asyncio
from collections import defaultdict, deque
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, nullcontext, suppress

import httpx
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from starlette.routing import Route

from app.api import auth, cart, catalogue, health, orders, profile, voice, weather
from app.api import eval as eval_api
from app.api.web import WebApp
from app.commerce.orders import Timeline
from app.commerce.service import Commerce
from app.commerce.similar import DishQuery
from app.connectors.embeddings import Embedder
from app.connectors.speech import Speaker, Transcriber
from app.connectors.weather import WeatherService
from app.core import jobs
from app.core.contracts import ErrorCode, ErrorEnvelope
from app.core.crypto import Secrets
from app.core.errors import HTTP_STATUS, DomainError
from app.core.feed import Feed
from app.core.limits import BodyLimitMiddleware
from app.core.settings import Settings, get_settings
from app.core.supabase import SupabaseAuth
from app.core.telemetry import TraceMiddleware, configure_logging, event
from app.db import SCHEMA_REVISION
from app.db.session import Database, Role
from app.genie import routes as genie_routes
from app.genie.tool_client import open_pool
from app.mcp_server.app import McpEndpoint


async def domain_error(_: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, DomainError)
    retry = error.details.get("retry_after_seconds")
    headers = {"Retry-After": str(retry)} if retry else None
    return JSONResponse(error.envelope(), status_code=error.status, headers=headers)


async def invalid_request(request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, RequestValidationError)
    fields = sorted({".".join(str(p) for p in e["loc"][1:]) for e in error.errors()})
    return await domain_error(request, DomainError(ErrorCode.INVALID_ARGUMENT, fields=fields[:10]))


async def database_error(request: Request, error: Exception) -> JSONResponse:
    """Lock timeouts and lost connections are retryable; details stay private."""
    event("database_error", error_code=type(getattr(error, "orig", error)).__name__)
    return await domain_error(request, DomainError(ErrorCode.TEMPORARILY_UNAVAILABLE))


def _readiness(db: Database):  # type: ignore[no-untyped-def]
    async def check() -> dict[str, str]:
        try:
            async with db.transaction(Role.WORKER) as tx:
                applied = (
                    await tx.execute(text("SELECT version_num FROM twiggy.alembic_version"))
                ).scalar_one_or_none()
        except Exception:
            return {"database": "unavailable"}
        # Migrations are applied before a deploy and only add. Revisions are numbered in order.
        ready = applied is not None and int(applied) >= int(SCHEMA_REVISION)
        return {"database": "ok", "schema": "ok" if ready else "outdated"}

    return check


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    worker = None
    if app.state.commerce:
        commerce = app.state.commerce
        worker = asyncio.create_task(
            jobs.run(
                app.state.db, app.state.secrets, commerce.clock, commerce.timeline, commerce.feed
            )
        )
    async with app.state.mcp.lifespan() if app.state.mcp else nullcontext():
        yield
    if worker:
        worker.cancel()
        with suppress(asyncio.CancelledError):
            await worker
    if app.state.mcp_pool:
        await app.state.mcp_pool.aclose()
    if isinstance(app.state.auth_provider, SupabaseAuth):
        await app.state.auth_provider.close()
    if app.state.transcriber:
        await app.state.transcriber.close()
    if app.state.speaker:
        await app.state.speaker.close()
    if app.state.weather:
        await app.state.weather.close()
    if app.state.dish_query:
        await app.state.dish_query.embedder.close()
    if app.state.db:
        await app.state.db.dispose()


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)
    app = FastAPI(
        title="Twiggy Genie",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
        # One error shape on every route; this also replaces FastAPI's default 422.
        responses={s: {"model": ErrorEnvelope} for s in sorted({*HTTP_STATUS.values(), 409})},
    )
    app.state.settings = settings
    app.state.db = app.state.secrets = app.state.auth_provider = app.state.readiness = None
    app.state.commerce = app.state.mcp = app.state.genie = app.state.mcp_pool = None
    app.state.feed = Feed()
    app.state.dish_query = None
    if "embedding" in settings.enabled_providers():
        assert settings.embedding_base_url and settings.embedding_api_key
        assert settings.embedding_model and settings.embedding_model_revision
        assert settings.embedding_dimensions
        app.state.dish_query = DishQuery(
            Embedder(
                settings.embedding_base_url,
                settings.embedding_api_key.get_secret_value(),
                settings.embedding_model,
                settings.embedding_dimensions,
                settings.embedding_send_dimensions,
                # A search waits for this, so it gives up early and finds nothing instead.
                httpx.AsyncClient(timeout=5),
            ),
            settings.embedding_model_revision,
        )
    app.state.transcriber = None
    app.state.voice_calls = defaultdict(deque)
    if settings.voice_on():
        assert settings.stt_base_url and settings.stt_api_key and settings.stt_model
        app.state.transcriber = Transcriber(
            settings.stt_base_url,
            settings.stt_api_key.get_secret_value(),
            settings.stt_model,
            settings.stt_language,
        )
    app.state.speaker = None
    app.state.speech_waiting = {}
    if settings.speech_on():
        assert settings.tts_base_url and settings.tts_api_key and settings.tts_model
        app.state.speaker = Speaker(
            settings.tts_base_url, settings.tts_api_key.get_secret_value(), settings.tts_model
        )
    app.state.weather = None
    if settings.enable_contextual_suggestions:
        # Its clock is the real one, whatever clock the orders run on.
        key = settings.openweather_api_key
        app.state.weather = WeatherService(
            settings.open_meteo_base_url,
            fallback_key=key.get_secret_value() if key else None,
        )
    if settings.database_url:
        # Eight for transactions and two that read credentials: the same ten as before.
        app.state.db = Database(settings.database_url.get_secret_value(), pool_size=8)
        app.state.secrets = Secrets.from_settings(settings)
        app.state.readiness = _readiness(app.state.db)
        app.state.commerce = Commerce(
            app.state.db,
            app.state.secrets,
            environment=settings.app_env,
            timeline=Timeline(
                settings.sim_accepted_minutes,
                settings.sim_preparing_minutes,
                settings.sim_out_for_delivery_minutes,
                settings.sim_delivered_minutes,
            ),
            scheduling=settings.enable_meal_scheduling,
            feed=app.state.feed,
        )
    if settings.supabase_url and settings.supabase_publishable_key:
        app.state.auth_provider = SupabaseAuth(
            settings.supabase_url, settings.supabase_publishable_key.get_secret_value()
        )
    app.add_middleware(BodyLimitMiddleware)
    app.add_middleware(TraceMiddleware)
    app.add_exception_handler(DomainError, domain_error)
    app.add_exception_handler(RequestValidationError, invalid_request)
    app.add_exception_handler(DBAPIError, database_error)
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(profile.router)
    app.include_router(eval_api.router)
    app.include_router(catalogue.router)
    app.include_router(cart.router)
    app.include_router(orders.router)
    app.include_router(voice.router)
    app.include_router(weather.router)
    if app.state.commerce:
        app.state.mcp = McpEndpoint(app.state, settings)
        # A route, not a mount: /mcp answers as written, with no redirect to /mcp/.
        app.router.routes.append(Route("/mcp", app.state.mcp))
        # Genie's connections to /mcp. None is opened before the first tool call.
        app.state.mcp_pool = open_pool()
        app.state.genie = genie_routes.build(app, settings, app.state.mcp_pool)
        app.include_router(genie_routes.router)
    if settings.enable_sse_smoke:
        app.include_router(health.smoke_router)
    if settings.web_dir:
        # Keep last: this mount matches every path that no route above has claimed.
        app.mount("/", WebApp(settings.web_dir), name="web")
    return app
