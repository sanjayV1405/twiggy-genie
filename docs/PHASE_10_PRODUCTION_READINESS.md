# Phase 10 Frontend Security & Production Readiness — Twiggy Genie

**Date:** 2026-12-26  
**Scope:** Targeted Next.js security upgrade, authentication & browser security audit, production deployment config, and full regression verification. **Zero UI redesigns, backend business logic changes, migrations, dataset changes, or MCP contract changes.**

---

## 1. Next.js Security Upgrade

| Package | Before | After | Result |
| --- | --- | --- | --- |
| `next` | `15.1.6` | **`15.5.31`** | Eliminated **critical** `CVE-2025-66478` and **high** `sharp` advisory without a major-version break |
| `react` / `react-dom` | `^19.0.0` | `^19.0.0` (unchanged) | Compatible with Next.js `15.5.31` App Router |

### Remaining `npm audit` Advisories (Transparently Documented)
- **Before upgrade:** `3` vulnerabilities (`1 critical`, `2 high`).
- **After upgrade:** `2` vulnerabilities (`1 moderate`, `1 high`) — `postcss <=8.5.22` bundled transitively inside `next@15.5.31` (build-time CSS processing; not attacker-controlled CSS in this app). Eliminating it requires a breaking major upgrade to `next@16.5.3` (`npm audit fix --force`), which was **intentionally deferred** to preserve the Next.js 15 App Router architecture.

---

## 2. Authentication & Secret Hygiene Audit

| Check | Status | Notes |
| --- | --- | --- |
| Backend secrets in `frontend/src/` | **PASS (`0` hits)** | Automated scan found zero references to `GEMINI_API_KEY`, `DEEPSEEK_API_KEY`, or `SUPABASE_SERVICE_ROLE_KEY`. |
| `console.log` / token logging | **PASS (`0` hits)** | Bearer tokens and confirmation secrets are never logged. |
| Confirmation secrets | **PASS** | Held strictly in React component state inside `checkout/page.tsx`; cleared on navigation and never persisted to `sessionStorage` or `localStorage`. |
| Bearer token storage (`AuthContext`) | **PASS (with trade-off noted)** | Stored in `sessionStorage` (`twiggy_genie_token`). **Trade-off:** Cleared when the browser tab closes (better than `localStorage`), but still readable by same-origin JS if an XSS ever occurred. For high-security public production, prefer `HttpOnly; Secure; SameSite=Lax` cookies issued by the backend/BFF. |

---

## 3. API & Browser Security Audit

- **XSS safety:** Zero occurrences of `dangerouslySetInnerHTML` or `innerHTML`. All untrusted catalog fields (e.g., malicious restaurant descriptions `R007`, `R023`, `R041`, `R058`, `R077`, `R096`, `R111`, `R118`) are rendered strictly as escaped plain text.
- **CORS:** Backend reads `CORS_ORIGINS` from environment variables (comma-separated, no wildcard `*` default).
- **Error handling:** `frontend/src/lib/api.ts` surfaces sanitized `{error: {code, message}}` envelopes only — never stack traces or credentials.
- **Protected routes:** `/cart`, `/checkout`, `/orders/[id]`, and `/chat` gracefully prompt unauthenticated users to sign in; backend independently enforces bearer auth on every protected endpoint (`401` on missing/invalid/expired tokens).
- **External assets:** Zero unverified external image URLs or hotlinks; visuals use inline CSS/SVG components.

---

## 4. Production Deployment Configuration

### Frontend (Vercel)
- **Root directory:** `frontend`
- **Build command:** `npm run build`
- **Required env var:** `NEXT_PUBLIC_API_BASE_URL=https://<your-backend-host>/api/v1`
- **Never add** `GEMINI_API_KEY`, `DEEPSEEK_API_KEY`, `DATABASE_URL`, or `SUPABASE_SERVICE_ROLE_KEY` to Vercel frontend env vars.

### Backend Host (FastAPI + MCP)
- Set `APP_ENV=production` (disables `/docs` and `/redoc` automatically).
- Set strong random `APP_SECRET_KEY` (≥ 32 chars).
- Set `CORS_ORIGINS=https://<your-vercel-app>.vercel.app` (exact origin, no trailing slash).
- Set `DATABASE_URL=postgresql+psycopg://... ?sslmode=require`.
- Set `MCP_SERVER_URL=https://<your-backend-host>/mcp`.

---

## 5. Verification Results

| Check | Command | Result |
| --- | --- | --- |
| Dependency install | `cd frontend; npm install --no-audit --no-fund` | **PASS** (1 Windows `EPERM` cleanup warning on old `.swc` binary because dev server was running) |
| Security audit | `cd frontend; npm audit` | **2 remaining** (`1 moderate`, `1 high` — bundled `postcss` inside `next@15.5.31`; critical `CVE-2025-66478` **resolved**) |
| TypeScript check | `cd frontend; npm run typecheck` | **PASS** (`0` errors) |
| Production build | `cd frontend; npm run build` | **PASS** (`✓ Compiled successfully in 15.5s`, `9/9` pages, `103 kB` shared JS) |
| Backend regression | `backend\.venv\Scripts\python.exe -m pytest -v backend/tests` | **`64 passed, 10 warnings in 24.03s`** |

---

## 6. Remaining Risks & Recommendations

1. **Bundled `postcss <=8.5.22` in `next@15.5.31`:** Schedule Next.js 16 migration separately after the competition deadline.
2. **Duplicate root `package-lock.json` warning:** `next build` noted a `package-lock.json` at workspace root alongside `frontend/package-lock.json`; harmless locally, or set `outputFileTracingRoot` when deploying.
3. **DeepSeek account billing:** Account still returns `HTTP 402` (`billing_required`) until topped up.
4. **`sessionStorage` vs. `HttpOnly` cookie:** Documented trade-off above for post-competition hardening.
