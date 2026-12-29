from __future__ import annotations

import asyncio
import logging
import os
import signal
import socket
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import TypeAlias
from uuid import UUID

from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.orm import Session

from app.application.adapters.runners import ExecutionResult, TaskRunner, WorkflowRunner
from app.application.services.agents.agent import AgentService
from app.application.services.trigger_execution import execute_run
from app.domain.entities.task import Task
from app.domain.entities.trigger_run import TriggerRun
from app.domain.enums.trigger import TriggerTargetType
from app.domain.enums.trigger_run import TriggerRunStatus
from app.infra.persistence.sqlalchemy.models.task import TaskModel
from app.infra.persistence.sqlalchemy.models.trigger_run import TriggerRunModel
from app.infra.runners.task_runner import AgentTaskRunner
from app.infra.runners.workflow_runner import PlaceholderWorkflowRunner

logger = logging.getLogger("app.infra.run_worker")
SessionFactory: TypeAlias = Callable[[], Session]
TaskRunnerFactory: TypeAlias = Callable[[Session], TaskRunner]

DEFAULT_IDLE_SLEEP_SECONDS = 5.0
DEFAULT_LEASE_SECONDS = 300
DEFAULT_HEARTBEAT_SECONDS = 60.0
DEFAULT_RETRY_BASE_SECONDS = 5
DEFAULT_RETRY_MAX_SECONDS = 300


@dataclass(frozen=True)
class ClaimedTriggerRun:
    run: TriggerRun
    task: Task | None


def create_task_runner(session: Session) -> TaskRunner:
    # Keep API composition out of module import so the CLI starts independently.
    from app.api.dependencies import (
        get_agent_playbook_repository,
        get_agent_hierarchy_adapter,
        get_agent_repository,
        get_agent_service,
        get_agent_tool_repository,
        get_ai_code_interpretor,
        get_ai_provider_key_service,
        get_ai_provider_repository,
        get_ai_tool_service,
        get_ai_web_tool,
        get_chat_session,
        get_chat_temporal_session_cache,
        get_crypto,
        get_mcp_client_tools,
        get_model_repository,
        get_playbook_repository,
        get_uow,
        get_user_mcp_server_repository,
        get_user_mcp_tool_service,
        get_user_repository,
    )

    user_repo = get_user_repository(session)
    agent_repo = get_agent_repository(session)
    uow = get_uow(session)
    crypto = get_crypto()
    mcp_client_tools = get_mcp_client_tools()
    user_mcp_service = get_user_mcp_tool_service(
        user_repo,
        get_user_mcp_server_repository(session),
        crypto,
        uow,
    )
    ai_tool_service = get_ai_tool_service(
        get_ai_web_tool(),
        get_ai_code_interpretor(),
        mcp_client_tools,
        user_mcp_service,
    )
    ai_provider_key_service = get_ai_provider_key_service(
        get_ai_provider_repository(session),
        user_repo,
        crypto,
        uow,
    )
    agent_service: AgentService = get_agent_service(
        user_repo,
        agent_repo,
        get_agent_tool_repository(session),
        get_model_repository(session),
        get_playbook_repository(session),
        get_agent_playbook_repository(session),
        user_mcp_service,
        mcp_client_tools,
        ai_tool_service,
        ai_provider_key_service,
        get_chat_temporal_session_cache(get_chat_session()),
        get_agent_hierarchy_adapter(agent_repo),
        uow,
    )
    return AgentTaskRunner(agent_service)


def claim_next_trigger_run(
    session_factory: SessionFactory,
    *,
    worker_id: str,
    lease_seconds: int = DEFAULT_LEASE_SECONDS,
) -> ClaimedTriggerRun | None:
    now = datetime.now(timezone.utc)
    session = session_factory()
    try:
        due_pending = and_(
            TriggerRunModel.status == TriggerRunStatus.PENDING.value,
            or_(
                TriggerRunModel.next_attempt_at.is_(None),
                TriggerRunModel.next_attempt_at <= now,
            ),
        )
        expired_running = and_(
            TriggerRunModel.status == TriggerRunStatus.RUNNING.value,
            or_(
                TriggerRunModel.locked_until.is_(None),
                TriggerRunModel.locked_until <= now,
            ),
        )
        statement = (
            select(TriggerRunModel)
            .where(or_(due_pending, expired_running))
            .order_by(func.coalesce(TriggerRunModel.next_attempt_at, TriggerRunModel.created_at))
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        run_model = session.scalar(statement)
        if run_model is None:
            session.rollback()
            return None

        run = run_model.to_domain()
        if run.status == TriggerRunStatus.RUNNING:
            if not run.can_retry():
                logger.warning(
                    "Trigger run %s exhausted attempts after its worker lease expired",
                    run.id,
                )
                run.mark_failed("Worker lease expired after maximum attempts", now)
                session.merge(TriggerRunModel.from_domain(run))
                session.commit()
                return None
            run.schedule_retry("Worker lease expired before completion", now)

        run.mark_running(
            worker_id=worker_id,
            started_at=now,
            locked_until=now + timedelta(seconds=lease_seconds),
        )
        if run.attempt > run.max_attempts:
            run.mark_failed("Maximum attempts reached", now)
            session.merge(TriggerRunModel.from_domain(run))
            session.commit()
            return None

        task = None
        if run.target_type == TriggerTargetType.TASK:
            task_model = session.get(TaskModel, run.target_id)
            if task_model is not None:
                task = task_model.to_domain()

        session.merge(TriggerRunModel.from_domain(run))
        session.commit()
        logger.info(
            "Claimed trigger run %s (target_type=%s, target_id=%s, attempt=%s/%s, worker=%s)",
            run.id,
            run.target_type.value,
            run.target_id,
            run.attempt,
            run.max_attempts,
            worker_id,
        )
        return ClaimedTriggerRun(run=run, task=task)
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def renew_trigger_run_lease(
    session_factory: SessionFactory,
    *,
    run_id: UUID,
    worker_id: str,
    lease_seconds: int = DEFAULT_LEASE_SECONDS,
) -> bool:
    now = datetime.now(timezone.utc)
    session = session_factory()
    try:
        result = session.execute(
            update(TriggerRunModel)
            .where(
                TriggerRunModel.id == run_id,
                TriggerRunModel.status == TriggerRunStatus.RUNNING.value,
                TriggerRunModel.locked_by == worker_id,
            )
            .values(
                locked_until=now + timedelta(seconds=lease_seconds),
                updated_at=now,
            )
            .returning(TriggerRunModel.id)
        )
        renewed = result.scalar_one_or_none() == run_id
        session.commit()
        return renewed
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def execute_claimed_run(
    claimed: ClaimedTriggerRun,
    *,
    session_factory: SessionFactory,
    task_runner_factory: TaskRunnerFactory,
    workflow_runner: WorkflowRunner,
) -> ExecutionResult:
    with session_factory() as session:
        task_runner = task_runner_factory(session)
        return execute_run(
            claimed.run,
            task=claimed.task,
            task_runner=task_runner,
            workflow_runner=workflow_runner,
        )


def finalize_trigger_run(
    session_factory: SessionFactory,
    *,
    run_id: UUID,
    worker_id: str,
    result: ExecutionResult,
    retry_base_seconds: int = DEFAULT_RETRY_BASE_SECONDS,
    retry_max_seconds: int = DEFAULT_RETRY_MAX_SECONDS,
) -> bool:
    now = datetime.now(timezone.utc)
    session = session_factory()
    try:
        run_model = session.get(TriggerRunModel, run_id)
        if run_model is None:
            logger.warning("Trigger run %s disappeared before finalization", run_id)
            session.rollback()
            return False
        if (
            run_model.status != TriggerRunStatus.RUNNING.value
            or run_model.locked_by != worker_id
        ):
            logger.warning("Worker %s no longer owns trigger run %s", worker_id, run_id)
            session.rollback()
            return False

        run = run_model.to_domain()
        if result.status == "SUCCEEDED":
            run.mark_succeeded(result.output, now)
        else:
            error = result.error or "Run failed"
            logger.warning("Trigger run %s failed: %s", run_id, error)
            if run.can_retry():
                exponent = min(max(run.attempt - 1, 0), 30)
                delay = min(retry_max_seconds, retry_base_seconds * (2**exponent))
                run.schedule_retry(error, now + timedelta(seconds=delay))
            else:
                run.mark_failed(error, now)

        session.merge(TriggerRunModel.from_domain(run))
        session.commit()
        logger.info(
            "Trigger run %s finalized with status %s (attempt=%s/%s)",
            run_id,
            run.status.value,
            run.attempt,
            run.max_attempts,
        )
        return True
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


async def _renew_lease_while_running(
    stop_event: asyncio.Event,
    session_factory: SessionFactory,
    *,
    run_id: UUID,
    worker_id: str,
    lease_seconds: int,
    heartbeat_seconds: float,
) -> None:
    while not stop_event.is_set():
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=heartbeat_seconds)
            return
        except asyncio.TimeoutError:
            pass

        try:
            renewed = await asyncio.to_thread(
                renew_trigger_run_lease,
                session_factory,
                run_id=run_id,
                worker_id=worker_id,
                lease_seconds=lease_seconds,
            )
        except Exception:
            logger.exception("Could not renew lease for trigger run %s", run_id)
            continue
        if not renewed:
            logger.error("Lease ownership lost for trigger run %s", run_id)
            return


async def run_worker_loop(
    stop_event: asyncio.Event,
    worker_id: str,
    idle_sleep: float = DEFAULT_IDLE_SLEEP_SECONDS,
    *,
    session_factory: SessionFactory | None = None,
    task_runner_factory: TaskRunnerFactory = create_task_runner,
    workflow_runner: WorkflowRunner | None = None,
    lease_seconds: int = DEFAULT_LEASE_SECONDS,
    heartbeat_seconds: float = DEFAULT_HEARTBEAT_SECONDS,
    retry_base_seconds: int = DEFAULT_RETRY_BASE_SECONDS,
    retry_max_seconds: int = DEFAULT_RETRY_MAX_SECONDS,
) -> None:
    if session_factory is None:
        from app.api.dependencies import get_database

        session_factory = get_database().session_factory
    if workflow_runner is None:
        workflow_runner = PlaceholderWorkflowRunner()

    while not stop_event.is_set():
        try:
            claimed = await asyncio.to_thread(
                claim_next_trigger_run,
                session_factory,
                worker_id=worker_id,
                lease_seconds=lease_seconds,
            )
        except Exception:
            logger.exception("Could not claim a trigger run")
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=idle_sleep)
            except asyncio.TimeoutError:
                pass
            continue

        if claimed is None:
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=idle_sleep)
            except asyncio.TimeoutError:
                pass
            continue

        heartbeat_stop = asyncio.Event()
        heartbeat_task = asyncio.create_task(
            _renew_lease_while_running(
                heartbeat_stop,
                session_factory,
                run_id=claimed.run.id,
                worker_id=worker_id,
                lease_seconds=lease_seconds,
                heartbeat_seconds=heartbeat_seconds,
            )
        )
        try:
            result = await asyncio.to_thread(
                execute_claimed_run,
                claimed,
                session_factory=session_factory,
                task_runner_factory=task_runner_factory,
                workflow_runner=workflow_runner,
            )
        except Exception as error:
            logger.exception("Execution failed for trigger run %s", claimed.run.id)
            result = ExecutionResult(status="FAILED", error=str(error))
        finally:
            heartbeat_stop.set()
            await heartbeat_task

        try:
            finalized = await asyncio.to_thread(
                finalize_trigger_run,
                session_factory,
                run_id=claimed.run.id,
                worker_id=worker_id,
                result=result,
                retry_base_seconds=retry_base_seconds,
                retry_max_seconds=retry_max_seconds,
            )
            if not finalized:
                logger.warning("Result for trigger run %s was not persisted", claimed.run.id)
        except Exception:
            logger.exception("Could not finalize trigger run %s", claimed.run.id)


def _validate_database_url(database_url: str) -> None:
    if not database_url:
        raise RuntimeError("DATABASE_URL must be set to run the trigger worker")
    if not database_url.startswith("postgresql"):
        raise RuntimeError("The trigger worker requires PostgreSQL for SKIP LOCKED claims")


async def _main() -> None:
    from app.api.dependencies import get_crypto, get_database
    from app.infra.config import get_settings
    from app.infra.logging import configure_logging

    configure_logging()

    settings = get_settings()
    database_url = settings.database_url
    _validate_database_url(database_url)
    if not settings.crypt_secret:
        raise RuntimeError("CRYPTO_SECRET must be set to run task executions")
    get_crypto()
    database = get_database()

    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, stop_event.set)
        except (NotImplementedError, RuntimeError):
            signal.signal(sig, lambda *_: loop.call_soon_threadsafe(stop_event.set))

    worker_id = os.getenv("WORKER_ID") or f"{socket.gethostname()}-{os.getpid()}"
    logger.info("Trigger worker %s started", worker_id)
    try:
        await run_worker_loop(
            stop_event=stop_event,
            worker_id=worker_id,
            session_factory=database.session_factory,
        )
    finally:
        database.dispose()


if __name__ == "__main__":
    asyncio.run(_main())
