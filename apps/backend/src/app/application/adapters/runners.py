from __future__ import annotations

from typing import Protocol

from app.application.adapters.dto.runner import ExecutionResult
from app.domain.entities.task import Task
from app.domain.entities.trigger_run import TriggerRun


class TaskRunner(Protocol):
    def run(self, task: Task) -> ExecutionResult: ...


class WorkflowRunner(Protocol):
    def run(self, run: TriggerRun) -> ExecutionResult: ...
