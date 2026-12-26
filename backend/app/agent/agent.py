"""Genie AI Agent orchestrator using FallbackProvider + official MCP client."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

from app.agent.conversation import (
    append_messages,
    get_history_for_llm,
    make_assistant_record,
    make_user_record,
)
from app.agent.deepseek_provider import DeepSeekProvider
from app.agent.fallback import FallbackProvider
from app.agent.gemini_provider import GeminiProvider
from app.agent.prompts import build_system_prompt
from app.agent.provider import ProviderError
from app.agent.schemas import AgentChatResponse, ToolTraceItem
from app.agent.tool_router import MCPToolRouter
from app.core.config import Settings
from app.models.session import ConversationSession
from app.models.user import User, UserProfile


def build_default_fallback_provider(settings: Settings) -> FallbackProvider:
    primary = GeminiProvider(
        api_key=settings.gemini_api_key,
        model=settings.gemini_model,
        timeout_seconds=settings.llm_timeout_seconds,
        max_retries=settings.llm_max_retries,
    )
    fallback = DeepSeekProvider(
        api_key=settings.deepseek_api_key,
        model=settings.deepseek_model,
        base_url=settings.deepseek_base_url,
        timeout_seconds=settings.llm_timeout_seconds,
        max_retries=settings.llm_max_retries,
    )
    return FallbackProvider(primary=primary, fallback=fallback)


class GenieAgent:
    """Runs bounded tool-calling turns routed strictly through the official MCP server."""

    def __init__(
        self,
        *,
        provider: FallbackProvider,
        tool_router: MCPToolRouter,
        max_tool_steps: int = 6,
        max_history_messages: int = 20,
    ) -> None:
        self.provider = provider
        self.tool_router = tool_router
        self.max_tool_steps = max_tool_steps
        self.max_history_messages = max_history_messages

    async def run_chat(
        self,
        *,
        db,
        user: User,
        profile: UserProfile | None,
        session_row: ConversationSession,
        user_message: str,
    ) -> AgentChatResponse:
        system_prompt = build_system_prompt(profile)
        history = get_history_for_llm(
            user.id, session_row.id, max_messages=self.max_history_messages
        )
        llm_messages: list[dict[str, Any]] = list(history)
        llm_messages.append({"role": "user", "content": user_message})

        tools = await self.tool_router.list_tools()
        traces: list[ToolTraceItem] = []
        provider_used = self.provider.primary.name
        fallback_triggered = False
        final_text = ""

        for _ in range(self.max_tool_steps):
            try:
                turn, used_fb = await self.provider.generate(
                    system_prompt=system_prompt,
                    messages=llm_messages,
                    tools=tools,
                )
            except ProviderError:
                final_text = (
                    "Both AI providers are temporarily unavailable. Please try again in a moment."
                )
                provider_used = "unavailable"
                break

            provider_used = turn.provider_name or provider_used
            if used_fb:
                fallback_triggered = True

            if not turn.tool_calls:
                final_text = turn.text or "I'm ready to help with your order."
                break

            # Append assistant tool-call turn once (no duplicate execution on fallback)
            llm_messages.append(
                {
                    "role": "assistant",
                    "content": turn.text or "",
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "name": tc.name,
                            "arguments": tc.arguments,
                            "raw_part": tc.raw_part,
                        }
                        for tc in turn.tool_calls
                    ],
                }
            )
            for tc in turn.tool_calls:
                result, trace = await self.tool_router.execute_tool(
                    tc.name,
                    tc.arguments,
                    order=len(traces) + 1,
                )
                traces.append(trace)
                llm_messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "name": tc.name,
                        "result": result,
                    }
                )
        else:
            if not final_text:
                final_text = (
                    "I reached the maximum tool-call steps for this turn. "
                    "Please refine or clarify your request."
                )

        session_row.model_used = provider_used
        db.commit()

        append_messages(
            user.id,
            session_row.id,
            [
                make_user_record(user_message),
                make_assistant_record(final_text, provider_used, traces),
            ],
            max_messages=self.max_history_messages,
        )

        return AgentChatResponse(
            conversation_id=session_row.id,
            response=final_text,
            provider_used=provider_used,
            fallback_triggered=fallback_triggered,
            tool_traces=traces,
        )

    async def run_chat_stream(
        self,
        *,
        db,
        user: User,
        profile: UserProfile | None,
        session_row: ConversationSession,
        user_message: str,
    ) -> AsyncIterator[str]:
        """Yield real SSE events as tools start/complete/fail and final response arrives."""

        def _sse(event: str, payload: dict[str, Any]) -> str:
            return f"event: {event}\ndata: {json.dumps(payload)}\n\n"

        system_prompt = build_system_prompt(profile)
        history = get_history_for_llm(
            user.id, session_row.id, max_messages=self.max_history_messages
        )
        llm_messages: list[dict[str, Any]] = list(history)
        llm_messages.append({"role": "user", "content": user_message})

        tools = await self.tool_router.list_tools()
        traces: list[ToolTraceItem] = []
        provider_used = self.provider.primary.name
        fallback_triggered = False
        final_text = ""

        for _ in range(self.max_tool_steps):
            try:
                turn, used_fb = await self.provider.generate(
                    system_prompt=system_prompt,
                    messages=llm_messages,
                    tools=tools,
                )
            except ProviderError:
                final_text = (
                    "Both AI providers are temporarily unavailable. Please try again in a moment."
                )
                provider_used = "unavailable"
                break

            provider_used = turn.provider_name or provider_used
            if used_fb:
                fallback_triggered = True

            if not turn.tool_calls:
                final_text = turn.text or "I'm ready to help with your order."
                yield _sse("chunk", {"text": final_text})
                break

            llm_messages.append(
                {
                    "role": "assistant",
                    "content": turn.text or "",
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "name": tc.name,
                            "arguments": tc.arguments,
                            "raw_part": tc.raw_part,
                        }
                        for tc in turn.tool_calls
                    ],
                }
            )
            for tc in turn.tool_calls:
                order = len(traces) + 1
                yield _sse("tool_started", {"order": order, "tool_name": tc.name})
                result, trace = await self.tool_router.execute_tool(
                    tc.name, tc.arguments, order=order
                )
                traces.append(trace)
                ev = "tool_completed" if trace.status == "completed" else "tool_failed"
                yield _sse(ev, trace.model_dump(mode="json"))
                llm_messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "name": tc.name,
                        "result": result,
                    }
                )
        else:
            if not final_text:
                final_text = (
                    "I reached the maximum tool-call steps for this turn. "
                    "Please refine or clarify your request."
                )
                yield _sse("chunk", {"text": final_text})

        session_row.model_used = provider_used
        db.commit()
        append_messages(
            user.id,
            session_row.id,
            [
                make_user_record(user_message),
                make_assistant_record(final_text, provider_used, traces),
            ],
            max_messages=self.max_history_messages,
        )

        final_resp = AgentChatResponse(
            conversation_id=session_row.id,
            response=final_text,
            provider_used=provider_used,
            fallback_triggered=fallback_triggered,
            tool_traces=traces,
        )
        yield _sse("final", final_resp.model_dump(mode="json"))
