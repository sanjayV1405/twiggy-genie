"""MCP cart tools: add_to_cart and view_cart."""

from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from app.core.exceptions import AppException
from app.mcp.context import open_authenticated_mcp_context
from app.mcp.schemas import tool_error, tool_ok
from app.services.cart_service import add_item_to_cart, get_user_cart


def register_cart_tools(mcp: FastMCP) -> None:
    @mcp.tool(
        name="add_to_cart",
        description=(
            "Add a dish (by dish_id) to the authenticated user's active cart. "
            "Enforces server-derived pricing, restaurant availability, single-restaurant cart, "
            "and Phase 5 dietary, allergen, and budget rules."
        ),
    )
    def add_to_cart(dish_id: str, quantity: int = 1) -> dict[str, Any]:
        if not dish_id or not dish_id.strip():
            return tool_error("invalid_dish_id", "dish_id is required.")
        if not isinstance(quantity, int) or isinstance(quantity, bool) or not (1 <= quantity <= 50):
            return tool_error(
                "invalid_quantity",
                "quantity must be an integer between 1 and 50.",
            )
        try:
            with open_authenticated_mcp_context() as (db, user):
                cart = add_item_to_cart(
                    db,
                    user,
                    dish_id=dish_id.strip(),
                    quantity=quantity,
                )
                return tool_ok(cart.model_dump(mode="json"))
        except AppException as exc:
            return tool_error(exc.error_code, exc.message, exc.details or None)

    @mcp.tool(
        name="view_cart",
        description="View the authenticated user's active cart with server-calculated INR subtotal.",
    )
    def view_cart() -> dict[str, Any]:
        try:
            with open_authenticated_mcp_context() as (db, user):
                cart = get_user_cart(db, user)
                return tool_ok(cart.model_dump(mode="json"))
        except AppException as exc:
            return tool_error(exc.error_code, exc.message, exc.details or None)
