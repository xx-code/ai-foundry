"""add tasks, workflows, triggers and trigger_runs

Revision ID: a1f3c9e27b04
Revises: 3cb35cc46dbf
Create Date: 2026-12-27 00:00:00.000000

"""
from typing import Any, Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a1f3c9e27b04'
down_revision: Union[str, Sequence[str], None] = '3cb35cc46dbf'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _column_names(inspector: Any, table: str) -> set[str]:
    return {col["name"] for col in inspector.get_columns(table)}


def _foreign_key_columns(inspector: Any, table: str) -> set[tuple[str, ...]]:
    return {tuple(fk["constrained_columns"]) for fk in inspector.get_foreign_keys(table)}


def _unique_columns(inspector: Any, table: str) -> set[tuple[str, ...]]:
    return {tuple(uq["column_names"]) for uq in inspector.get_unique_constraints(table)}


def _create_tasks() -> None:
    op.create_table(
        'tasks',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('agent_id', sa.Uuid(), nullable=False),
        sa.Column('input', sa.JSON(), nullable=True),
        sa.Column('output_schema', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['agent_id'], ['agents.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )


def _create_workflows() -> None:
    op.create_table(
        'workflows',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )


def _create_triggers() -> None:
    op.create_table(
        'triggers',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('trigger_type', sa.String(length=50), nullable=False),
        sa.Column('target_type', sa.String(length=50), nullable=False),
        sa.Column('target_id', sa.Uuid(), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.Column('timezone', sa.String(length=100), nullable=False),
        sa.Column('cron_expr', sa.String(length=255), nullable=True),
        sa.Column('interval_sec', sa.Integer(), nullable=True),
        sa.Column('due_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('payload', sa.JSON(), nullable=True),
        sa.Column('next_run_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('locked_until', sa.DateTime(timezone=True), nullable=True),
        sa.Column('locked_by', sa.String(length=255), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )


def _create_trigger_runs() -> None:
    op.create_table(
        'trigger_runs',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('trigger_id', sa.Uuid(), nullable=False),
        sa.Column('idempotency_key', sa.String(length=255), nullable=False),
        sa.Column('target_type', sa.String(length=50), nullable=False),
        sa.Column('target_id', sa.Uuid(), nullable=False),
        sa.Column('source', sa.String(length=50), nullable=False),
        sa.Column('scheduled_for', sa.DateTime(timezone=True), nullable=False),
        sa.Column('source_meta', sa.JSON(), nullable=True),
        sa.Column('output_payload', sa.JSON(), nullable=True),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.Column('attempt', sa.Integer(), nullable=False),
        sa.Column('max_attempts', sa.Integer(), nullable=False),
        sa.Column('next_attempt_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('error', sa.Text(), nullable=True),
        sa.Column('locked_until', sa.DateTime(timezone=True), nullable=True),
        sa.Column('locked_by', sa.String(length=255), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['trigger_id'], ['triggers.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('idempotency_key'),
    )


def upgrade() -> None:
    """Create trigger/task tables, adapting legacy untracked tables in place."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if 'tasks' not in tables:
        _create_tasks()
    else:
        columns = _column_names(inspector, 'tasks')
        for legacy in ('description', 'payload'):
            if legacy in columns:
                op.drop_column('tasks', legacy)
        if 'agent_id' not in columns:
            op.add_column('tasks', sa.Column('agent_id', sa.Uuid(), nullable=True))
        if 'input' not in columns:
            op.add_column('tasks', sa.Column('input', sa.JSON(), nullable=True))
        if 'output_schema' not in columns:
            op.add_column('tasks', sa.Column('output_schema', sa.JSON(), nullable=True))
        if ('agent_id',) not in _foreign_key_columns(inspector, 'tasks'):
            op.create_foreign_key(
                'tasks_agent_id_fkey', 'tasks', 'agents',
                ['agent_id'], ['id'], ondelete='RESTRICT',
            )
        if bind.execute(sa.text('SELECT 1 FROM tasks LIMIT 1')).first() is None:
            for column, col_type in (
                ('agent_id', sa.Uuid()),
                ('output_schema', sa.JSON()),
            ):
                op.alter_column(
                    'tasks', column,
                    existing_type=col_type,
                    nullable=False,
                )

    if 'workflows' not in tables:
        _create_workflows()

    if 'triggers' not in tables:
        _create_triggers()

    if 'trigger_runs' not in tables:
        _create_trigger_runs()
    else:
        columns = _column_names(inspector, 'trigger_runs')
        if 'input_payload' in columns:
            op.drop_column('trigger_runs', 'input_payload')
        if 'source_meta' not in columns:
            op.add_column('trigger_runs', sa.Column('source_meta', sa.JSON(), nullable=True))
        if ('idempotency_key',) not in _unique_columns(inspector, 'trigger_runs'):
            op.create_unique_constraint(
                'trigger_runs_idempotency_key_key',
                'trigger_runs',
                ['idempotency_key'],
            )
        if ('trigger_id',) not in _foreign_key_columns(inspector, 'trigger_runs'):
            op.create_foreign_key(
                'trigger_runs_trigger_id_fkey',
                'trigger_runs',
                'triggers',
                ['trigger_id'],
                ['id'],
                ondelete='CASCADE',
            )


def downgrade() -> None:
    """Revert to the legacy task/run columns."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if 'trigger_runs' in tables:
        columns = _column_names(inspector, 'trigger_runs')
        if 'source_meta' in columns:
            op.drop_column('trigger_runs', 'source_meta')
        if 'input_payload' not in columns:
            op.add_column('trigger_runs', sa.Column('input_payload', sa.JSON(), nullable=True))

    if 'tasks' in tables:
        columns = _column_names(inspector, 'tasks')
        for column, col_type in (
            ('output_schema', sa.JSON()),
            ('input', sa.JSON()),
            ('agent_id', sa.Uuid()),
        ):
            if column in columns:
                op.drop_column('tasks', column)
        if 'description' not in columns:
            op.add_column('tasks', sa.Column('description', sa.Text(), nullable=True))
        if 'payload' not in columns:
            op.add_column('tasks', sa.Column('payload', sa.JSON(), nullable=True))
