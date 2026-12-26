# Phase 08 Agent Test Report — Twiggy Genie

**Date:** 2026-12-26  
**Runner:** `backend\.venv\Scripts\python.exe -m pytest -v backend/tests`  
**Note:** Automated agent tests use deterministic mocked providers to test fallback, no-duplicate-calls, allowlisting, isolation, and SSE streaming without consuming external LLM quota. Live Gemini/DeepSeek calls were not executed during pytest.

---

## 1. Test Coverage Matrix (`52` total tests)

| Test File | Tests | Scope |
| --- | ---: | --- |
| `backend/tests/test_agent.py` | 6 | `/agent/health` zero key leakage, Gemini timeout/429 → DeepSeek fallback, non-retryable `bad_request` no-fallback, multi-turn context + disallowed tool blocking + `user_id` stripping + no duplicate tool calls on fallback + cross-user conversation `404`, both providers unavailable message, real SSE streaming events (`tool_started`, `tool_completed`, `chunk`, `final`), system prompt safety/confirmation invariants |
| `backend/tests/test_mcp_server.py` | 3 | Real official MCP Streamable HTTP client end-to-end tests |
| `backend/tests/test_confirmations.py` | 5 | Normal/₹2,000/₹2,001 confirmation, replay/expiry/ownership/snapshot, concurrent race test |
| `backend/tests/test_safety_engine.py` | 6 | Diets, allergens, budget, all 8 malicious restaurants, integration |
| `backend/tests/test_commerce.py` | 6 | Restaurants, menus, cart, preview, order lifecycle, ETA |
| `backend/tests/test_auth.py` | 9 | Auth, hashing, isolation, exact `POST /api/eval/token` contract |
| `backend/tests/test_import_dataset.py` | 2 | Dataset counts, IDs, idempotency, Phase 1 SHA-256 baseline |
| `backend/tests/test_config.py` | 6 | Config validation & CORS |
| `backend/tests/test_database_models.py` | 5 | 12 tables, PG DDL + GIN index, constraints |
| `backend/tests/test_health.py` | 4 | Connected/degraded health, zero secret leakage |

## 2. Database Migration Status

- No new migrations required. Supabase PostgreSQL head remains **`0004_secure_confirmation_fields (head)`**.
