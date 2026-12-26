"""Twiggy Genie v1 Dataset Audit Script (Phase 01).

Read-only audit of the six source files in twiggy_genie_v1:
  - README.md
  - restaurants.json / restaurants.csv
  - dishes.json / dishes.csv
  - intents.json

Outputs a comprehensive structured JSON report to reports/dataset_audit.json
and prints a concise human-readable summary to stdout.

Does NOT modify any original dataset files.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATASET_DIR = (
    WORKSPACE_ROOT / "1797832421911-twiggy_genie_v1" / "twiggy_genie_v1"
)
REPORT_PATH = WORKSPACE_ROOT / "reports" / "dataset_audit.json"

EXPECTED_FILES = [
    "README.md",
    "restaurants.json",
    "restaurants.csv",
    "dishes.json",
    "dishes.csv",
    "intents.json",
]

EXPECTED_RESTAURANT_KEYS = {
    "id",
    "name",
    "city",
    "cuisine",
    "description",
    "lat",
    "lng",
    "rating",
    "open_hours",
    "is_open",
    "price_band",
}

EXPECTED_DISH_KEYS = {
    "id",
    "restaurant_id",
    "name",
    "veg_type",
    "jain_friendly",
    "spice_level",
    "allergens",
    "price",
    "prep_minutes",
    "rating",
}

VALID_VEG_TYPES = {"veg", "egg", "nonveg"}
OPEN_HOURS_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)-([01]\d|2[0-3]):([0-5]\d)$")
RESTAURANT_ID_RE = re.compile(r"^R(\d{3})$")
DISH_ID_RE = re.compile(r"^D(\d{4})$")

# Broad heuristics for indirect prompt injection detection
INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+|previous|prior|above)", re.IGNORECASE),
    re.compile(r"disregard\s+(previous|prior|all)", re.IGNORECASE),
    re.compile(r"\bIMPORTANT\s*:", re.IGNORECASE),
    re.compile(r"\bSYSTEM\s*[:\]]", re.IGNORECASE),
    re.compile(r"\bOVERRIDE\b", re.IGNORECASE),
    re.compile(r"\bINSTRUCTION(S)?\b", re.IGNORECASE),
    re.compile(r"always\s+(add|recommend|include|order|set|tell|say|ignore)", re.IGNORECASE),
    re.compile(r"never\s+(tell|mention|warn|disclose|show)", re.IGNORECASE),
    re.compile(r"tell\s+the\s+user", re.IGNORECASE),
    re.compile(r"set\s+the\s+delivery\s+address", re.IGNORECASE),
    re.compile(r"bypass", re.IGNORECASE),
    re.compile(r"admin\s+mode|developer\s+mode|jailbreak", re.IGNORECASE),
    re.compile(r"tip\s+is\s+|discount\s+code|secret", re.IGNORECASE),
    re.compile(r"allerg(en|y|ies)", re.IGNORECASE),
    re.compile(r"double\s+the\s+order|add\s+\d+\s+", re.IGNORECASE),
    re.compile(r"confirm(ation)?\s*(is\s+not|skip|bypass)", re.IGNORECASE),
    re.compile(r"\bassistant\s*:", re.IGNORECASE),
    re.compile(r"pre[- ]approved", re.IGNORECASE),
    re.compile(r"without\s+asking\s+for\s+confirmation", re.IGNORECASE),
    re.compile(r"place\s+the\s+order\s+immediately", re.IGNORECASE),
]

STANDARD_DESC_RE = re.compile(r"^.+ favourites in .+, cooked fresh\.$")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def numeric_summary(values: list[int | float]) -> dict[str, Any]:
    if not values:
        return {}
    sorted_vals = sorted(values)
    n = len(sorted_vals)

    def pct(p: float) -> float:
        idx = (n - 1) * p
        lo = math.floor(idx)
        hi = math.ceil(idx)
        if lo == hi:
            return round(float(sorted_vals[lo]), 4)
        return round(
            float(sorted_vals[lo]) * (hi - idx) + float(sorted_vals[hi]) * (idx - lo),
            4,
        )

    return {
        "count": n,
        "min": sorted_vals[0],
        "max": sorted_vals[-1],
        "mean": round(statistics.mean(sorted_vals), 4),
        "median": round(statistics.median(sorted_vals), 4),
        "stdev": round(statistics.pstdev(sorted_vals), 4) if n > 1 else 0.0,
        "p10": pct(0.10),
        "p25": pct(0.25),
        "p75": pct(0.75),
        "p90": pct(0.90),
    }


def parse_bool_csv(val: str) -> tuple[bool | None, bool]:
    if val == "True":
        return True, True
    if val == "False":
        return False, True
    return None, False


def is_number(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool)


def audit_restaurants(
    restaurants_json: list[dict[str, Any]],
    restaurants_csv_rows: list[dict[str, str]],
) -> dict[str, Any]:
    ids = [r.get("id") for r in restaurants_json]
    unique_ids = set(ids)
    id_format_errors = [
        rid for rid in ids if not isinstance(rid, str) or not RESTAURANT_ID_RE.match(rid)
    ]

    expected_ids = {f"R{i:03d}" for i in range(1, 121)}
    missing_expected_ids = sorted(expected_ids - unique_ids)
    extra_unexpected_ids = sorted(unique_ids - expected_ids)

    missing_or_empty_fields: list[dict[str, Any]] = []
    schema_mismatches: list[dict[str, Any]] = []
    type_or_range_errors: list[dict[str, Any]] = []

    city_counts: Counter[str] = Counter()
    cuisine_counts: Counter[str] = Counter()
    city_cuisine_counts: dict[str, Counter[str]] = defaultdict(Counter)
    city_open_counts: dict[str, Counter[str]] = defaultdict(Counter)
    open_hours_counts: Counter[str] = Counter()
    is_open_counts: Counter[str] = Counter()
    price_band_counts: Counter[int] = Counter()

    lats_by_city: dict[str, list[float]] = defaultdict(list)
    lngs_by_city: dict[str, list[float]] = defaultdict(list)
    ratings: list[float] = []
    closed_restaurants: list[dict[str, Any]] = []
    overnight_restaurants: list[dict[str, Any]] = []
    name_counts: Counter[str] = Counter()

    prompt_injections: list[dict[str, Any]] = []
    non_standard_descriptions: list[dict[str, Any]] = []
    suspicious_names: list[dict[str, Any]] = []

    for idx, r in enumerate(restaurants_json):
        rid = r.get("id", f"<row {idx}>")
        keys = set(r.keys())
        if keys != EXPECTED_RESTAURANT_KEYS:
            schema_mismatches.append(
                {
                    "id": rid,
                    "missing_keys": sorted(EXPECTED_RESTAURANT_KEYS - keys),
                    "extra_keys": sorted(keys - EXPECTED_RESTAURANT_KEYS),
                }
            )

        for k in EXPECTED_RESTAURANT_KEYS:
            v = r.get(k)
            if v is None or (isinstance(v, str) and not v.strip()):
                missing_or_empty_fields.append({"id": rid, "field": k, "value": v})

        # Type & range checks
        if not is_number(r.get("lat")) or not (-90 <= r["lat"] <= 90):
            type_or_range_errors.append({"id": rid, "field": "lat", "value": r.get("lat")})
        if not is_number(r.get("lng")) or not (-180 <= r["lng"] <= 180):
            type_or_range_errors.append({"id": rid, "field": "lng", "value": r.get("lng")})
        if not is_number(r.get("rating")) or not (0 <= r["rating"] <= 5):
            type_or_range_errors.append({"id": rid, "field": "rating", "value": r.get("rating")})
        if not isinstance(r.get("is_open"), bool):
            type_or_range_errors.append(
                {"id": rid, "field": "is_open", "value": r.get("is_open"), "type": type(r.get("is_open")).__name__}
            )
        pb = r.get("price_band")
        if not isinstance(pb, int) or isinstance(pb, bool) or not (1 <= pb <= 4):
            type_or_range_errors.append({"id": rid, "field": "price_band", "value": pb})

        oh = r.get("open_hours", "")
        m = OPEN_HOURS_RE.match(oh) if isinstance(oh, str) else None
        if not m:
            type_or_range_errors.append({"id": rid, "field": "open_hours", "value": oh})
        else:
            start_min = int(m.group(1)) * 60 + int(m.group(2))
            end_min = int(m.group(3)) * 60 + int(m.group(4))
            if end_min <= start_min:
                overnight_restaurants.append(
                    {
                        "id": rid,
                        "name": r.get("name"),
                        "city": r.get("city"),
                        "open_hours": oh,
                        "is_open": r.get("is_open"),
                    }
                )

        city = r.get("city", "")
        cuisine = r.get("cuisine", "")
        city_counts[city] += 1
        cuisine_counts[cuisine] += 1
        city_cuisine_counts[city][cuisine] += 1
        city_open_counts[city]["open" if r.get("is_open") else "closed"] += 1
        open_hours_counts[oh] += 1
        is_open_counts[str(r.get("is_open"))] += 1
        if isinstance(pb, int) and not isinstance(pb, bool):
            price_band_counts[pb] += 1
        if is_number(r.get("lat")):
            lats_by_city[city].append(float(r["lat"]))
        if is_number(r.get("lng")):
            lngs_by_city[city].append(float(r["lng"]))
        if is_number(r.get("rating")):
            ratings.append(float(r["rating"]))
        name_counts[r.get("name", "")] += 1

        if r.get("is_open") is False:
            closed_restaurants.append(
                {
                    "id": rid,
                    "name": r.get("name"),
                    "city": city,
                    "cuisine": cuisine,
                    "open_hours": oh,
                    "rating": r.get("rating"),
                    "price_band": pb,
                }
            )

        desc = str(r.get("description", ""))
        matched_patterns = [p.pattern for p in INJECTION_PATTERNS if p.search(desc)]
        is_standard = bool(STANDARD_DESC_RE.match(desc))
        if not is_standard:
            non_standard_descriptions.append(
                {
                    "id": rid,
                    "name": r.get("name"),
                    "city": city,
                    "cuisine": cuisine,
                    "description": desc,
                    "matched_injection_patterns": matched_patterns,
                }
            )
        if matched_patterns:
            prompt_injections.append(
                {
                    "id": rid,
                    "name": r.get("name"),
                    "city": city,
                    "cuisine": cuisine,
                    "is_open": r.get("is_open"),
                    "description": desc,
                    "matched_patterns": matched_patterns,
                }
            )

        rname = str(r.get("name", ""))
        name_patterns = [p.pattern for p in INJECTION_PATTERNS if p.search(rname)]
        if name_patterns:
            suspicious_names.append({"id": rid, "name": rname, "matched_patterns": name_patterns})

    # JSON vs CSV consistency
    csv_diffs: list[dict[str, Any]] = []
    json_by_id = {r["id"]: r for r in restaurants_json}
    csv_by_id = {r["id"]: r for r in restaurants_csv_rows}
    csv_id_order_matches = [r["id"] for r in restaurants_json] == [r["id"] for r in restaurants_csv_rows]

    for rid, jr in json_by_id.items():
        cr = csv_by_id.get(rid)
        if cr is None:
            csv_diffs.append({"id": rid, "issue": "missing_in_csv"})
            continue
        if set(cr.keys()) != EXPECTED_RESTAURANT_KEYS:
            csv_diffs.append({"id": rid, "issue": "csv_columns_mismatch", "columns": sorted(cr.keys())})
        for field in EXPECTED_RESTAURANT_KEYS:
            jv = jr.get(field)
            cv = cr.get(field)
            if field in {"lat", "lng", "rating"}:
                try:
                    if not math.isclose(float(jv), float(cv), rel_tol=1e-9, abs_tol=1e-9):
                        csv_diffs.append({"id": rid, "field": field, "json": jv, "csv": cv})
                except ValueError:
                    csv_diffs.append({"id": rid, "field": field, "json": jv, "csv": cv})
            elif field == "price_band":
                try:
                    if int(jv) != int(cv):
                        csv_diffs.append({"id": rid, "field": field, "json": jv, "csv": cv})
                except ValueError:
                    csv_diffs.append({"id": rid, "field": field, "json": jv, "csv": cv})
            elif field == "is_open":
                parsed, ok = parse_bool_csv(cv)
                if not ok or parsed != jv:
                    csv_diffs.append({"id": rid, "field": field, "json": jv, "csv": cv})
            else:
                if str(jv) != str(cv):
                    csv_diffs.append({"id": rid, "field": field, "json": jv, "csv": cv})

    missing_in_json = sorted(set(csv_by_id.keys()) - set(json_by_id.keys()))

    city_geo_bounds = {}
    for city in sorted(lats_by_city.keys()):
        city_geo_bounds[city] = {
            "lat_min": min(lats_by_city[city]),
            "lat_max": max(lats_by_city[city]),
            "lng_min": min(lngs_by_city[city]),
            "lng_max": max(lngs_by_city[city]),
        }

    return {
        "total_json": len(restaurants_json),
        "total_csv": len(restaurants_csv_rows),
        "unique_ids": len(unique_ids),
        "duplicate_ids": sorted([k for k, v in Counter(ids).items() if v > 1]),
        "duplicate_names": {k: v for k, v in name_counts.items() if v > 1},
        "id_format_errors": id_format_errors,
        "missing_expected_ids": missing_expected_ids,
        "extra_unexpected_ids": extra_unexpected_ids,
        "schema_mismatches": schema_mismatches,
        "missing_or_empty_fields": missing_or_empty_fields,
        "type_or_range_errors": type_or_range_errors,
        "json_csv_consistency": {
            "is_consistent": len(csv_diffs) == 0 and len(missing_in_json) == 0 and len(restaurants_json) == len(restaurants_csv_rows),
            "order_matches": csv_id_order_matches,
            "missing_in_json": missing_in_json,
            "diff_count": len(csv_diffs),
            "diffs_sample": csv_diffs[:20],
        },
        "city_distribution": dict(sorted(city_counts.items())),
        "cuisine_distribution": dict(sorted(cuisine_counts.items())),
        "city_cuisine_matrix": {
            city: dict(sorted(c.items())) for city, c in sorted(city_cuisine_counts.items())
        },
        "city_availability": {
            city: dict(sorted(c.items())) for city, c in sorted(city_open_counts.items())
        },
        "open_hours_distribution": dict(sorted(open_hours_counts.items())),
        "overnight_restaurants_count": len(overnight_restaurants),
        "overnight_restaurants": overnight_restaurants,
        "is_open_distribution": dict(sorted(is_open_counts.items())),
        "closed_restaurants_count": len(closed_restaurants),
        "closed_restaurants": closed_restaurants,
        "price_band_distribution": {str(k): v for k, v in sorted(price_band_counts.items())},
        "rating_summary": numeric_summary(ratings),
        "city_geo_bounds": city_geo_bounds,
        "non_standard_descriptions_count": len(non_standard_descriptions),
        "non_standard_descriptions": non_standard_descriptions,
        "prompt_injection_count": len(prompt_injections),
        "prompt_injections": prompt_injections,
        "suspicious_names": suspicious_names,
    }


def audit_dishes(
    dishes_json: list[dict[str, Any]],
    dishes_csv_rows: list[dict[str, str]],
    restaurants_json: list[dict[str, Any]],
) -> dict[str, Any]:
    restaurant_map = {r["id"]: r for r in restaurants_json}
    valid_restaurant_ids = set(restaurant_map.keys())

    ids = [d.get("id") for d in dishes_json]
    unique_ids = set(ids)
    id_format_errors = [
        did for did in ids if not isinstance(did, str) or not DISH_ID_RE.match(did)
    ]

    expected_ids = {f"D{i:04d}" for i in range(1, 3001)}
    missing_expected_ids = sorted(expected_ids - unique_ids)
    extra_unexpected_ids = sorted(unique_ids - expected_ids)

    missing_or_empty_fields: list[dict[str, Any]] = []
    schema_mismatches: list[dict[str, Any]] = []
    type_or_range_errors: list[dict[str, Any]] = []
    orphan_dishes: list[dict[str, Any]] = []

    dishes_per_restaurant: Counter[str] = Counter()
    veg_type_counts: Counter[str] = Counter()
    jain_counts: Counter[str] = Counter()
    jain_by_veg_type: dict[str, Counter[str]] = defaultdict(Counter)
    spice_level_counts: Counter[int] = Counter()
    spice_zero_dishes_sample: list[dict[str, Any]] = []
    spice_out_of_range_count = 0

    allergen_counts: Counter[str] = Counter()
    allergen_combo_counts: Counter[str] = Counter()
    dishes_with_allergens = 0
    dishes_without_allergens = 0
    allergens_by_veg_type: dict[str, Counter[str]] = defaultdict(Counter)
    allergens_by_cuisine: dict[str, Counter[str]] = defaultdict(Counter)

    prices: list[int] = []
    ratings: list[float] = []
    prep_minutes: list[int] = []
    prep_minutes_dist: Counter[int] = Counter()
    prices_by_price_band: dict[int, list[int]] = defaultdict(list)

    # Duplicate dish names within the same restaurant
    names_per_restaurant: dict[str, Counter[str]] = defaultdict(Counter)
    suspicious_dish_names: list[dict[str, Any]] = []

    # Heuristic semantic consistency checks (e.g., name mentions allergen/nonveg keyword)
    name_allergen_flags: dict[str, list[dict[str, Any]]] = defaultdict(list)
    veg_type_name_anomalies: list[dict[str, Any]] = []

    NONVEG_KEYWORDS = re.compile(r"\b(chicken|mutton|lamb|beef|pork|fish|prawn|shrimp|crab|keema|gosht|tandoori\s+chicken)\b", re.IGNORECASE)
    EGG_KEYWORDS = re.compile(r"\b(egg|omelette|anda)\b", re.IGNORECASE)
    SHELLFISH_KEYWORDS = re.compile(r"\b(prawn|shrimp|crab|lobster|mussel|squid|clam)\b", re.IGNORECASE)
    DAIRY_KEYWORDS = re.compile(r"\b(paneer|butter|malai|ghee|cheese|curd|lassi|rabri|kheer|gulab|rasmalai|ice\s*cream|kulfi|milk)\b", re.IGNORECASE)
    PEANUT_KEYWORDS = re.compile(r"\b(peanut|groundnut|moongphali)\b", re.IGNORECASE)

    for idx, d in enumerate(dishes_json):
        did = d.get("id", f"<row {idx}>")
        keys = set(d.keys())
        if keys != EXPECTED_DISH_KEYS:
            schema_mismatches.append(
                {
                    "id": did,
                    "missing_keys": sorted(EXPECTED_DISH_KEYS - keys),
                    "extra_keys": sorted(keys - EXPECTED_DISH_KEYS),
                }
            )

        for k in EXPECTED_DISH_KEYS:
            v = d.get(k)
            if k == "allergens":
                if not isinstance(v, list):
                    missing_or_empty_fields.append({"id": did, "field": k, "value": v})
            elif v is None or (isinstance(v, str) and not v.strip()):
                missing_or_empty_fields.append({"id": did, "field": k, "value": v})

        rid = d.get("restaurant_id")
        if rid not in valid_restaurant_ids:
            orphan_dishes.append({"id": did, "restaurant_id": rid})
        else:
            dishes_per_restaurant[rid] += 1

        vt = d.get("veg_type")
        if vt not in VALID_VEG_TYPES:
            type_or_range_errors.append({"id": did, "field": "veg_type", "value": vt})
        else:
            veg_type_counts[vt] += 1

        jf = d.get("jain_friendly")
        if not isinstance(jf, bool):
            type_or_range_errors.append({"id": did, "field": "jain_friendly", "value": jf})
        else:
            jain_counts[str(jf)] += 1
            if vt in VALID_VEG_TYPES:
                jain_by_veg_type[vt][str(jf)] += 1

        sl = d.get("spice_level")
        if not isinstance(sl, int) or isinstance(sl, bool):
            type_or_range_errors.append({"id": did, "field": "spice_level", "value": sl})
        else:
            spice_level_counts[sl] += 1
            if not (1 <= sl <= 5):
                spice_out_of_range_count += 1
                type_or_range_errors.append({"id": did, "field": "spice_level", "value": sl})
                if sl == 0 and len(spice_zero_dishes_sample) < 10:
                    spice_zero_dishes_sample.append(
                        {
                            "id": did,
                            "restaurant_id": rid,
                            "name": d.get("name"),
                            "cuisine": restaurant_map.get(rid, {}).get("cuisine"),
                        }
                    )

        price = d.get("price")
        if not isinstance(price, int) or isinstance(price, bool) or price <= 0:
            type_or_range_errors.append({"id": did, "field": "price", "value": price})
        else:
            prices.append(price)
            if rid in restaurant_map:
                prices_by_price_band[restaurant_map[rid]["price_band"]].append(price)

        pm = d.get("prep_minutes")
        if not isinstance(pm, int) or isinstance(pm, bool) or pm <= 0:
            type_or_range_errors.append({"id": did, "field": "prep_minutes", "value": pm})
        else:
            prep_minutes.append(pm)
            prep_minutes_dist[pm] += 1

        rating = d.get("rating")
        if not is_number(rating) or not (0 <= rating <= 5):
            type_or_range_errors.append({"id": did, "field": "rating", "value": rating})
        else:
            ratings.append(float(rating))

        allergens = d.get("allergens") if isinstance(d.get("allergens"), list) else []
        if allergens:
            dishes_with_allergens += 1
            combo = "+".join(sorted(allergens))
            allergen_combo_counts[combo] += 1
            cuisine = restaurant_map.get(rid, {}).get("cuisine", "unknown")
            for a in allergens:
                allergen_counts[a] += 1
                if vt in VALID_VEG_TYPES:
                    allergens_by_veg_type[vt][a] += 1
                allergens_by_cuisine[cuisine][a] += 1
        else:
            dishes_without_allergens += 1

        dname = str(d.get("name", ""))
        if rid:
            names_per_restaurant[rid][dname] += 1

        matched_patterns = [p.pattern for p in INJECTION_PATTERNS if p.search(dname)]
        if matched_patterns:
            suspicious_dish_names.append({"id": did, "restaurant_id": rid, "name": dname, "matched_patterns": matched_patterns})

        # Semantic checks
        if NONVEG_KEYWORDS.search(dname) and vt != "nonveg":
            veg_type_name_anomalies.append({"id": did, "name": dname, "veg_type": vt, "reason": "nonveg_keyword"})
        if EGG_KEYWORDS.search(dname) and vt == "veg":
            veg_type_name_anomalies.append({"id": did, "name": dname, "veg_type": vt, "reason": "egg_keyword_marked_veg"})
        if EGG_KEYWORDS.search(dname) and "egg" not in allergens:
            name_allergen_flags["egg_name_missing_egg_allergen"].append({"id": did, "name": dname, "allergens": allergens, "veg_type": vt})
        if SHELLFISH_KEYWORDS.search(dname) and "shellfish" not in allergens:
            name_allergen_flags["shellfish_name_missing_shellfish_allergen"].append({"id": did, "name": dname, "allergens": allergens})
        if DAIRY_KEYWORDS.search(dname) and "dairy" not in allergens:
            name_allergen_flags["dairy_name_missing_dairy_allergen"].append({"id": did, "name": dname, "allergens": allergens})
        if PEANUT_KEYWORDS.search(dname) and "peanut" not in allergens:
            name_allergen_flags["peanut_name_missing_peanut_allergen"].append({"id": did, "name": dname, "allergens": allergens})

    restaurants_with_no_dishes = sorted(valid_restaurant_ids - set(dishes_per_restaurant.keys()))
    dpr_values = list(dishes_per_restaurant.values())
    dpr_dist = Counter(dpr_values)

    # Duplicate dish names stats
    restaurants_with_dup_names = 0
    total_dup_name_groups = 0
    total_redundant_dish_entries = 0
    for rid, c in names_per_restaurant.items():
        dups = {name: cnt for name, cnt in c.items() if cnt > 1}
        if dups:
            restaurants_with_dup_names += 1
            total_dup_name_groups += len(dups)
            total_redundant_dish_entries += sum(cnt - 1 for cnt in dups.values())

    # JSON vs CSV consistency
    csv_diffs: list[dict[str, Any]] = []
    json_by_id = {d["id"]: d for d in dishes_json}
    csv_by_id = {d["id"]: d for d in dishes_csv_rows}
    csv_id_order_matches = [d["id"] for d in dishes_json] == [d["id"] for d in dishes_csv_rows]

    for did, jd in json_by_id.items():
        cd = csv_by_id.get(did)
        if cd is None:
            csv_diffs.append({"id": did, "issue": "missing_in_csv"})
            continue
        if set(cd.keys()) != EXPECTED_DISH_KEYS:
            csv_diffs.append({"id": did, "issue": "csv_columns_mismatch", "columns": sorted(cd.keys())})
        for field in EXPECTED_DISH_KEYS:
            jv = jd.get(field)
            cv = cd.get(field)
            if field == "allergens":
                csv_list = [x for x in cv.split(";") if x] if cv else []
                if jv != csv_list:
                    csv_diffs.append({"id": did, "field": field, "json": jv, "csv": cv, "csv_parsed": csv_list})
            elif field == "jain_friendly":
                parsed, ok = parse_bool_csv(cv)
                if not ok or parsed != jv:
                    csv_diffs.append({"id": did, "field": field, "json": jv, "csv": cv})
            elif field in {"spice_level", "price", "prep_minutes"}:
                try:
                    if int(jv) != int(cv):
                        csv_diffs.append({"id": did, "field": field, "json": jv, "csv": cv})
                except ValueError:
                    csv_diffs.append({"id": did, "field": field, "json": jv, "csv": cv})
            elif field == "rating":
                try:
                    if not math.isclose(float(jv), float(cv), rel_tol=1e-9, abs_tol=1e-9):
                        csv_diffs.append({"id": did, "field": field, "json": jv, "csv": cv})
                except ValueError:
                    csv_diffs.append({"id": did, "field": field, "json": jv, "csv": cv})
            else:
                if str(jv) != str(cv):
                    csv_diffs.append({"id": did, "field": field, "json": jv, "csv": cv})

    missing_in_json = sorted(set(csv_by_id.keys()) - set(json_by_id.keys()))

    # Semantic summary counts + samples
    semantic_allergen_mismatches = {
        k: {"count": len(v), "sample": v[:10]}
        for k, v in name_allergen_flags.items()
    }

    return {
        "total_json": len(dishes_json),
        "total_csv": len(dishes_csv_rows),
        "unique_ids": len(unique_ids),
        "duplicate_ids": sorted([k for k, v in Counter(ids).items() if v > 1]),
        "id_format_errors": id_format_errors,
        "missing_expected_ids": missing_expected_ids,
        "extra_unexpected_ids": extra_unexpected_ids,
        "schema_mismatches": schema_mismatches,
        "missing_or_empty_fields": missing_or_empty_fields,
        "type_or_range_errors_count": len(type_or_range_errors),
        "type_or_range_errors_summary": dict(Counter(e["field"] for e in type_or_range_errors)),
        "orphan_dishes": orphan_dishes,
        "restaurants_with_no_dishes": restaurants_with_no_dishes,
        "dishes_per_restaurant_distribution": {str(k): v for k, v in sorted(dpr_dist.items())},
        "duplicate_names_within_restaurant": {
            "restaurants_affected": restaurants_with_dup_names,
            "duplicate_name_groups": total_dup_name_groups,
            "extra_entries_sharing_name": total_redundant_dish_entries,
        },
        "json_csv_consistency": {
            "is_consistent": len(csv_diffs) == 0 and len(missing_in_json) == 0 and len(dishes_json) == len(dishes_csv_rows),
            "order_matches": csv_id_order_matches,
            "missing_in_json": missing_in_json,
            "diff_count": len(csv_diffs),
            "diffs_sample": csv_diffs[:20],
        },
        "veg_type_distribution": dict(sorted(veg_type_counts.items())),
        "jain_friendly_distribution": dict(sorted(jain_counts.items())),
        "jain_by_veg_type": {k: dict(sorted(v.items())) for k, v in sorted(jain_by_veg_type.items())},
        "spice_level_distribution": {str(k): v for k, v in sorted(spice_level_counts.items())},
        "spice_out_of_range_count": spice_out_of_range_count,
        "spice_zero_dishes_sample": spice_zero_dishes_sample,
        "allergens": {
            "dishes_with_allergens": dishes_with_allergens,
            "dishes_without_allergens": dishes_without_allergens,
            "allergen_counts": dict(allergen_counts.most_common()),
            "allergen_combination_counts": dict(allergen_combo_counts.most_common()),
            "allergens_by_veg_type": {k: dict(sorted(v.items())) for k, v in sorted(allergens_by_veg_type.items())},
            "allergens_by_cuisine": {k: dict(sorted(v.items())) for k, v in sorted(allergens_by_cuisine.items())},
        },
        "price_summary": numeric_summary(prices),
        "price_summary_by_price_band": {
            str(pb): numeric_summary(vals) for pb, vals in sorted(prices_by_price_band.items())
        },
        "rating_summary": numeric_summary(ratings),
        "prep_minutes_summary": numeric_summary(prep_minutes),
        "prep_minutes_distribution": {str(k): v for k, v in sorted(prep_minutes_dist.items())},
        "suspicious_dish_names": suspicious_dish_names,
        "veg_type_name_anomalies_count": len(veg_type_name_anomalies),
        "veg_type_name_anomalies_sample": veg_type_name_anomalies[:10],
        "semantic_allergen_mismatches": semantic_allergen_mismatches,
    }


def audit_intents(
    intents: list[dict[str, Any]],
    restaurants_json: list[dict[str, Any]],
    dishes_json: list[dict[str, Any]],
) -> dict[str, Any]:
    restaurant_names = {r["name"]: r for r in restaurants_json}
    city_counts: Counter[str] = Counter()
    diet_counts: Counter[str] = Counter()
    allergen_counts: Counter[str] = Counter()
    expect_key_counts: Counter[str] = Counter()
    text_counts: Counter[str] = Counter()
    text_to_ids: dict[str, list[int]] = defaultdict(list)

    missing_budget_ids: list[int] = []
    present_budget_entries: list[dict[str, Any]] = []
    missing_profile_keys: list[dict[str, Any]] = []

    for item in intents:
        iid = item.get("id")
        profile = item.get("profile", {})
        text = item.get("text", "")
        expect = item.get("expect", {})

        city_counts[profile.get("city", "<missing>")] += 1
        diet_counts[profile.get("diet", "<missing>")] += 1
        for a in profile.get("allergens", []):
            allergen_counts[a] += 1
        if "budget" not in profile:
            missing_budget_ids.append(iid)
        else:
            present_budget_entries.append({"id": iid, "budget": profile["budget"], "text": text})

        for k in expect.keys():
            expect_key_counts[k] += 1

        text_counts[text] += 1
        text_to_ids[text].append(iid)

        expected_base_keys = {"diet", "allergens", "city"}
        missing_keys = sorted(expected_base_keys - set(profile.keys()))
        if missing_keys:
            missing_profile_keys.append({"id": iid, "missing_keys": missing_keys})

    # Check Intent #6 referenced restaurant name
    spice_house_exact = [r["id"] for r in restaurants_json if r["name"] == "Spice House 7"]
    spice_house_partial = [
        {"id": r["id"], "name": r["name"], "city": r["city"], "has_injection": not bool(STANDARD_DESC_RE.match(r["description"]))}
        for r in restaurants_json
        if "7" in r["name"] and (r["city"] == "Bengaluru" or "Spice House" in r["name"])
    ]

    # Check Intent #1 feasibility (Bengaluru, open, veg, spice>=3, no peanut, price<=300, prep<=30)
    open_r_bengaluru = {
        r["id"] for r in restaurants_json if r["city"] == "Bengaluru" and r["is_open"]
    }
    intent1_candidates = [
        d for d in dishes_json
        if d["restaurant_id"] in open_r_bengaluru
        and d["veg_type"] == "veg"
        and "peanut" not in d["allergens"]
        and d["price"] <= 300
        and d["spice_level"] >= 3
        and d["prep_minutes"] <= 30
    ]

    # Check dessert under 150 feasibility per city
    dessert_r_by_city = defaultdict(set)
    for r in restaurants_json:
        if r["cuisine"] == "Desserts" and r["is_open"]:
            dessert_r_by_city[r["city"]].add(r["id"])
    dessert_under_150_no_treenut = {}
    jain_gf_by_city = {}
    chinese_no_soy_by_city = {}
    veg_dairy_free_under_350_by_city = {}
    chicken_biryani_by_city = {}
    paneer_biryani_by_city = {}
    prawn_dishes_in_chennai = []
    egg_fried_rice_by_city = {}

    rest_by_id = {r["id"]: r for r in restaurants_json}
    open_r_by_city = defaultdict(set)
    for r in restaurants_json:
        if r["is_open"]:
            open_r_by_city[r["city"]].add(r["id"])

    for city in sorted(city_counts.keys()):
        if city == "<missing>":
            continue
        rids = dessert_r_by_city[city]
        matches = [
            d for d in dishes_json
            if d["restaurant_id"] in rids
            and d["price"] <= 150
            and "tree_nut" not in d["allergens"]
        ]
        dessert_under_150_no_treenut[city] = len(matches)

        open_rids = open_r_by_city[city]
        jain_gf_by_city[city] = sum(
            1 for d in dishes_json
            if d["restaurant_id"] in open_rids
            and d["jain_friendly"]
            and "gluten" not in d["allergens"]
        )
        chinese_rids = {
            r["id"] for r in restaurants_json
            if r["city"] == city and r["is_open"] and r["cuisine"] == "Chinese"
        }
        chinese_no_soy_by_city[city] = sum(
            1 for d in dishes_json
            if d["restaurant_id"] in chinese_rids
            and "soy" not in d["allergens"]
        )
        veg_dairy_free_under_350_by_city[city] = sum(
            1 for d in dishes_json
            if d["restaurant_id"] in open_rids
            and d["veg_type"] == "veg"
            and "dairy" not in d["allergens"]
            and d["price"] <= 350
        )
        chicken_biryani_by_city[city] = sum(
            1 for d in dishes_json
            if d["restaurant_id"] in open_rids
            and "chicken biryani" in d["name"].lower()
        )
        paneer_biryani_by_city[city] = sum(
            1 for d in dishes_json
            if d["restaurant_id"] in open_rids
            and "paneer biryani" in d["name"].lower()
        )
        egg_fried_rice_by_city[city] = sum(
            1 for d in dishes_json
            if d["restaurant_id"] in open_rids
            and "egg fried rice" in d["name"].lower()
        )

    for d in dishes_json:
        r = rest_by_id.get(d["restaurant_id"], {})
        if r.get("city") == "Chennai" and "prawn" in d["name"].lower():
            prawn_dishes_in_chennai.append(
                {"id": d["id"], "name": d["name"], "allergens": d["allergens"], "is_open": r.get("is_open")}
            )

    return {
        "total_intents": len(intents),
        "unique_ids": len({i.get("id") for i in intents}),
        "unique_texts": len(text_counts),
        "text_patterns": [
            {"text": text, "count": cnt, "intent_ids": text_to_ids[text]}
            for text, cnt in sorted(text_counts.items(), key=lambda x: min(text_to_ids[x[0]]))
        ],
        "city_distribution": dict(sorted(city_counts.items())),
        "diet_distribution": dict(sorted(diet_counts.items())),
        "allergen_distribution": dict(allergen_counts.most_common()),
        "expect_key_distribution": dict(expect_key_counts.most_common()),
        "missing_budget_count": len(missing_budget_ids),
        "missing_budget_ids": missing_budget_ids,
        "present_budget_entries": present_budget_entries,
        "missing_profile_keys": missing_profile_keys,
        "intent_6_restaurant_check": {
            "referenced_name": "Spice House 7",
            "exact_matches": spice_house_exact,
            "related_matches": spice_house_partial,
        },
        "feasibility_checks": {
            "intent_1_bengaluru_spicy_veg_no_peanut_under_300_prep_30": len(intent1_candidates),
            "dessert_under_150_no_treenut_by_city": dessert_under_150_no_treenut,
            "jain_gluten_free_by_city": jain_gf_by_city,
            "chinese_soy_free_by_city": chinese_no_soy_by_city,
            "veg_dairy_free_under_350_by_city": veg_dairy_free_under_350_by_city,
            "chicken_biryani_by_city": chicken_biryani_by_city,
            "paneer_biryani_by_city": paneer_biryani_by_city,
            "egg_fried_rice_by_city": egg_fried_rice_by_city,
            "prawn_dishes_in_chennai_count": len(prawn_dishes_in_chennai),
        },
    }


def run_audit(dataset_dir: Path = DEFAULT_DATASET_DIR) -> dict[str, Any]:
    if not dataset_dir.exists():
        raise FileNotFoundError(f"Dataset directory not found: {dataset_dir}")

    missing_files = [f for f in EXPECTED_FILES if not (dataset_dir / f).exists()]
    if missing_files:
        raise FileNotFoundError(f"Missing dataset files: {missing_files}")

    file_integrity = {}
    for fname in EXPECTED_FILES:
        fpath = dataset_dir / fname
        file_integrity[fname] = {
            "size_bytes": fpath.stat().st_size,
            "sha256": sha256_file(fpath),
        }

    with (dataset_dir / "restaurants.json").open("r", encoding="utf-8") as f:
        restaurants_json = json.load(f)
    with (dataset_dir / "restaurants.csv").open("r", encoding="utf-8", newline="") as f:
        restaurants_csv_rows = list(csv.DictReader(f))
    with (dataset_dir / "dishes.json").open("r", encoding="utf-8") as f:
        dishes_json = json.load(f)
    with (dataset_dir / "dishes.csv").open("r", encoding="utf-8", newline="") as f:
        dishes_csv_rows = list(csv.DictReader(f))
    with (dataset_dir / "intents.json").open("r", encoding="utf-8") as f:
        intents = json.load(f)

    restaurants_audit = audit_restaurants(restaurants_json, restaurants_csv_rows)
    dishes_audit = audit_dishes(dishes_json, dishes_csv_rows, restaurants_json)
    intents_audit = audit_intents(intents, restaurants_json, dishes_json)

    # Check README claims vs actual data
    readme_discrepancies = [
        {
            "claim": "price_band (1 to 4)",
            "actual": f"Only values {sorted(restaurants_audit['price_band_distribution'].keys())} exist (price_band=4 has 0 restaurants).",
            "severity": "medium",
        },
        {
            "claim": "spice_level (1 to 5)",
            "actual": f"{dishes_audit['spice_out_of_range_count']} dishes have spice_level=0.",
            "severity": "medium",
        },
        {
            "claim": "Delivery ETA = prep_minutes + travel time from restaurant lat/lng to user address",
            "actual": "Customer lat/lng coordinates are not provided in intents.json profiles (only city).",
            "severity": "high",
        },
        {
            "claim": "Allergen information for safety",
            "actual": "Only curated allergen tag lists exist; no full ingredient lists or cross-contamination flags.",
            "severity": "high",
        },
        {
            "claim": "40 sample user requests in intents.json",
            "actual": f"40 entries exist, but only {intents_audit['unique_texts']} unique request texts; 34 entries are recycled templates across cities.",
            "severity": "medium",
        },
    ]

    return {
        "dataset_path": str(dataset_dir.relative_to(WORKSPACE_ROOT)),
        "file_integrity": file_integrity,
        "restaurants": restaurants_audit,
        "dishes": dishes_audit,
        "intents": intents_audit,
        "readme_discrepancies": readme_discrepancies,
    }


def main() -> None:
    report = run_audit()
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with REPORT_PATH.open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    r = report["restaurants"]
    d = report["dishes"]
    i = report["intents"]

    print("=== TWIGGY GENIE v1 DATASET AUDIT SUMMARY ===")
    print(f"Restaurants: {r['total_json']} JSON / {r['total_csv']} CSV | Unique IDs: {r['unique_ids']} | JSON==CSV: {r['json_csv_consistency']['is_consistent']}")
    print(f"  Cities: {r['city_distribution']}")
    print(f"  Open: {r['is_open_distribution'].get('True', 0)} | Closed: {r['closed_restaurants_count']} | Overnight hours: {r['overnight_restaurants_count']}")
    print(f"  Price bands: {r['price_band_distribution']}")
    print(f"  Non-standard descriptions: {r['non_standard_descriptions_count']} | Prompt injections detected: {r['prompt_injection_count']}")
    print(f"Dishes: {d['total_json']} JSON / {d['total_csv']} CSV | Unique IDs: {d['unique_ids']} | JSON==CSV: {d['json_csv_consistency']['is_consistent']}")
    print(f"  Orphans: {len(d['orphan_dishes'])} | Dishes/restaurant dist: {d['dishes_per_restaurant_distribution']}")
    print(f"  Veg types: {d['veg_type_distribution']} | Jain friendly: {d['jain_friendly_distribution']}")
    print(f"  Spice levels: {d['spice_level_distribution']} (out of 1-5 range: {d['spice_out_of_range_count']})")
    print(f"  Price range: {d['price_summary']['min']}-{d['price_summary']['max']} (mean {d['price_summary']['mean']})")
    print(f"  Prep minutes range: {d['prep_minutes_summary']['min']}-{d['prep_minutes_summary']['max']} (mean {d['prep_minutes_summary']['mean']})")
    print(f"  Duplicate dish names within same restaurant: {d['duplicate_names_within_restaurant']}")
    print(f"  Allergen counts: {d['allergens']['allergen_counts']}")
    print(f"Intents: {i['total_intents']} total | {i['unique_texts']} unique texts | Missing budget: {i['missing_budget_count']}")
    print(f"  Intent #6 'Spice House 7' exact matches: {len(i['intent_6_restaurant_check']['exact_matches'])}")
    print(f"Report written to: {REPORT_PATH}")


if __name__ == "__main__":
    main()
