# Twiggy Genie

AI food ordering through web chat and authenticated MCP, with simulated delivery.

The commerce backend, the MCP server, the chat assistant and the web app (`frontend/`) are built.

- Behaviour and public contract: [prd.md](prd.md)
- Plans, gates and handoff status: [master plan](docs/superpowers/plans/2026-12-22-twiggy-master.md)

## Run the backend

Needs [uv](https://docs.astral.sh/uv/), Docker and a Supabase project.

```bash
cp .env.example .env        # fill in the Supabase and secret values
cd backend
uv sync
uv run python -m app.db.admin migrate     # uses MIGRATION_DATABASE_URL
uv run python -m app.db.admin provision   # writes DATABASE_URL for the restricted role
uv run python -m app.db.admin import      # loads twiggy_genie_v1
uv run uvicorn app.main:create_app --factory --port 8000
```

To run the web app during development, start the backend and then run `npm ci` and `npm run dev` in `frontend/`. It listens on port 3000 and forwards `/api` to port 8000.

API documentation is served at `/api/docs`. The exported schema is [openapi.json](backend/contracts/openapi.json).

Every secret must be at least 32 characters. `provision` sets a new password for the runtime role each time it runs, so running instances need the new `DATABASE_URL`.

## Test

Tests create and drop a throwaway database and only run against a local server.

```bash
docker run -d --name twiggy-testdb -e POSTGRES_PASSWORD=test -p 127.0.0.1:54329:5432 pgvector/pgvector:pg17
export TEST_DATABASE_URL=postgresql+asyncpg://postgres:test@127.0.0.1:54329/postgres
cd backend
uv run pytest
uv run ruff check .
uv run mypy app scripts
```

## Get a test bearer

```bash
curl -X POST http://localhost:8000/api/eval/token \
  -H 'content-type: application/json' \
  -d '{"diet":"veg","allergens":["peanuts"],"city":"Pune","budget":500}'
```

`budget` is in rupees. Every other amount in the API is integer paise. Each call creates a new synthetic customer that lasts 24 hours.

## Preference memory

Genie can remember what a person usually orders at each meal time, worked out from their placed orders, and the likes and dislikes they state in chat. It never overrides allergies, diet or budget, and never orders anything by itself.

It is off by default. Set `ENABLE_PREFERENCE_MEMORY=true` to turn it on. Then:

- The empty chat offers the usual order of the current meal time as its first starter.
- "Your food habits" under Profile lists the habits and tastes, each taste with a Forget button.
- A taste can also be forgotten by chat: "Forget that I do not like mushroom."

A habit needs two orders. To give a demo account a history, put its MCP token in `TWIGGY_DEMO_TOKEN`. The account needs an address and an empty cart, and each basket needs dishes of one restaurant that is open at 13:00 or 20:00. This writes real rows to the database in `DATABASE_URL`:

```bash
cd backend
PYTHONPATH=. uv run python scripts/seed_history.py --lunch DISH_ID,DISH_ID:2 --dinner DISH_ID --days 4 --yes
```

The memory eval runs six cases on a throwaway local database with the real model, so it makes paid calls:

```bash
cd backend
uv run python ../evals/memory.py
```

## Supabase settings

- Add `SUPABASE_AUTH_REDIRECT_URL` to the Auth redirect allow list, or verification and recovery links will not return to the app.
- The direct database host is IPv6 only. Use the session pooler URL from an IPv4-only network, including Docker Desktop.
- A Supabase Auth user who has signed in cannot be deleted while the matching Twiggy actor exists.

## Deploy

Render, free web service, built from the root Dockerfile. The image also builds the web app and serves it from the same origin as the API, so `APP_BASE_URL` is the service's own URL.

1. New Web Service, connect this repository, language Docker, region Frankfurt, instance type Free.
2. Health check path `/api/health/live`.
3. Environment: the runtime variables (`DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, the session, CSRF, token digest, encryption and rate limit secrets, the deployed URLs), plus `APP_ENV=production`, `PORT=8000` and `CLIENT_IP_HEADER=cf-connecting-ip`.
4. Add the deployed `/api/auth/callback` URL to the Supabase redirect allow list.

A free service sleeps after 15 minutes without incoming requests. An external monitor calls `/api/health/ready` every 10 minutes to keep it awake.

Keep the app in a region close to the database, because each request makes many round trips. Do not give the running app the migration URL or any Supabase secret key. Migrations and imports run from a checkout, not inside the image.
