# Pre-Phase 09 Live Integration Fix Report — Twiggy Genie

**Date:** 2026-12-26  
**Baseline before fixes:** `52 passed`  
**Regression suite after all fixes:** **`58 passed`** (see pytest run output)  
**Zero migrations, business logic, or dataset files modified.**

---

## 1. Root Causes & Fixes Applied

| # | Issue | Root Cause | Fix | Files Modified |
| ---: | --- | --- | --- | --- |
| 1 | Gemini API key leaked in `httpx` INFO log | Key sent via `?key=...` query param + `httpx` logged full URL at INFO | Moved auth strictly to `x-goog-api-key` HTTP header; set `httpx` & `httpcore` loggers to `WARNING` | `backend/app/agent/gemini_provider.py`, `backend/app/core/logging.py` |
| 2 | `MCPToolRouter` crashed with `TypeError` | `mcp==1.30.0` `streamable_http_client()` expects `http_client=httpx.AsyncClient(headers=...)`, not `headers=` | Wrapped calls in `async with httpx.AsyncClient(headers=self._headers, timeout=30.0)` and passed `http_client=` | `backend/app/agent/tool_router.py` |
| 3 | Gemini `gemini-2.0-flash` / `gemini-2.5-flash` returned `HTTP 404` | Models unavailable on `:generateContent` for configured key | Added safe `list_gemini_generate_models()`, verified **`gemini-3-flash-preview`**, updated default config | `backend/app/agent/gemini_provider.py`, `backend/app/core/config.py` |
| 4 | DeepSeek `HTTP 402` retried/generic error | No distinct `402` handler | Classified `402` as `billing_required`, `retryable=False` (0 retries) | `backend/app/agent/deepseek_provider.py` |
| 5 | **Gemini 3 turn-2 tool follow-up failed (`HTTP 400`)** | Reconstructing `functionCall` parts dropped Gemini 3 `thoughtSignature` metadata | Added `raw_part` field on `ProviderToolCall`, deep-copied original `functionCall` part verbatim in `GeminiProvider`, forwarded strictly inside internal `llm_messages` in `GenieAgent` (never leaked in API responses/traces/logs) | `backend/app/agent/provider.py`, `backend/app/agent/gemini_provider.py`, `backend/app/agent/agent.py` |

## 2. Live 3-Turn Gemini 3 + Real MCP Streamable HTTP Results

| Turn | User Message | MCP Tool Executed | Provider | Fallback | Latency | Status |
| ---: | --- | --- | --- | --- | ---: | --- |
| 1 | *"Find vegetarian restaurants in Chennai."* | `search_restaurants` (1 match: `Sweet House 6`) | `gemini-3-flash-preview` | `False` | `3839.0 ms` | **PASS (HTTP 200)** |
| 2 | *"Show the menu of Sweet House 6 (R006)."* | `get_menu` (2 dishes: `Masala Dosa`, `Jain Idli Sambar` + allergen disclaimer) | `gemini-3-flash-preview` | `False` | `4212.1 ms` | **PASS (HTTP 200)** |
| 3 | *"Add one Masala Dosa (D0126) to my cart."* | `add_to_cart` (1 item, subtotal INR `220`) | `gemini-3-flash-preview` | `False` | `3851.0 ms` | **PASS (HTTP 200)** |

*No real orders placed; isolated temp SQLite database used; zero API keys or bearer tokens printed.*

## 3. Remaining External Items

1. **DeepSeek account billing:** DeepSeek still returns `HTTP 402` (`billing_required`, 0 retries) until account balance is topped up.
2. **Gemini API key rotation:** Confirm your rotated key is active in `backend/.env` (the currently configured key authenticated cleanly via `x-goog-api-key` with zero URL/log leakage).
