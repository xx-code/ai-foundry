"""persist allowed tools for agents

Revision ID: c37a9d8e421b
Revises: f5b87c9a1d24
Create Date: 2026-12-27 19:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c37a9d8e421b"
down_revision: Union[str, Sequence[str], None] = "f5b87c9a1d24"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "agents",
        sa.Column("allowed_tools", sa.JSON(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("agents", "allowed_tools")
