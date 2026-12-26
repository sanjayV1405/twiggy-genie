"""Add users.password_hash and align user_profiles.diet constraint.

Revision ID: 0002_auth_password_and_diet
Revises: 0001_initial_schema
Create Date: 2026-12-25
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_auth_password_and_diet"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Nullable password_hash on users (evaluator accounts authenticate via token only)
    op.add_column("users", sa.Column("password_hash", sa.Text(), nullable=True))

    # 2. Align user_profiles.diet check constraint to contract values
    op.drop_constraint(
        op.f("ck_user_profiles_diet_valid"), "user_profiles", type_="check"
    )
    op.create_check_constraint(
        op.f("ck_user_profiles_diet_valid"),
        "user_profiles",
        "diet IN ('veg', 'jain', 'eggetarian', 'nonveg')",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("ck_user_profiles_diet_valid"), "user_profiles", type_="check"
    )
    op.create_check_constraint(
        op.f("ck_user_profiles_diet_valid"),
        "user_profiles",
        "diet IN ('veg', 'egg', 'nonveg', 'jain')",
    )
    op.drop_column("users", "password_hash")
