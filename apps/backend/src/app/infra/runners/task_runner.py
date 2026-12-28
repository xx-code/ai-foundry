from __future__ import annotations

from app.application.adapters.runners import ExecutionResult, TaskRunner
from app.application.services.agents.agent import AgentService
from app.domain.entities.task import Task


class AgentTaskRunner(TaskRunner):
    """Run a source-agnostic Task through its configured agent with structured output."""

    def __init__(self, agent_service: AgentService) -> None:
        self._agent_service = agent_service

    def run(self, task: Task) -> ExecutionResult:
        try:
            output = self._agent_service.run_task(task).get_or_throw()
            return ExecutionResult(status="SUCCEEDED", output=output)
        except Exception as e:
            return ExecutionResult(status="FAILED", error=str(e))
