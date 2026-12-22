"""Each run gets a fresh disposable database, migrated exactly like a real one."""

import secrets
import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.settings import ROOT_ENV
from app.db.admin import migrate, set_app_password
from app.db.session import Database


def _test_url() -> str:
    import os

    value = os.environ.get("TEST_DATABASE_URL")
    if not value and ROOT_ENV.exists():
        for line in ROOT_ENV.read_text().splitlines():
            if line.startswith("TEST_DATABASE_URL="):
                value = line.split("=", 1)[1].strip().strip("\"'")
    if not value:
        pytest.skip("TEST_DATABASE_URL is not set")
    url = make_url(value)
    if url.host not in {"localhost", "127.0.0.1"}:
        raise RuntimeError("tests only run against a local disposable database")
    return value


@pytest.fixture(scope="session")
async def database_urls():
    """(owner_url, app_url) for one throwaway database."""
    base = make_url(_test_url())
    name = f"twiggy_t_{uuid.uuid4().hex[:8]}"
    server = create_async_engine(base, isolation_level="AUTOCOMMIT")
    async with server.connect() as connection:
        await connection.execute(text(f'CREATE DATABASE "{name}"'))
    owner = base.set(database=name)
    owner_url = owner.render_as_string(hide_password=False)
    setup = create_async_engine(owner)
    async with setup.begin() as connection:
        await connection.execute(text("CREATE SCHEMA auth"))
        await connection.execute(text("CREATE TABLE auth.users (id uuid PRIMARY KEY)"))
    await setup.dispose()
    await migrate(owner_url)
    password = secrets.token_hex(16)
    await set_app_password(owner_url, password)
    app_url = owner.set(username="twiggy_app", password=password).render_as_string(
        hide_password=False
    )
    yield owner_url, app_url
    async with server.connect() as connection:
        await connection.execute(text(f'DROP DATABASE "{name}" WITH (FORCE)'))
    await server.dispose()


@pytest.fixture(scope="session")
async def owner_engine(database_urls):
    engine = create_async_engine(database_urls[0])
    yield engine
    await engine.dispose()


@pytest.fixture(scope="session")
async def seeded(database_urls):
    from app.db.import_catalogue import SEED_DIR, import_catalogue

    return await import_catalogue(database_urls[0], SEED_DIR)


@pytest.fixture(scope="session")
async def db(database_urls, seeded):
    database = Database(database_urls[1], pool_size=2)
    yield database
    await database.dispose()
