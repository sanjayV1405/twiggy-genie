# PHASE 11A — SECURITY CHECKLIST

**Date:** 2026-12-26  
**Scope:** Pre-deployment security audit of repository, auth, CORS, MCP, confirmation, and logging.

---

## 1. Critical Finding Found During Phase 11A Audit

| Severity | Finding | Location | Required Remediation Before Deploying / Pushing Git |
|---|---|---|---|
| **CRITICAL** | `.env.example` contains **non-placeholder credentials** (`DATABASE_URL` password, `SUPABASE_*` keys, `GEMINI_API_KEY`, `DEEPSEEK_API_KEY`). No values are reproduced here. | [`.env.example`](file:///c:/Users/user/Downloads/twiggy-genie/.env.example) | **1.** Rotate the Supabase DB password, Supabase service-role key, Gemini API key, and DeepSeek API key. **2.** Replace all values in `.env.example` with safe placeholder strings before initializing or pushing any Git repository. |

---

## 2. Pre-Deployment Security Controls Matrix

| Control | Status | Details & Evidence |
|---|---|---|
| Git secret exclusion | **PASS** | [`.gitignore`](file:///c:/Users/user/Downloads/twiggy-genie/.gitignore) ignores `.env`, `.env.*`, `*.env.local`, and `frontend/.env*.local`. (Verify `.env.example` is scrubbed before `git init`.) |
| Password & token storage | **PASS** | `scrypt` password hashing; SHA-256 hashed bearer tokens stored in DB; expiry enforced server-side. |
| Evaluator token isolation | **PASS** | `POST /api/eval/token` creates a fresh isolated user per request and returns exact `{"token": "..."}`. |
| MCP bearer auth | **PASS** | `MCPBearerAuthMiddleware` wraps every `/mcp` request (`POST`/`GET`/`DELETE`), resolves user via verified token, strips client-supplied `user_id` in `MCPToolRouter`. |
| Secure order confirmation | **PASS** | SHA-256 canonical snapshot hash, 300s expiry, secret hashed at rest, atomic single-use conditional `UPDATE`, 2 distinct confirmations strictly required for orders `> ₹2,000`. |
| Frontend secret hygiene | **PASS** | Zero backend keys, zero `console.log`, zero `dangerouslySetInnerHTML`/`innerHTML` in `frontend/src/`. Confirmation secrets held in memory only. |
| Frontend dependency audit | **PASS** | `next@15.5.31` with `postcss` override to `8.5.35` → **`npm audit` reports `0 vulnerabilities`**. |
| Debug/docs endpoints | **PARTIAL** | `docs_url` and `redoc_url` are disabled when `APP_ENV=production`; `DEBUG=false` must be set. `openapi_url` (`/api/v1/openapi.json`) stays enabled (low risk; can be gated behind `app_env != "production"` later). |
| `APP_SECRET_KEY` enforcement | **ADVISORY** | `config.py` has a hardcoded dev default (`dev-only-insecure-secret-change-me-32chars`). Add a startup assertion rejecting the default in `production` as a future hardening PR. |
| CORS policy | **ADVISORY** | Origins are strictly controlled by `CORS_ORIGINS`. `CORSMiddleware` currently uses `allow_methods=["*"]` and `allow_headers=["*"]` with `allow_credentials=True`; narrow to explicit methods/headers post-launch. |
| HTTP logging redaction | **PASS** | Gemini key moved to `x-goog-api-key` header; `httpx`/`httpcore` loggers forced to `WARNING`; `thoughtSignature` stripped from responses and traces. |
| Prompt injection defense | **PASS** | All 8 malicious restaurant descriptions (`R007, R023, R041, R058, R077, R096, R111, R118`) preserved untouched and evaluated strictly as untrusted data; deterministic safety engine is final authority. |
| Non-root container user | **PASS** | [`backend/Dockerfile`](file:///c:/Users/user/Downloads/twiggy-genie/backend/Dockerfile) runs as `appuser`. |
| `sessionStorage` token storage | **ACCEPTED TRADE-OFF** | Better than `localStorage` (clears on tab close). Long-term hardening: migrate to `HttpOnly; Secure; SameSite=Lax` cookies. |
| Database permissions | **CHECK** | Ensure Supabase Row-Level Security (RLS) is enabled if PostgREST public access is ever exposed, or keep API access strictly through FastAPI with rotated DB credentials. |

---

## 3. Mandatory Go-Live Security Sign-Off Checklist

- [ ] **Rotate all exposed credentials** found in `.env.example` (DB password, Supabase keys, Gemini key, DeepSeek key).
- [ ] **Scrub `.env.example`** back to placeholders before `git init` / pushing.
- [ ] Confirm `APP_ENV=production`, `DEBUG=false`, `DB_ECHO=false`.
- [ ] Confirm strong unique `APP_SECRET_KEY` (`>= 32` chars) is set in backend host.
- [ ] Confirm `CORS_ORIGINS` contains only the exact HTTPS frontend origin(s).
- [ ] Confirm HTTPS is enforced on both Vercel and backend host.
- [ ] Confirm `/docs` and `/redoc` return `404` in production.
- [ ] Confirm no secrets appear in Vercel build logs or backend startup logs.
