import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

INSERT = text(
    "INSERT INTO twiggy.dish_embeddings (dish_id, model_revision, dimensions, input_version, "
    "input_hash, embedding) VALUES (:dish, :rev, :dims, 'v1', 'h', CAST(:v AS extensions.vector))"
)


async def test_exact_cosine_order_with_stable_ties_per_model_revision(seeded, owner_engine):
    async with owner_engine.connect() as connection:
        tx = await connection.begin()
        for dish, vector in [("D0002", "[1,0]"), ("D0001", "[2,0]"), ("D0003", "[0,1]")]:
            await connection.execute(INSERT, {"dish": dish, "rev": "a", "dims": 2, "v": vector})
        await connection.execute(INSERT, {"dish": "D0004", "rev": "b", "dims": 2, "v": "[1,0]"})
        rows = await connection.execute(
            text(
                "SELECT dish_id FROM twiggy.dish_embeddings WHERE model_revision = 'a' "
                "ORDER BY embedding OPERATOR(extensions.<=>) CAST('[1,0]' AS extensions.vector), "
                "dish_id"
            )
        )
        assert rows.scalars().all() == ["D0001", "D0002", "D0003"]
        await tx.rollback()


@pytest.mark.parametrize("dims, vector", [(3, "[1,0]"), (2, "[0,0]"), (2, "[NaN,1]")])
async def test_invalid_vectors_are_refused(seeded, owner_engine, dims, vector):
    with pytest.raises(DBAPIError):
        async with owner_engine.begin() as connection:
            await connection.execute(
                INSERT, {"dish": "D0005", "rev": "bad", "dims": dims, "v": vector}
            )
