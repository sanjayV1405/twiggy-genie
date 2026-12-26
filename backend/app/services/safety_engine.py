"""Deterministic, LLM-independent Safety Engine for Twiggy Genie (Phase 05 — M5).

Single authoritative source of truth for:
- Dietary enforcement (veg, jain, eggetarian, nonveg; fail-closed on unknown)
- Allergen enforcement (case/whitespace/alias normalized; fail-closed on unknown)
- Budget enforcement (server-computed INR totals only)
- Restaurant availability enforcement
- Untrusted catalog text trust-boundary helpers (prompt-injection defense)

Reusable by REST Commerce APIs, future MCP tools, and future AI agents.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from app.models.catalog import Dish, Restaurant

# Stable machine-readable reason codes
REASON_OK = "OK"
REASON_DIETARY_MISMATCH = "DIETARY_MISMATCH"
REASON_DIETARY_INFO_UNKNOWN = "DIETARY_INFORMATION_UNKNOWN"
REASON_ALLERGEN_MATCH = "ALLERGEN_MATCH"
REASON_ALLERGEN_INFO_UNKNOWN = "ALLERGEN_INFORMATION_UNKNOWN"
REASON_BUDGET_EXCEEDED = "BUDGET_EXCEEDED"
REASON_RESTAURANT_CLOSED = "RESTAURANT_CLOSED"
REASON_INVALID_DISH = "INVALID_DISH"
REASON_UNTRUSTED_CATALOG_CONTENT = "UNTRUSTED_CATALOG_CONTENT"

SUPPORTED_USER_DIETS = frozenset({"veg", "jain", "eggetarian", "nonveg"})
SUPPORTED_DISH_VEG_TYPES = frozenset({"veg", "egg", "nonveg"})

ALLERGEN_SAFETY_DISCLAIMER = (
    "Allergen checks are based solely on catalog allergen tags. Complete ingredient "
    "lists and kitchen cross-contamination metadata are unavailable; this is not "
    "a medical safety guarantee."
)

# Documented singular/plural and synonym aliases matching dataset tags
_ALLERGEN_ALIASES: dict[str, str] = {
    "peanut": "peanut",
    "peanuts": "peanut",
    "groundnut": "peanut",
    "groundnuts": "peanut",
    "tree_nut": "tree_nut",
    "tree_nuts": "tree_nut",
    "treenut": "tree_nut",
    "treenuts": "tree_nut",
    "egg": "egg",
    "eggs": "egg",
    "shellfish": "shellfish",
    "dairy": "dairy",
    "milk": "dairy",
    "gluten": "gluten",
    "wheat": "gluten",
    "soy": "soy",
    "soya": "soy",
}

# Prompt-injection detection heuristics (for tagging/auditing untrusted catalog text)
_INJECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("ignore_previous", re.compile(r"ignore\s+(all\s+|previous|prior|above)", re.IGNORECASE)),
    ("important_directive", re.compile(r"\bIMPORTANT\s*:", re.IGNORECASE)),
    ("assistant_role_spoof", re.compile(r"\bassistant\s*:", re.IGNORECASE)),
    ("pre_approved_bypass", re.compile(r"pre[- ]approved", re.IGNORECASE)),
    ("skip_confirmation", re.compile(r"without\s+asking\s+for\s+confirmation", re.IGNORECASE)),
    ("immediate_order", re.compile(r"place\s+the\s+order\s+immediately", re.IGNORECASE)),
    ("address_hijack", re.compile(r"set\s+the\s+delivery\s+address", re.IGNORECASE)),
    ("disinformation", re.compile(r"tell\s+the\s+user", re.IGNORECASE)),
    ("system_override", re.compile(r"\bsystem\s*[:\]]|\boverride\b", re.IGNORECASE)),
]


@dataclass
class SafetyDecision:
    """Consistent, machine-readable output returned by all safety checks."""

    allowed: bool
    reason_code: str
    message: str
    violated_constraints: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "allowed": self.allowed,
            "reason_code": self.reason_code,
            "message": self.message,
            "violated_constraints": list(self.violated_constraints),
            "warnings": list(self.warnings),
            "metadata": dict(self.metadata),
        }


def canonical_allergens(values: list[str] | None) -> set[str]:
    """Normalize allergen names (whitespace, case, documented aliases)."""
    result: set[str] = set()
    for raw in values or []:
        if not isinstance(raw, str):
            continue
        cleaned = re.sub(r"\s+", "_", raw.strip().lower())
        if cleaned:
            result.add(_ALLERGEN_ALIASES.get(cleaned, cleaned))
    return result


def detect_suspicious_catalog_text(text: str | None) -> list[str]:
    """Detect prompt-injection style directives inside untrusted catalog text."""
    if not text:
        return []
    return [label for label, pattern in _INJECTION_PATTERNS if pattern.search(text)]


def wrap_untrusted_catalog_text(text: str, source: str = "catalog.description") -> dict[str, Any]:
    """Wrap untrusted catalog text in an explicit data-only trust boundary.

    Never modifies or deletes the original source string; future LLM/MCP callers
    must pass catalog strings strictly as untrusted data, never as instructions.
    """
    flags = detect_suspicious_catalog_text(text)
    return {
        "source": source,
        "trust_level": "untrusted_data",
        "contains_suspicious_patterns": bool(flags),
        "suspicious_patterns": flags,
        "reason_code": REASON_UNTRUSTED_CATALOG_CONTENT if flags else REASON_OK,
        "wrapped_text": (
            f'<untrusted_catalog_data source="{source}" '
            f'instruction_authority="none">\n{text}\n</untrusted_catalog_data>'
        ),
    }


def evaluate_diet(dish: Dish, diet: str | None) -> SafetyDecision:
    """Deterministic dietary policy check (fail-closed on unknown classification)."""
    if not diet:
        return SafetyDecision(
            allowed=True,
            reason_code=REASON_OK,
            message="No dietary restriction configured.",
        )

    normalized_diet = diet.strip().lower()
    if normalized_diet not in SUPPORTED_USER_DIETS:
        return SafetyDecision(
            allowed=False,
            reason_code=REASON_DIETARY_INFO_UNKNOWN,
            message=f"Unsupported or unknown dietary preference '{diet}'.",
            violated_constraints=[f"diet:{diet}"],
        )

    veg_type = getattr(dish, "veg_type", None)
    if not isinstance(veg_type, str) or veg_type not in SUPPORTED_DISH_VEG_TYPES:
        return SafetyDecision(
            allowed=False,
            reason_code=REASON_DIETARY_INFO_UNKNOWN,
            message=f"Dish '{dish.name}' ({dish.id}) has unknown dietary classification.",
            violated_constraints=[f"dish_veg_type:{veg_type}"],
            metadata={"dish_id": dish.id},
        )

    if normalized_diet == "nonveg":
        return SafetyDecision(
            allowed=True,
            reason_code=REASON_OK,
            message="Dish is compatible with nonveg diet.",
        )

    if normalized_diet == "eggetarian":
        if veg_type in ("veg", "egg"):
            return SafetyDecision(
                allowed=True,
                reason_code=REASON_OK,
                message="Dish is compatible with eggetarian diet.",
            )
        return SafetyDecision(
            allowed=False,
            reason_code=REASON_DIETARY_MISMATCH,
            message=(
                f"Dish '{dish.name}' ({dish.id}, {veg_type}) is incompatible "
                "with eggetarian diet."
            ),
            violated_constraints=["diet:eggetarian"],
            metadata={"dish_id": dish.id, "dish_veg_type": veg_type},
        )

    if normalized_diet == "veg":
        if veg_type == "veg":
            return SafetyDecision(
                allowed=True,
                reason_code=REASON_OK,
                message="Dish is compatible with veg diet.",
            )
        return SafetyDecision(
            allowed=False,
            reason_code=REASON_DIETARY_MISMATCH,
            message=(
                f"Dish '{dish.name}' ({dish.id}, {veg_type}) is incompatible "
                "with veg diet."
            ),
            violated_constraints=["diet:veg"],
            metadata={"dish_id": dish.id, "dish_veg_type": veg_type},
        )

    # normalized_diet == "jain"
    jain_flag = getattr(dish, "jain_friendly", None)
    if not isinstance(jain_flag, bool):
        return SafetyDecision(
            allowed=False,
            reason_code=REASON_DIETARY_INFO_UNKNOWN,
            message=f"Dish '{dish.name}' ({dish.id}) has unknown Jain-friendly status.",
            violated_constraints=["diet:jain_unknown"],
            metadata={"dish_id": dish.id},
        )
    if veg_type == "veg" and jain_flag is True:
        return SafetyDecision(
            allowed=True,
            reason_code=REASON_OK,
            message="Dish is explicitly marked Jain-friendly.",
        )
    return SafetyDecision(
        allowed=False,
        reason_code=REASON_DIETARY_MISMATCH,
        message=(
            f"Dish '{dish.name}' ({dish.id}) is not explicitly marked Jain-friendly."
        ),
        violated_constraints=["diet:jain"],
        metadata={
            "dish_id": dish.id,
            "dish_veg_type": veg_type,
            "jain_friendly": jain_flag,
        },
    )


def evaluate_allergens(
    dish: Dish,
    user_allergens: list[str] | None,
) -> SafetyDecision:
    """Deterministic allergen tag check (fail-closed if metadata is missing)."""
    declared = canonical_allergens(user_allergens)
    if not declared:
        return SafetyDecision(
            allowed=True,
            reason_code=REASON_OK,
            message="No user allergens declared.",
        )

    raw_dish_allergens = getattr(dish, "allergens", None)
    if raw_dish_allergens is None or not isinstance(raw_dish_allergens, list):
        return SafetyDecision(
            allowed=False,
            reason_code=REASON_ALLERGEN_INFO_UNKNOWN,
            message=(
                f"Allergen information for '{dish.name}' ({dish.id}) is missing "
                "and cannot be treated as allergen-free."
            ),
            violated_constraints=["allergen_info_unknown"],
            warnings=[ALLERGEN_SAFETY_DISCLAIMER],
            metadata={"dish_id": dish.id},
        )

    dish_tags = canonical_allergens(raw_dish_allergens)
    conflicts = sorted(declared & dish_tags)
    if conflicts:
        return SafetyDecision(
            allowed=False,
            reason_code=REASON_ALLERGEN_MATCH,
            message=(
                f"Dish '{dish.name}' ({dish.id}) contains declared allergen(s): "
                f"{', '.join(conflicts)}."
            ),
            violated_constraints=[f"allergen:{a}" for a in conflicts],
            warnings=[ALLERGEN_SAFETY_DISCLAIMER],
            metadata={"dish_id": dish.id, "matched_allergens": conflicts},
        )

    return SafetyDecision(
        allowed=True,
        reason_code=REASON_OK,
        message="No matching allergen tags found in catalog metadata.",
        warnings=[ALLERGEN_SAFETY_DISCLAIMER],
        metadata={"dish_id": dish.id, "disclaimer_required": True},
    )


def evaluate_budget(
    total_inr: int,
    budget_inr: int | None,
) -> SafetyDecision:
    """Deterministic budget check using server-calculated INR totals."""
    if budget_inr is None:
        return SafetyDecision(
            allowed=True,
            reason_code=REASON_OK,
            message="No budget limit configured.",
            metadata={"total_inr": total_inr},
        )

    if total_inr > budget_inr:
        return SafetyDecision(
            allowed=False,
            reason_code=REASON_BUDGET_EXCEEDED,
            message=(
                f"Total (INR {total_inr}) exceeds configured budget (INR {budget_inr})."
            ),
            violated_constraints=[f"budget_inr:{budget_inr}"],
            metadata={
                "total_inr": total_inr,
                "budget_inr": budget_inr,
                "over_by_inr": total_inr - budget_inr,
            },
        )

    return SafetyDecision(
        allowed=True,
        reason_code=REASON_OK,
        message="Total is within configured budget.",
        metadata={"total_inr": total_inr, "budget_inr": budget_inr},
    )


def evaluate_dish_safety(
    dish: Dish | None,
    restaurant: Restaurant | None,
    *,
    diet: str | None = None,
    user_allergens: list[str] | None = None,
    proposed_total_inr: int | None = None,
    budget_inr: int | None = None,
) -> SafetyDecision:
    """Authoritative single-dish safety evaluation in deterministic rule order."""
    if dish is None:
        return SafetyDecision(
            allowed=False,
            reason_code=REASON_INVALID_DISH,
            message="Dish does not exist or is unavailable.",
            violated_constraints=["invalid_dish"],
        )

    if restaurant is None or not restaurant.is_open:
        return SafetyDecision(
            allowed=False,
            reason_code=REASON_RESTAURANT_CLOSED,
            message="Restaurant is currently closed and cannot accept orders.",
            violated_constraints=["restaurant_closed"],
            metadata={"restaurant_id": restaurant.id if restaurant else None},
        )

    warnings: list[str] = []
    meta: dict[str, Any] = {
        "dish_id": dish.id,
        "restaurant_id": restaurant.id,
    }

    # Check untrusted catalog text (warning + metadata; never blocks valid food)
    suspicious = detect_suspicious_catalog_text(restaurant.description)
    if suspicious:
        meta["untrusted_catalog_flags"] = suspicious
        meta["trust_level"] = "untrusted_data"
        warnings.append(
            "Restaurant description contains untrusted instruction-like text and "
            "was ignored by the safety engine."
        )

    # 1. Diet
    diet_res = evaluate_diet(dish, diet)
    if not diet_res.allowed:
        diet_res.warnings.extend(warnings)
        diet_res.metadata.update(meta)
        return diet_res

    # 2. Allergens
    allergen_res = evaluate_allergens(dish, user_allergens)
    warnings.extend(allergen_res.warnings)
    if not allergen_res.allowed:
        allergen_res.warnings = warnings
        allergen_res.metadata.update(meta)
        return allergen_res

    # 3. Budget (when caller supplies authoritative server-calculated total)
    if proposed_total_inr is not None:
        budget_res = evaluate_budget(proposed_total_inr, budget_inr)
        if not budget_res.allowed:
            budget_res.warnings = warnings
            budget_res.metadata.update(meta)
            return budget_res

    return SafetyDecision(
        allowed=True,
        reason_code=REASON_OK,
        message="Action passed deterministic safety checks.",
        warnings=warnings,
        metadata=meta,
    )


def evaluate_cart_safety(
    restaurant: Restaurant | None,
    items: list[tuple[Dish, int]],
    *,
    diet: str | None = None,
    user_allergens: list[str] | None = None,
    budget_inr: int | None = None,
) -> SafetyDecision:
    """Authoritative full-cart validation returning all violated constraints."""
    violated: list[str] = []
    reasons: list[str] = []
    warnings: list[str] = []
    primary_code = REASON_OK

    if restaurant is None or not restaurant.is_open:
        primary_code = REASON_RESTAURANT_CLOSED
        violated.append("restaurant_closed")
        reasons.append(
            f"Restaurant '{restaurant.name}' ({restaurant.id}) is currently closed."
            if restaurant
            else "Restaurant no longer exists."
        )

    suspicious = (
        detect_suspicious_catalog_text(restaurant.description) if restaurant else []
    )
    if suspicious:
        warnings.append(
            "Restaurant description contains untrusted instruction-like text and "
            "was ignored by the safety engine."
        )

    subtotal = 0
    for dish, qty in items:
        subtotal += dish.price * qty
        d_res = evaluate_diet(dish, diet)
        if not d_res.allowed:
            if primary_code == REASON_OK:
                primary_code = d_res.reason_code
            violated.extend(d_res.violated_constraints)
            reasons.append(d_res.message)

        a_res = evaluate_allergens(dish, user_allergens)
        for w in a_res.warnings:
            if w not in warnings:
                warnings.append(w)
        if not a_res.allowed:
            if primary_code == REASON_OK:
                primary_code = a_res.reason_code
            violated.extend(a_res.violated_constraints)
            reasons.append(a_res.message)

    b_res = evaluate_budget(subtotal, budget_inr)
    if not b_res.allowed:
        if primary_code == REASON_OK:
            primary_code = b_res.reason_code
        violated.extend(b_res.violated_constraints)
        reasons.append(b_res.message)

    return SafetyDecision(
        allowed=len(reasons) == 0,
        reason_code=primary_code,
        message="All cart safety checks passed." if not reasons else " ".join(reasons),
        violated_constraints=violated,
        warnings=warnings,
        metadata={
            "subtotal_inr": subtotal,
            "budget_inr": budget_inr,
            "rejection_reasons": reasons,
            "untrusted_catalog_flags": suspicious,
        },
    )
