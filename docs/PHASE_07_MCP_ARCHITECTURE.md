# Phase 07 MCP Architecture — Twiggy Genie (M3)

**Date:** 2026-12-26  
**Official SDK:** `mcp==1.30.0` (`FastMCP`, Streamable HTTP transport)  
**Endpoint:** `POST/GET/DELETE /mcp` (mounted directly inside FastAPI, zero 307 redirects)  
**Scope:** Remote Streamable HTTP MCP server with per-request bearer authentication, isolated per-invocation DB sessions, and **exactly eight required tools** reusing existing backend services. **No Gemini, DeepSeek, AI agent, or chat UI implemented.**

---

## 1. Architecture Overview

```text
MCP Client / Inspector (Authorization: Bearer <token>)
   │
   ▼
[MCPBearerAuthMiddleware]  ── validates token & expiry on EVERY /mcp HTTP request
   │ sets request-scoped ContextVar (mcp_bearer_token_ctx)
   ▼
[FastMCP Streamable HTTP (/mcp, stateless_http=True, json_response=True)]
   │ invokes one of 8 registered tools
   ▼
[open_authenticated_mcp_context()] ── opens fresh SQLAlchemy Session + resolves verified User
   │
   ▼
[Existing Services (NO duplicated logic)]
   ├── restaurant_service.py
   ├── cart_service.py
   ├── order_service.py
   ├── safety_engine.py
   ├── confirmation_service.py
   └── auth_service.py
```

---

## 2. Exactly Eight Registered Tools

| # | Tool Name | Existing Service Called | Purpose |
| ---: | --- | --- | --- |
| 1 | `search_restaurants` | `restaurant_service.list_restaurants` + `safety_engine.wrap_untrusted_catalog_text` | Search open restaurants using user profile defaults & filters |
| 2 | `get_menu` | `restaurant_service.get_restaurant_menu` + `safety_engine` | Retrieve menu filtered by user diet/allergens + safety disclaimer |
| 3 | `add_to_cart` | `cart_service.add_item_to_cart` | Add dish (server pricing, single-restaurant, Phase 5 safety) |
| 4 | `view_cart` | `cart_service.get_user_cart` | View authenticated user's active cart |
| 5 | `preview_order` | `order_service.preview_order` | Deterministic preview + INR total + confirmation count (`order_placed=false`) |
| 6 | `place_order` | `confirmation_service.place_order_with_confirmation` | Atomic single-use confirmation consumption & order creation |
| 7 | `track_order` | `order_service.get_user_order` | Retrieve status & lifecycle timestamps (owner-scoped) |
| 8 | `cancel_order` | `order_service.cancel_order` | Cancel eligible (`placed`/`accepted`) order (owner-scoped) |

---

## 3. Uniform Tool Envelope

**Success:**
```json
{ "success": true, "data": { ... }, "error": null }
```

**Failure:**
```json
{ "success": false, "data": null, "error": { "code": "...", "message": "..." } }
```

No raw ORM models, stack traces, database URLs, or bearer tokens are ever returned or logged.

---

## 4. Security & Isolation Design

- **No global authenticated user variable:** Bearer token is stored only in a request-scoped `ContextVar` and reset in `finally:`.
- **Fresh DB session per invocation:** `open_authenticated_mcp_context()` opens and closes an isolated SQLAlchemy `Session` for every tool call.
- **Per-request auth enforcement:** `MCPBearerAuthMiddleware` rejects missing, invalid, revoked, or expired tokens with HTTP `401` on every request to `/mcp`.
- **Untrusted catalog text:** `search_restaurants` and `get_menu` include `description_trust` metadata wrapping descriptions in `<untrusted_catalog_data instruction_authority="none">` while preserving original DB strings verbatim.
- **Confirmation enforcement:** `place_order` strictly requires valid `confirmation_id` + `confirmation_secret`, rejects `confirmed=true` shortcuts, enforces replay prevention, and requires two distinct confirmations for orders strictly above **₹2,000**.
