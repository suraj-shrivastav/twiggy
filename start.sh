#!/bin/sh
# Start Twiggy Genie (web app, API and MCP) in one Docker container.
#   ./start.sh              http://localhost:8000
#   PORT=8080 ./start.sh    another port
# Settings come from .env (see .env.example). Ctrl+C stops it.
set -eu
cd "$(dirname "$0")"

PORT="${PORT:-8000}"
URL="http://localhost:$PORT"

fail() {
  echo "start.sh: $1" >&2
  exit 1
}
command -v docker >/dev/null 2>&1 || fail "Docker is not installed."
docker info >/dev/null 2>&1 || fail "Docker is not running. Start Docker Desktop and try again."
[ -f .env ] || fail ".env is missing. Copy .env.example to .env and fill it in."
if command -v lsof >/dev/null 2>&1 && lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
  fail "Port $PORT is in use. Stop what is using it, or run: PORT=8080 $0"
fi

echo "Building and starting Twiggy Genie at $URL (first build takes a few minutes)"

# The addresses in .env are for development on two ports; here one port serves everything.
# Inside the container the app always listens on 8000.
exec docker compose --project-directory . -p twiggy-genie -f - up --build <<EOF
services:
  app:
    build: .
    image: twiggy-genie
    env_file: .env
    environment:
      APP_BASE_URL: "$URL"
      API_BASE_URL: "$URL"
      SUPABASE_AUTH_REDIRECT_URL: "$URL/api/auth/callback"
      MCP_SERVER_URL: "http://localhost:8000/mcp"
      MCP_ALLOWED_ORIGINS: "$URL"
    ports:
      - "127.0.0.1:$PORT:8000"
EOF
