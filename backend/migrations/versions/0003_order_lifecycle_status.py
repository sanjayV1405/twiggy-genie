"""Align orders.status lifecycle check constraint to Phase 4 states.

Revision ID: 0003_order_lifecycle_status
Revises: 0002_auth_password_and_diet
Create Date: 2026-12-25
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003_order_lifecycle_status"
down_revision: Union[str, None] = "0002_auth_password_and_diet"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint(op.f("ck_orders_status_valid"), "orders", type_="check")
    op.create_check_constraint(
        op.f("ck_orders_status_valid"),
        "orders",
        "status IN ('placed', 'accepted', 'preparing', 'out_for_delivery', 'delivered', 'cancelled')",
    )
    op.alter_column(
        "orders",
        "status",
        existing_type=sa.Text(),
        server_default="placed",
        nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        "orders",
        "status",
        existing_type=sa.Text(),
        server_default="confirmed",
        nullable=False,
    )
    op.drop_constraint(op.f("ck_orders_status_valid"), "orders", type_="check")
    op.create_check_constraint(
        op.f("ck_orders_status_valid"),
        "orders",
        "status IN ('confirmed', 'preparing', 'out_for_delivery', 'delivered', 'cancelled')",
    )
