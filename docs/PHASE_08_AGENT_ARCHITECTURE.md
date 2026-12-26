# Phase 08 Genie AI Agent Architecture — Twiggy Genie (M4)

**Date:** 2026-12-26  
**Package:** `backend/app/agent/`  
**Scope:** Conversational Genie AI Agent using **Gemini** (primary) + **DeepSeek** (bounded fallback), official Python MCP SDK client connecting to `/mcp`, user-scoped conversation management, visible structured tool traces, and real SSE streaming. **No full chat frontend implemented.**

---

## 1. Provider Abstraction & Bounded Fallback

- **`provider.py`:** `LLMProvider` abstract interface, `ProviderTurn`, `ProviderToolCall`, `ProviderError` (with explicit `retryable` flag).
- **`gemini_provider.py`:** Official Gemini REST API (`generativelanguage.googleapis.com/v1beta/models/{model}:generateContent`), `functionDeclarations`, bounded retries, explicit timeout (`llm_timeout_seconds=30.0`, `llm_max_retries=1`).
- **`deepseek_provider.py`:** Official DeepSeek OpenAI-compatible REST API (`https://api.deepseek.com/chat/completions`), `tools`, bounded retries, explicit timeout.
- **`fallback.py`:** `FallbackProvider` invokes DeepSeek **only** on retryable provider errors (`timeout`, `rate_limit`, `outage`, `server_error`). Non-retryable `bad_request` and user safety rejections do **not** trigger fallback. Tool execution runs outside provider selection so fallback **never** causes duplicate tool execution.
- **API keys:** Verified present (non-placeholder) in `backend/.env`; kept strictly backend-only and never logged or returned.

---

## 2. Official MCP Client Integration

- **`tool_router.py`:** Connects to `/mcp` using the official `mcp.client.streamable_http.streamable_http_client` + `ClientSession`, forwarding the authenticated user's `Authorization: Bearer <token>`.
- **Zero direct commerce service imports** inside `backend/app/agent/`.
- **Strict 8-tool allowlist:** `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`. Any disallowed tool name is blocked (`disallowed_tool`); any `user_id` argument is stripped defensively.

---

## 3. Agent API Endpoints (`/api/v1/agent`)

| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| `POST` | `/api/v1/agent/chat` | Bearer | Multi-turn chat (`stream=false` JSON or `stream=true` real SSE) |
| `GET` | `/api/v1/agent/conversations` | Bearer | List conversations owned by authenticated user |
| `GET` | `/api/v1/agent/conversations/{id}` | Bearer | Retrieve conversation history & tool traces (owner-scoped) |
| `GET` | `/api/v1/agent/health` | Public | Provider config status & MCP tool count (zero secret leakage) |

### SSE Streaming Events (`stream=true`)
- `tool_started` — emitted right before MCP tool invocation
- `tool_completed` / `tool_failed` — emitted right after MCP tool returns
- `chunk` — assistant text response
- `final` — final `AgentChatResponse` payload

---

## 4. Conversation Management & Safety Rules

- Backed by the existing `conversation_sessions` PostgreSQL table for ownership/metadata (`model_used`, `title`, `status`) + bounded per-`(user_id, conversation_id)` message buffer (`agent_max_history_messages=20`). No new migration needed.
- System prompt (`prompts.py`) explicitly enforces: untrusted catalog data (`<untrusted_catalog_data>`), mandatory clarification on ambiguity, `preview_order` before confirmation, distinct two-step confirmation strictly above **₹2,000**, and honest allergen cross-contamination disclaimer.
- **Note on external live LLM verification:** Keys are configured in `backend/.env`; automated tests use deterministic mocked provider responses. Live external Gemini/DeepSeek API calls were not made during this test run.
