"""User-scoped conversation session manager backed by conversation_sessions table."""

from __future__ import annotations

import threading
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent.schemas import (
    ChatMessageRecord,
    ConversationDetailResponse,
    ConversationListResponse,
    ConversationSummary,
    ToolTraceItem,
)
from app.core.exceptions import AppException
from app.models.session import ConversationSession
from app.models.user import User

# Bounded per-user, per-conversation message buffer keyed strictly by (user_id, conversation_id)
_LOCK = threading.Lock()
_MESSAGES: dict[tuple[uuid.UUID, uuid.UUID], list[ChatMessageRecord]] = {}


def clear_conversation_store() -> None:
    """Test helper clearing in-memory message buffers."""
    with _LOCK:
        _MESSAGES.clear()


def get_or_create_session(
    db: Session,
    user: User,
    conversation_id: uuid.UUID | None,
    first_message: str,
) -> ConversationSession:
    if conversation_id is not None:
        session_row = db.scalar(
            select(ConversationSession).where(
                ConversationSession.id == conversation_id,
                ConversationSession.user_id == user.id,
            )
        )
        if session_row is None:
            raise AppException(
                message="Conversation not found.",
                status_code=status.HTTP_404_NOT_FOUND,
                error_code="conversation_not_found",
            )
        return session_row

    title = first_message.strip()[:80]
    session_row = ConversationSession(
        user_id=user.id,
        title=title,
        status="active",
    )
    db.add(session_row)
    db.commit()
    db.refresh(session_row)
    return session_row


def append_messages(
    user_id: uuid.UUID,
    conversation_id: uuid.UUID,
    records: list[ChatMessageRecord],
    *,
    max_messages: int = 20,
) -> None:
    key = (user_id, conversation_id)
    with _LOCK:
        buf = _MESSAGES.setdefault(key, [])
        buf.extend(records)
        if len(buf) > max_messages:
            _MESSAGES[key] = buf[-max_messages:]


def get_history_for_llm(
    user_id: uuid.UUID,
    conversation_id: uuid.UUID,
    *,
    max_messages: int = 20,
) -> list[dict[str, Any]]:
    key = (user_id, conversation_id)
    with _LOCK:
        buf = list(_MESSAGES.get(key, []))[-max_messages:]
    return [{"role": m.role, "content": m.content} for m in buf]


def list_user_conversations(db: Session, user: User) -> ConversationListResponse:
    rows = db.scalars(
        select(ConversationSession)
        .where(ConversationSession.user_id == user.id)
        .order_by(ConversationSession.updated_at.desc())
    ).all()
    items: list[ConversationSummary] = []
    with _LOCK:
        for row in rows:
            msg_count = len(_MESSAGES.get((user.id, row.id), []))
            items.append(
                ConversationSummary(
                    conversation_id=row.id,
                    title=row.title,
                    model_used=row.model_used,
                    status=row.status,
                    message_count=msg_count,
                    updated_at=row.updated_at,
                )
            )
    return ConversationListResponse(items=items, total=len(items))


def get_user_conversation_detail(
    db: Session,
    user: User,
    conversation_id: uuid.UUID,
) -> ConversationDetailResponse:
    row = db.scalar(
        select(ConversationSession).where(
            ConversationSession.id == conversation_id,
            ConversationSession.user_id == user.id,
        )
    )
    if row is None:
        raise AppException(
            message="Conversation not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="conversation_not_found",
        )
    with _LOCK:
        messages = list(_MESSAGES.get((user.id, row.id), []))
    return ConversationDetailResponse(
        conversation_id=row.id,
        title=row.title,
        model_used=row.model_used,
        status=row.status,
        messages=messages,
    )


def make_user_record(content: str) -> ChatMessageRecord:
    return ChatMessageRecord(
        role="user",
        content=content,
        timestamp=datetime.now(timezone.utc),
    )


def make_assistant_record(
    content: str,
    provider_used: str,
    tool_traces: list[ToolTraceItem],
) -> ChatMessageRecord:
    return ChatMessageRecord(
        role="assistant",
        content=content,
        timestamp=datetime.now(timezone.utc),
        provider_used=provider_used,
        tool_traces=tool_traces,
    )
