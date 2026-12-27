from datetime import datetime
from uuid import UUID

from app.domain.entities.entity import Entity
from app.domain.enums.trigger import TriggerStatusType, TriggerTargetType, TriggerType
from app.domain.exception import ValidationException


class Trigger(Entity):

    def __init__(
            self,
            name: str,
            trigger_type: TriggerType,
            target_type: TriggerTargetType,
            target_id: UUID,
            status: TriggerStatusType,
            user_id: UUID,
            timezone: str = "UTC",
            cron_expr: str | None = None,
            due_at: datetime | None = None,
            interval_sec: int | None = None,
            next_run_at: datetime | None = None,
            locked_until: datetime | None = None,
            locked_by: str | None = None,
            payload: dict | None = None,
            id: UUID | None = None,
            created_at: datetime | None = None,
            updated_at: datetime | None = None):
        super().__init__(id, created_at, updated_at)
        self._name = name
        self._trigger_type = trigger_type
        self._target_type = target_type
        self._target_id = target_id
        self._status = status
        self._user_id = user_id
        self._timezone = timezone

        self._cron_expr: str | None = None
        self._interval_sec: int | None = None
        self._due_at: datetime | None = None
        self._payload: dict | None = payload

        self._next_run_at = next_run_at
        self._locked_until = locked_until
        self._locked_by = locked_by

        self._validate_schedule_config(
            trigger_type=trigger_type,
            cron_expr=cron_expr,
            interval_sec=interval_sec,
            due_at=due_at,
        )
        self._cron_expr = cron_expr
        self._interval_sec = interval_sec
        self._due_at = due_at

    @staticmethod
    def _validate_schedule_config(
        trigger_type: TriggerType,
        cron_expr: str | None,
        interval_sec: int | None,
        due_at: datetime | None,
    ) -> None:
        if trigger_type == TriggerType.CRON:
            if not cron_expr or not cron_expr.strip():
                raise ValidationException("TRIGGER_CRON_REQUIRED", "cron_expr est requis pour un trigger CRON")
            if interval_sec is not None or due_at is not None:
                raise ValidationException("TRIGGER_CONFIG_CONFLICT", "Configuration incompatible avec CRON")
        elif trigger_type == TriggerType.INTERVAL:
            if interval_sec is None or interval_sec <= 0:
                raise ValidationException("TRIGGER_INTERVAL_INVALID", "interval_sec doit être > 0")
            if cron_expr is not None or due_at is not None:
                raise ValidationException("TRIGGER_CONFIG_CONFLICT", "Configuration incompatible avec INTERVAL")
        elif trigger_type == TriggerType.ONCE:
            if due_at is None:
                raise ValidationException("TRIGGER_DUE_AT_REQUIRED", "due_at est requis pour un trigger ONCE")
            if cron_expr is not None or interval_sec is not None:
                raise ValidationException("TRIGGER_CONFIG_CONFLICT", "Configuration incompatible avec ONCE")
        elif trigger_type == TriggerType.WEBHOOK:
            if any(x is not None for x in (cron_expr, interval_sec, due_at)):
                raise ValidationException("TRIGGER_CONFIG_CONFLICT", "WEBHOOK n'accepte pas de schedule")

    @property
    def user_id(self) -> UUID:
        return self._user_id

    @property
    def name(self) -> str:
        return self._name

    def set_name(self, name: str) -> None:
        if self._name != name:
            self._name = name
            self._mark_changed()

    @property
    def trigger_type(self) -> TriggerType:
        return self._trigger_type

    @property
    def target_type(self) -> TriggerTargetType:
        return self._target_type

    @property
    def target_id(self) -> UUID:
        return self._target_id

    @property
    def timezone(self) -> str:
        return self._timezone

    @property
    def status(self) -> TriggerStatusType:
        return self._status

    def set_status(self, status: TriggerStatusType) -> None:
        if self._status != status:
            self._status = status
            self._mark_changed()

    @property
    def cron_expr(self) -> str | None:
        return self._cron_expr

    @property
    def interval_sec(self) -> int | None:
        return self._interval_sec

    @property
    def due_at(self) -> datetime | None:
        return self._due_at

    @property
    def payload(self) -> dict | None:
        return self._payload

    def set_payload(self, payload: dict | None) -> None:
        if self._payload != payload:
            self._payload = payload
            self._mark_changed()

    @property
    def next_run_at(self) -> datetime | None:
        return self._next_run_at

    def schedule_next_run(self, next_run_at: datetime | None) -> None:
        self._next_run_at = next_run_at
        self._locked_until = None
        self._locked_by = None
        self._mark_changed()

    def mark_completed(self) -> None:
        self._status = TriggerStatusType.COMPLETED
        self._next_run_at = None
        self._locked_until = None
        self._locked_by = None
        self._mark_changed()

    @property
    def locked_until(self) -> datetime | None:
        return self._locked_until

    @property
    def locked_by(self) -> str | None:
        return self._locked_by
