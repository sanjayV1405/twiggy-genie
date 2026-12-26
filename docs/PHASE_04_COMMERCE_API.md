# Phase 04 Commerce API — Twiggy Genie (M2)

**Date:** 2026-12-25  
**Base Prefix:** `/api/v1` (existing `POST /api/eval/token` contract unchanged)  
**Scope:** Restaurant search/detail/menu, single-active-cart operations, deterministic order preview, order lifecycle foundations, and honest delivery ETA estimation. **No MCP server/tools, AI agents, LLM calls, final confirmation-ID mechanism, or chat frontend implemented.**

---

## 1. Schema Change & Migration

- **Migration:** [`backend/migrations/versions/0003_order_lifecycle_status.py`](../backend/migrations/versions/0003_order_lifecycle_status.py)
- **Supabase revision:** `0003_order_lifecycle_status (head)`
- **Change:** Updated `orders.ck_orders_status_valid` and column default to match the Phase 4 lifecycle states:
  - `placed` (default) → `accepted` → `preparing` → `out_for_delivery` → `delivered`
  - `cancelled` permitted only from `placed` or `accepted`
- **Security preserved:** `orders.confirmation_id` remains `NOT NULL UNIQUE FK → confirmations.id` so no unconfirmed order can ever be written.

---

## 2. API Endpoints

### Restaurants & Menus (Public Read)
| Method | Path | Query Filters | Notes |
| --- | --- | --- | --- |
| `GET` | `/api/v1/restaurants` | `city`, `cuisine`, `veg_only`, `min_price_band`, `max_price_band`, `min_rating`, `max_eta_minutes`, `include_closed` (`false`), `customer_lat`, `customer_lng`, `page`, `page_size` | Excludes closed restaurants by default. Paginated. |
| `GET` | `/api/v1/restaurants/{restaurant_id}` | `customer_lat`, `customer_lng` | Uses preserved source ID (`R001`–`R120`). `404` if not found. |
| `GET` | `/api/v1/restaurants/{restaurant_id}/menu` | `veg_type`, `jain_only`, `max_price`, `min_spice`, `max_spice`, `exclude_allergens` (comma-sep), `customer_lat`, `customer_lng` | Preserves duplicate dish names with distinct `id`s (`D0001`–`D3000`). Includes honest allergen disclaimer. |

### Cart (Bearer Auth Required; Single Active Cart per User)
| Method | Path | Body | Notes |
| --- | --- | --- | --- |
| `GET` | `/api/v1/cart` | — | Returns authenticated user's active cart (empty object if none). |
| `POST` | `/api/v1/cart/items` | `{"dish_id": "D0001", "quantity": 2}` | `extra="forbid"` rejects client prices/user IDs. Blocks closed restaurants & mixed-restaurant carts (`409`). |
| `PATCH` | `/api/v1/cart/items/{dish_id}` | `{"quantity": 3}` | Bounded `1..50`; recalculates authoritative price from DB; bumps `carts.version`. |
| `DELETE` | `/api/v1/cart/items/{dish_id}` | — | Removes dish; marks cart `abandoned` if empty. |

### Order Preview & Lifecycle (Bearer Auth Required)
| Method | Path | Body | Notes |
| --- | --- | --- | --- |
| `POST` | `/api/v1/orders/preview` | `{"delivery_address"?, "customer_lat"?, "customer_lng"?}` | Read-only deterministic validation. Checks restaurant open status, dietary compatibility, allergen conflicts, price drift, ETA, and budget warning. Never creates an order or removes invalid items. |
| `GET` | `/api/v1/orders` | — | Lists authenticated user's own orders. |
| `GET` | `/api/v1/orders/{order_id}` | — | Returns order + immutable item snapshots + event audit trail (`404` for other users). |
| `POST` | `/api/v1/orders/{order_id}/cancel` | `{"reason"?}` | Allowed only in `placed` or `accepted` (`409` otherwise). |
| `PATCH` | `/api/v1/orders/{order_id}/status` | `{"status", "note"?}` | Enforces strict transition matrix (`409` on invalid jump or terminal state). |

---

## 3. Order Lifecycle State Machine

```text
placed ──► accepted ──► preparing ──► out_for_delivery ──► delivered (terminal)
   │           │
   └───────────┴──► cancelled (terminal)
```

Every transition appends an audit record to `order_events`.

---

## 4. Honest Delivery ETA Assumptions

- Formula: `total_eta_minutes = prep_minutes + travel_minutes + buffer_minutes`
- Configurable constants in [`eta_service.py`](../backend/app/services/eta_service.py):
  - `DEFAULT_AVG_SPEED_KMH = 22.0`
  - `DEFAULT_HANDOFF_BUFFER_MINUTES = 5`
  - Minimum travel time: `5` minutes (when coordinates supplied).
- **Coordinate source:**
  - Both `customer_lat` & `customer_lng` provided → `eta_is_estimated = false` (`coordinate_source = "customer_coordinates"`).
  - Missing customer coordinates → documented city-centre fallback for Bengaluru, Chennai, Delhi, Hyderabad, Mumbai, Pune → **`eta_is_estimated = true`** (`coordinate_source = "city_centre_fallback"`).

---

## 5. Known Limitations & Deferred Work

- **Secure order placement (`POST /api/v1/orders`):** Intentionally deferred to the dedicated secure order-confirmation phase so confirmation IDs, snapshot hashes, and double-confirmation (> ₹2,000) are built properly without weak shortcuts.
- **Dishes have no `description` column** in the source dataset — none was invented.
- **Allergen cross-contamination & full ingredient lists** are not present in the dataset; menu & preview responses carry explicit safety disclaimers.
