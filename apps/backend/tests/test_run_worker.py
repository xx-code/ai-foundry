from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.application.adapters.runners import ExecutionResult
from app.domain.entities.task import Task
from app.domain.entities.trigger_run import TriggerRun
from app.domain.enums.trigger import TriggerTargetType
from app.domain.enums.trigger_run import TriggerRunSource, TriggerRunStatus
from app.infra.persistence.sqlalchemy.models import Base, TaskModel, TriggerRunModel
from app.infra.workers.run_worker import (
    claim_next_trigger_run,
    execute_claimed_run,
    finalize_trigger_run,
    renew_trigger_run_lease,
)
from app.infra.runners.workflow_runner import PlaceholderWorkflowRunner


def _session_factory():
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return sessionmaker(engine, expire_on_commit=False)


def _seed_run(session_factory, *, max_attempts: int = 3, attempt: int = 0, status="PENDING",
              locked_until=None):
    task_id = uuid4()
    run_id = uuid4()
    now = datetime.now(timezone.utc)
    task = Task(
        id=task_id,
        user_id=uuid4(),
        name="worker test",
        agent_id=uuid4(),
        input={"value": 7},
        output_schema={},
    )
    run = TriggerRun(
        id=run_id,
        trigger_id=uuid4(),
        idempotency_key=f"test:{run_id}",
        target_type=TriggerTargetType.TASK,
        target_id=task_id,
        source=TriggerRunSource.MANUAL,
        scheduled_for=now,
        status=TriggerRunStatus(status),
        attempt=attempt,
        max_attempts=max_attempts,
        locked_until=locked_until,
        locked_by="previous-worker" if locked_until is not None else None,
    )
    with session_factory() as session:
        session.add(TaskModel.from_domain(task))
        session.add(TriggerRunModel.from_domain(run))
        session.commit()
    return run_id


class _SuccessfulTaskRunner:
    def run(self, task):
        assert task.input == {"value": 7}
        return ExecutionResult(status="SUCCEEDED", output={"answer": 42})


def test_worker_claims_executes_and_persists_success(caplog):
    caplog.set_level("INFO", logger="app.infra.run_worker")
    session_factory = _session_factory()
    run_id = _seed_run(session_factory)

    claimed = claim_next_trigger_run(session_factory, worker_id="worker-1")

    assert claimed is not None
    assert claimed.run.id == run_id
    assert claimed.run.status == TriggerRunStatus.RUNNING
    assert claimed.run.attempt == 1
    result = execute_claimed_run(
        claimed,
        session_factory=session_factory,
        task_runner_factory=lambda _: _SuccessfulTaskRunner(),
        workflow_runner=PlaceholderWorkflowRunner(),
    )
    assert finalize_trigger_run(
        session_factory,
        run_id=run_id,
        worker_id="worker-1",
        result=result,
    )
    assert f"Trigger run {run_id} finalized with status SUCCEEDED" in caplog.text

    with session_factory() as session:
        run = session.get(TriggerRunModel, run_id)
        assert run is not None
        assert run.status == TriggerRunStatus.SUCCEEDED.value
        assert run.output_payload == {"answer": 42}
        assert run.locked_by is None
        assert run.locked_until is None


def test_worker_retries_failure_then_marks_exhausted_run_failed():
    session_factory = _session_factory()
    run_id = _seed_run(session_factory, max_attempts=2)

    first_claim = claim_next_trigger_run(session_factory, worker_id="worker-1")
    assert first_claim is not None
    assert finalize_trigger_run(
        session_factory,
        run_id=run_id,
        worker_id="worker-1",
        result=ExecutionResult(status="FAILED", error="temporary failure"),
        retry_base_seconds=1,
        retry_max_seconds=1,
    )
    with session_factory() as session:
        run = session.get(TriggerRunModel, run_id)
        assert run is not None
        assert run.status == TriggerRunStatus.PENDING.value
        assert run.error == "temporary failure"
        assert run.next_attempt_at is not None

    assert claim_next_trigger_run(session_factory, worker_id="worker-2") is None
    with session_factory() as session:
        run = session.get(TriggerRunModel, run_id)
        assert run is not None
        run.next_attempt_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        session.commit()

    second_claim = claim_next_trigger_run(session_factory, worker_id="worker-2")
    assert second_claim is not None
    assert second_claim.run.attempt == 2
    assert second_claim.run.next_attempt_at is None
    assert finalize_trigger_run(
        session_factory,
        run_id=run_id,
        worker_id="worker-2",
        result=ExecutionResult(status="FAILED", error="permanent failure"),
    )

    with session_factory() as session:
        run = session.get(TriggerRunModel, run_id)
        assert run is not None
        assert run.status == TriggerRunStatus.FAILED.value
        assert run.error == "permanent failure"
        assert run.finished_at is not None
        assert run.locked_by is None


def test_worker_reclaims_expired_lease_and_fails_exhausted_lease():
    session_factory = _session_factory()
    expired = datetime.now(timezone.utc) - timedelta(seconds=1)
    retryable_id = _seed_run(
        session_factory,
        status=TriggerRunStatus.RUNNING.value,
        attempt=1,
        locked_until=expired,
    )
    exhausted_id = _seed_run(
        session_factory,
        status=TriggerRunStatus.RUNNING.value,
        attempt=1,
        max_attempts=1,
        locked_until=expired,
    )

    claimed = claim_next_trigger_run(session_factory, worker_id="worker-2")

    assert claimed is not None
    assert claimed.run.id == retryable_id
    assert claimed.run.attempt == 2
    assert claimed.run.locked_by == "worker-2"
    assert claim_next_trigger_run(session_factory, worker_id="worker-2") is None
    with session_factory() as session:
        exhausted = session.get(TriggerRunModel, exhausted_id)
        assert exhausted is not None
        assert exhausted.status == TriggerRunStatus.FAILED.value
        assert exhausted.error == "Worker lease expired after maximum attempts"


def test_worker_renews_only_its_own_running_lease():
    session_factory = _session_factory()
    run_id = _seed_run(session_factory)
    claimed = claim_next_trigger_run(session_factory, worker_id="worker-1")
    assert claimed is not None

    assert renew_trigger_run_lease(
        session_factory,
        run_id=run_id,
        worker_id="worker-1",
        lease_seconds=600,
    )
    assert not renew_trigger_run_lease(
        session_factory,
        run_id=run_id,
        worker_id="other-worker",
        lease_seconds=600,
    )

    with session_factory() as session:
        run = session.get(TriggerRunModel, run_id)
        assert run is not None
        assert run.locked_until is not None
        assert run.locked_by == "worker-1"
