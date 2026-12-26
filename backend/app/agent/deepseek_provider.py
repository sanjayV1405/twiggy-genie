"""DeepSeek fallback LLM provider using the official OpenAI-compatible REST API."""

from __future__ import annotations

import json
import logging
import uuid
from typing import Any

import httpx

from app.agent.provider import LLMProvider, ProviderError, ProviderToolCall, ProviderTurn

logger = logging.getLogger(__name__)


def _to_openai_messages(
    system_prompt: str, messages: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = [{"role": "system", "content": system_prompt}]
    for msg in messages:
        role = msg.get("role")
        if role == "user":
            out.append({"role": "user", "content": str(msg.get("content", ""))})
        elif role == "assistant":
            entry: dict[str, Any] = {"role": "assistant"}
            if msg.get("content"):
                entry["content"] = str(msg["content"])
            else:
                entry["content"] = None
            tcs = msg.get("tool_calls") or []
            if tcs:
                entry["tool_calls"] = [
                    {
                        "id": tc.get("id") or str(uuid.uuid4()),
                        "type": "function",
                        "function": {
                            "name": tc["name"],
                            "arguments": json.dumps(tc.get("arguments", {})),
                        },
                    }
                    for tc in tcs
                ]
            out.append(entry)
        elif role == "tool":
            out.append(
                {
                    "role": "tool",
                    "tool_call_id": msg.get("tool_call_id") or str(uuid.uuid4()),
                    "content": json.dumps(msg["result"]),
                }
            )
    return out


def _to_openai_tools(tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": t["name"],
                "description": t.get("description", ""),
                "parameters": t.get("inputSchema") or {"type": "object", "properties": {}},
            },
        }
        for t in tools
    ]


class DeepSeekProvider(LLMProvider):
    name = "deepseek"

    def __init__(
        self,
        *,
        api_key: str | None,
        model: str = "deepseek-chat",
        base_url: str = "https://api.deepseek.com",
        timeout_seconds: float = 30.0,
        max_retries: int = 1,
    ) -> None:
        self.api_key = (api_key or "").strip()
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries

    async def generate(
        self,
        *,
        system_prompt: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> ProviderTurn:
        if not self.api_key:
            raise ProviderError(
                self.name, "not_configured", "DeepSeek API key is not configured.", retryable=False
            )

        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        body: dict[str, Any] = {
            "model": self.model,
            "messages": _to_openai_messages(system_prompt, messages),
            "temperature": 0.2,
        }
        if tools:
            body["tools"] = _to_openai_tools(tools)

        last_err: ProviderError | None = None
        for attempt in range(self.max_retries + 1):
            try:
                async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                    resp = await client.post(url, headers=headers, json=body)
                if resp.status_code == 429:
                    last_err = ProviderError(
                        self.name, "rate_limit", "DeepSeek rate limit reached.", retryable=True
                    )
                elif resp.status_code == 402:
                    raise ProviderError(
                        self.name,
                        "billing_required",
                        "DeepSeek is unavailable due to insufficient balance / billing required (HTTP 402).",
                        retryable=False,
                    )
                elif resp.status_code >= 500:
                    last_err = ProviderError(
                        self.name,
                        "server_error",
                        f"DeepSeek returned HTTP {resp.status_code}.",
                        retryable=True,
                    )
                elif resp.status_code in (401, 403):
                    raise ProviderError(
                        self.name,
                        "auth_error",
                        "DeepSeek authentication failed.",
                        retryable=False,
                    )
                elif resp.status_code >= 400:
                    raise ProviderError(
                        self.name,
                        "bad_request",
                        f"DeepSeek rejected request (HTTP {resp.status_code}).",
                        retryable=False,
                    )
                else:
                    return self._parse_response(resp.json())
            except httpx.TimeoutException:
                last_err = ProviderError(
                    self.name, "timeout", "DeepSeek request timed out.", retryable=True
                )
            except httpx.RequestError:
                last_err = ProviderError(
                    self.name, "outage", "DeepSeek endpoint unreachable.", retryable=True
                )

            if last_err and attempt < self.max_retries:
                logger.warning(
                    "Provider retry",
                    extra={"extra_fields": {"provider": self.name, "category": last_err.category}},
                )
                continue
            break

        assert last_err is not None
        raise last_err

    def _parse_response(self, data: dict[str, Any]) -> ProviderTurn:
        choices = data.get("choices") or []
        if not choices:
            return ProviderTurn(text="I could not generate a response. Please try again.", provider_name=self.name)
        message = choices[0].get("message", {})
        text = message.get("content")
        tool_calls: list[ProviderToolCall] = []
        for tc in message.get("tool_calls") or []:
            fn = tc.get("function", {})
            raw_args = fn.get("arguments", "{}")
            try:
                args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
            except json.JSONDecodeError:
                args = {}
            tool_calls.append(
                ProviderToolCall(
                    id=str(tc.get("id") or uuid.uuid4()),
                    name=str(fn.get("name", "")),
                    arguments=args if isinstance(args, dict) else {},
                )
            )
        return ProviderTurn(
            text=str(text).strip() if text else None,
            tool_calls=tool_calls,
            provider_name=self.name,
        )
