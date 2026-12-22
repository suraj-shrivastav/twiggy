"""Liveness, readiness and the temporary deployment smoke stream."""

import asyncio
import json
from collections.abc import AsyncIterator
from datetime import UTC, datetime

from fastapi import APIRouter, Query, Request
from fastapi.responses import JSONResponse, StreamingResponse

from app.core.telemetry import event, trace_id_var

router = APIRouter(prefix="/api/health", tags=["health"])
smoke_router = APIRouter(prefix="/api/smoke", tags=["smoke"])


@router.get("/live")
async def live() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
async def ready(request: Request) -> JSONResponse:
    check = request.app.state.readiness
    checks = await check() if check else {"database": "not_configured"}
    ok = all(value == "ok" for value in checks.values())
    return JSONResponse(
        {"status": "ok" if ok else "unavailable", "checks": checks},
        status_code=200 if ok else 503,
    )


@smoke_router.get("/stream")
async def stream(
    request: Request,
    events: int = Query(default=36, ge=1, le=60),
    interval_seconds: float = Query(default=10, ge=0, le=30),
) -> StreamingResponse:
    """Numbered events for checking that a proxy keeps one stream open."""
    keepalive = request.app.state.settings.sse_keepalive_seconds
    trace_id = trace_id_var.get()

    async def frames() -> AsyncIterator[str]:
        for seq in range(1, events + 1):
            remaining = interval_seconds if seq > 1 else 0
            while remaining > keepalive:
                await asyncio.sleep(keepalive)
                remaining -= keepalive
                yield ": keepalive\n\n"
            await asyncio.sleep(remaining)
            at = datetime.now(UTC).isoformat()
            payload = json.dumps({"seq": seq, "at": at, "trace_id": trace_id})
            event("smoke_event", seq=seq, stream_trace_id=trace_id)
            yield f"id: {seq}\ndata: {payload}\n\n"

    return StreamingResponse(
        frames(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"},
    )
