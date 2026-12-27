from enum import StrEnum


class TriggerRunStatus(StrEnum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"


class TriggerRunSource(StrEnum):
    CRON = "CRON"
    INTERVAL = "INTERVAL"
    ONCE = "ONCE"
    WEBHOOK = "WEBHOOK"
    MANUAL = "MANUAL"
