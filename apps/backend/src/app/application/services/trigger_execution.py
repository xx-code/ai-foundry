from __future__ import annotations

from app.application.adapters.runners import ExecutionResult, TaskRunner, WorkflowRunner
from app.domain.entities.task import Task
from app.domain.entities.trigger_run import TriggerRun
from app.domain.enums.trigger import TriggerTargetType


def execute_run(
    run: TriggerRun,
    *,
    task_runner: TaskRunner,
    workflow_runner: WorkflowRunner,
    task: Task | None = None,
) -> ExecutionResult:
    if run.target_type == TriggerTargetType.TASK:
        if task is None:
            return ExecutionResult(status="FAILED", error="TASK_NOT_FOUND")
        return task_runner.run(task)

    if run.target_type == TriggerTargetType.WORKFLOW:
        return workflow_runner.run(run)

    return ExecutionResult(status="FAILED", error=f"Unsupported target type: {run.target_type}")
