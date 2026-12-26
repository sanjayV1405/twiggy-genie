# PHASE 10 — FINAL POSTCSS DEPENDENCY SECURITY REVIEW

**Date:** 2026-12-26  
**Scope:** Targeted remediation and verification of PostCSS vulnerabilities reported by `npm audit` on `frontend/` while retaining **Next.js `15.5.31`**.  
**Status:** **RESOLVED — `npm audit` reports `0 vulnerabilities`.**

---

## 1. Exact Advisories Identified (Before Fix)

`npm audit` reported **2 vulnerabilities (1 moderate, 1 high)** originating from a single nested dependency: `node_modules/next/node_modules/postcss` (`postcss@8.4.31`), pinned directly by `next@15.5.31`.

| Advisory ID | Severity | Affected Range | Summary | Patched Requirement |
|---|---|---|---|---|
| `GHSA-qx2v-qp2m-jg93` | Moderate | `< 8.5.10` | XSS via unescaped `</style>` in CSS stringify output | `>= 8.5.10` |
| `GHSA-6g55-p6wh-862q` | High | `<= 8.5.11` | Arbitrary file read / information disclosure via `sourceMappingURL` in CSS comments | `>= 8.5.12` |
| `GHSA-r28c-9q8g-f849` | High | `<= 8.5.17` | Path traversal in previous source map auto-loading (`sourceMappingURL`) | `>= 8.5.18` |
| `GHSA-fxqj-rqcc-2cmp` | Moderate | `<= 8.5.22` | Incomplete fix for `GHSA-6g55-p6wh-862q` when `from` is unset | `>= 8.5.23` |

All four advisories are patched in **`postcss >= 8.5.23`**.

The npm audit auto-fix suggestion (`npm audit fix --force`) proposed upgrading to `next@16.5.3` (major breaking change) and was **NOT** run.

---

## 2. Vulnerable Dependency Path Analysis

### Before remediation (`npm ls postcss`)
- Root `postcss`: **`8.5.35`** (already patched; used by `autoprefixer@10.7.1` and `tailwindcss@3.4.19`).
- Nested `node_modules/next/node_modules/postcss`: **`8.4.31`** (vulnerable; pinned by `next@15.5.31`).

```text
twiggy-genie-frontend@0.2.0
+-- autoprefixer@10.7.1
| `-- postcss@8.5.35 deduped
+-- next@15.5.31
| `-- postcss@8.4.31   <-- vulnerable nested copy
+-- postcss@8.5.35
`-- tailwindcss@3.4.19
  `-- postcss@8.5.35 deduped
```

### After remediation (`npm ls postcss`)
Every dependency, including `next@15.5.31`, resolves to the patched root **`postcss@8.5.35`**.

```text
twiggy-genie-frontend@0.2.0 C:\Users\user\Downloads\twiggy-genie\frontend
+-- autoprefixer@10.7.1
| `-- postcss@8.5.35 deduped
+-- next@15.5.31 overridden
| `-- postcss@8.5.35 deduped
+-- postcss@8.5.35
`-- tailwindcss@3.4.19
  +-- postcss-import@15.1.0
  | `-- postcss@8.5.35 deduped
  +-- postcss-js@4.1.0
  | `-- postcss@8.5.35 deduped
  +-- postcss-load-config@6.0.1
  | `-- postcss@8.5.35 deduped
  +-- postcss-nested@6.2.0
  | `-- postcss@8.5.35 deduped
  `-- postcss@8.5.35 deduped
```

---

## 3. Targeted Change Applied

No upgrade to Next.js 16 and no `npm audit fix --force` was performed.

1. Added a minimal scoped override in [`frontend/package.json`](file:///c:/Users/user/Downloads/twiggy-genie/frontend/package.json):
   ```json
   "overrides": {
     "next": {
       "postcss": "$postcss"
     }
   }
   ```
   Using `$postcss` reuses the project's declared `postcss` (`^8.4.49`, resolved to `8.5.35`) rather than pinning a second version.

2. Removed the stale nested lockfile entry (`node_modules/next/node_modules/postcss`) from [`frontend/package-lock.json`](file:///c:/Users/user/Downloads/twiggy-genie/frontend/package-lock.json) and deleted `frontend/node_modules/next/node_modules/postcss`, because an initial `npm install` kept the already-locked `8.4.31` entry and flagged it as `invalid: postcss@8.4.31`.

3. Re-ran `npm install --no-audit --no-fund`, which reconciled cleanly with zero `ELSPROBLEMS` errors.

---

## 4. Verification Results

All commands were executed after the override and lockfile reconciliation:

| Check | Command | Exit Code | Result |
|---|---|---|---|
| Dependency tree | `npm ls postcss` (in `frontend/`) | `0` | All paths (including `next@15.5.31`) deduped to `postcss@8.5.35` |
| Security audit | `npm audit` (in `frontend/`) | `0` | `found 0 vulnerabilities` |
| Type check | `npm run typecheck` (`tsc --noEmit`) | `0` | Passed with 0 errors |
| Production build | `npm run build` (`next build`) | `0` | `✓ Compiled successfully in 5.0s`, 9/9 routes generated |
| Backend regression | `backend\.venv\Scripts\python.exe -m pytest -v backend/tests` | `0` | **`64 passed, 10 warnings in 15.33s`** |

### Production build route summary
- `/` (Static, 1.98 kB)
- `/_not-found` (Static, 995 B)
- `/cart` (Static, 3.93 kB)
- `/chat` (Static, 3.62 kB)
- `/checkout` (Static, 4.63 kB)
- `/orders/[id]` (Dynamic, 4.01 kB)
- `/profile` (Static, 4.19 kB)
- `/restaurants` (Static, 2.05 kB)
- `/restaurants/[id]` (Dynamic, 2.77 kB)
- Shared First Load JS: `103 kB`

---

## 5. Boundaries Preserved

- Retained **Next.js `15.5.31`** (no upgrade to Next.js 16).
- Did **not** run `npm audit fix --force`.
- Did **not** modify any frontend screens, components, or API client code.
- Did **not** modify backend business logic, database migrations (`0004_secure_confirmation_fields`), original dataset files, or the eight MCP tool contracts.
- No secrets, API keys, bearer tokens, or `.env` values were printed or modified.

---

## 6. Non-Blocking Observations / Remaining Notes

1. **Duplicate lockfile warning during `next build`:** Next.js warned about both `c:\Users\user\Downloads\twiggy-genie\package-lock.json` and `frontend\package-lock.json`. This does not affect security or build output, but setting `outputFileTracingRoot` in `next.config` or removing an unused root lockfile is recommended before deployment.
2. **Backend test deprecation warnings (10 warnings):** Pre-existing upstream deprecation warnings from FastAPI/Starlette/contextlib (`opentelemetry._logs`, `HTTP_422_UNPROCESSABLE_ENTITY`, `streamable_http_client`). All 64 tests pass.
3. **External DeepSeek fallback billing:** Unchanged from Pre-Phase 09 — DeepSeek API returns `HTTP 402` (`billing_required`, `retryable=False`). Needs account billing top-up externally if live fallback is required.
