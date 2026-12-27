from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.application.adapters.cron_translator import CronTranslator
from app.application.services.dto.base import CreatedDto, ListDto, Result
from app.application.services.dto.trigger import CreateTriggerDto, TriggerDto, UpdateTriggerDto
from app.application.services.dto.trigger_run import TriggerRunDto
from app.domain.entities.task import Task
from app.domain.entities.trigger import Trigger
from app.domain.entities.trigger_run import TriggerRun
from app.domain.entities.workflow import Workflow
from app.domain.enums.trigger import TriggerStatusType, TriggerTargetType, TriggerType
from app.domain.enums.trigger_run import TriggerRunSource, TriggerRunStatus
from app.domain.exception import ForbiddenException, NotFoundException, ValidationException
from app.domain.queries.comparator import Comparator
from app.domain.queries.condition import Condition
from app.domain.queries.query import Query
from app.domain.repositories.repository import Repository
from app.domain.repositories.unit_of_work import UnitOfWork


class TriggerService:
    def __init__(
            self,
            trigger_repo: Repository[Trigger],
            trigger_run_repo: Repository[TriggerRun],
            task_repo: Repository[Task],
            workflow_repo: Repository[Workflow],
            cron_translator: CronTranslator,
            uow: UnitOfWork):
        self._trigger_repo = trigger_repo
        self._trigger_run_repo = trigger_run_repo
        self._task_repo = task_repo
        self._cron_translator = cron_translator
        self._workflow_repo = workflow_repo
        self._uow = uow

    def _get_owned_trigger(self, trigger_id: UUID, user_id: UUID) -> Trigger:
        trigger = self._trigger_repo.get(trigger_id)
        if trigger is None:
            raise NotFoundException("TRIGGER_NOT_FOUND", "Le trigger est introuvable")
        if trigger.user_id != user_id:
            raise ForbiddenException("TRIGGER_USER_FORBIDDEN")
        return trigger

    def _ensure_target_exists(self, target_type: TriggerTargetType, target_id: UUID, user_id: UUID) -> None:
        if target_type == TriggerTargetType.TASK:
            task = self._task_repo.get(target_id)
            if task is None:
                raise NotFoundException("TASK_NOT_FOUND", "La task cible est introuvable")
            if task.user_id != user_id:
                raise ForbiddenException("TASK_USER_FORBIDDEN")
            return

        if target_type == TriggerTargetType.WORKFLOW:
            workflow = self._workflow_repo.get(target_id)
            if workflow is None:
                raise NotFoundException("WORKFLOW_NOT_FOUND", "Le workflow cible est introuvable")
            if workflow.user_id != user_id:
                raise ForbiddenException("WORKFLOW_USER_FORBIDDEN")
            return

        raise ValidationException("TRIGGER_TARGET_TYPE_INVALID", "Type de cible invalide")

    def _resolve_timezone(self, tz_name: str) -> ZoneInfo:
        try:
            return ZoneInfo(tz_name)
        except ZoneInfoNotFoundError as e:
            raise ValidationException("TRIGGER_TIMEZONE_INVALID", f"timezone invalide: {tz_name}") from e

    def _now_in_trigger_tz(self, trigger: Trigger) -> datetime:
        return datetime.now(self._resolve_timezone(trigger.timezone))

    def _initial_next_run_at(self, trigger: Trigger, base: datetime | None = None) -> datetime | None:
        tz = self._resolve_timezone(trigger.timezone)
        base = base.astimezone(tz) if base is not None else datetime.now(tz)
        if trigger.trigger_type == TriggerType.ONCE:
            return trigger.due_at.astimezone(tz) if trigger.due_at is not None else None
        if trigger.trigger_type == TriggerType.INTERVAL and trigger.interval_sec is not None:
            return base + timedelta(seconds=trigger.interval_sec)
        if trigger.trigger_type == TriggerType.CRON and trigger.cron_expr is not None:
            try:
                return self._cron_translator.next_run(trigger.cron_expr, base)
            except Exception as e:
                raise ValidationException("TRIGGER_CRON_INVALID", f"cron_expr invalide: {e}") from e
        return None

    def create_trigger(self, data: CreateTriggerDto) -> Result[CreatedDto]:
        try:
            self._ensure_target_exists(data.target_type, data.target_id, data.user_id)

            trigger = data.to_model()
            next_run_at = (
                self._cron_translator.next_run(trigger.cron_expr, datetime.now())
                if trigger.cron_expr is not None else self._initial_next_run_at(trigger)
            )
            if next_run_at is not None:
                trigger.schedule_next_run(next_run_at)

            self._trigger_repo.create(trigger)
            self._uow.commit()
            return Result.success(CreatedDto(str(trigger.id)))
        except Exception as e:
            return Result.fail(e)

    def update_trigger(self, data: UpdateTriggerDto) -> Result[None]:
        try:
            trigger = self._get_owned_trigger(data.trigger_id, data.user_id)

            if data.name is not None:
                trigger.set_name(data.name)
            if data.status is not None:
                trigger.set_status(data.status)
            if data.payload is not None:
                trigger.set_payload(data.payload)

            # schedule-related updates are limited to keep behavior explicit
            if any(v is not None for v in (data.cron_expr, data.due_at, data.interval_sec, data.timezone)):
                # rebuild with validated schedule config
                new_timezone = data.timezone if data.timezone is not None else trigger.timezone
                new_cron = data.cron_expr if data.cron_expr is not None else trigger.cron_expr
                new_due = data.due_at if data.due_at is not None else trigger.due_at
                new_interval = data.interval_sec if data.interval_sec is not None else trigger.interval_sec
                Trigger._validate_schedule_config(trigger.trigger_type, new_cron, new_interval, new_due)
                trigger._timezone = new_timezone
                trigger._cron_expr = new_cron
                trigger._due_at = new_due
                trigger._interval_sec = new_interval
                trigger._mark_changed()
                next_run_at = self._initial_next_run_at(trigger)
                if next_run_at is not None:
                    trigger.schedule_next_run(next_run_at)

            if trigger.has_changed:
                self._trigger_repo.update(trigger)
                self._uow.commit()

            return Result.success(None)
        except Exception as e:
            return Result.fail(e)

    def get_trigger(self, trigger_id: UUID, user_id: UUID) -> Result[TriggerDto]:
        try:
            trigger = self._get_owned_trigger(trigger_id, user_id)
            return Result.success(TriggerDto.from_model(trigger))
        except Exception as e:
            return Result.fail(e)

    def delete_trigger(self, trigger_id: UUID, user_id: UUID) -> Result[None]:
        try:
            trigger = self._get_owned_trigger(trigger_id, user_id)
            self._trigger_repo.delete(str(trigger.id))
            self._uow.commit()
            return Result.success(None)
        except Exception as e:
            return Result.fail(e)

    def list_triggers(self, user_id: UUID) -> Result[ListDto[TriggerDto]]:
        try:
            query = Query(
                conditions=(
                    Condition(field="user_id", operator=Comparator.EQUAL, value=user_id),
                )
            )
            triggers = self._trigger_repo.get_all(query)
            return Result.success(
                ListDto(
                    items=[TriggerDto.from_model(t) for t in triggers.items],
                    total=triggers.total,
                )
            )
        except Exception as e:
            return Result.fail(e)

    def dispatch_trigger(self, trigger_id: UUID, user_id: UUID) -> Result[TriggerRunDto]:
        """Manually handle/dispatch a trigger: create a run and execute it."""
        try:
            trigger = self._get_owned_trigger(trigger_id, user_id)
            if trigger.status != TriggerStatusType.ACTIVE:
                raise ValidationException("TRIGGER_NOT_ACTIVE", "Le trigger n'est pas actif")

            self._ensure_target_exists(trigger.target_type, trigger.target_id, user_id)

            now = datetime.now(timezone.utc)
            run = TriggerRun(
                trigger_id=trigger.id,
                idempotency_key=f"manual:{trigger.id}:{now.timestamp()}",
                target_type=trigger.target_type,
                target_id=trigger.target_id,
                source=TriggerRunSource.MANUAL,
                scheduled_for=now,
                input_payload=trigger.payload or {},
                status=TriggerRunStatus.PENDING,
                max_attempts=1,
            )

            # execute inline (minimal): mark running then succeed/fail
            run.mark_running(worker_id="inline", started_at=now, locked_until=now + timedelta(minutes=5))
            try:
                output = self._execute_target(trigger)
                run.mark_succeeded(output_payload=output, finished_at=datetime.now(timezone.utc))
            except Exception as exec_err:
                run.mark_failed(error=str(exec_err), finished_at=datetime.now(timezone.utc))

            # update trigger schedule/status
            if trigger.trigger_type == TriggerType.ONCE:
                trigger.mark_completed()
            elif trigger.trigger_type in (TriggerType.INTERVAL, TriggerType.CRON):
                next_run_at = self._initial_next_run_at(trigger, base=datetime.now(timezone.utc))
                if next_run_at is not None:
                    trigger.schedule_next_run(next_run_at)

            self._trigger_run_repo.create(run)
            if trigger.has_changed:
                self._trigger_repo.update(trigger)
            self._uow.commit()
            return Result.success(TriggerRunDto.from_model(run))
        except Exception as e:
            return Result.fail(e)

    def _execute_target(self, trigger: Trigger) -> dict:
        # Minimal execution: Task/Workflow execution is intentionally deferred.
        # We just acknowledge the dispatch so the trigger/run plumbing works end-to-end.
        if trigger.target_type == TriggerTargetType.TASK:
            task = self._task_repo.get(trigger.target_id)
            if task is None:
                raise NotFoundException("TASK_NOT_FOUND", "La task cible est introuvable")
            return {"dispatched": True, "target_type": "task", "target_id": str(trigger.target_id)}

        if trigger.target_type == TriggerTargetType.WORKFLOW:
            workflow = self._workflow_repo.get(trigger.target_id)
            if workflow is None:
                raise NotFoundException("WORKFLOW_NOT_FOUND", "Le workflow cible est introuvable")
            return {"dispatched": True, "target_type": "workflow", "target_id": str(trigger.target_id)}

        raise ValidationException("TRIGGER_TARGET_TYPE_INVALID", "Type de cible invalide")

    def list_runs(self, trigger_id: UUID, user_id: UUID) -> Result[ListDto[TriggerRunDto]]:
        try:
            self._get_owned_trigger(trigger_id, user_id)
            query = Query(
                conditions=(
                    Condition(field="trigger_id", operator=Comparator.EQUAL, value=trigger_id),
                )
            )
            runs = self._trigger_run_repo.get_all(query)
            return Result.success(
                ListDto(items=[TriggerRunDto.from_model(r) for r in runs.items], total=runs.total)
            )
        except Exception as e:
            return Result.fail(e)
