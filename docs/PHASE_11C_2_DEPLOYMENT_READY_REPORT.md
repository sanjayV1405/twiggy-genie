# PHASE 11C.2 — RENDER DEPLOYMENT PREPARATION REPORT

**Date:** 2026-12-26  
**Status:** **DEPLOYMENT-READY (pending owner approval to commit, push, and create Render service).**  
**Stop conditions honored:** No Render service created, no deployment executed, no migrations run, no GitHub visibility changes, no commits/pushes, and no secrets printed or transmitted.

---

## 1. Review of Uncommitted Phase 11C.1 Changes

Verified via `git status --short`, `git diff --cached --name-only`, and `git diff`:

- **Staged files:** **`0`** (nothing staged, no secrets staged or committed).
- **Modified tracked files (`4` files, `41 insertions / 1 deletion`):**
  - [`backend/app/api/v1/agent.py`](file:///c:/Users/user/Downloads/twiggy-genie/backend/app/api/v1/agent.py) (`+4`): Adds `Cache-Control: no-cache` and `X-Accel-Buffering: no` to SSE `StreamingResponse`.
  - [`backend/app/core/config.py`](file:///c:/Users/user/Downloads/twiggy-genie/backend/app/core/config.py) (`+15/-1`): Adds `validate_production_secret` rejecting default, placeholder (`replace*`), or `< 32`-char `APP_SECRET_KEY` when `APP_ENV=production`.
  - [`backend/tests/test_agent.py`](file:///c:/Users/user/Downloads/twiggy-genie/backend/tests/test_agent.py) (`+2`): Asserts SSE response headers.
  - [`backend/tests/test_config.py`](file:///c:/Users/user/Downloads/twiggy-genie/backend/tests/test_config.py) (`+20`): Tests production `APP_SECRET_KEY` enforcement.
- **Untracked local docs/cache:** `docs/PHASE_11B_GIT_SETUP_REPORT.md`, `docs/PHASE_11C_1_HARDENING_REPORT.md`, `docs/PHASE_11C_RENDER_PREFLIGHT.md`, and `frontend/tsconfig.tsbuildinfo` (do not commit `*.tsbuildinfo`).

---

## 2. Backend Test Suite Verification

Command: `backend\.venv\Scripts\python.exe -m pytest -v backend/tests`

- **Result:** **`66 passed, 10 warnings in 17.85s`** (exit code `0`).
- Zero secret values in logs or output.

---

## 3. Docker & Render `PORT` Verification

| Setting | Verified Configuration |
|---|---|
| Dockerfile | [`backend/Dockerfile`](file:///c:/Users/user/Downloads/twiggy-genie/backend/Dockerfile) (`python:3.11-slim`, non-root `appuser`, installs `requirements.txt`, copies `app`, `migrations`, `alembic.ini`) |
| Dockerignore | [`backend/.dockerignore`](file:///c:/Users/user/Downloads/twiggy-genie/backend/.dockerignore) excludes `.env`, `.env.*`, `.venv/`, `__pycache__/`, `tests/`, caches, local DBs |
| Render Root Directory | `backend` |
| Render Runtime | Docker |
| Render Start Command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1` |
| Render Instance Type | **Starter** (always-on; avoid Free tier for live SSE & evaluation) |
| Render Health Check Path | `/api/v1/health` |
| `MCP_SERVER_URL` binding | Set `PORT=8000` in Render env vars + `MCP_SERVER_URL=http://127.0.0.1:8000/mcp` (OR match Render's default `$PORT=10000` → `http://127.0.0.1:10000/mcp`). Uses internal loopback HTTP, never external TLS hop, while still traversing real Streamable HTTP + `MCPBearerAuthMiddleware`. |

---

## 4. Exact Render Environment Variable Checklist

### Required (set in Render → Environment)
| Variable | Exact Guidance |
|---|---|
| `APP_ENV` | `production` (enforces `>= 32`-char `APP_SECRET_KEY`, disables `/docs` & `/redoc`) |
| `APP_SECRET_KEY` | Fresh random secret `>= 32` chars (`python -c "import secrets; print(secrets.token_urlsafe(48))"`) |
| `DEBUG` | `false` |
| `DB_ECHO` | `false` |
| `PORT` | `8000` (recommended so `MCP_SERVER_URL` matches deterministically) |
| `MCP_SERVER_URL` | `http://127.0.0.1:8000/mcp` (must match `PORT`) |
| `CORS_ORIGINS` | Exact Vercel HTTPS origin, no trailing slash: `https://<your-vercel-app>.vercel.app` (temporarily `http://localhost:3000` until Vercel URL is assigned) |
| `DATABASE_URL` | `postgresql+psycopg://<USER>:<PASSWORD>@<HOST>:5432/postgres?sslmode=require` (rotated password) |
| `GEMINI_API_KEY` | Rotated live Gemini API key |

### Optional (defaults safe)
- `APP_NAME=Twiggy Genie API`
- `API_V1_PREFIX=/api/v1`
- `LOG_LEVEL=INFO`
- `DB_POOL_SIZE=5`, `DB_MAX_OVERFLOW=10`, `DB_POOL_TIMEOUT=10`
- `GEMINI_MODEL=gemini-3-flash-preview`
- `DEEPSEEK_API_KEY` *(optional fallback; currently `HTTP 402 billing_required` externally until topped up)*
- `DEEPSEEK_MODEL=deepseek-chat`, `DEEPSEEK_BASE_URL=https://api.deepseek.com`
- `LLM_TIMEOUT_SECONDS=30.0`, `LLM_MAX_RETRIES=1`
- `AGENT_MAX_TOOL_STEPS=6`, `AGENT_MAX_HISTORY_MESSAGES=20`

---

## 5. Supabase Session Pooler Fallback Instructions

Local direct connection verified (`postgresql+psycopg`, `sslmode=require`, head `0004_secure_confirmation_fields`, `120` restaurants, `3,000` dishes). If Render's IPv4 egress fails to reach Supabase's direct IPv6 endpoint:

1. In Supabase Dashboard → **Connect** → choose **Session pooler** (port `5432`, IPv4-compatible).
2. Replace scheme with **`postgresql+psycopg://`** and keep **`?sslmode=require`** at the end.
3. Update `DATABASE_URL` in Render → Environment and redeploy. Do **not** run destructive migrations or reset the database.

---

## 6. Deployment & Post-Deployment Smoke-Test Instructions

Once approved:

1. **Commit & push Phase 11C.1/11C.2 changes** (explicitly excluding `frontend/tsconfig.tsbuildinfo` and `.env`).
2. **Create Render Web Service** using Section 3 & Section 4 settings and wait for `Live` status.
3. **Run immediate post-deploy backend smoke tests** against `https://<render-host>`:
   - `GET /api/v1/health` → `200`, `status: "ok"`, `database.status: "connected"` (no secrets/URLs).
   - `GET /api/v1/agent/health` → `200`, `primary_provider.configured: true`, `mcp_tool_count: 8`.
   - `GET /docs` and `GET /redoc` → **`404`** (`APP_ENV=production`).
   - `POST /mcp` without `Authorization` → **`401`**.
   - `POST /api/eval/token` with `{"diet":"veg","allergens":["peanuts"],"city":"Chennai","budget":500}` → `200`, exact `{"token": "..."}`.
   - `GET /api/v1/restaurants?city=Chennai` (with eval token) → `200`, returns real restaurants.
   - `POST /api/v1/agent/chat` (`stream=true`, with eval token) → verifies unbuffered SSE headers (`cache-control: no-cache`, `x-accel-buffering: no`) and real `tool_started` / `tool_completed` / `chunk` / `final` frames.
   - `OPTIONS /api/v1/restaurants` with unauthorized `Origin: https://evil.example` → no `Access-Control-Allow-Origin` echoed.
4. **Update `CORS_ORIGINS`** immediately after Vercel frontend deployment (Phase 11D) to exact `https://<app>.vercel.app`.
