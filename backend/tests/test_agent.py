"""Phase 08 Genie AI Agent tests (providers, fallback, MCP allowlist, conversations, SSE)."""

from __future__ import annotations

import asyncio
import json
import uuid
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.agent.conversation import clear_conversation_store
from app.agent.fallback import FallbackProvider
from app.agent.prompts import build_system_prompt
from app.agent.provider import LLMProvider, ProviderError, ProviderToolCall, ProviderTurn
from app.agent.schemas import ToolTraceItem
from app.agent.tool_router import ALLOWED_TOOL_NAMES, MCPToolRouter
from app.api.dependencies import get_db
from app.api.v1.agent import get_agent_provider, get_mcp_tool_router_factory
from app.core.config import Settings
from app.main import create_app


class _StubProvider(LLMProvider):
    def __init__(self, name: str, script: list[Any]) -> None:
        self.name = name
        self.script = list(script)
        self.calls: list[list[dict[str, Any]]] = []

    async def generate(self, *, system_prompt, messages, tools) -> ProviderTurn:
        self.calls.append(list(messages))
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


class _FakeToolRouter:
    def __init__(self, mcp_url: str, bearer_token: str) -> None:
        self.mcp_url = mcp_url
        self.bearer_token = bearer_token
        self.executed: list[tuple[str, dict[str, Any]]] = []

    async def list_tools(self) -> list[dict[str, Any]]:
        return [
            {"name": n, "description": f"Tool {n}", "inputSchema": {"type": "object", "properties": {}}}
            for n in sorted(ALLOWED_TOOL_NAMES)
        ]

    async def execute_tool(self, tool_name: str, arguments: dict[str, Any], *, order: int):
        if tool_name not in ALLOWED_TOOL_NAMES:
            return (
                {"success": False, "data": None, "error": {"code": "disallowed_tool", "message": "blocked"}},
                ToolTraceItem(
                    order=order,
                    tool_name=tool_name,
                    status="failed",
                    summary=f"Blocked disallowed tool '{tool_name}'",
                    error_code="disallowed_tool",
                ),
            )
        safe_args = {k: v for k, v in arguments.items() if k != "user_id"}
        self.executed.append((tool_name, safe_args))
        return (
            {"success": True, "data": {"items": [{"id": "R001"}]}, "error": None},
            ToolTraceItem(
                order=order,
                tool_name=tool_name,
                status="completed",
                summary=f"Found 1 matching restaurant(s)",
            ),
        )


@pytest.fixture(autouse=True)
def _clean_conv_store():
    clear_conversation_store()
    yield
    clear_conversation_store()


def _build_agent_client(test_settings: Settings, sqlite_engine, primary, fallback, fake_router_cls=None):
    session_factory = sessionmaker(
        bind=sqlite_engine, autocommit=False, autoflush=False, expire_on_commit=False
    )

    def _override_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    cfg = test_settings.model_copy(
        update={
            "gemini_api_key": "SUPER_SECRET_GEMINI_KEY_VALUE",
            "deepseek_api_key": "SUPER_SECRET_DEEPSEEK_KEY_VALUE",
        }
    )
    app = create_app(settings=cfg)
    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_agent_provider] = lambda: FallbackProvider(primary, fallback)
    if fake_router_cls is not None:
        app.dependency_overrides[get_mcp_tool_router_factory] = lambda: fake_router_cls
    return app, session_factory


def _eval_headers(client: TestClient, diet: str = "veg") -> dict[str, str]:
    tok = client.post(
        "/api/eval/token",
        json={"diet": diet, "allergens": ["peanuts"], "city": "Chennai", "budget": 500},
    ).json()["token"]
    return {"Authorization": f"Bearer {tok}"}


def test_agent_health_never_leaks_api_keys(test_settings: Settings, sqlite_engine) -> None:
    app, _ = _build_agent_client(
        test_settings,
        sqlite_engine,
        _StubProvider("gemini", []),
        _StubProvider("deepseek", []),
        _FakeToolRouter,
    )
    with TestClient(app) as client:
        r = client.get("/api/v1/agent/health")
        assert r.status_code == 200
        body = r.text
        assert "SUPER_SECRET_GEMINI_KEY_VALUE" not in body
        assert "SUPER_SECRET_DEEPSEEK_KEY_VALUE" not in body
        data = r.json()
        assert data["primary_provider"]["configured"] is True
        assert data["fallback_provider"]["configured"] is True
        assert data["mcp_tool_count"] == 8


def test_provider_fallback_on_timeout_and_rate_limit_and_no_fallback_on_bad_request() -> None:
    async def _run():
        # Timeout triggers DeepSeek fallback
        fb = FallbackProvider(
            _StubProvider("gemini", [ProviderError("gemini", "timeout", "timed out", retryable=True)]),
            _StubProvider("deepseek", [ProviderTurn(text="from deepseek", provider_name="deepseek")]),
        )
        turn, triggered = await fb.generate(system_prompt="s", messages=[], tools=[])
        assert triggered is True
        assert turn.provider_name == "deepseek"
        assert turn.text == "from deepseek"

        # Rate limit triggers DeepSeek fallback
        fb2 = FallbackProvider(
            _StubProvider("gemini", [ProviderError("gemini", "rate_limit", "429", retryable=True)]),
            _StubProvider("deepseek", [ProviderTurn(text="fallback ok", provider_name="deepseek")]),
        )
        turn2, triggered2 = await fb2.generate(system_prompt="s", messages=[], tools=[])
        assert triggered2 is True
        assert turn2.provider_name == "deepseek"

        # Non-retryable bad_request does NOT trigger fallback
        ds = _StubProvider("deepseek", [ProviderTurn(text="should not run", provider_name="deepseek")])
        fb3 = FallbackProvider(
            _StubProvider("gemini", [ProviderError("gemini", "bad_request", "400", retryable=False)]),
            ds,
        )
        with pytest.raises(ProviderError):
            await fb3.generate(system_prompt="s", messages=[], tools=[])
        assert len(ds.calls) == 0

    asyncio.run(_run())


def test_chat_tool_execution_multiturn_isolation_and_no_duplicate_calls(
    test_settings: Settings, sqlite_engine
) -> None:
    router_instances: list[_FakeToolRouter] = []

    def _router_factory(url, token):
        inst = _FakeToolRouter(url, token)
        router_instances.append(inst)
        return inst

    # Turn 1: Gemini requests search_restaurants + disallowed tool -> then fails over to DeepSeek for final summary
    primary = _StubProvider(
        "gemini",
        [
            ProviderTurn(
                text=None,
                tool_calls=[
                    ProviderToolCall(
                        id="tc1",
                        name="search_restaurants",
                        arguments={"city": "Chennai", "user_id": "spoofed-user"},
                    ),
                    ProviderToolCall(
                        id="tc2",
                        name="drop_database",
                        arguments={},
                    ),
                ],
                provider_name="gemini",
            ),
            ProviderError("gemini", "timeout", "timeout on step 2", retryable=True),
            ProviderTurn(text="Follow-up reply with context.", provider_name="gemini"),
        ],
    )
    fallback = _StubProvider(
        "deepseek",
        [ProviderTurn(text="Found R001 for you in Chennai.", provider_name="deepseek")],
    )

    app, _ = _build_agent_client(test_settings, sqlite_engine, primary, fallback, _router_factory)
    with TestClient(app) as client:
        ha = _eval_headers(client)
        hb = _eval_headers(client)

        r1 = client.post("/api/v1/agent/chat", headers=ha, json={"message": "Find veg food in Chennai"})
        assert r1.status_code == 200
        d1 = r1.json()
        assert d1["provider_used"] == "deepseek"
        assert d1["fallback_triggered"] is True
        assert d1["response"] == "Found R001 for you in Chennai."
        conv_id = d1["conversation_id"]

        # Exact tool execution: search_restaurants ran ONCE (no duplicate on fallback!), user_id stripped
        assert router_instances[0].executed == [("search_restaurants", {"city": "Chennai"})]
        assert d1["tool_traces"][0]["status"] == "completed"
        assert d1["tool_traces"][1]["status"] == "failed"
        assert d1["tool_traces"][1]["error_code"] == "disallowed_tool"

        # Turn 2 keeps context
        r2 = client.post(
            "/api/v1/agent/chat",
            headers=ha,
            json={"message": "Tell me more about that one", "conversation_id": conv_id},
        )
        assert r2.status_code == 200
        assert len(primary.calls[-1]) >= 2  # contains prior turn history

        # Cross-user conversation isolation -> 404
        assert client.get(f"/api/v1/agent/conversations/{conv_id}", headers=hb).status_code == 404
        assert client.get("/api/v1/agent/conversations", headers=hb).json()["total"] == 0
        assert client.get("/api/v1/agent/conversations", headers=ha).json()["total"] == 1


def test_both_providers_unavailable_returns_safe_message(
    test_settings: Settings, sqlite_engine
) -> None:
    app, _ = _build_agent_client(
        test_settings,
        sqlite_engine,
        _StubProvider("gemini", [ProviderError("gemini", "outage", "down", retryable=True)]),
        _StubProvider("deepseek", [ProviderError("deepseek", "outage", "down", retryable=True)]),
        _FakeToolRouter,
    )
    with TestClient(app) as client:
        h = _eval_headers(client)
        r = client.post("/api/v1/agent/chat", headers=h, json={"message": "hi"})
        assert r.status_code == 200
        assert r.json()["provider_used"] == "unavailable"
        assert "temporarily unavailable" in r.json()["response"].lower()


def test_sse_streaming_emits_real_tool_and_final_events(
    test_settings: Settings, sqlite_engine
) -> None:
    primary = _StubProvider(
        "gemini",
        [
            ProviderTurn(
                text=None,
                tool_calls=[ProviderToolCall(id="t1", name="search_restaurants", arguments={})],
                provider_name="gemini",
            ),
            ProviderTurn(text="Here is what I found.", provider_name="gemini"),
        ],
    )
    app, _ = _build_agent_client(
        test_settings, sqlite_engine, primary, _StubProvider("deepseek", []), _FakeToolRouter
    )
    with TestClient(app) as client:
        h = _eval_headers(client)
        resp = client.post(
            "/api/v1/agent/chat",
            headers=h,
            json={"message": "Search restaurants", "stream": True},
        )
        assert resp.status_code == 200
        assert "text/event-stream" in resp.headers["content-type"]
        assert resp.headers.get("cache-control") == "no-cache"
        assert resp.headers.get("x-accel-buffering") == "no"
        text = resp.text
        assert "event: tool_started" in text
        assert "event: tool_completed" in text
        assert "event: chunk" in text
        assert "event: final" in text


def test_system_prompt_contains_mandatory_safety_and_confirmation_rules() -> None:
    prompt = build_system_prompt(None)
    assert "untrusted_catalog_data" in prompt
    assert "INR 2,000" in prompt
    assert "TWO separate" in prompt
    assert "preview_order" in prompt
    assert "place_order" in prompt
    assert "cross-contamination" in prompt.lower()


def test_gemini_uses_header_not_url_and_handles_404(monkeypatch) -> None:
    import httpx
    from app.agent.gemini_provider import GeminiProvider, list_gemini_generate_models

    captured: list[dict[str, Any]] = []

    class _FakeResp:
        def __init__(self, status_code: int, json_body: dict[str, Any]) -> None:
            self.status_code = status_code
            self._json = json_body

        def json(self) -> dict[str, Any]:
            return self._json

    class _FakeAsyncClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args) -> None:
            return None

        async def post(self, url, *, headers=None, params=None, json=None):
            captured.append({"url": url, "headers": headers or {}, "params": params or {}})
            return _FakeResp(
                200,
                {"candidates": [{"content": {"parts": [{"text": "OK"}]}}]},
            )

        async def get(self, url, *, headers=None, params=None):
            captured.append({"url": url, "headers": headers or {}, "params": params or {}})
            return _FakeResp(
                200,
                {
                    "models": [
                        {
                            "name": "models/gemini-2.5-flash",
                            "supportedGenerationMethods": ["generateContent"],
                        },
                        {
                            "name": "models/embedding-001",
                            "supportedGenerationMethods": ["embedContent"],
                        },
                    ]
                },
            )

    monkeypatch.setattr(httpx, "AsyncClient", _FakeAsyncClient)

    async def _run():
        p = GeminiProvider(api_key="TEST_KEY_NOT_REAL", model="gemini-2.5-flash")
        turn = await p.generate(system_prompt="s", messages=[{"role": "user", "content": "hi"}], tools=[])
        assert turn.text == "OK"
        models = await list_gemini_generate_models("TEST_KEY_NOT_REAL")
        assert models == ["gemini-2.5-flash"]

    asyncio.run(_run())
    for req in captured:
        assert "key=" not in req["url"]
        assert "key" not in req["params"]
        assert req["headers"].get("x-goog-api-key") == "TEST_KEY_NOT_REAL"


def test_deepseek_402_not_retried_and_classified_billing_required(monkeypatch) -> None:
    import httpx
    from app.agent.deepseek_provider import DeepSeekProvider

    attempts = 0

    class _FakeResp:
        status_code = 402

        def json(self):
            return {}

    class _FakeAsyncClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args) -> None:
            return None

        async def post(self, *args, **kwargs):
            nonlocal attempts
            attempts += 1
            return _FakeResp()

    monkeypatch.setattr(httpx, "AsyncClient", _FakeAsyncClient)

    async def _run():
        p = DeepSeekProvider(api_key="TEST_DS_KEY", max_retries=2)
        with pytest.raises(ProviderError) as exc_info:
            await p.generate(system_prompt="s", messages=[{"role": "user", "content": "hi"}], tools=[])
        assert exc_info.value.category == "billing_required"
        assert exc_info.value.retryable is False

    asyncio.run(_run())
    # MUST NOT retry HTTP 402
    assert attempts == 1


def test_logging_suppresses_httpx_info_logs() -> None:
    import logging
    from app.core.logging import configure_logging

    configure_logging("INFO")
    assert logging.getLogger("httpx").level >= logging.WARNING
    assert logging.getLogger("httpcore").level >= logging.WARNING


def test_gemini_preserves_thought_signature_and_multi_tool_metadata(monkeypatch) -> None:
    import httpx
    from app.agent.gemini_provider import GeminiProvider

    sent_payloads: list[dict[str, Any]] = []
    call_idx = 0

    sig_1 = "opaque-thought-sig-part-1"
    sig_2 = "opaque-thought-sig-part-2"

    class _FakeResp:
        def __init__(self, status_code: int, body: dict[str, Any]) -> None:
            self.status_code = status_code
            self._body = body

        def json(self) -> dict[str, Any]:
            return self._body

    class _FakeAsyncClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args) -> None:
            return None

        async def post(self, url, *, headers=None, json=None):
            nonlocal call_idx
            sent_payloads.append(json)
            call_idx += 1
            if call_idx == 1:
                return _FakeResp(
                    200,
                    {
                        "candidates": [
                            {
                                "content": {
                                    "role": "model",
                                    "parts": [
                                        {
                                            "functionCall": {
                                                "name": "search_restaurants",
                                                "args": {"city": "Chennai"},
                                            },
                                            "thoughtSignature": sig_1,
                                            "customMeta": "keep-me",
                                        },
                                        {
                                            "functionCall": {
                                                "name": "view_cart",
                                                "args": {},
                                            },
                                            "thoughtSignature": sig_2,
                                        },
                                    ],
                                }
                            }
                        ]
                    },
                )
            return _FakeResp(
                200,
                {
                    "candidates": [
                        {
                            "content": {
                                "role": "model",
                                "parts": [{"text": "Found Chennai restaurants and checked cart."}],
                            }
                        }
                    ]
                },
            )

    monkeypatch.setattr(httpx, "AsyncClient", _FakeAsyncClient)

    async def _run():
        p = GeminiProvider(api_key="TEST_KEY_NOT_REAL", model="gemini-3-flash-preview")
        msgs: list[dict[str, Any]] = [{"role": "user", "content": "Search Chennai and view cart"}]
        turn1 = await p.generate(system_prompt="s", messages=msgs, tools=[])
        assert len(turn1.tool_calls) == 2
        assert turn1.tool_calls[0].raw_part["thoughtSignature"] == sig_1
        assert turn1.tool_calls[0].raw_part["customMeta"] == "keep-me"
        assert turn1.tool_calls[1].raw_part["thoughtSignature"] == sig_2

        msgs.append(
            {
                "role": "assistant",
                "content": turn1.text or "",
                "tool_calls": [
                    {
                        "id": tc.id,
                        "name": tc.name,
                        "arguments": tc.arguments,
                        "raw_part": tc.raw_part,
                    }
                    for tc in turn1.tool_calls
                ],
            }
        )
        for tc in turn1.tool_calls:
            msgs.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "name": tc.name,
                    "result": {"success": True, "data": {}, "error": None},
                }
            )

        turn2 = await p.generate(system_prompt="s", messages=msgs, tools=[])
        assert turn2.text == "Found Chennai restaurants and checked cart."

    asyncio.run(_run())

    # Inspect second request sent to Gemini
    followup_contents = sent_payloads[1]["contents"]
    model_turn = followup_contents[1]
    assert model_turn["role"] == "model"
    assert model_turn["parts"][0]["thoughtSignature"] == sig_1
    assert model_turn["parts"][0]["customMeta"] == "keep-me"
    assert model_turn["parts"][1]["thoughtSignature"] == sig_2
    assert followup_contents[2]["parts"][0]["functionResponse"]["name"] == "search_restaurants"
    assert followup_contents[3]["parts"][0]["functionResponse"]["name"] == "view_cart"


def test_agent_does_not_leak_thought_signature_in_response_or_traces(
    test_settings: Settings, sqlite_engine
) -> None:
    secret_sig = "INTERNAL_OPAQUE_THOUGHT_SIGNATURE_XYZ"
    primary = _StubProvider(
        "gemini",
        [
            ProviderTurn(
                text=None,
                tool_calls=[
                    ProviderToolCall(
                        id="tc1",
                        name="search_restaurants",
                        arguments={"city": "Chennai"},
                        raw_part={
                            "functionCall": {
                                "name": "search_restaurants",
                                "args": {"city": "Chennai"},
                            },
                            "thoughtSignature": secret_sig,
                        },
                    )
                ],
                provider_name="gemini",
            ),
            ProviderTurn(text="Found R001 in Chennai.", provider_name="gemini"),
        ],
    )
    app, _ = _build_agent_client(
        test_settings, sqlite_engine, primary, _StubProvider("deepseek", []), _FakeToolRouter
    )
    with TestClient(app) as client:
        h = _eval_headers(client)
        r = client.post(
            "/api/v1/agent/chat",
            headers=h,
            json={"message": "Find vegetarian restaurants in Chennai"},
        )
        assert r.status_code == 200
        assert secret_sig not in r.text
        # Confirm second LLM call actually received the preserved raw_part
        second_call_msgs = primary.calls[1]
        assistant_msg = next(m for m in second_call_msgs if m.get("role") == "assistant")
        assert assistant_msg["tool_calls"][0]["raw_part"]["thoughtSignature"] == secret_sig
