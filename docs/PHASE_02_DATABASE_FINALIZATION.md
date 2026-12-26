# Phase 02 Database Finalization Report — Twiggy Genie

**Date:** 2026-12-25  
**Target:** Supabase PostgreSQL (`PostgreSQL 17.12 on aarch64-unknown-linux-gnu`)  
**Scope:** Virtual environment setup, `psycopg` v3 + SSL alignment, initial Alembic migration, and read-only post-migration verification. **No credentials exposed; no data seeded; no Phase 3 functionality implemented.**

---

## 1. Python Environment Setup

- Created virtual environment: `backend/.venv` (Python `3.10.11`).
- Installed all dependencies cleanly from `backend/requirements.txt` (unmodified).

Key installed versions:

| Package | Version |
| --- | --- |
| `psycopg` / `psycopg-binary` | `3.3.11` |
| `alembic` | `1.20.1` |
| `SQLAlchemy` | `2.0.59` |
| `fastapi` | `0.162.5` |
| `pydantic` | `2.14.4` |
| `pydantic-settings` | `2.15.0` |
| `uvicorn` | `0.54.0` |
| `pytest` | `8.4.2` |
| `httpx` | `0.29.0` |

---

## 2. PostgreSQL Driver & SSL Alignment

- Updated `backend/.env` `DATABASE_URL` in-place (preserving existing host, username, database, and password verbatim):
  - Scheme: `postgresql` → **`postgresql+psycopg`**
  - Query parameters: `[]` → **`['sslmode']`** (`sslmode=require`)
  - Port: `5432`, Database: `/postgres`
- Verified SQLAlchemy dialect/driver: `dialect=postgresql`, **`driver=psycopg`** (psycopg v3).
- `backend/requirements.txt` was **not** modified.

---

## 3. Pre-Migration Safety Checks

- Inspected `backend/migrations/versions/0001_initial_schema.py` — defines all 12 approved Phase 1 tables with foreign keys, indexes, check constraints, and unique constraints; no destructive operations in `upgrade()`.
- Verified Supabase `public` schema was completely clean (`0` tables, `IS_CLEAN_PUBLIC_SCHEMA: True`).

---

## 4. Migration Execution Result

Executed from `backend/` using `backend\.venv\Scripts\alembic.exe`:

```text
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
INFO  [alembic.runtime.migration] Running upgrade  -> 0001_initial_schema, Initial normalized schema for Twiggy Genie (12 core tables).
0001_initial_schema (head)
```

Exit code: **`0`**. Zero errors.

---

## 5. Read-Only Post-Migration Verification

- **Current Alembic revision:** `0001_initial_schema` (head)
- **Public tables (`13` total):** 12 expected application tables + `alembic_version`
- **Missing expected tables:** `[]`
- **Extra unexpected tables:** `[]`
- **Schema totals:** **18 Foreign Keys**, **25 Indexes** (20 explicit + 5 unique-constraint backing indexes), **5 Unique Constraints**, **29 Check Constraints**

| Table | PK | FKs | UQs | CKs | Indexes |
| --- | --- | ---: | ---: | ---: | --- |
| `access_tokens` | `id` | 1 | 1 | 0 | `ix_access_tokens_user_id`, `uq_access_tokens_token_hash` |
| `cart_items` | `id` | 2 | 1 | 2 | `ix_cart_items_cart_id`, `uq_cart_items_cart_dish` |
| `carts` | `id` | 3 | 0 | 2 | `ix_carts_user_id`, `uq_carts_one_active_per_user` (partial unique) |
| `confirmations` | `id` | 2 | 0 | 2 | `ix_confirmations_cart_state`, `ix_confirmations_user_expires` |
| `conversation_sessions` | `id` | 1 | 0 | 1 | `ix_conversation_sessions_user_id` |
| `dishes` | `id` | 1 | 0 | 6 | `ix_dishes_allergens_gin` (GIN), `ix_dishes_price`, `ix_dishes_restaurant_id`, `ix_dishes_spice_level`, `ix_dishes_veg_type_jain` |
| `order_events` | `id` | 2 | 0 | 0 | `ix_order_events_event_type`, `ix_order_events_order_created`, `ix_order_events_user_created` |
| `order_items` | `id` | 2 | 0 | 3 | `ix_order_items_order_id` |
| `orders` | `id` | 3 | 2 | 4 | `ix_orders_user_placed`, `uq_orders_confirmation_id`, `uq_orders_user_idempotency` |
| `restaurants` | `id` | 0 | 0 | 4 | `ix_restaurants_city_cuisine_is_open`, `ix_restaurants_city_is_open`, `ix_restaurants_rating` |
| `user_profiles` | `user_id` | 1 | 0 | 4 | — |
| `users` | `id` | 0 | 1 | 1 | `uq_users_email` |

### Row Counts (Confirming Clean State)
- `restaurants`: **`0`**
- `dishes`: **`0`**
- `users`: **`0`**
- `orders`: **`0`**

---

## 6. Errors / Issues

None. All steps completed cleanly. (Reminder: `APP_SECRET_KEY`, `GEMINI_API_KEY`, and `DEEPSEEK_API_KEY` remain placeholders in `backend/.env` until their respective phases.)
