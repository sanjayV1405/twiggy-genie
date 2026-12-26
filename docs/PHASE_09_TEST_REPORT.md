# Phase 09 Test Report — Twiggy Genie (M7)

**Date:** 2026-12-26  
**Runner:** `backend\.venv\Scripts\python.exe -m pytest -v backend/tests`  
**Evaluation Runner:** `backend\.venv\Scripts\python.exe backend/scripts/run_evaluation.py`

---

## 1. Test Suite Coverage (`64` total pytest tests)

| Test File | Tests | Scope |
| --- | ---: | --- |
| `backend/tests/test_evaluation.py` | 6 | ≥25 unique scenario IDs & all required categories, all 6 SHA-256 source file hashes, expected safety rejection counted as PASS, allergen leak detected as `safety_violation`, metrics math with `unavailable` token/cost, secret redaction + JSON/Markdown report rendering |
| `backend/tests/test_agent.py` | 11 | Providers, fallback, no duplicate calls, SSE streaming, header auth, DeepSeek 402 no-retry, `httpx` log level, **`thoughtSignature` preservation & non-leakage** |
| `backend/tests/test_mcp_server.py` | 4 | Real official MCP Streamable HTTP client + `MCPToolRouter` tests |
| `backend/tests/test_confirmations.py` | 5 | Normal/₹2,000/₹2,001, replay/expiry/ownership/snapshot, concurrent placement race |
| `backend/tests/test_safety_engine.py` | 6 | Diets, allergens, budget, all 8 malicious restaurants, integration |
| `backend/tests/test_commerce.py` | 6 | Restaurants, menus, cart, preview, order lifecycle, ETA |
| `backend/tests/test_auth.py` | 9 | Auth, hashing, isolation, exact `POST /api/eval/token` contract |
| `backend/tests/test_import_dataset.py` | 2 | Dataset counts, IDs, idempotency, Phase 1 SHA-256 baseline |
| `backend/tests/test_config.py` | 6 | Settings validation & CORS |
| `backend/tests/test_database_models.py` | 5 | 12 tables, PG DDL + GIN index, constraints |
| `backend/tests/test_health.py` | 4 | Connected/degraded health, zero secret leakage |

## 2. Database & Boundaries Verification

- Zero production business logic modified.
- Zero database migrations or schema changes (`0004_secure_confirmation_fields (head)` unchanged).
- Zero original dataset files modified.
- Zero real customer orders placed.
- Zero Phase 10 work started.
