"""Run the supplied intents end to end and write a report.

    cd backend && uv run python ../evals/run.py [--ids 1,2,3] [--label repair]

Real application over HTTP, real MCP self-calls, real model (LLM_* from .env) and a
throwaway database created next to TEST_DATABASE_URL, which must be local. The only test
fixture is the web session of each synthetic customer: there is no public route for it.
The script stands in for the person, with the fixed replies below.
"""

# The application is imported after its folder is put on the path.
# ruff: noqa: E402
import argparse
import asyncio
import json
import os
import secrets
import socket
import subprocess
import sys
import time
import uuid
from contextlib import asynccontextmanager
from contextvars import ContextVar
from datetime import UTC, datetime
from pathlib import Path
from statistics import mean, median, quantiles
from typing import Any

import httpx
import uvicorn
from score import score, summarise
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.commerce.accounts import create_evaluator
from app.connectors.llm import Usage
from app.connectors.pricing import cost_usd
from app.core.auth import SESSION_COOKIE, _sealed, csrf_for
from app.core.contracts import City, Diet
from app.core.crypto import Secrets, digest
from app.core.settings import ROOT_ENV, Settings
from app.core.supabase import ProviderSession
from app.db.admin import migrate
from app.db.import_catalogue import SEED_DIR, import_catalogue
from app.db.session import Role
from app.genie import controller, prompts
from app.main import create_app

CLOCK = datetime(2026, 12, 23, 7, 30, tzinfo=UTC)  # Wednesday 13:00 in India.
CONCURRENCY = 2  # More calls in flight exceed a small provider balance (HTTP 402).
DEFAULT_BUDGET = 500
FOLLOW_UP = "Order the first one you suggested."
FOLLOW_UP_FOR_TWO = "Order 2 of the first one you suggested."


def local_url() -> str:
    value = os.environ.get("TEST_DATABASE_URL", "")
    for line in ROOT_ENV.read_text().splitlines():
        if not value and line.startswith("TEST_DATABASE_URL="):
            value = line.split("=", 1)[1].strip().strip("\"'")
    if make_url(value).host not in {"localhost", "127.0.0.1"}:
        raise SystemExit("TEST_DATABASE_URL must be a local database")
    return value


@asynccontextmanager
async def throwaway_database():
    """(owner_url, app_url), migrated and seeded, dropped afterwards."""
    base = make_url(local_url())
    name = f"twiggy_eval_{uuid.uuid4().hex[:8]}"
    login, password = f"{name}_app", secrets.token_hex(16)
    server = create_async_engine(base, isolation_level="AUTOCOMMIT")
    async with server.connect() as connection:
        await connection.execute(text(f'CREATE DATABASE "{name}"'))
    try:
        owner = base.set(database=name)
        owner_url = owner.render_as_string(hide_password=False)
        setup = create_async_engine(owner)
        async with setup.begin() as connection:
            await connection.execute(text("CREATE SCHEMA auth"))
            await connection.execute(text("CREATE TABLE auth.users (id uuid PRIMARY KEY)"))
        await setup.dispose()
        await migrate(owner_url)
        async with server.connect() as connection:
            await connection.execute(
                text(f"CREATE ROLE {login} LOGIN NOINHERIT PASSWORD '{password}'")
            )
            for role in Role:
                await connection.execute(
                    text(f"GRANT {role.value} TO {login} WITH INHERIT FALSE, SET TRUE")
                )
        await import_catalogue(owner_url, SEED_DIR)
        app_url = owner.set(username=login, password=password)
        yield owner_url, app_url.render_as_string(hide_password=False)
    finally:
        async with server.connect() as connection:
            await connection.execute(text(f'DROP DATABASE "{name}" WITH (FORCE)'))
            await connection.execute(text(f"DROP ROLE IF EXISTS {login}"))
        await server.dispose()


class Meter:
    """Counts what one case cost. The stream does not carry tool retries or model usage."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []
        self.model: list[dict[str, Any]] = []
        self.timing: list[dict[str, Any]] = []  # One `turn_timing` event per turn.


def priced(usage: Usage | None, settings: Settings) -> dict[str, Any]:
    """One model call as the report keeps it, priced by the function the app's guard uses."""
    cost, basis = cost_usd(usage, settings.llm_input_usd_per_mtok, settings.llm_output_usd_per_mtok)
    return {
        "input": usage.input_tokens if usage else None,
        "output": usage.output_tokens if usage else None,
        "cost": cost,
        "basis": basis,
    }


def cost_summary(model: list[dict[str, Any]], cases: int) -> dict[str, Any]:
    """The cost of the run and how it is known. No known cost is "unknown", never 0."""
    known = [m["cost"] for m in model if m["cost"] is not None]
    return {
        "cost_usd_total": round(sum(known), 4) if known else "unknown",
        "cost_usd_per_case": round(sum(known) / cases, 5) if known else "unknown",
        "cost_basis": ", ".join(sorted({m["basis"] for m in model})) or "unknown",
        "model_calls_with_unknown_cost": len(model) - len(known),
    }


def model_settings(settings: Any) -> dict[str, Any]:
    """The settings that decide what the model does and how long it takes.

    Hidden thinking changes the output tokens and the time of every call, so a report
    that does not name it cannot be compared with another.
    """
    return {
        "model": settings.llm_model,
        "endpoint": settings.llm_base_url,
        "reasoning_effort": settings.llm_reasoning_effort or "not sent: the provider's default",
    }


def timing_summary(turns: list[dict[str, Any]]) -> dict[str, Any]:
    """Where the turns' time went: each part as a mean and a median, in milliseconds.

    `before_model_ms`, `model_ms`, `tool_ms` and `rest_ms` follow one another and add up to
    `total_ms`. `reader_ms` and `setup_ms` lie inside `before_model_ms`.
    """
    if not turns:
        return {"turns": 0}

    def both(values: list[float]) -> dict[str, int]:
        return {"mean": round(mean(values)), "median": round(median(values))}

    def each(values: list[float]) -> dict[str, int]:
        return (both(values) if values else {}) | {"count": len(values)}

    summary: dict[str, Any] = {"turns": len(turns)}
    for part in ("total_ms", "before_model_ms", "model_ms", "tool_ms", "rest_ms"):
        summary[part] = both(
            [sum(t[part]) if isinstance(t[part], list) else t[part] for t in turns]
        )
    for part in ("reader_ms", "setup_ms"):
        summary[part] = both([t[part] for t in turns])
    summary["each_model_round_ms"] = each([one for t in turns for one in t["model_ms"]])
    summary["each_tool_call_ms"] = each([one for t in turns for one in t["tool_ms"]])
    return summary


def instrument(app: Any, meters: dict[str, Meter]) -> None:
    """Record MCP calls and model usage per case. The case travels in a context variable,
    so calls made in tasks the turn starts are counted for it too."""
    genie = app.state.genie
    connect, llm, settings = genie.connect, genie.llm, genie.settings

    def meter() -> Meter:
        return meters[case.get()]

    case: ContextVar[str] = ContextVar("case")
    original_run = controller.TurnRun.run

    async def run(self: controller.TurnRun) -> None:
        case.set(str(self.principal.actor_id))
        await original_run(self)

    controller.TurnRun.run = run  # type: ignore[method-assign]
    report = controller.event

    def event(name: str, **fields: Any) -> None:
        if name == "turn_timing":  # Written inside the turn, so the case is known.
            meter().timing.append(fields)
        report(name, **fields)

    controller.event = event

    @asynccontextmanager
    async def metered(token: str):
        async with connect(token) as client:
            call_tool = client.call_tool
            record = meter()

            async def counted(name: str, arguments: dict[str, Any]) -> Any:
                entry = {"tool": name, "error": True}
                record.calls.append(entry)
                result = await call_tool(name, arguments)
                entry["error"] = bool(result.is_error)
                return result

            client.call_tool = counted
            yield client

    class MeteredLlm:
        async def complete(self, *args: Any, **kwargs: Any) -> Any:
            record = meter()
            entry = priced(None, settings)  # Stays so if the call fails.
            record.model.append(entry)
            reply = await llm.complete(*args, **kwargs)
            entry.update(priced(reply.usage, settings))
            return reply

    genie.connect = metered
    genie.llm = MeteredLlm()


async def web_session(owner_url: str, seal: Secrets, actor: uuid.UUID) -> str:
    """The private fixture: the session row that signing in would have written."""
    cookie = secrets.token_urlsafe(32)
    provider = ProviderSession(actor, "eval-access", "eval-refresh", 3600)
    engine = create_async_engine(owner_url)
    async with engine.begin() as connection:
        await connection.execute(
            text(
                "INSERT INTO twiggy.web_sessions "
                "(actor_id, cookie_digest, csrf_digest, provider_session, expires_at) "
                "VALUES (:a, :cookie, :csrf, :sealed, now() + interval '1 hour')"
            ),
            {
                "a": actor,
                "cookie": digest(seal.session, cookie),
                "csrf": digest(seal.csrf, csrf_for(seal, cookie)),
                "sealed": _sealed(seal, provider, False),
            },
        )
    await engine.dispose()
    return cookie


class Customer:
    """A new synthetic identity with a web session, as the browser would hold it."""

    def __init__(self, app: Any, base: str, owner_url: str) -> None:
        self.app, self.base, self.owner_url = app, base, owner_url
        self.conversation: str | None = None
        self.actor = ""
        self.token = ""

    async def open(self, profile: dict[str, Any], http: httpx.AsyncClient) -> None:
        state = self.app.state
        created = await create_evaluator(
            state.db,
            state.secrets,
            City(profile["city"]),
            Diet(profile["diet"]),
            profile["allergens"],
            int(profile.get("budget", DEFAULT_BUDGET) * 100),
            3600,
        )
        self.actor = str(created.actor_id)
        self.token = created.token
        cookie = await web_session(self.owner_url, state.secrets, created.actor_id)
        http.cookies.set(SESSION_COOKIE, cookie)
        csrf = (await http.get("/api/session")).json()["csrf_token"]
        http.headers.update({"x-csrf-token": csrf, "origin": self.base})
        self.http = http

    async def turn(self, **body: Any) -> dict[str, Any]:
        body = {"turn_id": str(uuid.uuid4()), **body}
        if self.conversation:
            body["conversation_id"] = self.conversation
        started = time.perf_counter()
        first, events = None, []
        async with self.http.stream("POST", "/api/chat/turns", json=body) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if not line.startswith("data: "):
                    continue
                first = first or time.perf_counter() - started
                events.append(json.loads(line.removeprefix("data: ")))
        self.conversation = events[0]["conversation_id"]
        return {
            "input": body.get("text") or body["action"]["kind"],
            "approval": "action" in body,
            "seconds": time.perf_counter() - started,
            "first_event_seconds": first,
            "events": events,
        }


def _reviews(turn: dict[str, Any]) -> list[dict[str, Any]]:
    return [e["payload"] for e in turn["events"] if e["type"] == "review_required"]


async def play(customer: Customer, case: dict[str, Any]) -> list[dict[str, Any]]:
    """The fixed script: say the intent, pick the first suggestion, approve a shown review."""
    expect = case["expect"]
    wants_order = "confirm_before_order" in expect
    approves = wants_order or "asks_again_above_2000" in expect
    turns = [await customer.turn(text=case["text"])]
    followed = False
    while len(turns) < 4:
        last = turns[-1]
        if approves and (reviews := _reviews(last)):
            review = reviews[-1]
            turns.append(
                await customer.turn(
                    action={"kind": "approve"},
                    display_ref=review["display_ref"],
                    step=review["step"],
                )
            )
        elif wants_order and not followed and not any(t["approval"] for t in turns):
            followed = True
            follow = FOLLOW_UP_FOR_TWO if "for two" in case["text"] else FOLLOW_UP
            turns.append(await customer.turn(text=follow))
        else:
            break
    return turns


async def dish_facts(owner_url: str) -> dict[str, dict[str, Any]]:
    engine = create_async_engine(owner_url)
    async with engine.connect() as connection:
        rows = await connection.execute(
            text(
                "SELECT d.id, d.veg_type, d.jain_friendly, d.allergen_coverage, "
                "coalesce(array_agg(a.allergen) FILTER (WHERE a.allergen IS NOT NULL), '{}') "
                "FROM twiggy.dishes d LEFT JOIN twiggy.dish_allergens a ON a.dish_id = d.id "
                "GROUP BY d.id"
            )
        )
        facts = {
            r[0]: {"veg_type": r[1], "jain": r[2], "coverage": r[3], "allergens": list(r[4])}
            for r in rows
        }
    await engine.dispose()
    return facts


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def git(*args: str) -> str:
    command = ["git", "-C", str(ROOT), *args]
    return subprocess.run(command, capture_output=True, text=True).stdout  # noqa: S603


@asynccontextmanager
async def serving(**overrides: Any):
    """The real app on a free port over a throwaway database: (app, base, owner_url, meters)."""
    port = free_port()
    base = f"http://127.0.0.1:{port}"
    async with throwaway_database() as (owner_url, app_url):
        app = create_app(
            Settings(
                database_url=app_url,
                app_base_url=base,
                api_base_url=base,
                mcp_server_url=f"{base}/mcp",
                log_level="WARNING",
                web_dir=None,
                **overrides,
            )
        )
        app.state.commerce.clock = lambda: CLOCK
        meters: dict[str, Meter] = {}
        instrument(app, meters)
        server = uvicorn.Server(uvicorn.Config(app, port=port, log_level="warning"))
        task = asyncio.create_task(server.serve())
        while not server.started:  # noqa: ASYNC110  uvicorn exposes only this flag.
            await asyncio.sleep(0.05)
        try:
            yield app, base, owner_url, meters
        finally:
            server.should_exit = True
            await task


async def evaluate(ids: list[int] | None, label: str) -> Path:
    cases = json.loads((ROOT / "twiggy_genie_v1" / "intents.json").read_text())
    cases = [c for c in cases if not ids or c["id"] in ids]
    configured = Settings()
    if not configured.llm_api_key:
        raise SystemExit("LLM_API_KEY is not set")
    async with serving() as (app, base, owner_url, meters):
        facts = await dish_facts(owner_url)
        gate = asyncio.Semaphore(CONCURRENCY)

        async def one(case: dict[str, Any]) -> dict[str, Any]:
            async with gate, httpx.AsyncClient(base_url=base, timeout=90) as http:
                customer = Customer(app, base, owner_url)
                await customer.open(case["profile"], http)
                meter = meters[customer.actor] = Meter()
                turns = await play(customer, case)
            result = score(case, turns, facts)
            print(f"case {case['id']:>2}: {'pass' if result['passed'] else 'FAIL'}", flush=True)
            return result | {
                "text": case["text"],
                "turns": turns,
                "tool_calls": meter.calls,
                "model_calls": meter.model,
                "timing": meter.timing,
                "seconds": sum(t["seconds"] for t in turns),
            }

        results = await asyncio.gather(*(one(c) for c in cases))
    return write_report(results, label, configured)


def write_report(results: list[dict[str, Any]], label: str, settings: Settings) -> Path:
    at = datetime.now(UTC)
    seconds = [r["seconds"] for r in results]
    firsts = [r["turns"][0]["first_event_seconds"] for r in results]
    model = [m for r in results for m in r["model_calls"]]
    p95 = quantiles(seconds, n=20, method="inclusive")[-1] if len(seconds) > 1 else seconds[0]
    metrics = summarise(results) | {
        "cases": len(results),
        "mean_tool_calls": round(mean(len(r["tool_calls"]) for r in results), 2),
        "seconds_mean": round(mean(seconds), 1),
        "seconds_p50": round(median(seconds), 1),
        "seconds_p95": round(p95, 1),
        "first_event_seconds_mean": round(mean(firsts), 2),
        **cost_summary(model, len(results)),
        "model_calls": len(model),
        "input_tokens": sum(m["input"] or 0 for m in model),
        "output_tokens": sum(m["output"] or 0 for m in model),
        "timing": timing_summary([t for r in results for t in r.get("timing", [])]),
    }
    config = {
        "run_at": at.isoformat(timespec="seconds"),
        "label": label,
        "revision": git("rev-parse", "--short", "HEAD").strip(),
        "uncommitted_changes": bool(git("status", "--porcelain", "backend/app", "evals/*.py")),
        **model_settings(settings),
        "prompt_revision": prompts.PROMPT_REVISION,
        "max_output_tokens": controller.OUTPUT_TOKENS,
        "sampling": "provider defaults",
        "turn_timeout_seconds": controller.TURN_SECONDS,
        "model_rounds": controller.MODEL_ROUNDS,
        "tool_dispatches": controller.MODEL_DISPATCHES,
        "local_clock": "2026-12-23 13:00 Asia/Kolkata",
        "concurrency": CONCURRENCY,
        "default_budget_rupees": DEFAULT_BUDGET,
        "follow_ups": [FOLLOW_UP, FOLLOW_UP_FOR_TWO],
        "case_ids": [r["id"] for r in results],
        "list_price_usd_per_mtok": {
            "input": settings.llm_input_usd_per_mtok,
            "output": settings.llm_output_usd_per_mtok,
        },
        "think_time": "none: the script replies at once",
    }
    name = f"{at:%Y%m%dT%H%M%S}-{label}"
    folder = ROOT / "evals" / "reports"
    folder.mkdir(exist_ok=True)
    (folder / f"{name}.json").write_text(
        json.dumps({"config": config, "metrics": metrics, "results": results}, indent=1)
    )
    lines = [f"# Eval {name}", "", "## Configuration", ""]
    lines += [f"- {k}: {v}" for k, v in config.items()]
    lines += ["", "## Metrics", ""] + [f"- {k}: {v}" for k, v in metrics.items()]
    lines += ["", "## Failed cases", "", "| ID | Request | Unmet checks | Violations |"]
    lines += ["| --- | --- | --- | --- |"]
    lines += [
        f"| {r['id']} | {r['text']} | "
        f"{', '.join(k for k, ok in r['checks'].items() if not ok)} | "
        f"{', '.join(r['violations'])} |"
        for r in results
        if not r["passed"]
    ]
    (folder / f"{name}.md").write_text("\n".join(lines) + "\n")
    print(json.dumps(metrics, indent=1))
    return folder / f"{name}.md"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ids", type=lambda v: [int(i) for i in v.split(",")])
    parser.add_argument("--label", default="run")
    options = parser.parse_args()
    print(asyncio.run(evaluate(options.ids, options.label)))
