# syntax=docker/dockerfile:1.7
FROM ghcr.io/astral-sh/uv:0.12.17 AS uv

FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend ./
ENV NEXT_TELEMETRY_DISABLED=1
# Build-time switch for the mascot. On by default; build with 0 to turn it off.
ARG NEXT_PUBLIC_FEATURE_MASCOT=1
ENV NEXT_PUBLIC_FEATURE_MASCOT=$NEXT_PUBLIC_FEATURE_MASCOT
RUN npm run build

FROM python:3.13-slim AS build
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_PROJECT_ENVIRONMENT=/app/.venv UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

FROM python:3.13-slim
WORKDIR /app
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1 WEB_DIR=/app/web
RUN useradd --system --no-create-home twiggy
COPY --from=build /app/.venv ./.venv
COPY backend/app ./app
COPY --from=web /web/out ./web
USER twiggy
EXPOSE 8000
# One worker: MCP sessions and the simulator loop live in this process.
CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", \
     "--proxy-headers", "--no-access-log", "--timeout-keep-alive", "620"]
