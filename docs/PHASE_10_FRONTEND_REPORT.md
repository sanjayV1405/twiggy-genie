# Phase 10 Frontend Implementation Report — Twiggy Genie

**Date:** 2026-12-26  
**Stack:** Next.js 15 App Router, TypeScript (`strict: true`), Tailwind CSS 3.4, native `fetch` + real SSE (`ReadableStream`).  
**Backend preservation:** Zero changes to backend logic, database migrations (`0004_secure_confirmation_fields`), dataset files, or the 8 MCP tools.

---

## 1. All Eight Implemented Screens

| # | Route | Screen | Backend Integration |
| ---: | --- | --- | --- |
| 1 | `/` | Landing / Home | `GET /api/v1/health` (live status card) |
| 2 | `/chat` | AI Genie Chat | `POST /api/v1/agent/chat` (`stream: true` real SSE events: `tool_started`, `tool_completed`, `tool_failed`, `chunk`, `final`) |
| 3 | `/restaurants` | Restaurant Discovery | `GET /api/v1/restaurants` (city, cuisine, diet, min rating, pagination) |
| 4 | `/restaurants/[id]` | Restaurant Details & Menu | `GET /api/v1/restaurants/{id}/menu` (diet, max price, allergen exclusion, XSS-safe plain-text `description`, allergen disclaimer) |
| 5 | `/cart` | Cart | `GET /api/v1/cart`, `PATCH/DELETE /api/v1/cart/items/{dish_id}` |
| 6 | `/checkout` | Order Preview & Secure Confirmation | `POST /api/v1/orders/preview`, `POST /api/v1/confirmations`, `/confirm`, `/confirm-second` (strict **₹2,000 boundary**), `POST /api/v1/orders` |
| 7 | `/orders/[id]` | Live Order Tracking | `GET /api/v1/orders/{id}` (10s polling; real 5-state timeline + `events` audit trail; `POST /cancel` when eligible) |
| 8 | `/profile` | User Profile & Preferences | `POST /api/v1/auth/login`, `/register`, `GET/PATCH /api/v1/profile`, `GET /api/v1/orders` |

## 2. Visual Assets Note

- The built-in `image-generator` subagent returned `HTTP 503 UNAVAILABLE` (no server capacity on `gemini-nano-banana-3`) for the 3 requested image generations.
- Rather than using broken images or static reference collages, the UI uses bespoke, lightweight **CSS/SVG liquid-glass visuals** (`GenieMascotArt` and `CuisineVisualBanner` in `frontend/src/components/ui/Visuals.tsx`). Custom PNG photography can be added to `frontend/public/images/` later without changing any layout or API code.

## 3. Security & Honesty Verification

- Zero backend secrets (`GEMINI_API_KEY`, `DEEPSEEK_API_KEY`, `SUPABASE_SERVICE_ROLE_KEY`) in frontend code.
- Confirmation secrets live strictly in React component state during checkout (never logged or written to `localStorage`).
- Restaurant `description` rendered strictly as plain text (immune to HTML/XSS injection).
- Zero fabricated delivery fees, fake orders, or simulated GPS movement.
- `prefers-reduced-motion` respected globally in `globals.css`.

## 4. Remaining Deployment Work

1. **Upgrade `next` before public deployment:** `npm install` flagged `next@15.1.6` for `CVE-2025-66478`. Upgrade to a patched Next.js 15.x release prior to production hosting.
2. **Environment setup:** Configure `NEXT_PUBLIC_API_BASE_URL` in `frontend/.env.local` (or Vercel project env vars) pointing to the deployed FastAPI backend, and ensure the backend `CORS_ORIGINS` includes the frontend origin.
3. **Optional visual polish:** Replace SVG/gradient cuisine banners with editorial PNG photography in `frontend/public/images/` once image generation capacity is available.
4. **Live DeepSeek fallback:** Top up DeepSeek account billing if you want secondary fallback active during live demos.
