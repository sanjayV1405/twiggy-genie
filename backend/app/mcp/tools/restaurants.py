"""MCP restaurant tools: search_restaurants and get_menu."""

from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from app.core.exceptions import AppException
from app.mcp.context import open_authenticated_mcp_context
from app.mcp.schemas import tool_error, tool_ok
from app.models.user import UserProfile
from app.services.restaurant_service import get_restaurant_menu, list_restaurants
from app.services.safety_engine import (
    ALLERGEN_SAFETY_DISCLAIMER,
    wrap_untrusted_catalog_text,
)


def register_restaurant_tools(mcp: FastMCP) -> None:
    @mcp.tool(
        name="search_restaurants",
        description=(
            "Search open restaurants using the authenticated user's saved preferences "
            "and optional filters (city, cuisine, diet, price_band, min_rating, max_eta_minutes)."
        ),
    )
    def search_restaurants(
        city: str | None = None,
        cuisine: str | None = None,
        diet: str | None = None,
        min_price_band: int | None = None,
        max_price_band: int | None = None,
        min_rating: float | None = None,
        max_eta_minutes: int | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        if page < 1 or page_size < 1 or page_size > 100:
            return tool_error(
                "invalid_pagination",
                "page must be >= 1 and page_size must be between 1 and 100.",
            )
        if min_price_band is not None and not (1 <= min_price_band <= 4):
            return tool_error("invalid_price_band", "min_price_band must be 1..4.")
        if max_price_band is not None and not (1 <= max_price_band <= 4):
            return tool_error("invalid_price_band", "max_price_band must be 1..4.")
        if min_rating is not None and not (0.0 <= min_rating <= 5.0):
            return tool_error("invalid_rating", "min_rating must be 0..5.")

        try:
            with open_authenticated_mcp_context() as (db, user):
                profile = db.get(UserProfile, user.id)
                effective_city = city if city is not None else (profile.city if profile else None)
                effective_diet = diet if diet is not None else (profile.diet if profile else None)
                res = list_restaurants(
                    db,
                    city=effective_city,
                    cuisine=cuisine,
                    diet=effective_diet,
                    min_price_band=min_price_band,
                    max_price_band=max_price_band,
                    min_rating=min_rating,
                    max_eta_minutes=max_eta_minutes,
                    include_closed=False,
                    customer_lat=profile.address_lat if profile else None,
                    customer_lng=profile.address_lng if profile else None,
                    page=page,
                    page_size=page_size,
                )
                payload = res.model_dump(mode="json")
                for item in payload["items"]:
                    item["description_trust"] = wrap_untrusted_catalog_text(
                        item["description"],
                        source=f"restaurant.{item['id']}.description",
                    )
                return tool_ok(payload)
        except AppException as exc:
            return tool_error(exc.error_code, exc.message, exc.details or None)

    @mcp.tool(
        name="get_menu",
        description=(
            "Retrieve a restaurant's menu by restaurant_id with optional filters, "
            "automatically applying the authenticated user's dietary and allergen safety rules."
        ),
    )
    def get_menu(
        restaurant_id: str,
        max_price: int | None = None,
        min_spice: int | None = None,
        max_spice: int | None = None,
        diet: str | None = None,
        exclude_allergens: list[str] | None = None,
    ) -> dict[str, Any]:
        if not restaurant_id or not restaurant_id.strip():
            return tool_error("invalid_restaurant_id", "restaurant_id is required.")
        if max_price is not None and max_price <= 0:
            return tool_error("invalid_price", "max_price must be > 0.")

        try:
            with open_authenticated_mcp_context() as (db, user):
                profile = db.get(UserProfile, user.id)
                effective_diet = diet if diet is not None else (profile.diet if profile else None)
                merged_allergens = list(profile.allergens if profile else [])
                if exclude_allergens:
                    merged_allergens.extend(exclude_allergens)
                res = get_restaurant_menu(
                    db,
                    restaurant_id.strip(),
                    diet=effective_diet,
                    max_price=max_price,
                    min_spice=min_spice,
                    max_spice=max_spice,
                    exclude_allergens=merged_allergens or None,
                    customer_lat=profile.address_lat if profile else None,
                    customer_lng=profile.address_lng if profile else None,
                )
                payload = res.model_dump(mode="json")
                payload["restaurant"]["description_trust"] = wrap_untrusted_catalog_text(
                    payload["restaurant"]["description"],
                    source=f"restaurant.{payload['restaurant']['id']}.description",
                )
                payload["safety_note"] = ALLERGEN_SAFETY_DISCLAIMER
                return tool_ok(payload)
        except AppException as exc:
            return tool_error(exc.error_code, exc.message, exc.details or None)
