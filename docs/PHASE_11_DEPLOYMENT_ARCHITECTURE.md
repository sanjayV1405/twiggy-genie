# PHASE 11A — DEPLOYMENT ARCHITECTURE

**Date:** 2026-12-26  
**Status:** Planning Only (No deployment executed)

---

## 1. Repository Audit Summary

| Area | Current Verified State | Action / Note |
|---|---|---|
| Git repository | **Not initialized** (`fatal: not a git repository`) | Must initialize Git **only after** scrubbing `.env.example` (see Security Checklist). |
| Root `package-lock.json` | Empty **91-byte stub** (`{"name":"twiggy-genie","lockfileVersion":3,"requires":true,"packages":{}}`) | Safe to remove (with user approval) before deployment to silence the Next.js duplicate-lockfile warning; alternatively set `outputFileTracingRoot` in `frontend/next.config.ts`. Not removed in Phase 11A. |
| Frontend `package-lock.json` | Valid lockfile (`69,576` bytes), `next@15.5.31`, PostCSS override to `8.5.35` | Canonical frontend lockfile. `npm audit` reports `0 vulnerabilities`. |
| Backend Dockerfile | [`backend/Dockerfile`](file:///c:/Users/user/Downloads/twiggy-genie/backend/Dockerfile) (`python:3.11-slim`, non-root `appuser`, port `8000`) | Uses fixed `--port 8000`. Cloud hosts injecting `$PORT` must override CMD or bind `${PORT:-8000}`. |
| Backend dependencies | [`backend/requirements.txt`](file:///c:/Users/user/Downloads/twiggy-genie/backend/requirements.txt) (`fastapi`, `uvicorn[standard]`, `SQLAlchemy 2.x`, `alembic`, `psycopg[binary] 3.x`, `mcp>=1.9.0,<2.0.0`) | Ready for Linux container deployment. |
| Database migrations | `0001_initial_schema` → `0002_auth_password_and_diet` → `0003_order_lifecycle_status` → **`0004_secure_confirmation_fields` (head)** | Already applied to Supabase PostgreSQL 17.12 (`120` restaurants, `3,000` dishes). |
| Health endpoint | `GET /api/v1/health` (app + DB status) and `GET /api/v1/agent/health` (AI provider config flags + MCP tool count) | Returns JSON `200` without leaking secrets or DB URLs. |
| MCP endpoint | `POST/GET/DELETE /mcp` via `FastMCP` (`stateless_http=True`, `json_response=True`, `enable_dns_rebinding_protection=False`) | Runs inside FastAPI lifespan (`mcp.session_manager.run()`). Protected per request by `MCPBearerAuthMiddleware`. |
| SSE streaming | `POST /api/v1/agent/chat` with `stream=true` (`StreamingResponse`, `media_type="text/event-stream"`) | Emits `tool_started`, `tool_completed`, `tool_failed`, `chunk`, and `final` events. Consumed by [`frontend/src/lib/sse.ts`](file:///c:/Users/user/Downloads/twiggy-genie/frontend/src/lib/sse.ts). |
| Docs / OpenAPI | `docs_url` and `redoc_url` automatically disabled when `APP_ENV=production` | Note: `openapi_url` remains served at `/api/v1/openapi.json` (consider disabling in prod if desired later). |

---

## 2. Recommended Deployment Architecture

```mermaid
flowchart LR
    U["User Browser / Evaluator"] -->|HTTPS| V["Vercel (Frontend)\nNext.js 15.5.31 App Router"]
    U -->|HTTPS + SSE + Bearer| B["Render Web Service (Backend)\nDocker: FastAPI + Uvicorn\n/api/v1/*, /api/eval/token, /mcp"]
    V -->|NEXT_PUBLIC_API_BASE_URL| B
    B -->|Loopback HTTP /mcp\nwith Bearer Token| B
    B -->|TLS + psycopg v3\nsslmode=require| DB["Supabase PostgreSQL 17.12\n(Existing Project)"]
    B -->|HTTPS + x-goog-api-key| G["Gemini API\n(gemini-3-flash-preview)"]
    B -.->|HTTPS fallback\n(currently HTTP 402)| D["DeepSeek API\n(deepseek-chat)"]
```

### Why this architecture fits Twiggy Genie
1. **Vercel (Frontend):** Native Next.js 15.5.31 App Router support, zero-config HTTPS, preview deployments, global CDN, and clean root-directory isolation (`frontend`). No backend secrets ever touch Vercel.
2. **Render Web Service — Paid Starter / Always-On (Backend):** Native Dockerfile support, proper ASGI lifespan execution (`mcp.session_manager.run()`), persistent HTTP/1.1 connections for SSE streaming and Streamable HTTP `/mcp`, zero cold-start sleep on paid Starter tier, easy HTTPS custom domain, and simple env-var secret management.
3. **Existing Supabase PostgreSQL 17.12 (Database):** Already provisioned, migrated to `0004_secure_confirmation_fields`, and seeded with the exact 120 restaurants and 3,000 dishes.

---

## 3. Hosting Provider Comparison

### Frontend (Next.js 15.5.31)
| Provider | Fit | Pros | Cons | Recommendation |
|---|---|---|---|---|
| **Vercel** | Excellent | Native Next.js 15 support, automatic HTTPS, PR previews, easy `frontend/` root dir | Hobby tier is non-commercial; Pro needed for team/SLA | **Recommended** |
| **Netlify** | Good | Good Next.js adapter, easy env management | Extra adapter layer for App Router edge cases | Viable alternative |
| **Cloudflare Pages** | Fair | Fast edge network | Requires `@cloudflare/next-on-pages` / OpenNext adjustments | Not recommended here |

### Backend (FastAPI + MCP Streamable HTTP + SSE)
| Provider | ASGI Lifespan | SSE / Long-Lived HTTP | Cold Starts / Sleep | Pricing Notes | Recommendation |
|---|---|---|---|---|---|
| **Render (Web Service, Starter+)** | Yes (Docker) | Yes (supports streaming HTTP) | Always-on on Starter (~$7/mo); free tier sleeps after 15m | Predictable monthly cost; free tier NOT reliable for live eval/SSE | **Recommended** |
| **Railway (Hobby/Pro)** | Yes (Docker) | Yes | Always-on | Usage-based (~$5+/mo) | Strong alternative |
| **Fly.io** | Yes (Docker) | Yes | Always-on (`min_machines_running=1`) | Usage-based (~$3–$6+/mo) | Strong alternative |
| **Google Cloud Run** | Yes (Docker) | Yes (up to 60m timeout) | Scales to 0 unless `min-instances=1` | Pay-per-use; slightly higher setup complexity | Good if GCP-native |
| **Vercel Serverless Python** | **Poor** | **Limited** (buffering & timeout caps) | Cold starts | Breaks reliable `mcp.session_manager` lifespan & long SSE | **Not recommended** |
| **Render/Railway Free Tier** | Yes | Throttled / drops on sleep | Sleeps aggressively (30–60s wake) | Unreliable for automated Round 2 evaluator tests | **Not recommended for live eval** |

---

## 4. MCP & SSE Runtime Considerations

- **Stateless MCP HTTP (`stateless_http=True`, `json_response=True`):** Safe behind reverse proxies and allows scaling workers later because session state is not pinned to a single process. Conversations are persisted in PostgreSQL (`conversation_sessions`).
- **`MCP_SERVER_URL` loopback setting:** Set `MCP_SERVER_URL=http://127.0.0.1:<PORT>/mcp` on the backend host so the agent calls the local FastAPI `/mcp` route over loopback without an external TLS hop, while still traversing the real official MCP Streamable HTTP transport and `MCPBearerAuthMiddleware`.
- **External evaluator MCP access:** Automated evaluators can connect directly to `https://<backend-host>/mcp` with `Authorization: Bearer <token>`.
- **Proxy SSE buffering note:** `POST /api/v1/agent/chat` (`stream=true`) returns `StreamingResponse(media_type="text/event-stream")`. If placed behind Nginx or a buffering proxy, add `X-Accel-Buffering: no` and `Cache-Control: no-cache` in a future small hardening PR.
- **Database connection pooling:** `config.py` defaults to `db_pool_size=5`, `db_max_overflow=10`. On Supabase direct port `5432`, keep worker count low (start with `1` Uvicorn worker, scale carefully) so connections stay well under Supabase's pool limit.

---

## 5. Known Architectural Risks

1. **Duplicate lockfile warning** during `next build` due to the 91-byte root `package-lock.json`.
2. **DeepSeek fallback is currently non-functional externally** (`HTTP 402 billing_required`). Primary Gemini (`gemini-3-flash-preview`) must be healthy until DeepSeek billing is topped up.
3. **`backend/Dockerfile` fixed port `8000`:** Configure host port `8000` or override the start command to bind the host's `$PORT`.
4. **No automated CI/CD or container healthcheck `HEALTHCHECK` instruction** in `backend/Dockerfile` yet (configure `/api/v1/health` in the hosting dashboard).
