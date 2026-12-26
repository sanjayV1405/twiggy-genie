# Phase 06 Secure Order Confirmation — Twiggy Genie

**Date:** 2026-12-26  
**Migration:** [`0004_secure_confirmation_fields.py`](../backend/migrations/versions/0004_secure_confirmation_fields.py) (`head` on Supabase PostgreSQL)  
**Core Service:** [`confirmation_service.py`](../backend/app/services/confirmation_service.py)  
**Scope:** Snapshot-bound, expiring, single-use confirmation lifecycle with double confirmation strictly above ₹2,000, atomic order placement (`POST /api/v1/orders`), and full Phase 5 safety revalidation. **No MCP server/tools, AI agents, LLM integrations, or chat frontend implemented.**

---

## 1. Confirmation State Machine

- **Orders ≤ ₹2,000 (including exactly ₹2,000):**
  `issued` → `POST /confirm` → `ready_to_place` (`count=1`) → `POST /api/v1/orders` → `consumed`
- **Orders strictly > ₹2,000 (e.g., ₹2,001):**
  `issued` → `POST /confirm` → `first_confirmed` (`count=1`) → `POST /confirm-second` → `ready_to_place` (`count=2`) → `POST /api/v1/orders` → `consumed`
- Terminal invalid states: `expired`, `invalidated`, `consumed`.

Repeating `/confirm` cannot satisfy the second step. First confirmation alone cannot place a high-value order.

---

## 2. Canonical Snapshot Hashing

`compute_cart_snapshot_hash()` serializes with `sort_keys=True, separators=(",", ":")` and computes `SHA-256` over:
- `currency` (`"INR"`), `user_id`, `cart_id`, `cart_version`, `restaurant_id`, `delivery_address`
- Sorted `items` (`dish_id`, `quantity`, DB `unit_price_inr`, `line_total_inr`)
- `subtotal_inr`, `total_inr` (exact integer INR, no floats)
- `profile_constraints` (`diet`, sorted canonical `allergens`, `budget_inr`)
- `safety_allowed`

Any change to cart contents, quantities, DB prices, cart version, or relevant profile preferences changes the hash and **invalidates** the confirmation. Cart mutations (`add`/`update`/`remove`) also proactively invalidate open confirmations in the DB.

---

## 3. API Contracts (All Bearer-Auth Required)

| Method | Path | Behavior |
| --- | --- | --- |
| `POST` | `/api/v1/confirmations` | Issues confirmation from validated active cart; returns `confirmation_id` & raw `confirmation_secret` **once**. |
| `GET` | `/api/v1/confirmations/{id}` | Returns safe status (**never** exposes `confirmation_secret` or `secret_hash`). |
| `POST` | `/api/v1/confirmations/{id}/confirm` | First explicit confirmation (revalidates expiry, ownership, snapshot, safety). |
| `POST` | `/api/v1/confirmations/{id}/confirm-second` | Second distinct confirmation for orders **> ₹2,000**. |
| `POST` | `/api/v1/orders` | Requires `confirmation_id` + `confirmation_secret`. Rejects `confirmed=true` or client prices (`extra="forbid"`). Atomically consumes confirmation once and creates placed order + item snapshots + audit event. |

---

## 4. Single-Use, Expiry & Transaction Strategy

- Confirmation secrets are 32-byte `secrets.token_urlsafe(32)`; only `SHA-256(secret)` is persisted in `confirmations.secret_hash` (unique). Raw secret is never logged.
- Default TTL: **300 seconds** (`DEFAULT_CONFIRMATION_TTL_SECONDS = 300`).
- Atomic consumption uses a conditional `UPDATE confirmations SET status='consumed', consumed_at=:now WHERE id=:id AND user_id=:uid AND status='ready_to_place' AND consumed_at IS NULL AND invalidated_at IS NULL` and asserts `rowcount == 1`.
- Order creation, `OrderItem` snapshots, `confirmation.order_id` linkage, `cart.status = 'checked_out'`, and `OrderEvent` logging execute inside **one database transaction**; any failure rolls back completely so a confirmation is never left consumed without a corresponding order.
