# Architecture — Twiggy Genie (Phase 02 Foundation)

## 1. Design Principles

1. **Layered Separation of Concerns:** API route handlers remain thin and delegate all logic to `app/services/`. Database models live exclusively in `app/models/`, Pydantic contracts in `app/schemas/`, and infrastructure in `app/core/` & `app/database/`.
2. **Dependency Injection:** FastAPI `Depends()` supplies validated `Settings` (`get_settings`) and request-scoped SQLAlchemy `Session` (`get_db`), enabling clean overrides in tests.
3. **Zero Trust Towards Clients & LLMs:** Security invariants documented in Phase 1 ([`SECURITY_THREATS.md`](./SECURITY_THREATS.md)) are reinforced structurally in the schema (`CHECK` constraints, `UNIQUE` constraints, partial unique indexes, SHA-256 token hashes).
4. **Secret Hygiene:** No hardcoded credentials. Environment variables are validated via Pydantic Settings v2 and never included in health responses, error envelopes, or logs.

## 2. Backend Module Layout (`backend/app/`)

| Module | Responsibility |
| --- | --- |
| `core/config.py` | Typed Pydantic Settings v2 configuration (`DATABASE_URL`, `CORS_ORIGINS`, `APP_ENV`, `APP_SECRET_KEY`, Supabase & LLM placeholders). |
| `core/logging.py` | Single-line JSON structured logging with `request_id` context propagation. |
| `core/exceptions.py` | `AppException` hierarchy and centralized FastAPI handlers returning sanitized `{"error": {"code", "message", "request_id"}}`. |
| `core/security.py` | SHA-256 token hashing (`hash_access_token`), constant-time compare (`verify_token_hash`), and opaque token generation. |
| `database/base.py` | SQLAlchemy 2.x `DeclarativeBase` with Alembic naming convention and UTC `TimestampMixin`. |
| `database/session.py` | Engine factory (PostgreSQL pooling / SQLite thread safety), `SessionLocal`, `get_db()`, and safe `check_database_connection()` probe. |
| `middleware/request_context.py` | Generates/propagates `X-Request-ID` header and emits structured access logs. |
| `models/` | 12 normalized ORM entities matching Phase 1 [`DATABASE_DESIGN.md`](./DATABASE_DESIGN.md). |
| `schemas/` | Pydantic v2 envelopes (`HealthResponse`, `DatabaseHealth`, `ErrorResponse`). |
| `services/` | Business logic layer (`health_service.py` in Phase 2). |
| `api/v1/` | Versioned FastAPI routers mounted under `/api/v1`. |
| `main.py` | `create_app(settings=None)` application factory + CORS + middleware + exception handlers. |

## 3. Structural Adaptation from Suggested Tree

- The provided dataset remains at its original path `1797832421911-twiggy_genie_v1/twiggy_genie_v1/` to guarantee zero modification or movement of Phase 1 source assets.
- All 12 Phase 1 entities are grouped logically under `backend/app/models/` (`user.py`, `catalog.py`, `session.py`, `cart.py`, `order.py`, `auth.py`) and re-exported in `app/models/__init__.py`.

## 4. Key Architectural Decisions

- **Monetary type:** Exact integer **INR** (`INTEGER`) matching Phase 1 [`DATABASE_DESIGN.md`](./DATABASE_DESIGN.md) and the dataset's rupee integers (zero floating-point drift).
- **Cross-dialect types:** Models use SQLAlchemy 2.x `Uuid(as_uuid=True)`, `ARRAY(Text).with_variant(JSON, "sqlite")`, `JSONB.with_variant(JSON, "sqlite")`, and `BigInteger.with_variant(Integer, "sqlite")`. This emits **native PostgreSQL DDL** (`UUID`, `TEXT[]` + GIN index, `JSONB`, `BIGSERIAL`) for Supabase while allowing isolated SQLite unit testing.
- **Health endpoint behavior:** `GET /api/v1/health` always returns HTTP `200` with `status: "ok"` when the DB responds to `SELECT 1` or `status: "degraded"` when unavailable, reporting app and DB status separately without exposing connection strings or secrets.

## 5. Deferred to Subsequent Phases

Explicitly **not** implemented in Phase 2: MCP server & tools, Gemini/DeepSeek agent orchestration, catalog search endpoints, cart/order business logic, payments, full chat UI, and order tracking simulator.
