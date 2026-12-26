# Phase 04 Test Report — Twiggy Genie

**Date:** 2026-12-25  
**Runner:** `backend\.venv\Scripts\python.exe -m pytest -v backend/tests`  
**Environment:** Isolated in-memory SQLite databases for pytest; live Supabase PostgreSQL upgraded to `0003_order_lifecycle_status (head)`.

---

## 1. Test Suite Coverage (`32` total tests)

| Test File | Tests | Scope |
| --- | ---: | --- |
| `backend/tests/test_commerce.py` | 6 | Restaurant search/filters/pagination/closed exclusion, menu retrieval/duplicate names/allergen alias exclusion, cart CRUD/price tampering/mixed restaurant/closed restaurant/isolation, order preview/price recalc/allergen rejection/closed rejection/ETA fallback vs exact coords, order lifecycle transitions/cancellation/snapshot integrity/cross-user denial, ETA estimator unit math |
| `backend/tests/test_auth.py` | 9 | Registration, login, scrypt/SHA-256 hashes, bearer token validation/expiry, profile isolation, exact `POST /api/eval/token` contract across 4 diets, fresh user per request, invalid inputs |
| `backend/tests/test_import_dataset.py` | 2 | Counts, IDs, relationships, idempotency, Phase 1 SHA-256 baseline match |
| `backend/tests/test_config.py` | 6 | Settings validation & CORS parsing |
| `backend/tests/test_database_models.py` | 5 | 12 tables, PG DDL + GIN index, preserved IDs + `spice_level=0`, `jain_implies_veg`, FK/unique constraints |
| `backend/tests/test_health.py` | 4 | Health endpoint connected/degraded, zero secret leakage, live SQLite probe |

---

## 2. Database Migration Verification

- `alembic upgrade head` executed against Supabase PostgreSQL:
  - `Running upgrade 0002_auth_password_and_diet -> 0003_order_lifecycle_status`
  - Current head: **`0003_order_lifecycle_status (head)`**
  - Existing 120 restaurants and 3,000 dishes preserved untouched.
