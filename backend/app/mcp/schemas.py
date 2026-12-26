"""Uniform MCP tool response envelopes and error helpers."""

from __future__ import annotations

from typing import Any


def tool_ok(data: Any) -> dict[str, Any]:
    """Return consistent success envelope for MCP tools."""
    return {
        "success": True,
        "data": data,
        "error": None,
    }


def tool_error(
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return consistent sanitized error envelope (never leaks secrets/traces)."""
    err: dict[str, Any] = {
        "code": code,
        "message": message,
    }
    if details:
        err["details"] = details
    return {
        "success": False,
        "data": None,
        "error": err,
    }
