"""Idempotent dataset importer for Twiggy Genie v1 (Phase 03).

Run from the ``backend/`` directory using the project virtual environment:

    python scripts/import_dataset.py

Preserves exact source IDs (R001-R120, D0001-D3000) and all original field values,
including untrusted restaurant description text. Never modifies source dataset files.
Uses batched transactions and reports any validation failures with record IDs.
Writes a structured report to ``../reports/dataset_import_report.json``.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

BACKEND_DIR = Path(__file__).resolve().parent.parent
WORKSPACE_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings
from app.database.session import build_engine
from app.models.catalog import Dish, Restaurant

DEFAULT_DATASET_DIR = (
    WORKSPACE_ROOT / "1797832421911-twiggy_genie_v1" / "twiggy_genie_v1"
)
DEFAULT_REPORT_PATH = WORKSPACE_ROOT / "reports" / "dataset_import_report.json"

RESTAURANT_ID_RE = re.compile(r"^R\d{3}$")
DISH_ID_RE = re.compile(r"^D\d{4}$")
VALID_VEG_TYPES = {"veg", "egg", "nonveg"}
BATCH_SIZE = 250


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_number(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool)


def validate_restaurant(record: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
    errors: list[str] = []
    rid = record.get("id")
    if not isinstance(rid, str) or not RESTAURANT_ID_RE.match(rid):
        errors.append(f"invalid id: {rid!r}")

    for field in ("name", "city", "cuisine", "description", "open_hours"):
        v = record.get(field)
        if not isinstance(v, str) or not v.strip():
            errors.append(f"missing/invalid {field}")

    lat = record.get("lat")
    if not _is_number(lat) or not (-90 <= lat <= 90):
        errors.append(f"invalid lat: {lat!r}")
    lng = record.get("lng")
    if not _is_number(lng) or not (-180 <= lng <= 180):
        errors.append(f"invalid lng: {lng!r}")
    rating = record.get("rating")
    if not _is_number(rating) or not (0 <= rating <= 5):
        errors.append(f"invalid rating: {rating!r}")
    if not isinstance(record.get("is_open"), bool):
        errors.append(f"invalid is_open: {record.get('is_open')!r}")
    pb = record.get("price_band")
    if not isinstance(pb, int) or isinstance(pb, bool) or not (1 <= pb <= 4):
        errors.append(f"invalid price_band: {pb!r}")

    if errors:
        return None, errors

    return (
        {
            "id": rid,
            "name": record["name"],
            "city": record["city"],
            "cuisine": record["cuisine"],
            # Preserve exact source description as untrusted data
            "description": record["description"],
            "lat": float(lat),
            "lng": float(lng),
            "rating": Decimal(str(rating)),
            "open_hours": record["open_hours"],
            "is_open": record["is_open"],
            "price_band": pb,
        },
        [],
    )


def validate_dish(
    record: dict[str, Any],
    valid_restaurant_ids: set[str],
) -> tuple[dict[str, Any] | None, list[str]]:
    errors: list[str] = []
    did = record.get("id")
    if not isinstance(did, str) or not DISH_ID_RE.match(did):
        errors.append(f"invalid id: {did!r}")

    rid = record.get("restaurant_id")
    if not isinstance(rid, str) or rid not in valid_restaurant_ids:
        errors.append(f"orphan/invalid restaurant_id: {rid!r}")

    name = record.get("name")
    if not isinstance(name, str) or not name.strip():
        errors.append("missing/invalid name")

    vt = record.get("veg_type")
    if vt not in VALID_VEG_TYPES:
        errors.append(f"invalid veg_type: {vt!r}")

    jf = record.get("jain_friendly")
    if not isinstance(jf, bool):
        errors.append(f"invalid jain_friendly: {jf!r}")
    elif jf and vt != "veg":
        errors.append("jain_friendly=true requires veg_type='veg'")

    sl = record.get("spice_level")
    # Phase 1 audit confirmed 430 dataset dishes have spice_level=0
    if not isinstance(sl, int) or isinstance(sl, bool) or not (0 <= sl <= 5):
        errors.append(f"invalid spice_level: {sl!r}")

    allergens = record.get("allergens")
    if not isinstance(allergens, list) or not all(
        isinstance(a, str) and a.strip() for a in allergens
    ):
        errors.append(f"invalid allergens: {allergens!r}")

    price = record.get("price")
    if not isinstance(price, int) or isinstance(price, bool) or price <= 0:
        errors.append(f"invalid price: {price!r}")

    pm = record.get("prep_minutes")
    if not isinstance(pm, int) or isinstance(pm, bool) or pm <= 0:
        errors.append(f"invalid prep_minutes: {pm!r}")

    rating = record.get("rating")
    if not _is_number(rating) or not (0 <= rating <= 5):
        errors.append(f"invalid rating: {rating!r}")

    if errors:
        return None, errors

    return (
        {
            "id": did,
            "restaurant_id": rid,
            "name": name,
            "veg_type": vt,
            "jain_friendly": jf,
            "spice_level": sl,
            "allergens": list(allergens),
            "price": price,
            "prep_minutes": pm,
            "rating": Decimal(str(rating)),
        },
        [],
    )


def _upsert_batch(
    session: Session,
    dialect_name: str,
    model: type[Restaurant] | type[Dish],
    rows: list[dict[str, Any]],
) -> None:
    if not rows:
        return
    if dialect_name == "postgresql":
        stmt = pg_insert(model.__table__).values(rows)
    elif dialect_name == "sqlite":
        stmt = sqlite_insert(model.__table__).values(rows)
    else:
        raise ValueError(f"Unsupported dialect for upsert: {dialect_name!r}")

    update_cols = {
        c.name: stmt.excluded[c.name]
        for c in model.__table__.columns
        if c.name not in ("id", "created_at")
    }
    stmt = stmt.on_conflict_do_update(
        index_elements=["id"],
        set_=update_cols,
    )
    session.execute(stmt)


def import_dataset(
    engine: Engine,
    dataset_dir: Path = DEFAULT_DATASET_DIR,
    batch_size: int = BATCH_SIZE,
) -> dict[str, Any]:
    """Load, validate, idempotently upsert, and verify the Twiggy Genie v1 dataset."""
    restaurants_path = dataset_dir / "restaurants.json"
    dishes_path = dataset_dir / "dishes.json"
    if not restaurants_path.exists() or not dishes_path.exists():
        raise FileNotFoundError(f"Dataset files not found in {dataset_dir}")

    hashes_before = {
        "restaurants.json": sha256_file(restaurants_path),
        "dishes.json": sha256_file(dishes_path),
    }

    with restaurants_path.open("r", encoding="utf-8") as f:
        raw_restaurants = json.load(f)
    with dishes_path.open("r", encoding="utf-8") as f:
        raw_dishes = json.load(f)

    # Validate restaurants
    valid_restaurants: list[dict[str, Any]] = []
    restaurant_errors: list[dict[str, Any]] = []
    seen_restaurant_ids: set[str] = set()
    for idx, rec in enumerate(raw_restaurants):
        parsed, errs = validate_restaurant(rec)
        rid = rec.get("id", f"<row {idx}>")
        if parsed and rid in seen_restaurant_ids:
            errs = [f"duplicate restaurant id in source: {rid}"]
            parsed = None
        if errs:
            restaurant_errors.append({"id": rid, "errors": errs})
        else:
            assert parsed is not None
            seen_restaurant_ids.add(parsed["id"])
            valid_restaurants.append(parsed)

    # Validate dishes
    valid_dishes: list[dict[str, Any]] = []
    dish_errors: list[dict[str, Any]] = []
    seen_dish_ids: set[str] = set()
    for idx, rec in enumerate(raw_dishes):
        parsed, errs = validate_dish(rec, seen_restaurant_ids)
        did = rec.get("id", f"<row {idx}>")
        if parsed and did in seen_dish_ids:
            errs = [f"duplicate dish id in source: {did}"]
            parsed = None
        if errs:
            dish_errors.append({"id": did, "errors": errs})
        else:
            assert parsed is not None
            seen_dish_ids.add(parsed["id"])
            valid_dishes.append(parsed)

    if restaurant_errors or dish_errors:
        raise ValueError(
            f"Validation failed: {len(restaurant_errors)} restaurant error(s), "
            f"{len(dish_errors)} dish error(s). Aborting without partial writes."
        )

    dialect_name = engine.dialect.name
    with Session(engine) as session:
        before_restaurants = session.scalar(select(func.count(Restaurant.id))) or 0
        before_dishes = session.scalar(select(func.count(Dish.id))) or 0

        # Transactional batched upsert
        for i in range(0, len(valid_restaurants), batch_size):
            _upsert_batch(
                session,
                dialect_name,
                Restaurant,
                valid_restaurants[i : i + batch_size],
            )
        for i in range(0, len(valid_dishes), batch_size):
            _upsert_batch(
                session,
                dialect_name,
                Dish,
                valid_dishes[i : i + batch_size],
            )
        session.commit()

        # Post-import verification
        after_restaurants = session.scalar(select(func.count(Restaurant.id))) or 0
        after_dishes = session.scalar(select(func.count(Dish.id))) or 0

        db_restaurant_ids = set(session.scalars(select(Restaurant.id)).all())
        db_dish_ids = set(session.scalars(select(Dish.id)).all())

        orphan_count = (
            session.scalar(
                select(func.count(Dish.id)).where(
                    ~Dish.restaurant_id.in_(select(Restaurant.id))
                )
            )
            or 0
        )

        # Verify every restaurant has 25 dishes and expected IDs match
        expected_r_ids = {f"R{i:03d}" for i in range(1, 121)}
        expected_d_ids = {f"D{i:04d}" for i in range(1, 3001)}

        per_rest_counts = session.execute(
            select(Dish.restaurant_id, func.count(Dish.id)).group_by(Dish.restaurant_id)
        ).all()
        dish_count_values = sorted({cnt for _, cnt in per_rest_counts})

    hashes_after = {
        "restaurants.json": sha256_file(restaurants_path),
        "dishes.json": sha256_file(dishes_path),
    }

    report: dict[str, Any] = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "dialect": dialect_name,
        "dataset_dir": str(dataset_dir.relative_to(WORKSPACE_ROOT)),
        "source_counts": {
            "restaurants": len(raw_restaurants),
            "dishes": len(raw_dishes),
        },
        "validation": {
            "restaurant_errors_count": len(restaurant_errors),
            "restaurant_errors": restaurant_errors,
            "dish_errors_count": len(dish_errors),
            "dish_errors": dish_errors,
            "skipped_records": 0,
        },
        "database_counts": {
            "restaurants_before": before_restaurants,
            "restaurants_after": after_restaurants,
            "restaurants_inserted": after_restaurants - before_restaurants,
            "dishes_before": before_dishes,
            "dishes_after": after_dishes,
            "dishes_inserted": after_dishes - before_dishes,
        },
        "integrity": {
            "all_expected_restaurant_ids_present": expected_r_ids == db_restaurant_ids,
            "missing_restaurant_ids": sorted(expected_r_ids - db_restaurant_ids),
            "all_expected_dish_ids_present": expected_d_ids == db_dish_ids,
            "missing_dish_ids_count": len(expected_d_ids - db_dish_ids),
            "orphan_dishes_count": orphan_count,
            "distinct_dishes_per_restaurant_counts": dish_count_values,
            "source_files_unchanged": hashes_before == hashes_after,
            "source_hashes": hashes_after,
        },
    }
    return report


def main() -> None:
    settings = get_settings()
    engine = build_engine(settings)
    try:
        report = import_dataset(engine)
    finally:
        engine.dispose()

    DEFAULT_REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_REPORT_PATH.write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    dbc = report["database_counts"]
    integ = report["integrity"]
    print("=== TWIGGY GENIE DATASET IMPORT SUMMARY ===")
    print(
        f"Restaurants: {dbc['restaurants_before']} -> {dbc['restaurants_after']} "
        f"(+{dbc['restaurants_inserted']})"
    )
    print(
        f"Dishes:      {dbc['dishes_before']} -> {dbc['dishes_after']} "
        f"(+{dbc['dishes_inserted']})"
    )
    print(f"Expected R001-R120 present: {integ['all_expected_restaurant_ids_present']}")
    print(f"Expected D0001-D3000 present: {integ['all_expected_dish_ids_present']}")
    print(f"Orphan dishes: {integ['orphan_dishes_count']}")
    print(f"Dishes/restaurant counts: {integ['distinct_dishes_per_restaurant_counts']}")
    print(f"Source files unchanged: {integ['source_files_unchanged']}")
    print(f"Report written to: {DEFAULT_REPORT_PATH}")


if __name__ == "__main__":
    main()
