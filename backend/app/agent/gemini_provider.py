"""Gemini primary LLM provider using the official Generative Language REST API.

Authentication is sent strictly via the ``x-goog-api-key`` HTTP header —
never in URL query parameters.
"""

from __future__ import annotations

import copy
import logging
import uuid
from typing import Any

import httpx

from app.agent.provider import LLMProvider, ProviderError, ProviderToolCall, ProviderTurn

logger = logging.getLogger(__name__)

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"


def _to_gemini_contents(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    contents: list[dict[str, Any]] = []
    for msg in messages:
        role = msg.get("role")
        if role == "user":
            contents.append({"role": "user", "parts": [{"text": str(msg.get("content", ""))}]})
        elif role == "assistant":
            parts: list[dict[str, Any]] = []
            if msg.get("content"):
                parts.append({"text": str(msg["content"])})
            for tc in msg.get("tool_calls", []):
                raw_part = tc.get("raw_part")
                if isinstance(raw_part, dict):
                    # Preserve complete original functionCall part (incl. thoughtSignature)
                    parts.append(copy.deepcopy(raw_part))
                else:
                    parts.append(
                        {
                            "functionCall": {
                                "name": tc["name"],
                                "args": tc.get("arguments", {}),
                            }
                        }
                    )
            if parts:
                contents.append({"role": "model", "parts": parts})
        elif role == "tool":
            contents.append(
                {
                    "role": "user",
                    "parts": [
                        {
                            "functionResponse": {
                                "name": msg["name"],
                                "response": {"result": msg["result"]},
                            }
                        }
                    ],
                }
            )
    return contents


def _to_gemini_tools(tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not tools:
        return []
    declarations = []
    for t in tools:
        schema = t.get("inputSchema") or {"type": "object", "properties": {}}
        declarations.append(
            {
                "name": t["name"],
                "description": t.get("description", ""),
                "parameters": schema,
            }
        )
    return [{"functionDeclarations": declarations}]


async def list_gemini_generate_models(
    api_key: str,
    *,
    timeout_seconds: float = 15.0,
) -> list[str]:
    """Discover Gemini models supporting ``generateContent`` using header auth only."""
    cleaned = api_key.strip()
    if not cleaned:
        raise ProviderError(
            "gemini", "not_configured", "Gemini API key is not configured.", retryable=False
        )
    async with httpx.AsyncClient(timeout=timeout_seconds) as client:
        resp = await client.get(
            GEMINI_API_BASE,
            headers={"x-goog-api-key": cleaned},
        )
    if resp.status_code != 200:
        raise ProviderError(
            "gemini",
            "auth_error" if resp.status_code in (401, 403) else "model_discovery_failed",
            f"Gemini model discovery returned HTTP {resp.status_code}.",
            retryable=False,
        )
    models = resp.json().get("models") or []
    supported: list[str] = []
    for m in models:
        methods = m.get("supportedGenerationMethods") or []
        name = str(m.get("name", ""))
        if "generateContent" in methods and name.startswith("models/"):
            supported.append(name.removeprefix("models/"))
    return supported


class GeminiProvider(LLMProvider):
    name = "gemini"

    def __init__(
        self,
        *,
        api_key: str | None,
        model: str = "gemini-3-flash-preview",
        timeout_seconds: float = 30.0,
        max_retries: int = 1,
    ) -> None:
        self.api_key = (api_key or "").strip()
        self.model = model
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
                self.name, "not_configured", "Gemini API key is not configured.", retryable=True
            )

        url = f"{GEMINI_API_BASE}/{self.model}:generateContent"
        headers = {
            "x-goog-api-key": self.api_key,
            "Content-Type": "application/json",
        }
        body: dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": _to_gemini_contents(messages),
            "generationConfig": {"temperature": 0.2},
        }
        gemini_tools = _to_gemini_tools(tools)
        if gemini_tools:
            body["tools"] = gemini_tools

        last_err: ProviderError | None = None
        for attempt in range(self.max_retries + 1):
            try:
                async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                    resp = await client.post(url, headers=headers, json=body)
                if resp.status_code == 429:
                    last_err = ProviderError(
                        self.name, "rate_limit", "Gemini rate limit reached.", retryable=True
                    )
                elif resp.status_code == 402:
                    raise ProviderError(
                        self.name,
                        "billing_required",
                        "Gemini unavailable due to billing requirement (HTTP 402).",
                        retryable=True,
                    )
                elif resp.status_code == 404:
                    raise ProviderError(
                        self.name,
                        "model_not_found",
                        f"Configured Gemini model '{self.model}' was not found (HTTP 404).",
                        retryable=True,
                    )
                elif resp.status_code >= 500:
                    last_err = ProviderError(
                        self.name,
                        "server_error",
                        f"Gemini returned HTTP {resp.status_code}.",
                        retryable=True,
                    )
                elif resp.status_code in (401, 403):
                    raise ProviderError(
                        self.name,
                        "auth_error",
                        "Gemini authentication failed.",
                        retryable=True,
                    )
                elif resp.status_code >= 400:
                    raise ProviderError(
                        self.name,
                        "bad_request",
                        f"Gemini rejected request (HTTP {resp.status_code}).",
                        retryable=False,
                    )
                else:
                    return self._parse_response(resp.json())
            except httpx.TimeoutException:
                last_err = ProviderError(
                    self.name, "timeout", "Gemini request timed out.", retryable=True
                )
            except httpx.RequestError:
                last_err = ProviderError(
                    self.name, "outage", "Gemini endpoint unreachable.", retryable=True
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
        candidates = data.get("candidates") or []
        if not candidates:
            return ProviderTurn(
                text="I could not generate a response. Please try again.",
                provider_name=self.name,
            )
        parts = candidates[0].get("content", {}).get("parts", [])
        text_chunks: list[str] = []
        tool_calls: list[ProviderToolCall] = []
        for part in parts:
            if "text" in part and part["text"]:
                text_chunks.append(str(part["text"]))
            if "functionCall" in part:
                fc = part["functionCall"]
                tool_calls.append(
                    ProviderToolCall(
                        id=str(uuid.uuid4()),
                        name=str(fc.get("name", "")),
                        arguments=dict(fc.get("args") or {}),
                        raw_part=copy.deepcopy(part),
                    )
                )
        return ProviderTurn(
            text="\n".join(text_chunks).strip() if text_chunks else None,
            tool_calls=tool_calls,
            provider_name=self.name,
        )
