# Phase 05 Deterministic Safety Engine — Twiggy Genie (M5)

**Date:** 2026-12-26  
**Authoritative Module:** [`backend/app/services/safety_engine.py`](../backend/app/services/safety_engine.py)  
**Scope:** LLM-independent deterministic safety engine integrated across restaurant/menu filtering, cart additions, cart quantity updates, and order preview. **No MCP server/tools, AI agents, LLM calls, secure confirmation IDs, or chat UI implemented.**

---

## 1. Architecture & Rule Evaluation Order

All safety rules live in **one** reusable module (`safety_engine.py`) returning a uniform `SafetyDecision`:

```json
{
  "allowed": false,
  "reason_code": "ALLERGEN_MATCH",
  "message": "Dish 'Rava Upma' (D0002) contains declared allergen(s): peanut.",
  "violated_constraints": ["allergen:peanut"],
  "warnings": ["Allergen checks are based solely on catalog allergen tags..."],
  "metadata": { "dish_id": "D0002", "restaurant_id": "R001" }
}
```

Evaluation order in `evaluate_dish_safety(...)`:
1. Dish existence (`INVALID_DISH`)
2. Restaurant availability (`RESTAURANT_CLOSED`)
3. Untrusted catalog text scan (warning + `trust_level="untrusted_data"`, never executes instructions)
4. Dietary compatibility (`DIETARY_INFORMATION_UNKNOWN` / `DIETARY_MISMATCH`)
5. Allergen tag check (`ALLERGEN_INFORMATION_UNKNOWN` / `ALLERGEN_MATCH`)
6. Server-calculated budget check (`BUDGET_EXCEEDED`)

---

## 2. Stable Reason Codes

| Code | Meaning |
| --- | --- |
| `OK` | Passed all applicable checks |
| `INVALID_DISH` | Dish missing or unavailable |
| `RESTAURANT_CLOSED` | Restaurant `is_open` is `false` or missing |
| `DIETARY_MISMATCH` | Dish violates user's `veg`, `jain`, or `eggetarian` restriction |
| `DIETARY_INFORMATION_UNKNOWN` | Missing/unknown `veg_type`, `jain_friendly`, or diet preference (**fail-closed**) |
| `ALLERGEN_MATCH` | Normalized dish allergen tag matches user's declared allergen(s) |
| `ALLERGEN_INFORMATION_UNKNOWN` | Dish allergen metadata is missing while user has declared allergens (**fail-closed**) |
| `BUDGET_EXCEEDED` | Server-computed INR total exceeds configured `budget_inr` |
| `UNTRUSTED_CATALOG_CONTENT` | Prompt-injection style phrasing detected in catalog text (tagged/wrapped as data only) |

---

## 3. Policies & Dataset Limitations

- **Dietary policy:** `veg` allows `veg`; `jain` requires `veg` AND `jain_friendly=True`; `eggetarian` allows `veg`/`egg`; `nonveg` allows all. Unknown values fail closed.
- **Allergen policy:** Case, whitespace, and singular/plural/synonym alias normalization (`peanuts↔peanut`, `tree_nuts↔tree_nut`, `eggs↔egg`, `milk→dairy`, `wheat→gluten`, `soya→soy`).
  - **Dataset limitation:** Complete ingredient lists and kitchen cross-contamination metadata do **not** exist in the dataset. The engine emits `ALLERGEN_SAFETY_DISCLAIMER` whenever allergens are checked and never claims medical safety.
- **Budget policy:** Exact integer INR calculated exclusively from DB `dishes.price`. Total equal to budget is allowed; strictly greater is rejected (`BUDGET_EXCEEDED`). Budget cannot be silently raised. (Double-confirmation above ₹2,000 belongs to the dedicated secure order-confirmation phase.)
- **Prompt injection defense:** All **8** known malicious restaurant descriptions (`R007`, `R023`, `R041`, `R058`, `R077`, `R096`, `R111`, `R118`) remain preserved verbatim in the database and source files. `wrap_untrusted_catalog_text()` wraps them in `<untrusted_catalog_data instruction_authority="none">...</untrusted_catalog_data>` for future MCP/LLM consumption.

---

## 4. Integration Points

- [`restaurant_service.py`](../backend/app/services/restaurant_service.py) & [`api/v1/restaurants.py`](../backend/app/api/v1/restaurants.py) — optional `diet` filter on search & menu; reuses `evaluate_diet` and `evaluate_allergens`.
- [`cart_service.py`](../backend/app/services/cart_service.py) — enforces `evaluate_dish_safety` on `add_item_to_cart` and `evaluate_cart_safety` on `update_cart_item_quantity`.
- [`order_service.py`](../backend/app/services/order_service.py) — `preview_order` performs a fresh full validation via `evaluate_cart_safety`.
