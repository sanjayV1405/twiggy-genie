"""Bounded primary-to-fallback provider orchestrator (Gemini -> DeepSeek)."""

from __future__ import annotations

import logging
from typing import Any

from app.agent.provider import LLMProvider, ProviderError, ProviderTurn

logger = logging.getLogger(__name__)


class FallbackProvider:
    """Runs primary provider and falls back ONLY on retryable provider errors."""

    def __init__(self, primary: LLMProvider, fallback: LLMProvider) -> None:
        self.primary = primary
        self.fallback = fallback

    async def generate(
        self,
        *,
        system_prompt: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> tuple[ProviderTurn, bool]:
        """Return ``(turn, fallback_triggered)``. Never executes tools itself."""
        try:
            turn = await self.primary.generate(
                system_prompt=system_prompt,
                messages=messages,
                tools=tools,
            )
            return turn, False
        except ProviderError as exc:
            if not exc.retryable:
                raise
            logger.warning(
                "Falling back to secondary provider",
                extra={
                    "extra_fields": {
                        "primary": self.primary.name,
                        "fallback": self.fallback.name,
                        "category": exc.category,
                    }
                },
            )

        turn = await self.fallback.generate(
            system_prompt=system_prompt,
            messages=messages,
            tools=tools,
        )
        return turn, True
