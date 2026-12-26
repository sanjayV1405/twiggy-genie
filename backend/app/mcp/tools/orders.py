"""MCP order tools: preview_order, place_order, track_order, and cancel_order."""

from __future__ import annotations

import uuid
from typing import Any

from mcp.server.fastmcp import FastMCP

from app.core.exceptions import AppException
from app.mcp.context import open_authenticated_mcp_context
from app.mcp.schemas import tool_error, tool_ok
from app.schemas.commerce import OrderPreviewRequest
from app.services.confirmation_service import (
    HIGH_VALUE_THRESHOLD_INR,
    place_order_with_confirmation,
)
from app.services.order_service import cancel_order as svc_cancel_order
from app.services.order_service import get_user_order
from app.services.order_service import preview_order as svc_preview_order


def _parse_uuid(value: str, field_name: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(str(value).strip())
    except (ValueError, TypeError):
        return None


def register_order_tools(mcp: FastMCP) -> None:
    @mcp.tool(
        name="preview_order",
        description=(
            "Validate the authenticated user's active cart and return exact INR totals, "
            "ETA estimate, safety warnings/rejections, and confirmation requirements. "
            "Does NOT place an order."
        ),
    )
    def preview_order(
        delivery_address: str | None = None,
        customer_lat: float | None = None,
        customer_lng: float | None = None,
    ) -> dict[str, Any]:
        try:
            req = OrderPreviewRequest(
                delivery_address=delivery_address,
                customer_lat=customer_lat,
                customer_lng=customer_lng,
            )
            with open_authenticated_mcp_context() as (db, user):
                preview = svc_preview_order(db, user, req)
                data = preview.model_dump(mode="json")
                data["requires_double_confirm"] = (
                    preview.total_inr > HIGH_VALUE_THRESHOLD_INR
                )
                data["required_confirmations"] = (
                    2 if preview.total_inr > HIGH_VALUE_THRESHOLD_INR else 1
                )
                data["order_placed"] = False
                return tool_ok(data)
        except AppException as exc:
            return tool_error(exc.error_code, exc.message, exc.details or None)

    @mcp.tool(
        name="place_order",
        description=(
            "Place an order using a valid, explicitly confirmed, single-use confirmation_id "
            "and confirmation_secret. Orders strictly above INR 2,000 require two distinct "
            "confirmations before calling this tool. Never accepts confirmed=true shortcuts."
        ),
    )
    def place_order(
        confirmation_id: str,
        confirmation_secret: str,
        idempotency_key: str | None = None,
        customer_lat: float | None = None,
        customer_lng: float | None = None,
    ) -> dict[str, Any]:
        parsed_cid = _parse_uuid(confirmation_id, "confirmation_id")
        if parsed_cid is None:
            return tool_error(
                "invalid_confirmation_id",
                "confirmation_id must be a valid UUID.",
            )
        if not confirmation_secret or len(confirmation_secret.strip()) < 16:
            return tool_error(
                "invalid_confirmation_secret",
                "A valid confirmation_secret is required.",
            )
        try:
            with open_authenticated_mcp_context() as (db, user):
                order = place_order_with_confirmation(
                    db,
                    user,
                    confirmation_id=parsed_cid,
                    raw_secret=confirmation_secret.strip(),
                    idempotency_key=idempotency_key,
                    customer_lat=customer_lat,
                    customer_lng=customer_lng,
                )
                return tool_ok(order.model_dump(mode="json"))
        except AppException as exc:
            return tool_error(exc.error_code, exc.message, exc.details or None)

    @mcp.tool(
        name="track_order",
        description="Retrieve status and lifecycle timestamps for an order owned by the authenticated user.",
    )
    def track_order(order_id: str) -> dict[str, Any]:
        parsed_oid = _parse_uuid(order_id, "order_id")
        if parsed_oid is None:
            return tool_error("invalid_order_id", "order_id must be a valid UUID.")
        try:
            with open_authenticated_mcp_context() as (db, user):
                order = get_user_order(db, user, parsed_oid)
                return tool_ok(order.model_dump(mode="json"))
        except AppException as exc:
            return tool_error(exc.error_code, exc.message, exc.details or None)

    @mcp.tool(
        name="cancel_order",
        description="Cancel an eligible order (placed or accepted) owned by the authenticated user.",
    )
    def cancel_order(order_id: str, reason: str | None = None) -> dict[str, Any]:
        parsed_oid = _parse_uuid(order_id, "order_id")
        if parsed_oid is None:
            return tool_error("invalid_order_id", "order_id must be a valid UUID.")
        try:
            with open_authenticated_mcp_context() as (db, user):
                order = svc_cancel_order(db, user, parsed_oid, reason=reason)
                return tool_ok(order.model_dump(mode="json"))
        except AppException as exc:
            return tool_error(exc.error_code, exc.message, exc.details or None)
