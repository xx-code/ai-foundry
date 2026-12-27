import os
import threading
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session, sessionmaker

from app.domain.enums.ai_provider import AiProvider
from app.infra.persistence.sqlalchemy.models.agent import AgentModel
from app.infra.persistence.sqlalchemy.models.ai_provider_key import AiProviderKeyModel
from app.infra.persistence.sqlalchemy.models.base import Base
from app.infra.persistence.sqlalchemy.models.model import ModelModel
from app.infra.persistence.sqlalchemy.models.task import TaskModel
from app.infra.persistence.sqlalchemy.models.trigger import TriggerModel
from app.infra.persistence.sqlalchemy.models.trigger_run import TriggerRunModel
from app.infra.persistence.sqlalchemy.models.user import UserModel
from app.infra.workers.trigger_scheduler import claim_and_enqueue_due_triggers


DATABASE_URL = os.getenv("TEST_DATABASE_URL") or os.getenv("DATABASE_URL") or ""


def _skip_if_no_postgres():
    if not DATABASE_URL:
        pytest.skip("TEST_DATABASE_URL/DATABASE_URL not set")
    if not DATABASE_URL.startswith("postgresql"):
        pytest.skip("Dispatcher claim test requires PostgreSQL (FOR UPDATE SKIP LOCKED)")


def _make_session_factory():
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)
    schema = f"test_dispatch_{uuid4().hex[:8]}"
    with engine.begin() as conn:
        conn.execute(text(f'CREATE SCHEMA "{schema}"'))
        conn.execute(text(f'SET search_path TO "{schema}"'))
        Base.metadata.create_all(conn)

    SessionFactory = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def factory():
        session = SessionFactory()
        session.execute(text(f'SET search_path TO "{schema}"'))
        return session

    return engine, factory, schema


def _seed_due_trigger(session: Session) -> TriggerModel:
    now = datetime.now(timezone.utc)
    user = UserModel(
        id=uuid4(),
        email=f"t-{uuid4()}@example.com",
        user_name=f"user-{uuid4().hex[:8]}",
        external_id=f"ext-{uuid4().hex[:8]}",
        created_at=now,
        updated_at=now,
    )
    session.add(user)
    session.flush()

    provider_key = AiProviderKeyModel(
        id=uuid4(),
        user_id=user.id,
        api_key="test-key",
        name="test-key",
        provider=AiProvider.OPEN_AI,
        created_at=now,
        updated_at=now,
    )
    session.add(provider_key)
    session.flush()

    model = ModelModel(
        id=uuid4(),
        user_id=user.id,
        provider_key_id=provider_key.id,
        name="test-model",
        provider_model_id="gpt-4o-mini",
        default_instruction="You are a test agent.",
        params={"temperature": 0.0, "max_tokens": 100, "timeout": 10, "reasoning": "none"},
        created_at=now,
        updated_at=now,
    )
    session.add(model)
    session.flush()

    agent = AgentModel(
        id=uuid4(),
        user_id=user.id,
        model_id=model.id,
        name="test-agent",
        instruction=None,
        created_at=now,
        updated_at=now,
    )
    session.add(agent)
    session.flush()

    task = TaskModel(
        id=uuid4(),
        user_id=user.id,
        name="test-task",
        agent_id=agent.id,
        input={"question": "What is 2+2?"},
        output_schema={"type": "object", "properties": {"answer": {"type": "integer"}}, "required": ["answer"]},
        created_at=now,
        updated_at=now,
    )
    session.add(task)
    session.flush()

    trigger = TriggerModel(
        id=uuid4(),
        user_id=user.id,
        name="due-trigger",
        trigger_type="once",
        target_type="task",
        target_id=task.id,
        status="active",
        timezone="UTC",
        cron_expr=None,
        interval_sec=None,
        due_at=None,
        payload={"k": "v"},
        next_run_at=now - timedelta(minutes=1),
        locked_until=None,
        locked_by=None,
        created_at=now,
        updated_at=now,
    )
    session.add(trigger)
    session.commit()
    session.refresh(trigger)
    return trigger


def test_claim_and_enqueue_due_triggers_is_atomic_across_parallel_dispatchers():
    _skip_if_no_postgres()
    engine, SessionFactory, schema = _make_session_factory()

    seed_session = SessionFactory()
    try:
        trigger = _seed_due_trigger(seed_session)
        trigger_id = trigger.id
        scheduled_for = trigger.next_run_at
    finally:
        seed_session.close()

    results: list[int] = []
    errors: list[Exception] = []

    def worker(name: str):
        session = SessionFactory()
        try:
            count = claim_and_enqueue_due_triggers(session, worker_id=name, limit=50)
            session.commit()
            results.append(count)
        except Exception as e:
            session.rollback()
            errors.append(e)
        finally:
            session.close()

    t1 = threading.Thread(target=worker, args=("dispatcher-1",))
    t2 = threading.Thread(target=worker, args=("dispatcher-2",))
    t1.start()
    t2.start()
    t1.join()
    t2.join()

    check = SessionFactory()
    try:
        assert not errors, f"dispatcher errors: {errors}"
        assert sum(results) == 1

        runs = list(check.scalars(select(TriggerRunModel).where(TriggerRunModel.trigger_id == trigger_id)))
        assert len(runs) == 1
        assert runs[0].scheduled_for == scheduled_for
        assert runs[0].idempotency_key == f"{trigger_id}:{scheduled_for.isoformat()}"

        updated = check.get(TriggerModel, trigger_id)
        assert updated is not None
        assert updated.status == "completed"
        assert updated.next_run_at is None
        assert updated.locked_until is None
        assert updated.locked_by is None
    finally:
        check.close()
        with engine.begin() as conn:
            conn.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        engine.dispose()
