from __future__ import annotations

from app.application.adapters.runners import ExecutionResult, WorkflowRunner
from app.domain.entities.trigger_run import TriggerRun


class PlaceholderWorkflowRunner(WorkflowRunner):
    def run(self, run: TriggerRun) -> ExecutionResult:
        return ExecutionResult(
            status="FAILED",
            error="Workflow execution is not implemented yet",
        )
