# PHASE 11C — RENDER BACKEND DEPLOYMENT PREFLIGHT

**Date:** 2026-12-26  
**Status:** Preflight Complete — **NO Render service created, NO deployment executed, NO migrations run.**  
**GitHub Visibility:** Kept **PUBLIC** as explicitly requested by the owner.

---

## 1. Git History Security Audit

Scanned **all commits** in full Git history (`git log -p --all --no-color`, `3` commits total: `29c4cdb`, `19bf004`, `e135f75`) without printing secret values.

| Metric | Result |
|---|---|
| Commits scanned | `3` |
| Secret pattern hits | **`0`** (`HISTORY_SECRET_HITS=0`) |
| Tracked `.env` files | Only placeholder templates: `.env.example`, `frontend/.env.example` |
| Real credentials in Git history | **None found** |

**Note on owner-side credential rotation:** Rotation of previously exposed credentials (from the pre-Git `.env.example` discovered in Phase 11A) must be confirmed by the owner in provider dashboards (Supabase DB password, Supabase secret/service-role key, Gemini API key, DeepSeek API key) before setting values in Render.

---

## 2. Backend Deployment Readiness Matrix

| Area | Status | Verified Details |
|---|---|---|
| [`backend/Dockerfile`](file:///c:/Users/user/Downloads/twiggy-genie/backend/Dockerfile) | **Ready (override start CMD)** | `python:3.11-slim`, non-root `appuser`, installs `requirements.txt`, copies `app`, `migrations`, `alembic.ini`. Default `CMD` binds fixed `--port 8000`; on Render override start command to bind `$PORT`. |
| [`backend/.dockerignore`](file:///c:/Users/user/Downloads/twiggy-genie/backend/.dockerignore) | **Ready** | Excludes `.env`, `.env.*`, `.venv/`, `__pycache__/`, `.pytest_cache/`, `tests/`, `*.db`, `*.sqlite*`. |
| [`backend/requirements.txt`](file:///c:/Users/user/Downloads/twiggy-genie/backend/requirements.txt) | **Ready** | `fastapi`, `uvicorn[standard]`, `pydantic v2`, `SQLAlchemy 2.x`, `alembic`, `psycopg[binary] 3.x`, `mcp>=1.9.0,<2.0.0`. |
| Workers & Lifespan | **Ready** | Run with **`--workers 1`**; FastAPI lifespan runs `async with mcp.session_manager.run(): yield`. |
| Health Endpoint | **Ready** | `GET /api/v1/health` returns app status + DB status separately; leaks no credentials or DB URL. `GET /api/v1/agent/health` reports configured flags + `mcp_tool_count: 8`. |
| MCP Streamable HTTP | **Ready** | `POST/GET/DELETE /mcp` via `FastMCP` (`stateless_http=True`, `json_response=True`, `enable_dns_rebinding_protection=False`), protected per request by `MCPBearerAuthMiddleware`. |
| SSE Streaming | **Ready (minor advisory)** | `POST /api/v1/agent/chat` (`stream=true`) returns `StreamingResponse(media_type="text/event-stream")`. **Advisory:** Does not currently set `Cache-Control: no-cache` or `X-Accel-Buffering: no` headers — test live on Render and add headers if proxy buffering occurs. |
| `APP_SECRET_KEY` | **BLOCKER (local `.env`)** | Local `backend/.env` failed Pydantic `Settings` validation (`min_length=16`) because `APP_SECRET_KEY` is currently shorter than 16 characters (value intentionally **not** printed). Production requires a strong random key (`>= 32` chars). Also note `config.py` does not yet reject its hardcoded dev default when `APP_ENV=production`. |
| `CORS_ORIGINS` | **Ready** | Strictly controlled via env var (comma-separated, no wildcard default). Set to exact Vercel HTTPS origin (`https://<app>.vercel.app`, no trailing slash). |
| Docs endpoints | **Ready** | `docs_url` and `redoc_url` are automatically disabled when `APP_ENV=production`. |

---

## 3. Supabase Database Connectivity Check (Read-Only)

Executed directly against the configured `DATABASE_URL` without printing credentials or hostnames:

| Check | Result |
|---|---|
| Driver scheme | `postgresql+psycopg` (`psycopg` v3) |
| SSL required (`sslmode=require`) | **`True`** |
| Using Supabase Session Pooler | **`False`** (direct connection) |
| Current Alembic head | **`0004_secure_confirmation_fields`** |
| `restaurants` row count | **`120`** |
| `dishes` row count | **`3,000`** |

> **Render IPv4/IPv6 note:** Because `DATABASE_URL` currently uses the direct connection (`USING_POOLER=False`), if Render's IPv4 egress cannot reach Supabase's direct IPv6 endpoint, switch Render's `DATABASE_URL` to the **Supabase Session Pooler** URI (`postgresql+psycopg://...pooler.supabase.com:5432/postgres?sslmode=require`). Do **not** run destructive operations or reset the DB.

---

## 4. Exact Render Web Service Configuration (Prepared, Not Created)

| Setting | Value |
|---|---|
| **Service Type** | Web Service |
| **Repository** | `https://github.com/sanjayV1405/twiggy-genie` (branch: `main`) |
| **Root Directory** | `backend` |
| **Runtime** | Docker |
| **Dockerfile Path** | `Dockerfile` (relative to `backend`) |
| **Instance Type** | **Starter** (always-on; avoid Free tier due to sleep/cold starts during SSE & eval) |
| **Docker Start Command** | `uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1` |
| **Health Check Path** | `/api/v1/health` |
| **Auto-Deploy** | Enabled on `main` (or manual during evaluation window) |

> **Matching `PORT` and `MCP_SERVER_URL`:** Render defaults `$PORT` to `10000`. Either set `PORT=8000` in Render env vars and use `MCP_SERVER_URL=http://127.0.0.1:8000/mcp`, **or** leave Render's default `PORT=10000` and set `MCP_SERVER_URL=http://127.0.0.1:10000/mcp`.

---

## 5. Environment Variable Checklist for Render

### Required Environment Variables (set in Render → Environment)
| Variable | Value Guidance |
|---|---|
| `APP_ENV` | `production` |
| `APP_SECRET_KEY` | Generate fresh: `python -c "import secrets; print(secrets.token_urlsafe(48))"` (`>= 32` chars) |
| `DEBUG` | `false` |
| `CORS_ORIGINS` | Exact Vercel frontend origin (no trailing slash), e.g. `https://<app>.vercel.app` (temporarily `http://localhost:3000` until Vercel deploys) |
| `DATABASE_URL` | Rotated Supabase PostgreSQL URI with `postgresql+psycopg://` and `?sslmode=require` (prefer Session Pooler if direct fails) |
| `DB_ECHO` | `false` |
| `GEMINI_API_KEY` | Rotated live Gemini API key |
| `MCP_SERVER_URL` | `http://127.0.0.1:<PORT>/mcp` (must match Render's listen port) |

### Optional Environment Variables (document separately)
| Variable | Default / Guidance |
|---|---|
| `APP_NAME` | `Twiggy Genie API` |
| `API_V1_PREFIX` | `/api/v1` |
| `LOG_LEVEL` | `INFO` |
| `DB_POOL_SIZE` | `5` |
| `DB_MAX_OVERFLOW` | `10` |
| `DB_POOL_TIMEOUT` | `10` |
| `GEMINI_MODEL` | `gemini-3-flash-preview` |
| `DEEPSEEK_API_KEY` | Optional fallback (currently `HTTP 402 billing_required` externally until topped up) |
| `DEEPSEEK_MODEL` | `deepseek-chat` |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` |
| `LLM_TIMEOUT_SECONDS` | `30.0` |
| `LLM_MAX_RETRIES` | `1` |
| `AGENT_MAX_TOOL_STEPS` | `6` |
| `AGENT_MAX_HISTORY_MESSAGES` | `20` |
| `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY` | Optional (unused by current core SQLAlchemy routes) |

---

## 6. Remaining Blockers Before Live Deployment

1. **Fix `APP_SECRET_KEY` length locally & generate strong key for Render:** Local `backend/.env` currently has `APP_SECRET_KEY` `< 16` chars (fails Pydantic startup validation). Update locally and generate a `>= 32`-char secret for Render.
2. **Owner confirmation of credential rotation:** Confirm rotated values are ready for Supabase DB password, Gemini API key, and (optional) DeepSeek API key.
3. **Owner approval to deploy on Render** (no service created yet).
4. *(Non-blocking)* Verify whether Render needs Supabase **Session Pooler** URI vs. direct connection.
5. *(Non-blocking)* Confirm live SSE frames stream unbuffered on Render; add `X-Accel-Buffering: no` / `Cache-Control: no-cache` later only if buffering appears.
6. *(Non-blocking)* DeepSeek fallback remains `HTTP 402` externally until billing is topped up.
