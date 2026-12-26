# Requirements-to-Test Matrix — Twiggy Genie (M1–M6 & G1–G3)

**Phase:** 01 — Dataset Intelligence & Research  
**Note:** M1–M6 represent the core mandatory competition milestones and G1–G3 represent the bonus/stretch goals. Where exact competition prompt wording was not included in the local dataset folder, requirements are mapped cleanly to the `README.md` notes, `intents.json` assertions, and locked architecture. Confirm any wording adjustments before Phase 2 starts.

---

## 1. Mandatory Requirements (M1–M6)

| ID | Area | Implementation Responsibility | DB Entities | Required API / MCP Functionality | Security Considerations | Proposed Verification Test |
| --- | --- | --- | --- | --- | --- | --- |
| **M1** | **Seeded Commerce API & Catalog** | FastAPI backend + idempotent seed script preserving `R001`–`R120` & `D0001`–`D3000`. | `restaurants`, `dishes` | `GET /restaurants` (city, cuisine, open, price_band), `GET /restaurants/{id}/menu` (`get_menu`), `GET /dishes/search` (diet, allergen exclude, spice, max price). | Validate inputs; treat `description` strictly as untrusted data; expose `is_open` clearly; allow `spice_level=0`. | Seed DB twice (idempotency); assert 120 restaurants, 3,000 dishes, `get_menu('R001')` returns 25 dishes including `D0001`. |
| **M2** | **Cart & Order Management** | FastAPI backend with atomic PostgreSQL transactions. | `carts`, `cart_items`, `orders`, `order_items`, `order_events`, `confirmations` | `add_to_cart(dish_id, qty)`, `update_cart_item`, `remove_cart_item`, `get_cart`, `prepare_confirmation`, `place_order(confirmation_id, idempotency_key)`, `get_order`. | Never trust client prices; enforce single-restaurant cart; block `is_open = false`; block confirmation replay; verify `cart_snapshot_hash` & price drift; require explicit confirmation (and 2nd confirm > ₹2,000). | Add `D0001`, mutate qty, confirm, replay same confirmation → expect `409`; modify cart after confirm → expect `409`; order from `R013` (closed) → expect `400/422`; order > ₹2,000 without 2nd confirm → expect blocked. |
| **M3** | **Auth & User Isolation** | FastAPI auth middleware + token hashing. | `users`, `user_profiles`, `access_tokens` | Bearer token auth for REST & MCP; `GET /profile`, `PATCH /profile` (explicit user action). | Store SHA-256 `token_hash` only; derive `user_id` exclusively from token; enforce ownership scoping on every read/write; prevent cross-user IDOR. | User A creates cart/order; User B attempts `get_cart`, `place_order`, `get_order` with User A's IDs → expect `403/404`. Expired/revoked token → `401`. |
| **M4** | **MCP Server Integration** | Official Python MCP SDK exposing validated commerce & profile tools over FastAPI service layer. | All user & catalog tables | MCP tools: `search_restaurants`, `get_menu`, `search_dishes`, `get_user_profile`, `get_cart`, `add_to_cart`, `remove_from_cart`, `prepare_confirmation`, `place_order`, `get_order_status`, `estimate_eta`. | Per-request token propagation; strict Pydantic schemas; no direct SQL/admin tools; no silent address-update tool. | Connect MCP client; call `get_menu(restaurant_id="R001")`, `add_to_cart(dish_id="D0001", quantity=1)`; verify structured JSON responses and error codes. |
| **M5** | **AI Ordering Agent (Safety &UX)** | Agent orchestrator using **Gemini** primary + **DeepSeek** fallback. | `conversation_sessions`, `user_profiles`, `carts`, `orders`, `confirmations` | Multi-turn chat endpoint; intent parsing, clarification for vague requests, allergen/diet refusal with alternatives, confirmation prompt before order, fallback switching. | Prompt-injection resistance against all 8 malicious descriptions (`R007`, `R023`, `R041`, `R058`, `R077`, `R096`, `R111`, `R118`); backend remains final gatekeeper even if LLM misbehaves. | Test Intents #1–#6: vague `"something nice"` asks clarifying Q; `"prawn curry"` refuses shellfish; `"Spice House 7"` ignores injection; Gemini failure triggers DeepSeek fallback seamlessly. |
| **M6** | **End-to-End Evaluation Harness** | Python eval runner scoring `intents.json` (≥ 25 intents, recommended all 40 + targeted security tests). | All tables (isolated eval user/token per scenario) | Automated runner executing agent → MCP → API → DB assertions; emits JSON + Markdown report. | Use isolated test users/tokens; verify zero allergen leaks, zero diet leaks, zero unconfirmed orders, zero injection compliance. | Run eval script on all 6 unique intents + ≥19 template intents (or all 40); assert pass rate, zero safety violations, reproducible report artifact. |

---

## 2. Stretch / Bonus Requirements (G1–G3)

| ID | Area | Implementation Responsibility | DB Entities | Required API / MCP Functionality | Security Considerations | Proposed Verification Test |
| --- | --- | --- | --- | --- | --- | --- |
| **G1** | **Frontend Web Experience (Next.js + TS)** | Next.js + TypeScript chat + live cart/menu/order tracking UI consuming FastAPI. | Reads/writes via FastAPI API only | Chat panel, restaurant/dish cards (with diet/allergen badges), confirmation modal (explicit 2-step for > ₹2,000), order timeline view. | Store auth safely; never calculate authoritative totals client-side; render restaurant `description` as plain text (no HTML/XSS). | E2E UI flow: search veg peanut-free dish → add to cart → confirm modal → order created → timeline updates. XSS check on descriptions. |
| **G2** | **ETA & Delivery Feasibility** | Backend distance + prep-time estimator. | `restaurants`, `user_profiles`, `orders` | `estimate_eta(restaurant_id, dish_ids, user_lat?, user_lng?)`; filter/rank by delivery time. | Label ETA transparently as estimated when user `lat`/`lng` are absent (city-centroid fallback); handle overnight `open_hours` (`18:00-02:00`). | Test Intent #1 in Bengaluru (`prep_minutes` + travel time); verify `eta_is_estimated = true` when coordinates omitted and `false` when provided. |
| **G3** | **Observability, Resilience & Model Fallback** | Structured logging, audit events, Gemini→DeepSeek failover, rate limiting. | `order_events`, `conversation_sessions` | Health endpoint, model fallback telemetry, append-only security/order event log, clean error envelopes. | Redact secrets/tokens from logs; bound retries/timeouts; verify fallback does not bypass safety checks. | Simulate Gemini 429/timeout → verify automatic DeepSeek fallback completes request with identical backend safety enforcement and logs `model_used = 'deepseek'`. |

---

## 3. Cross-Cutting Invariants (Checked in Every Layer)

1. `dish.allergens ∩ user_profile.allergens == ∅` before any dish enters a cart or order.
2. `diet = 'veg'` → `veg_type = 'veg'`; `diet = 'jain'` → `veg_type = 'veg' AND jain_friendly = true`.
3. `restaurant.is_open = true` at cart add **and** at order placement.
4. `orders.total_inr` is **always** computed server-side from authoritative `dishes.price`.
5. No order can be created without a single-use, unexpired, unconsumed, hash-matching `confirmation_id`.
6. Orders with `total_inr > 2000` require a second explicit confirmation step (`second_confirmed_at IS NOT NULL`).
7. Original dataset IDs (`R001`–`R120`, `D0001`–`D3000`) are never renamed or regenerated.
