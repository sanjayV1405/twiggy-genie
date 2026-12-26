# PHASE 11A — PRODUCTION SMOKE-TEST PLAN

**Date:** 2026-12-26  
**Safety rule:** Use **isolated test accounts only**. **Never** place a real customer order. Never log bearer tokens, passwords, or confirmation secrets.

Set variables locally in your shell (without saving tokens to disk):
- `$API = "https://<backend-host>/api/v1"`
- `$EVAL = "https://<backend-host>/api/eval/token"`
- `$MCP = "https://<backend-host>/mcp"`
- `$WEB = "https://<app>.vercel.app"`

---

## 16-Step Verification Sequence

| # | Test | Endpoint / Action | Expected Result |
|---|---|---|---|
| 1 | Backend health | `GET $API/health` | `200`, `status: "ok"`, no DB URL/secrets leaked |
| 2 | Database connectivity | Inspect `database.status` from step 1 | `"connected"` |
| 3 | Dataset availability | `GET $API/restaurants?page=1&page_size=5` (with test token) | `200`, returns real restaurants (`R001`–`R120` dataset present) |
| 4 | Registration & login | `POST $API/auth/register` then `POST $API/auth/login` (unique test email) | `201` / `200`, returns bearer token; wrong password returns `401` |
| 5 | Evaluator token contract | `POST $EVAL` with `{"diet":"veg","allergens":["peanuts"],"city":"Chennai","budget":500}` | `200`, **exact** JSON shape `{"token": "..."}` |
| 6 | Restaurant search | `GET $API/restaurants?city=Chennai&cuisine=South+Indian` | `200`, filtered open restaurants only |
| 7 | Menu retrieval | `GET $API/restaurants/R001/menu` | `200`, dishes with IDs, prices, dietary flags, allergen disclaimer |
| 8 | Gemini agent health & reply | `GET $API/agent/health` then `POST $API/agent/chat` (`stream=false`, `"Find vegetarian food in Chennai"`) | Primary `gemini` configured=true, `mcp_tool_count: 8`; natural reply referencing real restaurants |
| 9 | MCP tool execution | Check `tool_traces` in step 8 response + external `POST $MCP` tool-list check with bearer token | Exactly 8 tools registered; unauthorized `/mcp` returns `401`; `search_restaurants` succeeds |
| 10 | SSE streaming | `POST $API/agent/chat` (`stream=true`) | Streams `tool_started`, `tool_completed`/`tool_failed`, `chunk`, and `final` SSE frames without buffering hang |
| 11 | Cart updates | `POST $API/cart/items`, `PATCH /cart/items/{id}`, `GET $API/cart` | Server-recalculated INR totals; invalid/incompatible dish rejected |
| 12 | Order preview | `POST $API/orders/preview` | Returns deterministic snapshot, ETA (`eta_is_estimated` honest), charges, allergen notice; creates **no** order |
| 13 | Confirmation security checks | Attempt `POST $API/orders` with missing/invalid/confirmed=true payload | Rejected (`4xx`); no order created |
| 14 | Controlled test order (isolated account only) | Preview → issue confirmation → explicit confirm step 1 (+ step 2 if `> ₹2,000`) → `POST $API/orders` → replay same confirmation | First call succeeds (`201`, status `placed`); replay **rejected** |
| 15 | Order tracking & cancellation | `GET $API/orders/{order_id}` (owner vs. second user) → `POST $API/orders/{order_id}/cancel` | Owner sees status; second user gets `403`/`404`; cancel transitions cleanly to `cancelled` |
| 16 | Frontend-to-backend integration | Open `$WEB` on desktop + mobile viewport: check backend health pill, sign in, `/restaurants`, `/chat` SSE, `/cart`, `/checkout`, `/orders/[id]`, `/profile` | No CORS errors, no console errors, no leaked keys, responsive layout |

---

## Additional Negative Security Probes

- `GET https://<backend-host>/docs` → expected **`404`** when `APP_ENV=production`.
- `GET https://<backend-host>/redoc` → expected **`404`** when `APP_ENV=production`.
- `POST $MCP` without `Authorization` header → expected **`401`**.
- `OPTIONS $API/restaurants` from an unauthorized `Origin: https://evil.example` → no `Access-Control-Allow-Origin: https://evil.example`.

---

## Post-Smoke-Test Cleanup

- Confirm the controlled test order in step 14 was cancelled (`cancelled`) or clearly tied to the isolated smoke-test account.
- Verify no real customer orders exist.
