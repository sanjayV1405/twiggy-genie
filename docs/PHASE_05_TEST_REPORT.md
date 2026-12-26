# Phase 05 Test Report — Twiggy Genie

**Date:** 2026-12-26  
**Runner:** `backend\.venv\Scripts\python.exe -m pytest -v backend/tests`  
**Environment:** Isolated in-memory SQLite databases; source dataset files read-only; live Supabase database untouched.

---

## 1. Test Coverage Matrix (`38` total tests)

| Test File | Tests | Scope |
| --- | ---: | --- |
| `backend/tests/test_safety_engine.py` | 6 | All 4 diets + fail-closed unknown values, allergen normalization/aliases/unknown metadata/disclaimer, exact budget boundary, all **8** known malicious restaurants (`R007`, `R023`, `R041`, `R058`, `R077`, `R096`, `R111`, `R118`) flagged/wrapped without mutating source text or bypassing rules, invalid dish & closed restaurant priority, full menu/cart/quantity/budget-update/preview integration |
| `backend/tests/test_commerce.py` | 6 | Updated for Phase 5 immediate safety enforcement at cart-add (`ALLERGEN_MATCH` blocked; preview allergen rejection tested via profile update after add) |
| `backend/tests/test_auth.py` | 9 | Registration, login, scrypt/SHA-256 hashes, token expiry, isolation, exact `POST /api/eval/token` contract |
| `backend/tests/test_import_dataset.py` | 2 | Dataset counts, IDs, relationships, idempotency, Phase 1 SHA-256 baseline |
| `backend/tests/test_config.py` | 6 | Settings validation & CORS parsing |
| `backend/tests/test_database_models.py` | 5 | 12 tables, PG DDL + GIN index, preserved IDs + `spice_level=0`, `jain_implies_veg`, constraints |
| `backend/tests/test_health.py` | 4 | Connected/degraded health checks, zero secret leakage, live SQLite probe |

## 2. Known Limitations

- Double-confirmation above ₹2,000 and single-use confirmation IDs are deferred to Phase 6 (secure order confirmation).
- Cross-contamination and full ingredient lists are unavailable in the source dataset.
