"""ConversationSession ORM model."""

from __future__ import annotations

import uuid

from sqlalchemy import CheckConstraint, ForeignKey, Index, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin


class ConversationSession(Base, TimestampMixin):
    __tablename__ = "conversation_sessions"
    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'closed', 'archived')", name="status_valid"
        ),
        Index("ix_conversation_sessions_user_id", "user_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    title: Mapped[str | None] = mapped_column(Text, nullable=True)
    model_used: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        Text, nullable=False, default="active", server_default="active"
    )

    user: Mapped["User"] = relationship(back_populates="conversation_sessions")
    carts: Mapped[list["Cart"]] = relationship(back_populates="session")
