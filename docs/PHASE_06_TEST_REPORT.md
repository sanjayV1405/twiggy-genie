# Phase 06 Test Report — Twiggy Genie

**Date:** 2026-12-26  
**Runner:** `backend\.venv\Scripts\python.exe -m pytest -v backend/tests`  
**Environment:** Isolated in-memory SQLite databases; live Supabase PostgreSQL upgraded to `0004_secure_confirmation_fields (head)`.

---

## 1. Test Coverage Matrix (`43` total tests)

| Test File | Tests | Scope |
| --- | ---: | --- |
| `backend/tests/test_confirmations.py` | 5 | Normal confirmation & exact ₹2,000 single-step boundary, secret hashing & non-leakage, replay rejection, high-value ₹2,001 two-step enforcement & duplicate-step rejection, expiry/unknown/cross-user/boolean-shortcut rejection, snapshot invalidation (cart mutation, DB price change, profile allergen change, closed restaurant without consuming confirmation), **concurrent placement race test (`[201, 409]`, 1 order created)** |
| `backend/tests/test_safety_engine.py` | 6 | All 4 diets, unknown fail-closed, allergens/aliases/unknown/disclaimer, budget boundary, all 8 malicious restaurants, integration |
| `backend/tests/test_commerce.py` | 6 | Restaurants, menus, cart CRUD/isolation, preview, order lifecycle transitions, ETA |
| `backend/tests/test_auth.py` | 9 | Register, login, scrypt/SHA-256 hashes, token expiry, isolation, exact `POST /api/eval/token` contract |
| `backend/tests/test_import_dataset.py` | 2 | Dataset counts, IDs, relationships, idempotency, Phase 1 SHA-256 baseline |
| `backend/tests/test_config.py` | 6 | Settings validation & CORS parsing |
| `backend/tests/test_database_models.py` | 5 | 12 tables, PG DDL + GIN index, preserved IDs + `spice_level=0`, `jain_implies_veg`, constraints |
| `backend/tests/test_health.py` | 4 | Connected/degraded health checks, zero secret leakage, live SQLite probe |

## 2. Database Migration Status

- `alembic upgrade head` executed cleanly against Supabase PostgreSQL:
  - `Running upgrade 0003_order_lifecycle_status -> 0004_secure_confirmation_fields`
  - Current head: **`0004_secure_confirmation_fields (head)`**
