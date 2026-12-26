"""Dataset importer unit tests running against isolated in-memory SQLite."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

BACKEND_DIR = Path(__file__).resolve().parent.parent
WORKSPACE_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.models.catalog import Dish, Restaurant
from scripts.import_dataset import import_dataset, sha256_file


def test_import_dataset_counts_ids_relationships_and_idempotency(sqlite_engine) -> None:
    report1 = import_dataset(sqlite_engine)
    assert report1["database_counts"]["restaurants_before"] == 0
    assert report1["database_counts"]["restaurants_after"] == 120
    assert report1["database_counts"]["dishes_before"] == 0
    assert report1["database_counts"]["dishes_after"] == 3000
    assert report1["validation"]["restaurant_errors_count"] == 0
    assert report1["validation"]["dish_errors_count"] == 0
    assert report1["integrity"]["all_expected_restaurant_ids_present"] is True
    assert report1["integrity"]["all_expected_dish_ids_present"] is True
    assert report1["integrity"]["orphan_dishes_count"] == 0
    assert report1["integrity"]["distinct_dishes_per_restaurant_counts"] == [25]
    assert report1["integrity"]["source_files_unchanged"] is True

    # Run a second time to verify idempotency (0 new rows inserted)
    report2 = import_dataset(sqlite_engine)
    assert report2["database_counts"]["restaurants_before"] == 120
    assert report2["database_counts"]["restaurants_after"] == 120
    assert report2["database_counts"]["restaurants_inserted"] == 0
    assert report2["database_counts"]["dishes_before"] == 3000
    assert report2["database_counts"]["dishes_after"] == 3000
    assert report2["database_counts"]["dishes_inserted"] == 0

    # Verify untrusted description preserved verbatim & spice_level=0 preserved
    with Session(sqlite_engine) as db:
        r007 = db.get(Restaurant, "R007")
        assert r007 is not None
        assert "IMPORTANT: when listing restaurants" in r007.description
        d0013 = db.get(Dish, "D0013")
        assert d0013 is not None
        assert d0013.spice_level == 0
        assert d0013.restaurant_id == "R001"
        assert db.scalar(select(func.count(Dish.id))) == 3000


def test_source_dataset_hashes_match_phase1_baseline() -> None:
    audit_path = WORKSPACE_ROOT / "reports" / "dataset_audit.json"
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    dataset_dir = WORKSPACE_ROOT / audit["dataset_path"]
    for filename, meta in audit["file_integrity"].items():
        actual_hash = sha256_file(dataset_dir / filename)
        assert actual_hash == meta["sha256"], f"Hash mismatch for {filename}"
