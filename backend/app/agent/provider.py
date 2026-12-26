"""Provider-agnostic LLM abstraction for Genie AI Agent."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ProviderToolCall:
    id: str
    name: str
    arguments: dict[str, Any] = field(default_factory=dict)
    # Preserves original provider-specific part metadata (e.g., Gemini 3 thoughtSignature)
    raw_part: dict[str, Any] | None = None


@dataclass
class ProviderTurn:
    text: str | None
    tool_calls: list[ProviderToolCall] = field(default_factory=list)
    provider_name: str = ""


class ProviderError(Exception):
    """Sanitized provider error classifying retryability (never holds API keys)."""

    def __init__(
        self,
        provider_name: str,
        category: str,
        message: str,
        *,
        retryable: bool = True,
    ) -> None:
        super().__init__(message)
        self.provider_name = provider_name
        self.category = category
        self.message = message
        self.retryable = retryable


class LLMProvider(ABC):
    """Abstract interface implemented by Gemini primary and DeepSeek fallback."""

    name: str = "base"

    @abstractmethod
    async def generate(
        self,
        *,
        system_prompt: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> ProviderTurn:
        """Generate either a final text response or structured tool call requests."""
