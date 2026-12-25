"""Database round trips per request, counted on the wire: python ../evals/roundtrips.py

Run from backend/. The real app is served over a throwaway local database, reached through
a TCP proxy. A round trip is one send by the client after the server last spoke, so BEGIN,
COMMIT and statement prepares are all counted. Each request is measured on its third run.
No model is called. The order worker ticks every 15 seconds: a tick that falls inside a
measurement adds its own three round trips, so a number that is off by three is run again.

The unit test tests/genie/test_round_trips.py counts by a rule. This counts what crosses the
wire, to show that the rule and the wire agree.
"""

import asyncio
import os
import uuid
from collections.abc import Awaitable, Callable

import httpx
import run
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.auth import SESSION_COOKIE
from app.db import session

Call = Callable[[], Awaitable[httpx.Response]]


class Wire:
    trips = 0


async def pump(
    reader: asyncio.StreamReader,
    writer: asyncio.StreamWriter,
    from_client: bool,
    state: dict[str, bool],
) -> None:
    try:
        while data := await reader.read(65536):
            if from_client and state["server_spoke"]:
                Wire.trips += 1
                state["server_spoke"] = False
            elif not from_client:
                state["server_spoke"] = True
            writer.write(data)
            await writer.drain()
    except (ConnectionError, asyncio.CancelledError):
        pass
    finally:
        writer.close()


async def proxy(port: int) -> asyncio.Server:
    async def accept(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        up_reader, up_writer = await asyncio.open_connection("127.0.0.1", port)
        state = {"server_spoke": True}
        await asyncio.gather(
            pump(reader, up_writer, True, state), pump(up_reader, writer, False, state)
        )

    return await asyncio.start_server(accept, "127.0.0.1", 0)


async def measured(label: str, call: Call, warm: int = 2) -> httpx.Response:
    for _ in range(warm):  # Warm the pool and the prepared statements.
        await call()
    await asyncio.sleep(0.2)  # Let the server finish what it does after it answered.
    before = Wire.trips
    answer = await call()
    await asyncio.sleep(0.2)
    print(f"{label:<44} {Wire.trips - before:>3}  {answer.status_code}", flush=True)
    return answer


async def left_open(owner_url: str) -> int:
    """Sessions of any role that sit inside a transaction nobody is ending."""
    engine = create_async_engine(owner_url)
    try:
        async with engine.connect() as connection:
            found = await connection.execute(
                text(
                    "SELECT count(*) FROM pg_stat_activity "
                    "WHERE datname = current_database() AND state LIKE 'idle in transaction%'"
                )
            )
            return int(found.scalar_one())
    finally:
        await engine.dispose()


async def main() -> None:
    url = make_url(run.local_url())
    server = await proxy(url.port or 5432)
    port = server.sockets[0].getsockname()[1]
    os.environ["TEST_DATABASE_URL"] = url.set(port=port).render_as_string(hide_password=False)
    async with (
        run.serving() as (app, base, owner_url, _meters),
        httpx.AsyncClient(base_url=base, timeout=60) as http,
    ):
        customer = run.Customer(app, base, owner_url)
        await customer.open({"city": "Pune", "diet": "veg", "allergens": []}, http)

        await measured("GET /api/session", lambda: http.get("/api/session"))
        await measured("GET /api/profile", lambda: http.get("/api/profile"))
        await measured("GET /api/cart", lambda: http.get("/api/cart"))
        await measured("GET /api/restaurants", lambda: http.get("/api/restaurants"))
        await measured("GET /api/orders", lambda: http.get("/api/orders"))
        found = (await http.get("/api/restaurants")).json()["restaurants"]
        pick = next(r for r in found if r["restaurant"]["is_open"] and r["matching_dishes"])
        dish = pick["matching_dishes"][0]["dish_id"]
        count = 0

        async def quantity() -> httpx.Response:
            nonlocal count
            count += 1
            cart = (await http.get("/api/cart")).json()
            return await http.put(
                "/api/cart",
                json={
                    "cart_id": cart["cart_id"],
                    "expected_cart_version": cart["cart_version"],
                    "idempotency_key": str(uuid.uuid4()),
                    "items": [{"dish_id": dish, "quantity": count}],
                },
            )

        # Each run reads the cart (its own round trips) and then writes it.
        await measured("GET /api/cart + PUT /api/cart", quantity)

        # A connection that sat unused is tested before it is used again: one statement
        # for the credential pool's and one for the connection the request then stays on.
        session.IDLE_PING_SECONDS = 0.3
        await asyncio.sleep(0.5)
        await measured("GET /api/cart, after sitting idle", lambda: http.get("/api/cart"), warm=0)
        session.IDLE_PING_SECONDS = 30.0

        # Credentials that must be refused, and what refusing them costs.
        cookie = http.cookies.get(SESSION_COOKIE)
        async with httpx.AsyncClient(base_url=base, timeout=60) as stranger:
            await measured("GET /api/cart, no cookie", lambda: stranger.get("/api/cart"))
            stranger.cookies.set(SESSION_COOKIE, "x" * 5000)
            await measured("GET /api/cart, cookie too long", lambda: stranger.get("/api/cart"))
            stranger.cookies.set(SESSION_COOKIE, uuid.uuid4().hex)
            await measured("GET /api/cart, unknown cookie", lambda: stranger.get("/api/cart"))
            signed_out = await http.post("/api/auth/logout")
            print(f"{'POST /api/auth/logout':<44}      {signed_out.status_code}")
            stranger.cookies.set(SESSION_COOKIE, cookie or "")
            await measured("GET /api/cart, signed-out cookie", lambda: stranger.get("/api/cart"))

        print(f"{'left inside a transaction':<44} {await left_open(owner_url):>3}")
    server.close()


if __name__ == "__main__":
    asyncio.run(main())
