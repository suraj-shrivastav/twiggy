import json

from sqlalchemy import text

from app.core.contracts import Diet
from tests.support.commerce import commerce, customer, open_dishes


async def embed(owner_engine, vectors):
    async with owner_engine.begin() as connection:
        await connection.execute(text("DELETE FROM twiggy.dish_embeddings"))
        for dish_id, vector in vectors.items():
            await connection.execute(
                text(
                    "INSERT INTO twiggy.dish_embeddings (dish_id, model_revision, dimensions, "
                    "input_version, input_hash, embedding) "
                    "VALUES (:d, 'test', 2, 'v1', 'h', CAST(:v AS extensions.vector))"
                ),
                {"d": dish_id, "v": json.dumps(vector)},
            )


async def test_ranking_keeps_baseline_order_without_vectors_and_never_adds_blocked_dishes(
    db, owner_engine
):
    shop, me = commerce(db), await customer(db, diet=Diet.VEG)
    veg = [d.id for d in await open_dishes(owner_engine, where="d.veg_type = 'veg'", limit=3)]
    meat = (await open_dishes(owner_engine, where="d.veg_type = 'nonveg'"))[0].id
    shortlist = [veg[0], meat, veg[1], veg[2]]
    await embed(owner_engine, {})
    plain = await shop.rank_candidates(me, shortlist, [1.0, 0.0], "test")
    assert plain.dish_ids == veg and plain.mode == "baseline"
    assert plain.fallback_reason == "missing_vectors"
    await embed(owner_engine, {veg[0]: [0, 1], veg[1]: [1, 1], veg[2]: [1, 0], meat: [1, 0]})
    ranked = await shop.rank_candidates(me, shortlist, [1.0, 0.0], "test")
    assert ranked.dish_ids == [veg[2], veg[1], veg[0]] and ranked.mode == "semantic"
    await embed(owner_engine, {})
