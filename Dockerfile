# syntax=docker/dockerfile:1.7
FROM ghcr.io/astral-sh/uv:0.12.17 AS uv

FROM python:3.13-slim AS build
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_PROJECT_ENVIRONMENT=/app/.venv UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

FROM python:3.13-slim
WORKDIR /app
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1
RUN useradd --system --no-create-home twiggy
COPY --from=build /app/.venv ./.venv
COPY backend/app ./app
USER twiggy
EXPOSE 8000
# One worker: MCP sessions and the simulator loop live in this process.
CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", \
     "--proxy-headers", "--no-access-log", "--timeout-keep-alive", "620"]
