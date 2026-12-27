from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from app.domain.entities.trigger_run import TriggerRun
from app.domain.enums.trigger import TriggerTargetType
from app.infra.runners.task_runner import TaskRunner
from app.infra.runners.workflow_runner import WorkflowRunner


@dataclass
class ExecutionResult:
    status: Literal["SUCCEEDED", "FAILED"]
    output: dict[str, Any] | None = None
    error: str | None = None


task_runner = TaskRunner()
workflow_runner = WorkflowRunner()


async def execute_run(run: TriggerRun) -> ExecutionResult:
    if run.target_type == TriggerTargetType.TASK:
        result = await task_runner.run(task_id=str(run.target_id), override_input=run.input_payload)
        return ExecutionResult(status=result.status, output=result.output, error=result.error)

    if run.target_type == TriggerTargetType.WORKFLOW:
        result = await workflow_runner.run(workflow_id=str(run.target_id), initial_state=run.input_payload)
        return ExecutionResult(status=result.status, output=result.output, error=result.error)

    return ExecutionResult(status="FAILED", error=f"Unsupported target type: {run.target_type}")
