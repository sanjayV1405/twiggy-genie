# Phase 03 Implementation — Dataset Import & Authentication

**Date:** 2026-12-25  
**Scope:** Dataset import into Supabase PostgreSQL, user registration/login, profile management, and exact evaluator token endpoint (`POST /api/eval/token`). **No Commerce APIs, MCP tools, AI agents, chat UI, or order placement implemented.**

---

## 1. Schema Gaps Identified & Minimal Migration

Before implementing auth, two small gaps between Phase 2 `0001_initial_schema` and Phase 3 requirements were identified:

1. **`users.password_hash` missing:** Added nullable `TEXT` column so registered customers store password hashes while passwordless evaluator users (`role = 'eval'`) authenticate via bearer token only.
2. **`user_profiles.diet` check constraint mismatch:** Phase 2 used `('veg', 'egg', 'nonveg', 'jain')`; Phase 3 / evaluator contract specifies `('veg', 'jain', 'eggetarian', 'nonveg')`. Updated the check constraint while leaving `dishes.veg_type` unchanged (`('veg', 'egg', 'nonveg')`) to match the source dataset.

**Migration applied:** [`backend/migrations/versions/0002_auth_password_and_diet.py`](../backend/migrations/versions/0002_auth_password_and_diet.py)  
**Current Supabase revision:** `0002_auth_password_and_diet (head)`

---

## 2. Dataset Import (`backend/scripts/import_dataset.py`)

- **Command (run from `backend/` using `.venv`):**
  ```powershell
  .\.venv\Scripts\python.exe scripts/import_dataset.py
  ```
- **Behavior:**
  - Validates all 120 restaurants and 3,000 dishes before writing (reports any failures with record IDs; never silently discards invalid rows).
  - Preserves exact original IDs (`R001`–`R120`, `D0001`–`D3000`) and all field values, including `spice_level = 0` (430 dishes) and untrusted restaurant `description` text (treated strictly as data).
  - Uses batched transactional upserts (`ON CONFLICT (id) DO UPDATE`, batch size `250`) supporting both PostgreSQL and SQLite.
  - Verifies source file SHA-256 hashes before and after import.
  - Writes structured report to [`reports/dataset_import_report.json`](../reports/dataset_import_report.json).
- **Live Supabase Results:**
  - **Run 1:** Restaurants `0 → 120 (+120)`, Dishes `0 → 3000 (+3000)`, `0` validation errors, `0` orphans, `25` dishes per restaurant.
  - **Run 2 (Idempotency):** Restaurants `120 → 120 (+0)`, Dishes `3000 → 3000 (+0)`.
  - **Source file integrity:** Unchanged (`source_files_unchanged: true`).

---

## 3. Authentication & Profile Endpoints

| Method | Path | Auth | Behavior |
| --- | --- | --- | --- |
| `POST` | `/api/v1/auth/register` | Public | Creates `users` + `user_profiles`, hashes password with `scrypt`, issues bearer token (stored as SHA-256 hash only). Rejects duplicate emails with `409`. |
| `POST` | `/api/v1/auth/login` | Public | Verifies password in constant time; returns identical `401` on unknown email or wrong password. Issues hashed bearer token. |
| `GET` | `/api/v1/profile` | Bearer | Returns the authenticated user's own profile (`user_id` resolved exclusively from token). |
| `PATCH` | `/api/v1/profile` | Bearer | Updates only the authenticated user's own profile (`extra="forbid"` rejects spoofed `user_id` with `422`). |

### Evaluator Token Endpoint (Exact Competition Contract)

| Method | Path | Auth | Response |
| --- | --- | --- | --- |
| `POST` | `/api/eval/token` | Public | **`{"token": "<bearer_token>"}`** (no extra fields) |

- Request body: `{"diet": "veg" | "jain" | "eggetarian" | "nonveg", "allergens": [...], "city": "...", "budget": <int > 0, optional>}`.
- Every valid request creates a **fresh, isolated `eval` user** (`eval-<uuid>@twiggy-eval.local`, `password_hash=NULL`), stores exact integer INR `budget_inr` with zero conversion, and issues a hashed bearer token scoped to that user only.

---

## 4. Security Decisions

- **Password hashing:** Built-in stdlib `hashlib.scrypt` (`n=16384, r=8, p=1`, random 16-byte salt, constant-time `hmac.compare_digest`). Zero external C-extension issues, modern memory-hard KDF.
- **Bearer tokens:** Cryptographically secure 32-byte URL-safe opaque tokens (`secrets.token_urlsafe(32)`). Only `SHA-256(token)` is persisted in `access_tokens.token_hash`.
- **User isolation:** `get_current_user` derives `User` exclusively from the validated bearer token; client-supplied `user_id` fields are rejected (`extra="forbid"`).
- **Secret hygiene:** No passwords, tokens, API keys, or DB URLs logged or returned. `backend/.env` remains Git-ignored.
- **Driver alignment:** Updated default fallback in `backend/app/core/config.py` from `postgresql+psycopg2://` to `postgresql+psycopg://` to match `requirements.txt` and `backend/.venv`.

---

## 5. Files Created & Modified

**Created:**
- `backend/migrations/versions/0002_auth_password_and_diet.py`
- `backend/scripts/import_dataset.py`
- `backend/app/schemas/auth.py`
- `backend/app/services/auth_service.py`
- `backend/app/api/v1/auth.py`
- `backend/app/api/eval.py`
- `backend/tests/test_import_dataset.py`
- `backend/tests/test_auth.py`
- `reports/dataset_import_report.json`
- `docs/PHASE_03_IMPLEMENTATION.md`
- `docs/PHASE_03_TEST_REPORT.md`

**Modified:**
- `backend/app/models/user.py` (`password_hash` + `diet` constraint)
- `backend/app/core/security.py` (`hash_password` / `verify_password`)
- `backend/app/core/config.py` (default `postgresql+psycopg://` scheme)
- `backend/app/api/dependencies.py` (`get_current_user`)
- `backend/app/api/v1/router.py` (include `auth_router`)
- `backend/app/main.py` (include `eval_router`)
- `backend/tests/test_health.py` (mock DB probe inside secret-leakage unit test)

---

## 6. Known Limitations

- `APP_SECRET_KEY`, `GEMINI_API_KEY`, and `DEEPSEEK_API_KEY` remain placeholders in `backend/.env` until later phases.
- Token revocation / logout endpoint is deferred (schema column `access_tokens.revoked_at` already exists and is enforced by `resolve_authenticated_user`).
- No Phase 4 functionality (Commerce APIs, MCP server/tools, AI agents, chat UI) has been implemented.
