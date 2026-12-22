"""Validated, atomic, repeatable import of the supplied catalogue (JSON or CSV)."""

import csv
import hashlib
import json
import statistics
import unicodedata
from dataclasses import dataclass, field
from datetime import time
from pathlib import Path
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.contracts import Allergen, City, VegType

SEED_DIR = Path(__file__).resolve().parents[3] / "twiggy_genie_v1"
PUNCTUATION = set("()'-,.&")


class ImportRejected(Exception):
    pass


@dataclass
class Source:
    restaurants: list[dict[str, Any]]
    dishes: list[dict[str, Any]]
    quarantined: list[str] = field(default_factory=list)
    missing: dict[str, list[str]] = field(default_factory=dict)


@dataclass
class Report:
    cities: int
    restaurants: int
    dishes: int
    closed_restaurants: int
    quarantined: list[str]
    missing: dict[str, list[str]]


def safe_label(raw: object, generic: str) -> tuple[str, bool]:
    """PRD section 6: NFKC, one line, 1-64 characters, letters, numbers, label punctuation."""
    if not isinstance(raw, str):
        return generic, False
    normalized = unicodedata.normalize("NFKC", raw)
    if any(unicodedata.category(c).startswith("C") for c in normalized):
        return generic, False
    label = " ".join(normalized.split())
    allowed = all(
        c == " " or c in PUNCTUATION or unicodedata.category(c)[0] in "LMN" for c in label
    )
    lowered = label.lower()
    if not 1 <= len(label) <= 64 or not allowed or "www." in lowered or "http" in lowered:
        return generic, False
    return label, True


def _read(directory: Path, stem: str) -> list[dict[str, Any]]:
    json_file = directory / f"{stem}.json"
    if json_file.exists():
        loaded: list[dict[str, Any]] = json.loads(json_file.read_text(encoding="utf-8"))
        return loaded
    with (directory / f"{stem}.csv").open(encoding="utf-8", newline="") as handle:
        rows: list[dict[str, Any]] = list(csv.DictReader(handle))
    for row in rows:
        for key, value in row.items():
            if key == "allergens":
                row[key] = [part for part in value.split(";") if part]
            elif value == "":
                row[key] = None
            elif key in {"jain_friendly", "is_open"}:
                row[key] = {"true": True, "false": False}.get(value.lower())
            elif key in {"spice_level", "price", "prep_minutes", "price_band"}:
                row[key] = int(value)
            elif key in {"lat", "lng", "rating"}:
                row[key] = float(value)
    return rows


def _whole(value: object, low: int, high: int) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool) and low <= value <= high:
        return value
    return None


def _hours(value: object) -> tuple[time | None, time | None]:
    try:
        start, end = str(value).split("-")
        return time.fromisoformat(start), time.fromisoformat(end)
    except ValueError:
        return None, None


def load_source(directory: Path) -> Source:
    source = Source([], [])
    cities = {city.value for city in City}
    seen: set[str] = set()

    def lack(name: str, identifier: str, value: object) -> None:
        if value is None:
            source.missing.setdefault(name, []).append(identifier)

    def unique(identifier: str) -> None:
        if not identifier or identifier in seen:
            raise ImportRejected(f"duplicate or missing id {identifier!r}")
        seen.add(identifier)

    for row in _read(directory, "restaurants"):
        identifier = str(row.get("id") or "")
        unique(identifier)
        if row.get("city") not in cities:
            raise ImportRejected(f"unsupported city for {identifier}")
        name, name_ok = safe_label(row.get("name"), f"Restaurant {identifier}")
        cuisine, cuisine_ok = safe_label(row.get("cuisine"), "Unlisted")
        if not (name_ok and cuisine_ok):
            source.quarantined.append(f"{identifier}:label")
        opens, closes = _hours(row.get("open_hours"))
        lack("open_hours", identifier, opens)
        lack("coordinates", identifier, row.get("lat") if row.get("lng") is not None else None)
        source.restaurants.append(
            {
                "id": identifier,
                "city": row["city"],
                "name": name,
                "cuisine": cuisine,
                "rating": float(row["rating"]),
                "price_band": int(row["price_band"]),
                "lat": row.get("lat"),
                "lng": row.get("lng"),
                "opens_at": opens,
                "closes_at": closes,
                "is_open": row.get("is_open") is True,
            }
        )
    restaurants = {r["id"]: r for r in source.restaurants}
    known_allergens = {a.value for a in Allergen}
    for row in _read(directory, "dishes"):
        identifier = str(row.get("id") or "")
        unique(identifier)
        parent = restaurants.get(str(row.get("restaurant_id")))
        if parent is None:
            raise ImportRejected(f"dish {identifier} has no restaurant")
        rupees = _whole(row.get("price"), 0, 10**10)
        if rupees is None:
            raise ImportRejected(f"dish {identifier} has no whole-rupee price")
        name, name_ok = safe_label(row.get("name"), f"Dish {identifier}")
        if not name_ok:
            source.quarantined.append(f"{identifier}:label")
        raw = row.get("allergens")
        allergens: list[str] = []
        if raw is None:
            coverage = "unknown"
        elif isinstance(raw, list) and all(a in known_allergens for a in raw):
            coverage, allergens = "known", sorted(set(raw))
        else:
            coverage = "invalid"
            source.quarantined.append(f"{identifier}:allergens")
        veg = row.get("veg_type")
        jain = row.get("jain_friendly")
        dish = {
            "id": identifier,
            "restaurant_id": parent["id"],
            "name": name,
            "price_paise": rupees * 100,
            "rating": row.get("rating"),
            "veg_type": veg if veg in {v.value for v in VegType} else None,
            "jain_friendly": jain if isinstance(jain, bool) else None,
            "spice_level": _whole(row.get("spice_level"), 0, 5),
            "prep_minutes": _whole(row.get("prep_minutes"), 0, 1440),
            "allergen_coverage": coverage,
        }
        for column in ("rating", "veg_type", "jain_friendly", "spice_level", "prep_minutes"):
            lack(column, identifier, dish[column])
        lack("allergens", identifier, raw if coverage != "invalid" else None)
        # Embedding input holds only reviewed labels and structured facts.
        reviewed = name_ok and coverage == "known"
        facts = [dish["name"], parent["cuisine"], dish["veg_type"], dish["spice_level"], allergens]
        dish["embedding_input_hash"] = (
            hashlib.sha256(json.dumps(facts).encode()).hexdigest() if reviewed else None
        )
        dish["allergens"] = allergens
        source.dishes.append(dish)
    return source


def _upsert(table: str, columns: list[str], key: list[str]) -> str:
    """Write only real changes so a repeated import leaves rows and timestamps alone."""
    updated = [c for c in columns if c not in key]
    names = ", ".join(columns)
    values = ", ".join(f":{c}" for c in columns)
    # Table and column names are literals from this module; values stay bound.
    return (  # noqa: S608
        f"INSERT INTO twiggy.{table} AS t ({names}) VALUES ({values}) "  # noqa: S608
        f"ON CONFLICT ({', '.join(key)}) DO UPDATE SET "
        + ", ".join(f"{c} = excluded.{c}" for c in updated)
        + f" WHERE ({', '.join('t.' + c for c in updated)}) IS DISTINCT FROM "
        f"({', '.join('excluded.' + c for c in updated)})"
    )


async def import_catalogue(owner_url: str, directory: Path) -> Report:
    """Maintenance command: one transaction, so a failure keeps the last usable catalogue."""
    source = load_source(directory)
    anchors = []
    for city in City:
        points = [r for r in source.restaurants if r["city"] == city.value and r["lat"]]
        if points:
            anchors.append(
                {
                    "name": city.value,
                    "anchor_lat": statistics.median(r["lat"] for r in points),
                    "anchor_lng": statistics.median(r["lng"] for r in points),
                    "timezone": "Asia/Kolkata",
                }
            )
    dishes = [{k: v for k, v in d.items() if k != "allergens"} for d in source.dishes]
    links = [{"dish_id": d["id"], "allergen": a} for d in source.dishes for a in d["allergens"]]
    engine = create_async_engine(owner_url, hide_parameters=True)
    try:
        async with engine.begin() as tx:
            await tx.execute(text("SELECT pg_advisory_xact_lock(92733868296025)"))
            await tx.execute(text(_upsert("cities", list(anchors[0]), ["name"])), anchors)
            await tx.execute(
                text(_upsert("restaurants", list(source.restaurants[0]), ["id"])),
                source.restaurants,
            )
            await tx.execute(text(_upsert("dishes", list(dishes[0]), ["id"])), dishes)
            await tx.execute(
                text(
                    "DELETE FROM twiggy.dish_allergens WHERE dish_id = ANY(:ids) "
                    "AND NOT (dish_id || ':' || allergen) = ANY(:keep)"
                ),
                {
                    "ids": [d["id"] for d in dishes],
                    "keep": [f"{x['dish_id']}:{x['allergen']}" for x in links],
                },
            )
            if links:
                await tx.execute(
                    text(
                        "INSERT INTO twiggy.dish_allergens (dish_id, allergen) "
                        "VALUES (:dish_id, :allergen) ON CONFLICT DO NOTHING"
                    ),
                    links,
                )
            await tx.execute(
                text(
                    "DELETE FROM twiggy.dish_embeddings e USING twiggy.dishes d "
                    "WHERE e.dish_id = d.id "
                    "AND d.embedding_input_hash IS DISTINCT FROM e.input_hash"
                )
            )
    finally:
        await engine.dispose()
    return Report(
        cities=len(anchors),
        restaurants=len(source.restaurants),
        dishes=len(dishes),
        closed_restaurants=sum(not r["is_open"] for r in source.restaurants),
        quarantined=source.quarantined,
        missing=source.missing,
    )
