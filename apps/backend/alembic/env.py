import os
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from dotenv import load_dotenv
from sqlalchemy import create_engine

# Import models so Base.metadata is fully populated for autogenerate.
from app.infra.persistence.sqlalchemy.models import (  # noqa: F401
    AiProviderKeyModel,
    AuditModel,
    Base,
    ModelModel,
    ModelToolModel,
    UserMcpServerModel,
    UserModel,
    UserPasswordModel,
    AgentModel,
    AgentToolModel,
    PlaybookModel,
    AgentPlaybookModel,
    TaskModel,
    WorkflowModel,
    TriggerModel,
    TriggerRunModel,
)

# Load .env from the backend root (apps/backend/.env).
_BACKEND_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(_BACKEND_ROOT / ".env")

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata
DATABASE_URL = os.environ["DATABASE_URL"]


def run_migrations_offline() -> None:
    context.configure(
        url=DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(DATABASE_URL)
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
