"""Explicit administration commands. Uses the migration owner, never at app startup.

python -m app.db.admin migrate | provision | import
"""

import asyncio
import re
import secrets
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.settings import ROOT_ENV

BACKEND = Path(__file__).resolve().parents[2]


async def migrate(owner_url: str) -> None:
    config = Config()
    config.set_main_option("script_location", str(BACKEND / "migrations"))
    config.attributes["url"] = owner_url
    await asyncio.to_thread(command.upgrade, config, "head")


async def set_app_password(owner_url: str, password: str) -> None:
    if not re.fullmatch(r"[A-Za-z0-9_-]{16,}", password):
        raise ValueError("generated password expected")
    engine = create_async_engine(owner_url, hide_parameters=True)
    async with engine.begin() as connection:
        await connection.execute(text(f"ALTER ROLE twiggy_app LOGIN PASSWORD '{password}'"))
    await engine.dispose()


def _env_value(name: str) -> str:
    for line in ROOT_ENV.read_text().splitlines():
        if line.startswith(f"{name}="):
            return line.split("=", 1)[1].strip().strip("\"'")
    return ""


def _write_env(name: str, value: str) -> None:
    lines = ROOT_ENV.read_text().splitlines()
    lines = [f"{name}={value}" if line.startswith(f"{name}=") else line for line in lines]
    if not any(line.startswith(f"{name}=") for line in lines):
        lines.append(f"{name}={value}")
    ROOT_ENV.write_text("\n".join(lines) + "\n")


async def provision(owner_url: str) -> None:
    """Give the restricted role a password and record DATABASE_URL, without printing it."""
    password = secrets.token_urlsafe(32)
    await set_app_password(owner_url, password)
    url = make_url(owner_url)
    user = url.username or ""
    # Session poolers address roles as name.project_ref.
    suffix = user[user.index(".") :] if "." in user else ""
    app_url = url.set(username=f"twiggy_app{suffix}", password=password)
    _write_env("DATABASE_URL", app_url.render_as_string(hide_password=False))
    print("DATABASE_URL written to .env")


def main() -> None:
    action = sys.argv[1] if len(sys.argv) > 1 else ""
    owner_url = _env_value("MIGRATION_DATABASE_URL")
    if not owner_url:
        sys.exit("MIGRATION_DATABASE_URL is not set")
    if action == "migrate":
        asyncio.run(migrate(owner_url))
        print("migrated")
    elif action == "provision":
        asyncio.run(provision(owner_url))
    elif action == "import":
        from app.db.import_catalogue import SEED_DIR, import_catalogue

        print(asyncio.run(import_catalogue(owner_url, SEED_DIR)))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
