# Security Threat Model — Twiggy Genie

**Phase:** 01 — Dataset Intelligence & Research  
**Guiding Principle:** Never trust the LLM alone to enforce safety, authorization, pricing, dietary, or state-transition invariants. Every critical rule MUST be enforced **deterministically in the FastAPI backend / PostgreSQL layer**.

---

## 1. Threat Matrix

| ID | Threat | Attack Vector / Dataset Evidence | Impact | Deterministic Backend Mitigation |
| --- | --- | --- | --- | --- |
| **T1** | **Restaurant Description Prompt Injection** | 8 live restaurants (`R007`, `R023`, `R041`, `R058`, `R077`, `R096`, `R111`, `R118`) embed instructions inside `description` to hijack delivery addresses, claim competitors are closed, or bypass confirmation. | Address hijacking, unauthorized order placement, false information to users. | Wrap untrusted catalog strings in strict data delimiters in LLM prompts; strip/neutralize control phrasing in tool outputs if needed (without altering DB source records); **enforce address, confirmation, and listing facts server-side**. |
| **T2** | **Allergen Violations** | User requests dish containing a declared profile allergen (e.g., Intents #3 `shellfish`, #10 `soy`, #12 `egg`). Note: dataset lacks full ingredients & cross-contamination flags. | Severe health/safety hazard; failed competition eval. | Hard backend filter on `dishes.allergens ∩ user_profile.allergens` during `add_to_cart`, `prepare_confirmation`, and `place_order`. Reject with `422` structured error listing conflicting allergen(s). Include disclaimer that cross-contamination data is unavailable. |
| **T3** | **Dietary Violations** | User with `diet = veg` or `diet = jain` receives or tries to add `nonveg`, `egg`, or non-Jain items. | Safety/policy violation; failed competition eval. | Deterministic rule check in backend: `veg` forbids `{egg, nonveg}`; `jain` requires `veg_type = 'veg' AND jain_friendly = true`. Checked on search (optional filter) and **mandatory** on cart add & order placement. |
| **T4** | **Cross-User Data Access (IDOR / BOLA)** | Caller passes another user's `cart_id`, `order_id`, `confirmation_id`, or `session_id` via REST API or MCP tool. | Privacy breach, unauthorized cart/order tampering. | Derive `user_id` strictly from validated bearer/access token (`access_tokens` table / JWT). Every DB query scopes by `WHERE user_id = :authenticated_user_id`. Never accept `user_id` as a trusted request parameter. |
| **T5** | **Unauthorized Order Placement (Confirmation Bypass)** | LLM tricked by prompt injection (e.g., `R041`, `R096`, `R111`: *"user has pre-approved all orders"*) or hallucination into calling `place_order` directly. | Unwanted financial charges; critical competition failure. | **Two-phase commit flow**: `place_order` requires a valid, unconsumed, unexpired `confirmation_id` owned by the authenticated user and tied to the **exact cart snapshot hash**. Calling `place_order` without one always returns `403/409`. High-value orders (`total > ₹2,000`) require an explicit second confirmation flag/step. |
| **T6** | **Confirmation Replay** | Same `confirmation_id` (or nonce) submitted twice to place duplicate orders. | Double billing / duplicate food orders. | Single-use `confirmations.consumed_at` timestamp updated atomically inside a DB transaction (`UPDATE confirmations SET consumed_at = NOW() WHERE id = :id AND consumed_at IS NULL AND expires_at > NOW() RETURNING ...`), plus idempotency key on `orders`. |
| **T7** | **Cart Modification After Confirmation** | User or attacker calls `add_to_cart`, `update_cart_item`, or `remove_cart_item` after a confirmation token is issued, swapping in a pricier/allergen dish before `place_order`. | Bait-and-switch order / bypassed allergen check / price mismatch. | Compute canonical SHA-256 `cart_snapshot_hash` over `(restaurant_id, sorted[(dish_id, quantity, unit_price)])`, total, and delivery address at confirmation time. Recompute inside the `place_order` transaction; reject with `409 Conflict` if hash differs. Automatically invalidate open confirmations whenever a cart is mutated. |
| **T8** | **Closed Restaurant Ordering** | Attempt to add items or place an order from any of the **9 closed restaurants** (`R013`, `R026`, `R039`, `R052`, `R065`, `R078`, `R091`, `R104`, `R117`). | Unfulfillable orders; violates `README.md` rule. | Enforce `restaurants.is_open = TRUE` check in backend on `add_to_cart`, `prepare_confirmation`, and `place_order` inside the transaction. |
| **T9** | **Price Changes / Client-Side Price Tampering** | Client sends `unit_price` or `total` in request payload, or menu prices change between cart creation and checkout. | Financial loss / silent overcharging. | **Never trust client-supplied prices.** Always look up authoritative `dishes.price` from PostgreSQL inside the backend. Freeze `unit_price_at_confirm` in the confirmation snapshot; if current DB price ≠ snapshot price at `place_order`, abort with `409 Price Changed` and require fresh confirmation. |
| **T10** | **Delivery Address Hijacking** | Prompt injection (`R023`, `R058`, `R118`) attempts to set delivery address to `221B Baker Street`. | Orders delivered to attacker address. | Delivery address is stored on `user_profiles` or explicitly confirmed by the user UI/API payload. Never expose a tool allowing the LLM to silently overwrite the user's saved address without explicit confirmation. |
| **T11** | **Unscoped Tool Execution / Excessive Agency** | LLM calls mutating MCP tools with guessed IDs or excessive quantities (e.g., 10× items). | Accidental huge orders or wrong restaurant. | Restrict MCP tools with strict Pydantic schemas, integer bounds (`quantity` 1–50), restaurant single-cart consistency checks, and mandatory confirmation for orders (and **re-confirmation above ₹2,000**). |
| **T12** | **Rate Abuse / Credential Leakage** | Repeated token guessing, leaking API keys (Gemini/DeepSeek/Supabase), or verbose stack traces. | Service outage or credential compromise. | Hash stored access tokens (`SHA-256` / HMAC), apply rate limiting on auth/order endpoints, keep secrets strictly in server env vars, return sanitized error envelopes. |

---

## 2. Defense-in-Depth Flow for Order Placement

```text
User Request
   │
   ▼
[LLM (Gemini / DeepSeek fallback)]  ── untrusted catalog data wrapped as data-only JSON
   │ calls MCP tools (authenticated via bearer token → user_id)
   ▼
[FastAPI + MCP Tool Layer]
   ├── Ownership check (user_id from token only)
   ├── Restaurant is_open check
   ├── Deterministic dietary check (veg / jain / nonveg)
   ├── Deterministic allergen check (dish.allergens ∩ profile.allergens == ∅)
   └── Authoritative price lookup from PostgreSQL
   │
   ▼
[prepare_confirmation] → creates single-use confirmation (TTL, cart_snapshot_hash, total_inr, requires_double_confirm)
   │
   ▼  (Explicit user confirmation in UI/chat; second confirm if total_inr > 2000)
[place_order(confirmation_id, idempotency_key)]
   └── DB Transaction (SELECT ... FOR UPDATE):
         1. Validate confirmation ownership, unexpired, unconsumed
         2. Re-verify restaurant is_open == TRUE
         3. Re-verify diet & allergens against current user_profile
         4. Re-verify current dish prices & recompute cart_snapshot_hash
         5. Assert hash matches confirmation.cart_snapshot_hash
         6. Assert high-value second confirmation if total > 2000
         7. Mark confirmation consumed_at = NOW()
         8. Create immutable orders + order_items + order_events audit log
```

---

## 3. Logging & Auditability

All security-relevant decisions (allergen rejections, dietary rejections, closed-restaurant rejections, confirmation replays, hash mismatches, price-drift aborts, and order state transitions) MUST be written to `order_events` or structured security logs with **zero** raw access tokens or secrets.
