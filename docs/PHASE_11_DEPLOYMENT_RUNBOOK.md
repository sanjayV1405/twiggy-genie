# PHASE 11A — DEPLOYMENT RUNBOOK

**Date:** 2026-12-26  
**Status:** Runbook Only — Do NOT execute until Phase 11A is approved and `.env.example` credentials are rotated.

---

## Stage 0 — Pre-Flight Hygiene (Mandatory Before Pushing Git)

1. **Rotate credentials** previously present in `.env.example` (Supabase DB password, Supabase keys, Gemini API key, DeepSeek API key).
2. **Scrub `.env.example`** so every value is a safe placeholder (never commit real secrets).
3. **Update `backend/.env`** locally with the rotated values (keep ignored by `.gitignore`).
4. **Resolve duplicate lockfile warning** (recommended, after approval): remove the empty 91-byte root `package-lock.json` OR set `outputFileTracingRoot` in `frontend/next.config.ts`.
5. **Re-run local verification** before pushing:
   ```powershell
   Set-Location frontend; npm audit; npm run typecheck; npm run build
   Set-Location ..; backend\.venv\Scripts\python.exe -m pytest -v backend/tests
   ```
   Expected: `0 vulnerabilities`, `0` TS errors, `9/9` routes built, `64 passed`.

---

## Stage 1 — Initialize Git & Push Private Repository

```powershell
git init
git status
# Confirm .env and backend/.env are NOT listed, and .env.example has ONLY placeholders
git add .
git commit -m "chore: initial Twiggy Genie release candidate"
# Add your private GitHub remote and push:
# git remote add origin https://github.com/<org>/<repo>.git
# git branch -M main
# git push -u origin main
```

---

## Stage 2 — Verify Supabase Database (Read-Only Check)

Do **NOT** run destructive commands. Confirm the existing Supabase project is at migration head `0004_secure_confirmation_fields` and contains `120` restaurants / `3,000` dishes:

```powershell
Set-Location backend
.\.venv\Scripts\alembic.exe current
# Expected: 0004_secure_confirmation_fields (head)
```

If deploying against a brand-new clean database in the future:
```powershell
alembic upgrade head
python scripts/import_dataset.py
```

---

## Stage 3 — Deploy Backend (Render Web Service — Docker, Starter+)

1. Create a **New Web Service** connected to the private repo.
2. Settings:
   - **Root Directory:** `backend`
   - **Runtime:** Docker (`backend/Dockerfile`)
   - **Instance Type:** Starter (always-on; avoid Free tier for live SSE/MCP)
   - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1`
   - **Health Check Path:** `/api/v1/health`
3. Set all required server-side environment variables from [`PHASE_11_ENVIRONMENT_CHECKLIST.md`](file:///c:/Users/user/Downloads/twiggy-genie/docs/PHASE_11_ENVIRONMENT_CHECKLIST.md) (initially set `CORS_ORIGINS=http://localhost:3000`, then update after Vercel assigns its URL).
4. Set `MCP_SERVER_URL=http://127.0.0.1:<PORT>/mcp` (matching Render's assigned `$PORT`, typically `10000` on Render — verify in Render dashboard or set `PORT=8000` explicitly so `http://127.0.0.1:8000/mcp` always matches).
5. Trigger deploy and verify `GET https://<backend-host>/api/v1/health` returns `200` with `status: "ok"`.

---

## Stage 4 — Deploy Frontend (Vercel)

1. Import the same private repository in Vercel.
2. Settings:
   - **Framework Preset:** Next.js
   - **Root Directory:** `frontend`
   - **Install Command:** `npm install` (uses `frontend/package-lock.json` and `overrides`)
   - **Build Command:** `npm run build`
3. Set **only**:
   - `NEXT_PUBLIC_API_BASE_URL=https://<backend-host>/api/v1`
4. Deploy and copy the assigned HTTPS origin `https://<app>.vercel.app`.

---

## Stage 5 — Finalize CORS & Execute Smoke Tests

1. Update backend `CORS_ORIGINS` to `https://<app>.vercel.app` (exact origin, no trailing slash) and let the backend service restart.
2. Execute every step in [`PHASE_11_SMOKE_TEST_PLAN.md`](file:///c:/Users/user/Downloads/twiggy-genie/docs/PHASE_11_SMOKE_TEST_PLAN.md).

---

## Stage 6 — Rollback Strategy

| Layer | Rollback Procedure | Data Safety |
|---|---|---|
| **Frontend (Vercel)** | Deployments → select previous healthy deployment → **Instant Rollback**. | Zero DB impact. |
| **Backend (Render)** | Events/Deploys → select previous healthy deploy → **Rollback to this deploy**. | Zero DB impact if schema unchanged. |
| **Database (Supabase)** | Do **not** blindly run `alembic downgrade` on live data. Take a Supabase backup/snapshot before any future migration; restore via Supabase Dashboard PITR/backup only if corruption occurs. | Preserves existing 120 restaurants, 3,000 dishes, and orders. |
| **Credential Incident** | Rotate affected key immediately in Supabase / Google AI Studio / DeepSeek, update env var on Render, trigger redeploy. | Invalidates leaked token/key immediately. |
