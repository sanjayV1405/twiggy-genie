# Phase 03 Test Report — Twiggy Genie

**Date:** 2026-12-25  
**Runner:** `backend\.venv\Scripts\python.exe -m pytest -v backend/tests`  
**Environment:** Isolated in-memory SQLite databases for pytest; live Supabase PostgreSQL verified read-only / idempotently for dataset import & Alembic migration `0002_auth_password_and_diet`.

---

## 1. Test Coverage Matrix (`26` total tests)

| Test File | Tests | Scope |
| --- | ---: | --- |
| `backend/tests/test_import_dataset.py` | 2 | Exact counts (120 / 3,000), expected IDs, 0 orphans, 25/restaurant, idempotent 2nd run (`+0`), `R007` untrusted description & `D0013` `spice_level=0` preserved, Phase 1 SHA-256 baseline match |
| `backend/tests/test_auth.py` | 9 | Registration (`201`), scrypt password hash & SHA-256 token hash storage, duplicate email rejection (`409`), login (`200`), wrong password (`401`), bearer token validation / missing / invalid / expired (`401`), profile GET/PATCH & cross-user isolation (`extra="forbid"` rejects spoofed `user_id`), `POST /api/eval/token` exact contract across all 4 diets (`veg`, `jain`, `eggetarian`, `nonveg`), fresh isolated user per request, invalid diet & budget (`0`, `-250`) rejection (`422`) |
| `backend/tests/test_config.py` | 6 | Defaults, CORS parsing, invalid DB URL, invalid API prefix, short secret key, invalid env |
| `backend/tests/test_database_models.py` | 5 | All 12 tables in metadata, PostgreSQL DDL (`UUID`, `TEXT[]`, `JSONB`, `USING gin`), preserved IDs + `spice_level=0`, `jain_implies_veg` CHECK constraint, FK/unique constraints (`confirmation_id`, single active cart) |
| `backend/tests/test_health.py` | 4 | Connected (`ok`), unavailable (`degraded`), zero secret/URL leakage, real SQLite connectivity |

---

## 2. Live Supabase Database Verification

- **Migration:** `0001_initial_schema -> 0002_auth_password_and_diet (head)` (transactional DDL, exit `0`).
- **Import Run 1:** `restaurants: 0 -> 120 (+120)`, `dishes: 0 -> 3000 (+3000)`.
- **Import Run 2 (idempotency):** `restaurants: 120 -> 120 (+0)`, `dishes: 3000 -> 3000 (+0)`.
- **Integrity:** `R001`–`R120` complete, `D0001`–`D3000` complete, `0` orphan dishes, `25` dishes per restaurant, `0` validation errors, `source_files_unchanged: true`.
- **Report:** [`reports/dataset_import_report.json`](../reports/dataset_import_report.json).

---

## 3. Regression Note Found & Fixed

- On the first Phase 3 pytest run inside `backend/.venv`, `test_health_response_never_leaks_secrets_or_db_url` failed with `ModuleNotFoundError: No module named 'psycopg2'` because it did not mock `check_database_connection` and `config.py`'s fallback default URL still used `postgresql+psycopg2://`.
- **Fixed:** Updated `config.py` default scheme to `postgresql+psycopg://` (matching `requirements.txt` & `.venv`) and mocked `check_database_connection` inside that unit test. Re-ran full suite immediately after.
