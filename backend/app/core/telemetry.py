"""Structured JSON logs with one trace ID per request and allowlist-style redaction."""

import json
import logging
import re
import sys
import uuid
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

from starlette.types import ASGIApp, Message, Receive, Scope, Send

trace_id_var: ContextVar[str] = ContextVar("trace_id", default="")
TRACE_HEADER = b"x-trace-id"
_SAFE_TRACE = re.compile(r"\A[A-Za-z0-9-]{8,64}\Z")
_SENSITIVE = re.compile(
    r"authorization|cookie|password|token|secret|key|address|street|allerg|confirmation|"
    r"challenge|invite|email|transcript|message_text|prompt|code",
    re.IGNORECASE,
)
_NOT_SENSITIVE = {"status_code", "result_code", "error_code", "model_key_id"}
log = logging.getLogger("twiggy")


def redact(value: Any, name: str = "") -> Any:
    if name and name not in _NOT_SENSITIVE and _SENSITIVE.search(name):
        return "[redacted]"
    if isinstance(value, dict):
        return {k: redact(v, str(k)) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v) for v in value]
    return value


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        line: dict[str, Any] = {
            "at": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "event": record.getMessage(),
            "trace_id": trace_id_var.get(),
        }
        line.update(redact(getattr(record, "fields", {})))
        if record.exc_info and record.exc_info[0]:
            line["exception"] = record.exc_info[0].__name__
        return json.dumps(line, default=str)


def configure_logging(level: str) -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    log.handlers = [handler]
    log.setLevel(level)
    log.propagate = False


def event(name: str, **fields: Any) -> None:
    log.info(name, extra={"fields": fields})


def warning(name: str, **fields: Any) -> None:
    """Something the operator should put right. The app goes on."""
    log.warning(name, extra={"fields": fields})


class TraceMiddleware:
    """Pure ASGI so that streaming responses are never buffered."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        incoming = dict(scope["headers"]).get(TRACE_HEADER, b"").decode("latin-1")
        trace_id = incoming if _SAFE_TRACE.match(incoming) else uuid.uuid4().hex
        token = trace_id_var.set(trace_id)
        status = 500

        async def send_with_trace(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                message["headers"] = [*message["headers"], (TRACE_HEADER, trace_id.encode())]
            await send(message)

        started = datetime.now(UTC)
        try:
            await self.app(scope, receive, send_with_trace)
        finally:
            elapsed = (datetime.now(UTC) - started).total_seconds() * 1000
            event(
                "http_request",
                method=scope["method"],
                path=scope["path"],
                status_code=status,
                duration_ms=round(elapsed),
            )
            trace_id_var.reset(token)
