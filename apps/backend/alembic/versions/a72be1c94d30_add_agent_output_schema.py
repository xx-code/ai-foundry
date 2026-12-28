"""persist agent output schema

Revision ID: a72be1c94d30
Revises: c37a9d8e421b
Create Date: 2026-12-27 21:03:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a72be1c94d30"
down_revision: Union[str, Sequence[str], None] = "c37a9d8e421b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "agents",
        sa.Column("output_schema", sa.JSON(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("agents", "output_schema")
