# Pre-Phase 09 Live AI Provider Smoke Test (Final) — Twiggy Genie

**Date:** 2026-12-26  
**Scope:** Real authenticated Gemini 3 multi-step conversation over real MCP Streamable HTTP, DeepSeek status check, and security verification. Zero secrets printed; zero `.env` values modified; zero real orders placed.

---

## 1. Live Results Summary (Real API Calls)

| Test | Type | Model / Target | Latency | Status |
| --- | --- | --- | ---: | --- |
| Turn 1: Search veg restaurants in Chennai | **Real Gemini 3 + Real MCP** | `gemini-3-flash-preview` → `search_restaurants` | `3839.0 ms` | **PASS (HTTP 200, `fallback=False`)** |
| Turn 2: Show menu of `R006` | **Real Gemini 3 + Real MCP** | `gemini-3-flash-preview` → `get_menu` | `4212.1 ms` | **PASS (HTTP 200, `fallback=False`)** |
| Turn 3: Add `D0126` (`Masala Dosa`) to cart | **Real Gemini 3 + Real MCP** | `gemini-3-flash-preview` → `add_to_cart` | `3851.0 ms` | **PASS (HTTP 200, `fallback=False`)** |
| Live DeepSeek request (prior smoke test) | **Real DeepSeek API** | `deepseek-chat` | `610.6 ms` | **FAIL (`billing_required`, HTTP 402, 0 retries)** |

## 2. Security Verification

- **Header-only auth:** `x-goog-api-key` used for Gemini; zero `?key=` in URLs.
- **No credential or `thoughtSignature` leakage:** `httpx` and `httpcore` suppressed to `WARNING`; `raw_part` / `thoughtSignature` kept strictly in internal `llm_messages` and never returned in responses, traces, or logs.
- **Unmodified assets:** No `.env`, migration, business logic, or original dataset modifications.

## 3. Automated Tests vs. Real Tests

- **Real external API tests:** Listed in Section 1 above (`gemini-3-flash-preview` 3-turn MCP flow **3/3 PASS**).
- **Deterministic mocked tests:** Full pytest suite in `backend/tests/` (covering `thoughtSignature` preservation, multi-tool metadata, DeepSeek `402` no-retry, fallback, MCP protocol, confirmations, safety engine, commerce, auth, import, DB models, config, health).
