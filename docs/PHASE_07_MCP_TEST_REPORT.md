# Phase 07 MCP Test Report — Twiggy Genie

**Date:** 2026-12-26  
**Runner:** `backend\.venv\Scripts\python.exe -m pytest -v backend/tests`  
**Protocol Client:** Official Python MCP SDK `mcp==1.30.0` (`streamablehttp_client` + `ClientSession`) against an ephemeral local Uvicorn server backed by an isolated SQLite database.

---

## 1. Test Coverage Matrix (`46` total tests)

| Test File | Tests | Scope |
| --- | ---: | --- |
| `backend/tests/test_mcp_server.py` | 3 | HTTP `401` on missing/invalid/expired bearer tokens; real MCP initialization + exact 8-tool discovery; full end-to-end flow (`search_restaurants` excluding closed & flagging `R007` injection, `get_menu` filtering veg/peanut + disclaimer, `add_to_cart` rejecting `ALLERGEN_MATCH`/`DIETARY_MISMATCH`/`BUDGET_EXCEEDED`, `view_cart`, `preview_order` with `order_placed=false`, `place_order` rejecting fake confirmation, valid confirmation placement, replay rejection, `track_order`, cross-user denial for User B, `cancel_order`); high-value `₹2,001` two-step confirmation enforcement over MCP |
| `backend/tests/test_confirmations.py` | 5 | Normal & exact ₹2,000 boundary, ₹2,001 two-step, expiry/replay/ownership/boolean shortcuts, snapshot invalidation, concurrent 2-thread placement (`[201, 409]`, 1 order) |
| `backend/tests/test_safety_engine.py` | 6 | 4 diets + unknown fail-closed, allergens/aliases/unknown/disclaimer, budget boundary, all 8 malicious restaurants, integration |
| `backend/tests/test_commerce.py` | 6 | Restaurants, menus, cart CRUD/isolation, preview, order lifecycle, ETA |
| `backend/tests/test_auth.py` | 9 | Register, login, scrypt/SHA-256 hashes, token expiry, isolation, exact `POST /api/eval/token` contract |
| `backend/tests/test_import_dataset.py` | 2 | Dataset counts, IDs, relationships, idempotency, Phase 1 SHA-256 baseline |
| `backend/tests/test_config.py` | 6 | Settings validation & CORS parsing |
| `backend/tests/test_database_models.py` | 5 | 12 tables, PG DDL + GIN index, preserved IDs + `spice_level=0`, `jain_implies_veg`, constraints |
| `backend/tests/test_health.py` | 4 | Connected/degraded health checks, zero secret leakage, live SQLite probe |

## 2. Database Migration Status

- No new migrations required in Phase 7.
- Current Supabase PostgreSQL head remains: **`0004_secure_confirmation_fields (head)`**.
