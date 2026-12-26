"""Add secure confirmation lifecycle fields to confirmations table.

Revision ID: 0004_secure_confirmation_fields
Revises: 0003_order_lifecycle_status
Create Date: 2026-12-26
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0004_secure_confirmation_fields"
down_revision: Union[str, None] = "0003_order_lifecycle_status"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("confirmations", sa.Column("secret_hash", sa.Text(), nullable=True))
    op.add_column(
        "confirmations",
        sa.Column("subtotal_inr", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "confirmations",
        sa.Column("currency", sa.Text(), server_default="INR", nullable=False),
    )
    op.add_column(
        "confirmations",
        sa.Column("delivery_address", sa.Text(), server_default="", nullable=False),
    )
    op.add_column(
        "confirmations",
        sa.Column("status", sa.Text(), server_default="issued", nullable=False),
    )
    op.add_column(
        "confirmations",
        sa.Column("confirmation_count", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "confirmations",
        sa.Column("first_confirmed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "confirmations",
        sa.Column("order_id", sa.Uuid(as_uuid=True), nullable=True),
    )

    op.create_unique_constraint(
        op.f("uq_confirmations_secret_hash"), "confirmations", ["secret_hash"]
    )
    op.create_unique_constraint(
        op.f("uq_confirmations_order_id"), "confirmations", ["order_id"]
    )
    op.create_foreign_key(
        op.f("fk_confirmations_order_id_orders"),
        "confirmations",
        "orders",
        ["order_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_check_constraint(
        op.f("ck_confirmations_subtotal_non_negative"),
        "confirmations",
        "subtotal_inr >= 0",
    )
    op.create_check_constraint(
        op.f("ck_confirmations_confirmation_count_non_negative"),
        "confirmations",
        "confirmation_count >= 0",
    )
    op.create_check_constraint(
        op.f("ck_confirmations_status_valid"),
        "confirmations",
        "status IN ('issued', 'first_confirmed', 'ready_to_place', 'consumed', 'expired', 'invalidated')",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("ck_confirmations_status_valid"), "confirmations", type_="check"
    )
    op.drop_constraint(
        op.f("ck_confirmations_confirmation_count_non_negative"),
        "confirmations",
        type_="check",
    )
    op.drop_constraint(
        op.f("ck_confirmations_subtotal_non_negative"), "confirmations", type_="check"
    )
    op.drop_constraint(
        op.f("fk_confirmations_order_id_orders"), "confirmations", type_="foreignkey"
    )
    op.drop_constraint(
        op.f("uq_confirmations_order_id"), "confirmations", type_="unique"
    )
    op.drop_constraint(
        op.f("uq_confirmations_secret_hash"), "confirmations", type_="unique"
    )

    op.drop_column("confirmations", "order_id")
    op.drop_column("confirmations", "first_confirmed_at")
    op.drop_column("confirmations", "confirmation_count")
    op.drop_column("confirmations", "status")
    op.drop_column("confirmations", "delivery_address")
    op.drop_column("confirmations", "currency")
    op.drop_column("confirmations", "subtotal_inr")
    op.drop_column("confirmations", "secret_hash")
