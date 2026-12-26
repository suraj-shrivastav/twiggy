"""Dish names close to what was asked, by stored vectors. It finds names, never adds.

A closest name always exists, so a match below the cut-off counts as none. The cut-off and
the instruction come from a trial on the seed names with the embedding model.
"""

import json
import re

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.connectors.embeddings import Embedder

INSTRUCTION = "Instruct: Find the menu dish the person means. Spellings may be wrong or in Hindi."
CUTOFF = 0.56
CLOSE = 0.03  # Names this near the best one are offered beside it.
MOST = 3
_SIZE = re.compile(r"\s*\((?:Regular|Large|Special|Combo)\)$")


def dish_text(name: str) -> str:
    """Sizes of one dish mean the same food, so they share a vector."""
    return _SIZE.sub("", name)


HINTS = 50  # The speech provider advises 20 to 50 terms.


async def city_dish_names(tx: AsyncConnection, city: str) -> list[str]:
    """The dishes a person in this city can ask for, most offered first, sizes left out."""
    found = await tx.execute(
        text(
            "SELECT d.name, count(DISTINCT r.id) AS offered FROM twiggy.dishes d "
            "JOIN twiggy.restaurants r ON r.id = d.restaurant_id "
            "WHERE r.city = :city AND r.active GROUP BY d.name ORDER BY offered DESC, d.name"
        ),
        {"city": city},
    )
    return list(dict.fromkeys(dish_text(row.name) for row in found))[:HINTS]


class DishQuery:
    """Turns the asked words into a vector of the same kind as the stored dish vectors."""

    def __init__(self, embedder: Embedder, model_revision: str) -> None:
        self.embedder = embedder
        self.model_revision = model_revision

    async def vector(self, asked: str) -> list[float]:
        (found,) = await self.embedder.embed([f"{INSTRUCTION}\nQuery: {asked}"])
        return found


async def close_names(tx: AsyncConnection, vector: list[float], model_revision: str) -> list[str]:
    """Names over the whole catalogue, so a dish this city lacks is not swapped for another."""
    scored = await tx.execute(
        text(
            "SELECT d.name, max(1 - (e.embedding OPERATOR(extensions.<=>) "
            "CAST(:q AS extensions.vector))) AS score FROM twiggy.dish_embeddings e "
            "JOIN twiggy.dishes d ON d.id = e.dish_id "
            "WHERE e.model_revision = :m AND e.dimensions = :n "
            "GROUP BY d.name ORDER BY score DESC, d.name LIMIT 40"
        ),
        {"q": json.dumps(vector), "m": model_revision, "n": len(vector)},
    )
    best: dict[str, float] = {}
    for row in scored:
        best.setdefault(dish_text(row.name), row.score)
    top = max(best.values(), default=0)
    return [n for n, score in best.items() if score >= CUTOFF and score >= top - CLOSE][:MOST]
