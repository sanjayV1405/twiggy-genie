"""Official Python MCP SDK client router enforcing strict 8-tool allowlist."""

from __future__ import annotations

import json
from typing import Any

import httpx
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamable_http_client

from app.agent.schemas import ToolTraceItem
from app.mcp.server import REQUIRED_TOOL_NAMES

ALLOWED_TOOL_NAMES = frozenset(REQUIRED_TOOL_NAMES)


def _extract_result_dict(result) -> dict[str, Any]:
    if getattr(result, "structuredContent", None) and isinstance(
        result.structuredContent, dict
    ):
        sc = result.structuredContent
        if "result" in sc and isinstance(sc["result"], dict):
            return sc["result"]
        if "success" in sc:
            return sc
    content = getattr(result, "content", None) or []
    if content and hasattr(content[0], "text"):
        try:
            parsed = json.loads(content[0].text)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            return {"success": False, "data": None, "error": {"code": "invalid_tool_json", "message": "Malformed tool response."}}
    return {"success": False, "data": None, "error": {"code": "empty_tool_response", "message": "Tool returned no data."}}


def _summarize_tool_result(tool_name: str, result: dict[str, Any]) -> str:
    if not result.get("success"):
        err = result.get("error") or {}
        return f"{tool_name} failed: {err.get('code', 'error')}"
    data = result.get("data") or {}
    if tool_name == "search_restaurants":
        count = len(data.get("items") or [])
        return f"Found {count} matching restaurant(s)"
    if tool_name == "get_menu":
        count = len(data.get("dishes") or [])
        return f"Loaded {count} compatible dish(es)"
    if tool_name in ("add_to_cart", "view_cart"):
        count = data.get("item_count", 0)
        subtotal = data.get("subtotal_inr", 0)
        return f"Cart has {count} item(s), subtotal INR {subtotal}"
    if tool_name == "preview_order":
        total = data.get("total_inr", 0)
        orderable = data.get("is_orderable", False)
        return f"Preview total INR {total} (orderable={orderable})"
    if tool_name == "place_order":
        return f"Order placed (status={data.get('status', 'placed')}, total INR {data.get('total_inr', 0)})"
    if tool_name == "track_order":
        return f"Order status: {data.get('status', 'unknown')}"
    if tool_name == "cancel_order":
        return f"Order cancelled (status={data.get('status', 'cancelled')})"
    return "Completed"


class MCPToolRouter:
    """Connects to /mcp via official MCP Streamable HTTP client with bearer auth."""

    def __init__(self, mcp_url: str, bearer_token: str) -> None:
        self.mcp_url = mcp_url
        self._headers = {"Authorization": f"Bearer {bearer_token}"}

    async def list_tools(self) -> list[dict[str, Any]]:
        """Discover tool schemas from the live MCP server, filtered to the 8 allowed tools."""
        async with httpx.AsyncClient(headers=self._headers, timeout=30.0) as http_client:
            async with streamable_http_client(self.mcp_url, http_client=http_client) as (
                read,
                write,
                _,
            ):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    resp = await session.list_tools()
                    return [
                        {
                            "name": t.name,
                            "description": t.description or "",
                            "inputSchema": t.inputSchema or {"type": "object", "properties": {}},
                        }
                        for t in resp.tools
                        if t.name in ALLOWED_TOOL_NAMES
                    ]

    async def execute_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        *,
        order: int,
    ) -> tuple[dict[str, Any], ToolTraceItem]:
        """Validate allowlist and execute exactly one tool call via official MCP client."""
        if tool_name not in ALLOWED_TOOL_NAMES:
            err_result = {
                "success": False,
                "data": None,
                "error": {
                    "code": "disallowed_tool",
                    "message": f"Tool '{tool_name}' is not allowed.",
                },
            }
            trace = ToolTraceItem(
                order=order,
                tool_name=tool_name,
                status="failed",
                summary=f"Blocked disallowed tool '{tool_name}'",
                error_code="disallowed_tool",
            )
            return err_result, trace

        # Strip any attempted user_id injection defensively
        safe_args = {k: v for k, v in (arguments or {}).items() if k != "user_id"}

        async with httpx.AsyncClient(headers=self._headers, timeout=30.0) as http_client:
            async with streamable_http_client(self.mcp_url, http_client=http_client) as (
                read,
                write,
                _,
            ):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    raw_res = await session.call_tool(tool_name, safe_args)
                    result = _extract_result_dict(raw_res)

        ok = bool(result.get("success"))
        err_code = None if ok else (result.get("error") or {}).get("code", "tool_error")
        trace = ToolTraceItem(
            order=order,
            tool_name=tool_name,
            status="completed" if ok else "failed",
            summary=_summarize_tool_result(tool_name, result),
            error_code=err_code,
        )
        return result, trace
