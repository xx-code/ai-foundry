from enum import Enum


class TriggerType(str, Enum):
    ONCE = "once"
    INTERVAL = "interval"
    CRON = "cron"
    WEBHOOK = "webhook"


class TriggerTargetType(str, Enum):
    TASK = "task"
    WORKFLOW = "workflow"


class TriggerStatusType(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
