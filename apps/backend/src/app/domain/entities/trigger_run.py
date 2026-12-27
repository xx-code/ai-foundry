from datetime import datetime
from uuid import UUID

from app.domain.entities.entity import Entity
from app.domain.enums.trigger import TriggerTargetType
from app.domain.enums.trigger_run import TriggerRunSource, TriggerRunStatus
from app.domain.exception import ValidationException


class TriggerRun(Entity):
    def __init__(
        self,
        trigger_id: UUID,
        idempotency_key: str,
        target_type: TriggerTargetType,
        target_id: UUID,
        source: TriggerRunSource,
        scheduled_for: datetime,
        source_meta: dict | None = None,
        output_payload: dict | None = None,
        status: TriggerRunStatus = TriggerRunStatus.PENDING,
        attempt: int = 0,
        max_attempts: int = 3,
        next_attempt_at: datetime | None = None,
        started_at: datetime | None = None,
        finished_at: datetime | None = None,
        error: str | None = None,
        locked_until: datetime | None = None,
        locked_by: str | None = None,
        id: UUID | None = None,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ):
        super().__init__(id, created_at, updated_at)

        if not idempotency_key or not idempotency_key.strip():
            raise ValidationException("RUN_IDEMPOTENCY_REQUIRED", "idempotency_key est requis")
        if max_attempts < 1:
            raise ValidationException("RUN_MAX_ATTEMPTS_INVALID", "max_attempts doit être >= 1")
        if attempt < 0:
            raise ValidationException("RUN_ATTEMPT_INVALID", "attempt doit être >= 0")

        self._trigger_id = trigger_id
        self._idempotency_key = idempotency_key
        self._target_type = target_type
        self._target_id = target_id
        self._source = source
        self._scheduled_for = scheduled_for
        self._source_meta = source_meta or {}
        self._output_payload = output_payload
        self._status = status
        self._attempt = attempt
        self._max_attempts = max_attempts
        self._next_attempt_at = next_attempt_at
        self._started_at = started_at
        self._finished_at = finished_at
        self._error = error
        self._locked_until = locked_until
        self._locked_by = locked_by

    @property
    def trigger_id(self) -> UUID:
        return self._trigger_id

    @property
    def idempotency_key(self) -> str:
        return self._idempotency_key

    @property
    def target_type(self) -> TriggerTargetType:
        return self._target_type

    @property
    def target_id(self) -> UUID:
        return self._target_id

    @property
    def source(self) -> TriggerRunSource:
        return self._source

    @property
    def scheduled_for(self) -> datetime:
        return self._scheduled_for

    @property
    def source_meta(self) -> dict:
        return self._source_meta

    @property
    def output_payload(self) -> dict | None:
        return self._output_payload

    @property
    def status(self) -> TriggerRunStatus:
        return self._status

    @property
    def attempt(self) -> int:
        return self._attempt

    @property
    def max_attempts(self) -> int:
        return self._max_attempts

    @property
    def next_attempt_at(self) -> datetime | None:
        return self._next_attempt_at

    @property
    def started_at(self) -> datetime | None:
        return self._started_at

    @property
    def finished_at(self) -> datetime | None:
        return self._finished_at

    @property
    def error(self) -> str | None:
        return self._error

    @property
    def locked_until(self) -> datetime | None:
        return self._locked_until

    @property
    def locked_by(self) -> str | None:
        return self._locked_by

    def can_retry(self) -> bool:
        return self._attempt < self._max_attempts

    def mark_running(self, worker_id: str, started_at: datetime, locked_until: datetime) -> None:
        if self._status != TriggerRunStatus.PENDING:
            raise ValidationException(
                "RUN_INVALID_TRANSITION",
                f"Impossible de démarrer un run en statut {self._status}")
        self._status = TriggerRunStatus.RUNNING
        self._attempt += 1
        self._started_at = started_at
        self._locked_by = worker_id
        self._locked_until = locked_until
        self._next_attempt_at = None
        self._error = None
        self._mark_changed()

    def mark_succeeded(self, output_payload: dict | None, finished_at: datetime) -> None:
        if self._status != TriggerRunStatus.RUNNING:
            raise ValidationException(
                "RUN_INVALID_TRANSITION",
                f"Impossible de terminer un run en statut {self._status}")
        self._status = TriggerRunStatus.SUCCEEDED
        self._output_payload = output_payload
        self._finished_at = finished_at
        self._locked_by = None
        self._locked_until = None
        self._next_attempt_at = None
        self._error = None
        self._mark_changed()

    def schedule_retry(self, error: str, next_attempt_at: datetime) -> None:
        if self._status != TriggerRunStatus.RUNNING:
            raise ValidationException(
                "RUN_INVALID_TRANSITION",
                f"Impossible de replanifier un run en statut {self._status}")
        if not self.can_retry():
            raise ValidationException("RUN_MAX_ATTEMPTS_REACHED", "Nombre maximal de tentatives atteint")
        self._status = TriggerRunStatus.PENDING
        self._error = error
        self._next_attempt_at = next_attempt_at
        self._locked_by = None
        self._locked_until = None
        self._mark_changed()

    def mark_failed(self, error: str, finished_at: datetime) -> None:
        if self._status != TriggerRunStatus.RUNNING:
            raise ValidationException("RUN_INVALID_TRANSITION", f"Impossible d'échouer un run en statut {self._status}")
        self._status = TriggerRunStatus.FAILED
        self._error = error
        self._finished_at = finished_at
        self._locked_by = None
        self._locked_until = None
        self._next_attempt_at = None
        self._mark_changed()
