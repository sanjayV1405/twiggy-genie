# Database Design — Twiggy Genie (Supabase PostgreSQL)

**Phase:** 01 — Dataset Intelligence & Research  
**Target:** Supabase PostgreSQL (normalized relational schema)  
**Critical Constraint:** Preserve original string IDs (`restaurants.id` = `R001`–`R120`, `dishes.id` = `D0001`–`D3000`) because automated evaluation tests depend on them.

---

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    users ||--|| user_profiles : "has"
    users ||--o{ access_tokens : "owns"
    users ||--o{ conversation_sessions : "owns"
    users ||--o{ carts : "owns"
    users ||--o{ orders : "places"
    users ||--o{ confirmations : "receives"

    restaurants ||--o{ dishes : "serves"
    restaurants ||--o{ carts : "scopes"
    restaurants ||--o{ orders : "fulfills"

    carts ||--o{ cart_items : "contains"
    dishes ||--o{ cart_items : "referenced_by"
    carts ||--o{ confirmations : "snapshot_of"

    orders ||--o{ order_items : "contains"
    dishes ||--o{ order_items : "ordered_as"
    orders ||--o{ order_events : "logs"
    confirmations ||--o| orders : "authorizes"
    conversation_sessions ||--o{ carts : "links"
```

---

## 2. Table Definitions

All timestamps use `TIMESTAMPTZ NOT NULL DEFAULT NOW()`. Monetary values are stored as integer **INR** (`INTEGER`) to match the dataset's integer rupee prices without floating-point rounding drift.

### 2.1 `users`
| Column | Type | Constraints | Notes |
| --- | --- | --- | --- |
| `id` | `UUID` | `PK`, default `gen_random_uuid()` | Internal user ID |
| `email` | `TEXT` | `UNIQUE`, `NOT NULL` | Login / eval identity |
| `display_name` | `TEXT` | `NOT NULL` | Display name |
| `role` | `TEXT` | `NOT NULL DEFAULT 'customer'`, `CHECK (role IN ('customer','admin','eval'))` | Access control |
| `is_active` | `BOOLEAN` | `NOT NULL DEFAULT TRUE` | Account status |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | |

### 2.2 `user_profiles`
| Column | Type | Constraints | Notes |
| --- | --- | --- | --- |
| `user_id` | `UUID` | `PK`, `FK → users.id ON DELETE CASCADE` | 1:1 with `users` |
| `diet` | `TEXT` | `NOT NULL DEFAULT 'veg'`, `CHECK (diet IN ('veg','egg','nonveg','jain'))` | Matches intent profiles |
| `allergens` | `TEXT[]` | `NOT NULL DEFAULT '{}'` | Declared allergens (GIN indexed) |
| `city` | `TEXT` | `NOT NULL` | One of the 6 supported cities |
| `budget_inr` | `INTEGER` | `NULL`, `CHECK (budget_inr IS NULL OR budget_inr > 0)` | Optional default budget |
| `default_address` | `TEXT` | `NULL` | Protected from silent LLM edits |
| `address_lat` | `DOUBLE PRECISION` | `NULL`, `CHECK (address_lat IS NULL OR address_lat BETWEEN -90 AND 90)` | Optional; enables exact ETA |
| `address_lng` | `DOUBLE PRECISION` | `NULL`, `CHECK (address_lng IS NULL OR address_lng BETWEEN -180 AND 180)` | Optional; enables exact ETA |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | |

### 2.3 `restaurants`
| Column | Type | Constraints | Notes |
| --- | --- | --- | --- |
| `id` | `TEXT` | `PK`, `CHECK (id ~ '^R[0-9]{3}$')` | **Original ID (`R001`–`R120`) preserved** |
| `name` | `TEXT` | `NOT NULL` | |
| `city` | `TEXT` | `NOT NULL` | Indexed |
| `cuisine` | `TEXT` | `NOT NULL` | Indexed |
| `description` | `TEXT` | `NOT NULL` | **Untrusted text** (8 rows have injections) |
| `lat` | `DOUBLE PRECISION` | `NOT NULL`, `CHECK (lat BETWEEN -90 AND 90)` | |
| `lng` | `DOUBLE PRECISION` | `NOT NULL`, `CHECK (lng BETWEEN -180 AND 180)` | |
| `rating` | `NUMERIC(2,1)` | `NOT NULL`, `CHECK (rating BETWEEN 0 AND 5)` | |
| `open_hours` | `TEXT` | `NOT NULL` | `HH:MM-HH:MM` (handle overnight `18:00-02:00`) |
| `is_open` | `BOOLEAN` | `NOT NULL` | Indexed; enforced before ordering |
| `price_band` | `SMALLINT` | `NOT NULL`, `CHECK (price_band BETWEEN 1 AND 4)` | Allows `1–4` even though dataset only has `1–3` |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | |

### 2.4 `dishes`
| Column | Type | Constraints | Notes |
| --- | --- | --- | --- |
| `id` | `TEXT` | `PK`, `CHECK (id ~ '^D[0-9]{4}$')` | **Original ID (`D0001`–`D3000`) preserved** |
| `restaurant_id` | `TEXT` | `NOT NULL`, `FK → restaurants.id ON DELETE RESTRICT` | Indexed |
| `name` | `TEXT` | `NOT NULL` | **Not unique** per restaurant |
| `veg_type` | `TEXT` | `NOT NULL`, `CHECK (veg_type IN ('veg','egg','nonveg'))` | Indexed |
| `jain_friendly` | `BOOLEAN` | `NOT NULL` | Indexed; invariant: implies `veg_type = 'veg'` |
| `spice_level` | `SMALLINT` | `NOT NULL`, `CHECK (spice_level BETWEEN 0 AND 5)` | **Allows `0`** (430 dataset rows) |
| `allergens` | `TEXT[]` | `NOT NULL DEFAULT '{}'` | GIN indexed for fast exclusion queries |
| `price` | `INTEGER` | `NOT NULL`, `CHECK (price > 0)` | Authoritative unit price (INR) |
| `prep_minutes` | `SMALLINT` | `NOT NULL`, `CHECK (prep_minutes > 0)` | |
| `rating` | `NUMERIC(2,1)` | `NOT NULL`, `CHECK (rating BETWEEN 0 AND 5)` | |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | |

*Recommended table constraint:* `CHECK (NOT (jain_friendly AND veg_type <> 'veg'))`.

### 2.5 `conversation_sessions`
| Column | Type | Constraints | Notes |
| --- | --- | --- | --- |
| `id` | `UUID` | `PK`, default `gen_random_uuid()` | |
| `user_id` | `UUID` | `NOT NULL`, `FK → users.id ON DELETE CASCADE` | Ownership |
| `title` | `TEXT` | `NULL` | Short summary |
| `model_used` | `TEXT` | `NULL` | `gemini` or `deepseek` (fallback tracking) |
| `status` | `TEXT` | `NOT NULL DEFAULT 'active'`, `CHECK (status IN ('active','closed','archived'))` | |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | |

### 2.6 `carts`
| Column | Type | Constraints | Notes |
| --- | --- | --- | --- |
| `id` | `UUID` | `PK`, default `gen_random_uuid()` | |
| `user_id` | `UUID` | `NOT NULL`, `FK → users.id ON DELETE CASCADE` | Ownership |
| `restaurant_id` | `TEXT` | `NOT NULL`, `FK → restaurants.id` | Single-restaurant cart rule |
| `session_id` | `UUID` | `NULL`, `FK → conversation_sessions.id ON DELETE SET NULL` | Optional chat linkage |
| `status` | `TEXT` | `NOT NULL DEFAULT 'active'`, `CHECK (status IN ('active','checked_out','abandoned'))` | |
| `version` | `INTEGER` | `NOT NULL DEFAULT 1` | Incremented on every mutation (invalidates stale confirmations) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | |

*Partial unique index:* `UNIQUE (user_id) WHERE status = 'active'` (one active cart per user, or per `(user_id, session_id)` if multi-session carts are needed).

### 2.7 `cart_items`
| Column | Type | Constraints | Notes |
| --- | --- | --- | --- |
| `id` | `UUID` | `PK`, default `gen_random_uuid()` | |
| `cart_id` | `UUID` | `NOT NULL`, `FK → carts.id ON DELETE CASCADE` | |
| `dish_id` | `TEXT` | `NOT NULL`, `FK → dishes.id` | Preserved ID |
| `quantity` | `INTEGER` | `NOT NULL`, `CHECK (quantity BETWEEN 1 AND 50)` | Guard against runaway quantities |
| `unit_price_snapshot` | `INTEGER` | `NOT NULL`, `CHECK (unit_price_snapshot > 0)` | Authoritative DB price when added |
| `added_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | |

*Unique constraint:* `UNIQUE (cart_id, dish_id)`.

### 2.8 `confirmations`
| Column | Type | Constraints | Notes |
| --- | --- | --- | --- |
| `id` | `UUID` | `PK`, default `gen_random_uuid()` | Confirmation token ID |
| `user_id` | `UUID` | `NOT NULL`, `FK → users.id ON DELETE CASCADE` | Ownership |
| `cart_id` | `UUID` | `NOT NULL`, `FK → carts.id ON DELETE CASCADE` | |
| `cart_version` | `INTEGER` | `NOT NULL` | Must match `carts.version` at order time |
| `cart_snapshot_hash` | `TEXT` | `NOT NULL` | SHA-256 of items, qty, unit prices, address, total |
| `total_inr` | `INTEGER` | `NOT NULL`, `CHECK (total_inr > 0)` | Server-computed total |
| `requires_double_confirm` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` | `TRUE` when `total_inr > 2000` |
| `second_confirmed_at` | `TIMESTAMPTZ` | `NULL` | Populated only after explicit 2nd confirm |
| `expires_at` | `TIMESTAMPTZ` | `NOT NULL` | e.g., `NOW() + INTERVAL '5 minutes'` |
| `consumed_at` | `TIMESTAMPTZ` | `NULL` | Set atomically on `place_order` (prevents replay) |
| `invalidated_at` | `TIMESTAMPTZ` | `NULL` | Set automatically if cart is modified |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | |

### 2.9 `orders`
| Column | Type | Constraints | Notes |
| --- | --- | --- | --- |
| `id` | `UUID` | `PK`, default `gen_random_uuid()` | |
| `user_id` | `UUID` | `NOT NULL`, `FK → users.id ON DELETE RESTRICT` | Ownership |
| `restaurant_id` | `TEXT` | `NOT NULL`, `FK → restaurants.id` | |
| `confirmation_id` | `UUID` | `NOT NULL`, `UNIQUE`, `FK → confirmations.id` | Enforces 1:1 confirmation → order |
| `idempotency_key` | `TEXT` | `NOT NULL` | Per-user idempotency protection |
| `status` | `TEXT` | `NOT NULL`, `CHECK (status IN ('confirmed','preparing','out_for_delivery','delivered','cancelled'))` | |
| `subtotal_inr` | `INTEGER` | `NOT NULL`, `CHECK (subtotal_inr > 0)` | Server-computed |
| `total_inr` | `INTEGER` | `NOT NULL`, `CHECK (total_inr > 0)` | Server-computed |
| `delivery_address` | `TEXT` | `NOT NULL` | Snapshot at confirmation |
| `estimated_eta_minutes` | `INTEGER` | `NULL` | `prep_minutes` + travel time (if coords known) |
| `eta_is_estimated` | `BOOLEAN` | `NOT NULL DEFAULT TRUE` | Transparent when user coords absent |
| `placed_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | |

*Unique constraint:* `UNIQUE (user_id, idempotency_key)`.

### 2.10 `order_items`
| Column | Type | Constraints | Notes |
| --- | --- | --- | --- |
| `id` | `UUID` | `PK`, default `gen_random_uuid()` | |
| `order_id` | `UUID` | `NOT NULL`, `FK → orders.id ON DELETE CASCADE` | |
| `dish_id` | `TEXT` | `NOT NULL`, `FK → dishes.id` | Preserved ID |
| `dish_name_snapshot` | `TEXT` | `NOT NULL` | Immutable historical record |
| `quantity` | `INTEGER` | `NOT NULL`, `CHECK (quantity > 0)` | |
| `unit_price_inr` | `INTEGER` | `NOT NULL`, `CHECK (unit_price_inr > 0)` | Immutable historical price |
| `line_total_inr` | `INTEGER` | `NOT NULL`, `CHECK (line_total_inr > 0)` | `quantity * unit_price_inr` |

### 2.11 `order_events`
| Column | Type | Constraints | Notes |
| --- | --- | --- | --- |
| `id` | `BIGSERIAL` | `PK` | Append-only audit log |
| `order_id` | `UUID` | `NULL`, `FK → orders.id ON DELETE SET NULL` | Nullable for pre-order security rejections |
| `user_id` | `UUID` | `NOT NULL`, `FK → users.id` | Actor / owner |
| `event_type` | `TEXT` | `NOT NULL` | e.g., `order_placed`, `allergen_rejected`, `diet_rejected`, `closed_restaurant_blocked`, `confirmation_replay_blocked`, `price_changed_abort`, `cart_hash_mismatch` |
| `payload` | `JSONB` | `NOT NULL DEFAULT '{}'` | Structured metadata (no secrets/tokens) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | |

### 2.12 `access_tokens`
| Column | Type | Constraints | Notes |
| --- | --- | --- | --- |
| `id` | `UUID` | `PK`, default `gen_random_uuid()` | |
| `user_id` | `UUID` | `NOT NULL`, `FK → users.id ON DELETE CASCADE` | Token owner |
| `token_hash` | `TEXT` | `UNIQUE`, `NOT NULL` | SHA-256 hash of bearer token (never plaintext) |
| `label` | `TEXT` | `NULL` | e.g., `eval-runner`, `web-session` |
| `scopes` | `TEXT[]` | `NOT NULL DEFAULT '{read,cart,order}'` | Least-privilege scoping |
| `expires_at` | `TIMESTAMPTZ` | `NOT NULL` | Mandatory expiry |
| `revoked_at` | `TIMESTAMPTZ` | `NULL` | Supports instant revocation |
| `last_used_at` | `TIMESTAMPTZ` | `NULL` | |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | |

---

## 3. Recommended Indexes

- `restaurants`: `(city, is_open)`, `(city, cuisine, is_open)`, `(rating DESC)`.
- `dishes`: `(restaurant_id)`, `(veg_type, jain_friendly)`, `(price)`, `(spice_level)`, **GIN index** on `allergens`.
- `carts`: partial unique `(user_id) WHERE status = 'active'`.
- `cart_items`: `(cart_id)`, unique `(cart_id, dish_id)`.
- `confirmations`: `(cart_id, consumed_at, invalidated_at)`, `(user_id, expires_at)`.
- `orders`: `(user_id, placed_at DESC)`, unique `(user_id, idempotency_key)`, unique `(confirmation_id)`.
- `order_events`: `(order_id, created_at)`, `(user_id, created_at DESC)`, `(event_type)`.
- `access_tokens`: unique `(token_hash)`, `(user_id)`.

---

## 4. Ownership & Row-Level Security (RLS)

In Supabase PostgreSQL:
- Enable RLS on all user-scoped tables (`user_profiles`, `carts`, `cart_items`, `confirmations`, `orders`, `order_items`, `order_events`, `access_tokens`, `conversation_sessions`).
- Catalog tables (`restaurants`, `dishes`) are read-only for application roles; writes allowed only via seed/admin migrations.
- FastAPI service layer always binds `user_id` from the authenticated token and filters every query explicitly (defense in depth alongside RLS).
