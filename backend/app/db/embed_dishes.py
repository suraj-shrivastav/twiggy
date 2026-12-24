"""Stores one vector per reviewed dish. Uses the migration owner, never at app startup.

python -m app.db.embed_dishes [--dry-run]

Only the dish name is embedded: adding cuisine and other facts ranked dish names worse.
A repeated run embeds only dishes that are new or whose reviewed facts changed.
"""

import asyncio
import json
import os
import sys
from collections.abc import Awaitable, Callable

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.commerce.similar import dish_text
from app.connectors.embeddings import Embedder
from app.core.settings import get_settings

INPUT_VERSION = "name-v1"
BATCH = 100

Embed = Callable[[list[str]], Awaitable[list[list[float]]]]


async def embed_dishes(
    owner_url: str, embed: Embed, model_revision: str, dimensions: int, write: bool = True
) -> dict[str, int]:
    engine = create_async_engine(owner_url, hide_parameters=True)
    try:
        async with engine.connect() as connection:
            stale = (
                await connection.execute(
                    text(
                        "SELECT d.id, d.name, d.embedding_input_hash AS hash FROM twiggy.dishes d "
                        "LEFT JOIN twiggy.dish_embeddings e ON e.dish_id = d.id "
                        "AND e.model_revision = :m AND e.input_hash = d.embedding_input_hash "
                        "AND e.input_version = :v "
                        "WHERE d.embedding_input_hash IS NOT NULL AND e.dish_id IS NULL "
                        "ORDER BY d.id"
                    ),
                    {"m": model_revision, "v": INPUT_VERSION},
                )
            ).all()
        texts = sorted({dish_text(row.name) for row in stale})
        counts = {"dishes": len(stale), "texts": len(texts)}
        if not write or not stale:
            return counts
        # The provider is called outside any transaction.
        vectors: dict[str, str] = {}
        for start in range(0, len(texts), BATCH):
            part = texts[start : start + BATCH]
            for name, vector in zip(part, await embed(part), strict=True):
                vectors[name] = json.dumps(vector)
        same: dict[str, list[tuple[str, str]]] = {}
        for row in stale:
            same.setdefault(dish_text(row.name), []).append((row.id, row.hash))
        # One statement per text, so each vector crosses the network once, not once per dish.
        statement = text(
            "INSERT INTO twiggy.dish_embeddings "
            "(dish_id, model_revision, dimensions, input_version, input_hash, embedding) "
            "SELECT t.id, :m, :n, :v, t.hash, CAST(:e AS extensions.vector) "
            "FROM unnest(CAST(:ids AS text[]), CAST(:hashes AS text[])) AS t(id, hash) "
            "ON CONFLICT (dish_id, model_revision) DO UPDATE SET "
            "dimensions = excluded.dimensions, input_version = excluded.input_version, "
            "input_hash = excluded.input_hash, embedding = excluded.embedding, "
            "refreshed_at = now()"
        )
        async with engine.begin() as connection:
            for name, dishes in same.items():
                await connection.execute(
                    statement,
                    {
                        "m": model_revision,
                        "n": dimensions,
                        "v": INPUT_VERSION,
                        "e": vectors[name],
                        "ids": [dish for dish, _ in dishes],
                        "hashes": [digest for _, digest in dishes],
                    },
                )
        return counts
    finally:
        await engine.dispose()


async def main(write: bool) -> None:
    settings = get_settings()
    owner_url = os.environ["MIGRATION_DATABASE_URL"]
    if "embedding" not in settings.enabled_providers():
        sys.exit("Set the EMBEDDING_* values first.")
    assert settings.embedding_base_url and settings.embedding_api_key
    assert settings.embedding_model and settings.embedding_model_revision
    assert settings.embedding_dimensions
    client = Embedder(
        settings.embedding_base_url,
        settings.embedding_api_key.get_secret_value(),
        settings.embedding_model,
        settings.embedding_dimensions,
        settings.embedding_send_dimensions,
    )
    try:
        counts = await embed_dishes(
            owner_url,
            client.embed,
            settings.embedding_model_revision,
            settings.embedding_dimensions,
            write,
        )
    finally:
        await client.close()
    print("written" if write else "would write", counts)


if __name__ == "__main__":
    asyncio.run(main("--dry-run" not in sys.argv[1:]))
