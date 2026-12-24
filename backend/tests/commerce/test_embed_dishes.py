"""The batch that stores dish vectors, on the disposable database."""

from app.db.embed_dishes import dish_text, embed_dishes
from tests.support.commerce import rows

REVISION = "test-embed-batch"


def test_sizes_of_one_dish_share_a_text():
    assert dish_text("Paneer Tikka Salad (Large)") == "Paneer Tikka Salad"
    assert dish_text("Veg Thali (Coastal) (Combo)") == "Veg Thali (Coastal)"


async def test_every_reviewed_dish_gets_one_vector_and_only_once(
    database_urls, owner_engine, seeded
):
    calls: list[list[str]] = []

    async def embed(texts: list[str]) -> list[list[float]]:
        calls.append(texts)
        return [[1.0, float(len(t))] for t in texts]

    owner = database_urls[0]
    reviewed = await rows(
        owner_engine,
        "SELECT count(*) AS n FROM twiggy.dishes WHERE embedding_input_hash IS NOT NULL",
    )
    planned = await embed_dishes(owner, embed, REVISION, 2, write=False)
    assert calls == [] and planned["dishes"] == reviewed[0].n

    assert await embed_dishes(owner, embed, REVISION, 2) == planned
    sent = [t for batch in calls for t in batch]
    assert len(sent) == len(set(sent)) == planned["texts"] < planned["dishes"]
    stored = await rows(
        owner_engine,
        "SELECT count(*) AS n FROM twiggy.dish_embeddings WHERE model_revision = :m",
        m=REVISION,
    )
    assert stored[0].n == planned["dishes"]

    calls.clear()
    assert await embed_dishes(owner, embed, REVISION, 2) == {"dishes": 0, "texts": 0}
    assert calls == []
