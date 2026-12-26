# PHASE 11A — ENVIRONMENT VARIABLE CHECKLIST

**Date:** 2026-12-26  
**Rule:** Never print, commit, or place real secret values in frontend variables or documentation.

---

## 1. Backend Environment Variables (Server-Side Only)

Configure these in the backend host's encrypted secret manager (e.g., Render Environment tab).

| Variable | Required | Production Value Guidance | Sensitive? |
|---|---|---|---|
| `APP_ENV` | **Yes** | `production` (disables `/docs` and `/redoc`) | No |
| `APP_SECRET_KEY` | **Yes** | Cryptographically random string, `>= 32` chars (never keep `config.py` default) | **YES (Secret)** |
| `APP_NAME` | No | `Twiggy Genie API` | No |
| `API_V1_PREFIX` | No | `/api/v1` | No |
| `DEBUG` | **Yes** | `false` | No |
| `LOG_LEVEL` | No | `INFO` (note: `httpx`/`httpcore` loggers are forced to `WARNING` in code) | No |
| `CORS_ORIGINS` | **Yes** | Exact frontend HTTPS origin(s), comma-separated, **no trailing slash**, e.g. `https://<app>.vercel.app` | No |
| `DATABASE_URL` | **Yes** | `postgresql+psycopg://<user>:<password>@<supabase-host>:5432/postgres?sslmode=require` | **YES (Secret)** |
| `DB_POOL_SIZE` | No | `5` (keep conservative for Supabase direct connections) | No |
| `DB_MAX_OVERFLOW` | No | `10` | No |
| `DB_POOL_TIMEOUT` | No | `10` | No |
| `DB_ECHO` | **Yes** | `false` | No |
| `SUPABASE_URL` | Optional | `https://<project-ref>.supabase.co` | No |
| `SUPABASE_ANON_KEY` | Optional | Supabase publishable/anon key (unused by current core API) | Moderate |
| `SUPABASE_SERVICE_ROLE_KEY` | Optional | Supabase service-role key (server-side only; **never** expose to frontend) | **YES (Secret)** |
| `GEMINI_API_KEY` | **Yes** | Valid Gemini API key (rotated after earlier exposure) | **YES (Secret)** |
| `GEMINI_MODEL` | No | `gemini-3-flash-preview` (verified live) | No |
| `DEEPSEEK_API_KEY` | Optional | Valid DeepSeek key once billing is topped up (currently `HTTP 402` externally) | **YES (Secret)** |
| `DEEPSEEK_MODEL` | No | `deepseek-chat` | No |
| `DEEPSEEK_BASE_URL` | No | `https://api.deepseek.com` | No |
| `LLM_TIMEOUT_SECONDS` | No | `30.0` | No |
| `LLM_MAX_RETRIES` | No | `1` | No |
| `MCP_SERVER_URL` | **Yes** | `http://127.0.0.1:<PORT>/mcp` (matches backend listen port) or `https://<backend-host>/mcp` | No |
| `AGENT_MAX_TOOL_STEPS` | No | `6` | No |
| `AGENT_MAX_HISTORY_MESSAGES` | No | `20` | No |

### Generating a strong `APP_SECRET_KEY` (run locally, do not commit output)
```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

---

## 2. Frontend Environment Variables (Vercel)

Configure in Vercel → Project Settings → Environment Variables. Set **Root Directory** to `frontend`.

| Variable | Required | Production Value Guidance | Sensitive? |
|---|---|---|---|
| `NEXT_PUBLIC_API_BASE_URL` | **Yes** | `https://<backend-host>/api/v1` (no trailing slash) | No (public) |

> **Hard rule:** NEVER add `DATABASE_URL`, `APP_SECRET_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `GEMINI_API_KEY`, or `DEEPSEEK_API_KEY` to Vercel or prefix any secret with `NEXT_PUBLIC_`.

---

## 3. Supabase SSL & Connectivity Checklist

- [ ] Connection URI scheme uses **`postgresql+psycopg://`** (psycopg v3).
- [ ] Query string includes **`sslmode=require`**.
- [ ] Database firewall / network restrictions allow the backend host's egress (IPv4/IPv6 compatibility verified — note Supabase direct `db.*.supabase.co` can be IPv6-only on some projects; if backend host is IPv4-only, use the Supabase **Session Pooler** URI with `sslmode=require`).
- [ ] Do **not** run destructive migrations or re-import with `DROP TABLE` against production.
