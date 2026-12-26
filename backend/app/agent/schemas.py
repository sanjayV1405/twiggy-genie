"""Pydantic v2 schemas for Genie AI Agent API (Phase 08 — M4)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ToolTraceItem(BaseModel):
    """Safe, structured tool execution trace (never contains tokens or secrets)."""

    order: int
    tool_name: str
    status: Literal["completed", "failed"]
    summary: str
    error_code: str | None = None


class ChatMessageRecord(BaseModel):
    role: Literal["user", "assistant"]
    content: str
    timestamp: datetime
    provider_used: str | None = None
    tool_traces: list[ToolTraceItem] = Field(default_factory=list)


class AgentChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=4000)
    conversation_id: uuid.UUID | None = None
    stream: bool = False


class AgentChatResponse(BaseModel):
    conversation_id: uuid.UUID
    response: str
    provider_used: str
    fallback_triggered: bool = False
    tool_traces: list[ToolTraceItem] = Field(default_factory=list)


class ConversationSummary(BaseModel):
    conversation_id: uuid.UUID
    title: str | None = None
    model_used: str | None = None
    status: str
    message_count: int
    updated_at: datetime


class ConversationDetailResponse(BaseModel):
    conversation_id: uuid.UUID
    title: str | None = None
    model_used: str | None = None
    status: str
    messages: list[ChatMessageRecord] = Field(default_factory=list)


class ConversationListResponse(BaseModel):
    items: list[ConversationSummary]
    total: int


class ProviderStatus(BaseModel):
    name: str
    configured: bool
    model: str


class AgentHealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    primary_provider: ProviderStatus
    fallback_provider: ProviderStatus
    mcp_tool_count: int
