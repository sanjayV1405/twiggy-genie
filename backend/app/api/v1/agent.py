"""Agent API routes under /api/v1/agent (authenticated chat, conversations, health)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Header
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.agent.agent import GenieAgent, build_default_fallback_provider
from app.agent.conversation import (
    get_or_create_session,
    get_user_conversation_detail,
    list_user_conversations,
)
from app.agent.schemas import (
    AgentChatRequest,
    AgentChatResponse,
    AgentHealthResponse,
    ConversationDetailResponse,
    ConversationListResponse,
    ProviderStatus,
)
from app.agent.tool_router import MCPToolRouter
from app.api.dependencies import Settings, get_current_user, get_db, get_settings
from app.mcp.auth import extract_bearer_token
from app.mcp.server import REQUIRED_TOOL_NAMES
from app.models.user import User, UserProfile

router = APIRouter(prefix="/agent", tags=["agent"])


def get_agent_provider(settings: Settings = Depends(get_settings)):
    """DI provider for FallbackProvider (easy to override in tests)."""
    return build_default_fallback_provider(settings)


def get_mcp_tool_router_factory():
    """DI factory producing an MCPToolRouter bound to the current user's token."""
    return MCPToolRouter


@router.get(
    "/health",
    response_model=AgentHealthResponse,
    summary="Report AI provider configuration status without exposing secrets",
)
def agent_health(settings: Settings = Depends(get_settings)) -> AgentHealthResponse:
    gem_ok = bool(settings.gemini_api_key and settings.gemini_api_key.strip())
    ds_ok = bool(settings.deepseek_api_key and settings.deepseek_api_key.strip())
    return AgentHealthResponse(
        status="ok" if (gem_ok or ds_ok) else "degraded",
        primary_provider=ProviderStatus(
            name="gemini",
            configured=gem_ok,
            model=settings.gemini_model,
        ),
        fallback_provider=ProviderStatus(
            name="deepseek",
            configured=ds_ok,
            model=settings.deepseek_model,
        ),
        mcp_tool_count=len(REQUIRED_TOOL_NAMES),
    )


@router.post(
    "/chat",
    response_model=AgentChatResponse,
    summary="Send a natural-language message to Genie (supports stream=true SSE)",
)
async def agent_chat(
    payload: AgentChatRequest,
    authorization: str | None = Header(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    provider=Depends(get_agent_provider),
    router_factory=Depends(get_mcp_tool_router_factory),
):
    raw_token = extract_bearer_token(authorization) or ""
    session_row = get_or_create_session(
        db, current_user, payload.conversation_id, payload.message
    )
    profile = db.get(UserProfile, current_user.id)
    tool_router = router_factory(settings.mcp_server_url, raw_token)
    agent = GenieAgent(
        provider=provider,
        tool_router=tool_router,
        max_tool_steps=settings.agent_max_tool_steps,
        max_history_messages=settings.agent_max_history_messages,
    )

    if payload.stream:
        return StreamingResponse(
            agent.run_chat_stream(
                db=db,
                user=current_user,
                profile=profile,
                session_row=session_row,
                user_message=payload.message,
            ),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
            },
        )

    return await agent.run_chat(
        db=db,
        user=current_user,
        profile=profile,
        session_row=session_row,
        user_message=payload.message,
    )


@router.get(
    "/conversations",
    response_model=ConversationListResponse,
    summary="List conversations owned by the authenticated user",
)
def read_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConversationListResponse:
    return list_user_conversations(db, current_user)


@router.get(
    "/conversations/{conversation_id}",
    response_model=ConversationDetailResponse,
    summary="Retrieve one conversation owned by the authenticated user",
)
def read_conversation(
    conversation_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConversationDetailResponse:
    return get_user_conversation_detail(db, current_user, conversation_id)
