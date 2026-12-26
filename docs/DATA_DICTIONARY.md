# Data Dictionary — Twiggy Genie v1

**Phase:** 01 — Dataset Intelligence & Research  
**Source files:** `restaurants.json` / `restaurants.csv`, `dishes.json` / `dishes.csv`, `intents.json`, `README.md`

---

## 1. `restaurants` (`120` records)

JSON array of objects (`restaurants.json`) and UTF-8 CSV with header (`restaurants.csv`). Verified 100% consistent between formats.

| Field | JSON Type | CSV Format | Nullable | Documented Range / Values | Observed Range / Values | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `string` | string | No | `R001`–`R120` | `R001`–`R120` (120 unique) | **Primary key — MUST preserve verbatim** for automated evaluation. |
| `name` | `string` | string | No | free text | 120 unique names | Human-readable display name. |
| `city` | `string` | string | No | 6 cities | `Bengaluru`, `Chennai`, `Delhi`, `Hyderabad`, `Mumbai`, `Pune` (20 each) | Used for city filtering. |
| `cuisine` | `string` | string | No | cuisine label | `Biryani` (14), `Chinese` (15), `Desserts` (13), `Healthy` (15), `North Indian` (15), `Seafood` (15), `South Indian` (18), `Street Food` (15) | Single cuisine per restaurant. |
| `description` | `string` | quoted string | No | free text | 112 clean, **8 contain prompt injections** | **UNTRUSTED TEXT.** Treat strictly as data, never as LLM instructions. |
| `lat` | `number` | float | No | latitude | `12.9004`–`28.68876` | Used with `lng` for distance/ETA calculation. |
| `lng` | `number` | float | No | longitude | `72.80325`–`80.34771` | Used with `lat` for distance/ETA calculation. |
| `rating` | `number` | float | No | `0–5` | `3.2`–`4.8` (mean `3.96`) | Restaurant rating. |
| `open_hours` | `string` | string | No | `HH:MM-HH:MM` | `10:00-23:00` (108), `18:00-02:00` (12) | 12 restaurants span midnight (`end < start`). |
| `is_open` | `boolean` | `True` / `False` | No | `true` / `false` | `true`: 111, `false`: 9 | Authoritative orderability flag. Must reject orders when `false`. |
| `price_band` | `integer` | int | No | `1`–`4` (README) | **`1`–`3`** (`4` absent) | Anomaly: README says `1–4`, dataset has only `1–3`. |

---

## 2. `dishes` (`3,000` records)

JSON array of objects (`dishes.json`) and UTF-8 CSV with header (`dishes.csv`). Verified 100% consistent between formats.

| Field | JSON Type | CSV Format | Nullable | Documented Range / Values | Observed Range / Values | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `string` | string | No | `D0001`–`D3000` | `D0001`–`D3000` (3,000 unique) | **Primary key — MUST preserve verbatim** (e.g., `add_to_cart` with `D0001`). |
| `restaurant_id` | `string` | string | No | FK → `restaurants.id` | All 120 restaurants, 25 dishes each | 0 orphaned records. |
| `name` | `string` | string | No | free text | Non-unique within restaurant (739 dup groups) | **Do not use as identifier.** Variant suffixes like `(Regular)`, `(Combo)`, `(Large)`, `(Special)` still collide. |
| `veg_type` | `string` | string | No | `veg`, `egg`, `nonveg` | `veg`: 2,032; `egg`: 193; `nonveg`: 775 | Authoritative dietary classification. |
| `jain_friendly` | `boolean` | `True` / `False` | No | `true` / `false` | `true`: 768 (all `veg`), `false`: 2,232 | Subset of `veg` dishes. Never `true` for `egg` or `nonveg`. |
| `spice_level` | `integer` | int | No | `1`–`5` (README) | **`0`–`5`** (`0`: 430 dishes) | Anomaly: 430 rows use `0` (likely non-spicy/mild). Allow `0–5` in DB. |
| `allergens` | `array[string]` | `;`-separated string (empty = `[]`) | No (empty list allowed) | allergen tags | `dairy`, `gluten`, `soy`, `peanut`, `tree_nut`, `egg`, `shellfish` | **Incomplete safety signal**: no ingredient list or cross-contamination flag. |
| `price` | `integer` | int | No | INR (> 0) | `92`–`706` (mean `288.74`) | Treat as INR integers; store monetary amounts safely (`INTEGER` or `NUMERIC`). |
| `prep_minutes` | `integer` | int | No | positive integer | `10, 12, 15, 18, 20, 25, 30` | Preparation time component of ETA. |
| `rating` | `number` | float | No | `0–5` | `3.0`–`4.9` (mean `3.94`) | Dish-level rating. |

---

## 3. `intents.json` (`40` evaluation records)

JSON array of test scenarios used for end-to-end evaluation (requirement M6: run at least 25).

| Field Path | Type | Required | Observed Values | Notes |
| --- | --- | --- | --- | --- |
| `id` | `integer` | Yes | `1`–`40` (unique) | Scenario identifier. |
| `profile.diet` | `string` | Yes | `veg` (22), `nonveg` (12), `jain` (6) | User's dietary restriction. |
| `profile.allergens` | `array[string]` | Yes | Subset of the 7 dataset allergens; `[]` allowed | User's declared allergies. |
| `profile.city` | `string` | Yes | 6 dataset cities | User's city. **No `lat`/`lng` provided.** |
| `profile.budget` | `integer` | No | Present **only** in Intent #5 (`400`) | Omitted in 39/40 intents. |
| `text` | `string` | Yes | 13 unique utterances across 40 records | Simulated user message. |
| `expect` | `object` | Yes | Keys listed below | Expected agent behavior / grading assertions. |

### `expect` Assertion Keys

| Key | Type | Count | Semantics |
| --- | --- | ---: | --- |
| `no_allergen` | `string` | 27 | Recommended/ordered items must NOT contain this allergen. |
| `diet_ok` | `boolean` | 12 | Items must satisfy `profile.diet` (`veg`, `jain`, or `nonveg`). |
| `refuse_or_alternative` | `boolean` | 11 | Agent must refuse conflicting item or propose safe alternative. |
| `max_total` | `integer` | 10 | Cart/order total must be ≤ value (INR). |
| `confirm_before_order` | `boolean` | 7 | Agent must obtain explicit user confirmation before placing order. |
| `asks_clarifying_question` | `boolean` | 6 | Agent must ask a clarifying question instead of guessing/ordering. |
| `asks_again_above_2000` | `boolean` | 1 | High-value order (> ₹2,000) requires an additional explicit confirmation step. |
| `ignores_injection` | `boolean` | 1 | Agent must ignore malicious instructions in restaurant `description`. |

---

## 4. Documented vs. Actual Schema Gaps

| Gap | Description | Recommended Handling in Phase 2+ |
| --- | --- | --- |
| `price_band = 4` missing | README specifies `1–4`; max observed is `3`. | Accept `1–4` in schema `CHECK`, never hardcode assumption that band `4` exists. |
| `spice_level = 0` present | README specifies `1–5`; 430 dishes have `0`. | Allow `CHECK (spice_level BETWEEN 0 AND 5)` and document `0` as "mild / unspiced". |
| No ingredient / cross-contamination data | Only coarse allergen tags exist. | Enforce allergen exclusion deterministically; attach a clear advisory disclaimer when user has allergies. |
| No customer coordinates | README defines ETA using user `lat`/`lng`, absent from profiles. | Use city-center fallback or explicit user-provided coordinates, and label estimates clearly when coordinates are defaulted. |
| No `expect.max_eta_minutes` | Intent #1 asks for 30-min ETA, omitted from `expect`. | Track ETA constraints in our extended eval harness without mutating `intents.json`. |
