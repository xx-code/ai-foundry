"""persist sub-agent relationships

Revision ID: f5b87c9a1d24
Revises: a1f3c9e27b04
Create Date: 2026-12-27 18:25:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f5b87c9a1d24"
down_revision: Union[str, Sequence[str], None] = "a1f3c9e27b04"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "agents",
        sa.Column(
            "sub_agent_ids",
            sa.JSON(),
            nullable=False,
            server_default=sa.text("'[]'"),
        ),
    )
    op.alter_column("agents", "sub_agent_ids", server_default=None)


def downgrade() -> None:
    op.drop_column("agents", "sub_agent_ids")
