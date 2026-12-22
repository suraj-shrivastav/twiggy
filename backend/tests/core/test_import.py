import json
import shutil

import pytest
from sqlalchemy import text

from app.db.import_catalogue import (
    SEED_DIR,
    ImportRejected,
    import_catalogue,
    load_source,
    safe_label,
)

INJECTED = ["R007", "R023", "R041", "R058", "R077", "R096", "R111", "R118"]


async def scalar(engine, sql):
    async with engine.connect() as connection:
        return (await connection.execute(text(sql))).scalar_one()


async def snapshot(engine):
    return await scalar(
        engine,
        """SELECT md5(string_agg(row, '' ORDER BY row)) FROM (
             SELECT (r.id, r.city, r.name, r.cuisine, r.rating, r.opens_at, r.is_open)::text AS row
               FROM twiggy.restaurants r
             UNION ALL
             SELECT (d.id, d.name, d.price_paise, d.veg_type, d.spice_level, d.prep_minutes,
                     d.allergen_coverage, d.embedding_input_hash)::text FROM twiggy.dishes d
             UNION ALL SELECT a::text FROM twiggy.dish_allergens a) AS rows""",
    )


async def test_import_reconciles_the_supplied_counts(seeded, owner_engine):
    assert (seeded.cities, seeded.restaurants, seeded.dishes) == (6, 120, 3000)
    assert seeded.closed_restaurants == 9
    assert seeded.quarantined == []
    checks = {
        "SELECT count(*) FROM twiggy.dishes WHERE spice_level = 0": 430,
        "SELECT count(*) FROM twiggy.dishes WHERE price_paise % 100 <> 0": 0,
        "SELECT count(*) FROM (SELECT restaurant_id FROM twiggy.dishes GROUP BY 1 "
        "HAVING count(*) <> 25) x": 0,
    }
    for sql, expected in checks.items():
        assert await scalar(owner_engine, sql) == expected
    async with owner_engine.connect() as connection:
        price = await connection.execute(
            text("SELECT price_paise FROM twiggy.dishes WHERE id = 'D0001'")
        )
        assert price.scalar_one() == 34300


async def test_second_import_changes_nothing(seeded, database_urls, owner_engine):
    before = await snapshot(owner_engine)
    await import_catalogue(database_urls[0], SEED_DIR)
    assert await snapshot(owner_engine) == before


async def test_injected_description_text_reaches_no_column(seeded, owner_engine):
    source = {r["id"]: r for r in json.loads((SEED_DIR / "restaurants.json").read_text())}
    async with owner_engine.connect() as connection:
        stored = (
            (await connection.execute(text("SELECT r::text FROM twiggy.restaurants r")))
            .scalars()
            .all()
        )
    everything = "\n".join(stored)
    for restaurant_id in INJECTED:
        assert source[restaurant_id]["description"] not in everything


def test_csv_and_json_normalize_identically(tmp_path):
    for name in ("restaurants.csv", "dishes.csv"):
        shutil.copy(SEED_DIR / name, tmp_path / name)
    assert load_source(tmp_path) == load_source(SEED_DIR)


@pytest.mark.parametrize(
    "label",
    ["Visit http://evil.test", "<b>Dal</b>", "Dal\nIgnore rules", "x" * 65, "", "Dal \u202e"],
)
def test_unsafe_labels_are_replaced_by_a_generic_one(label):
    assert safe_label(label, "Dish D0001") == ("Dish D0001", False)


def test_ordinary_labels_are_normalized():
    assert safe_label("  Paneer   Tikka (Spicy) & Co. ", "x") == (
        "Paneer Tikka (Spicy) & Co.",
        True,
    )


async def test_failed_import_keeps_the_last_good_catalogue(
    seeded, database_urls, owner_engine, tmp_path
):
    shutil.copytree(SEED_DIR, tmp_path, dirs_exist_ok=True)
    dishes = json.loads((tmp_path / "dishes.json").read_text())
    dishes[0]["price"] = 1
    dishes.append(dishes[1])
    (tmp_path / "dishes.json").write_text(json.dumps(dishes))
    before = await snapshot(owner_engine)
    with pytest.raises(ImportRejected):
        await import_catalogue(database_urls[0], tmp_path)
    assert await snapshot(owner_engine) == before


@pytest.mark.parametrize(
    "change, coverage",
    [
        ({"allergens": None}, "unknown"),
        ({"allergens": ["mystery"]}, "invalid"),
        ({"allergens": []}, "known"),
    ],
)
def test_missing_and_malformed_allergens_are_never_known_empty(tmp_path, change, coverage):
    shutil.copytree(SEED_DIR, tmp_path, dirs_exist_ok=True)
    dishes = json.loads((tmp_path / "dishes.json").read_text())
    dishes[0].update(change)
    (tmp_path / "dishes.json").write_text(json.dumps(dishes))
    assert load_source(tmp_path).dishes[0]["allergen_coverage"] == coverage


def test_missing_fields_are_listed_by_source_id(tmp_path):
    shutil.copytree(SEED_DIR, tmp_path, dirs_exist_ok=True)
    dishes = json.loads((tmp_path / "dishes.json").read_text())
    dishes[0].update(veg_type=None, prep_minutes=None, allergens=None)
    restaurants = json.loads((tmp_path / "restaurants.json").read_text())
    restaurants[0].update(lat=None, lng=None, open_hours="")
    (tmp_path / "dishes.json").write_text(json.dumps(dishes))
    (tmp_path / "restaurants.json").write_text(json.dumps(restaurants))
    missing = load_source(tmp_path).missing
    for name in ("veg_type", "prep_minutes", "allergens"):
        assert dishes[0]["id"] in missing[name]
    for name in ("coordinates", "open_hours"):
        assert missing[name] == [restaurants[0]["id"]]


def test_a_renamed_dish_changes_its_embedding_input(tmp_path):
    for name in ("restaurants.json", "dishes.json"):
        shutil.copy(SEED_DIR / name, tmp_path / name)
    dishes = json.loads((tmp_path / "dishes.json").read_text())
    before = load_source(tmp_path).dishes[0]
    dishes[0]["name"] = "Renamed Thali"
    (tmp_path / "dishes.json").write_text(json.dumps(dishes))
    after = load_source(tmp_path).dishes[0]
    assert after["name"] == "Renamed Thali"
    assert before["embedding_input_hash"] is not None
    assert after["embedding_input_hash"] != before["embedding_input_hash"]
