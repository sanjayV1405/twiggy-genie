# Database Setup & Migrations — Twiggy Genie

## 1. Schema Overview

The initial Alembic revision [`backend/migrations/versions/0001_initial_schema.py`](../backend/migrations/versions/0001_initial_schema.py) creates all **12 normalized tables** approved in Phase 1 [`DATABASE_DESIGN.md`](./DATABASE_DESIGN.md):

1. `users` (`UUID` PK)
2. `user_profiles` (`user_id` PK/FK → `users.id`)
3. `restaurants` (`TEXT` PK preserving **`R001`–`R120`**)
4. `dishes` (`TEXT` PK preserving **`D0001`–`D3000`**, `spice_level BETWEEN 0 AND 5`, `CHECK (NOT (jain_friendly AND veg_type <> 'veg'))`, GIN index on `allergens`)
5. `conversation_sessions` (`UUID` PK)
6. `carts` (`UUID` PK, partial unique index `uq_carts_one_active_per_user` on `(user_id) WHERE status = 'active'`)
7. `cart_items` (`UNIQUE (cart_id, dish_id)`, `quantity BETWEEN 1 AND 50`)
8. `confirmations` (`cart_snapshot_hash`, `requires_double_confirm`, `second_confirmed_at`, `expires_at`, `consumed_at`, `invalidated_at`)
9. `orders` (`confirmation_id` `UNIQUE`, `UNIQUE (user_id, idempotency_key)`, `eta_is_estimated`)
10. `order_items` (`dish_name_snapshot`, immutable `unit_price_inr`, `line_total_inr`)
11. `order_events` (`BIGSERIAL` PK on PG, nullable `order_id`, `JSONB` `payload`)
12. `access_tokens` (`token_hash` `UNIQUE`, `scopes`, `expires_at`, `revoked_at`)

## 2. Monetary Representation

Prices and totals use **exact integer INR** (`INTEGER`), matching both the approved Phase 1 [`DATABASE_DESIGN.md`](./DATABASE_DESIGN.md) and the dataset's integer rupee values. This eliminates floating-point rounding drift without introducing unnecessary unit conversions.

## 3. Supabase PostgreSQL Connection

Set `DATABASE_URL` in `.env` using the direct Postgres connection string (SSL required):

```text
DATABASE_URL=postgresql+psycopg://postgres:<PASSWORD>@db.<PROJECT_REF>.supabase.co:5432/postgres?sslmode=require
```

> Use `postgresql+psycopg2://...` if running with `psycopg2-binary` instead of `psycopg` v3.

## 4. Alembic Migration Commands

Run from `backend/`:

```powershell
# Check current revision
alembic current

# Apply all migrations to a clean database
alembic upgrade head

# Preview SQL without executing against a database
alembic upgrade head --sql

# Roll back the initial migration
alembic downgrade base
```

## 5. Verification Status (Phase 2)

- **PostgreSQL DDL compilation:** Verified via SQLAlchemy `postgresql.dialect()` tests in `backend/tests/test_database_models.py` (`UUID`, `TEXT[]`, `JSONB`, `BIGSERIAL`, `USING gin` index, `CHECK` constraints).
- **Schema constraints & relationships:** Verified against an isolated in-memory SQLite database in pytest (`spice_level = 0`, `jain_friendly` invariant, `confirmation_id` uniqueness, single active cart per user).
- **Live PostgreSQL migration note:** `alembic` CLI and a local PostgreSQL server / Docker daemon are not installed in this environment. Before seeding in Phase 3, run `alembic upgrade head` against the target Supabase PostgreSQL instance after installing `backend/requirements.txt`.
