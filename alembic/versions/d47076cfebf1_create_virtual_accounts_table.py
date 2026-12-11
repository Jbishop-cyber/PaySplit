"""create virtual accounts table

Revision ID: d47076cfebf1
Revises: 92509e55d562
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d47076cfebf1"
down_revision: Union[str, Sequence[str], None] = "92509e55d562"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "virtual_accounts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("account_number", sa.String(length=20), nullable=False),
        sa.Column("account_name", sa.String(length=200), nullable=False),
        sa.Column("bank_name", sa.String(length=100), nullable=False),
        sa.Column(
            "provider",
            sa.String(length=100),
            server_default="PaySplit Demo Provider",
            nullable=True,
        ),
        sa.Column(
            "is_demo",
            sa.Boolean(),
            server_default=sa.true(),
            nullable=True,
        ),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.true(),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=True,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("account_number"),
        sa.UniqueConstraint("user_id"),
    )
    op.create_index(
        op.f("ix_virtual_accounts_id"),
        "virtual_accounts",
        ["id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_virtual_accounts_id"),
        table_name="virtual_accounts",
    )
    op.drop_table("virtual_accounts")
    