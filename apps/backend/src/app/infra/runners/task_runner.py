from __future__ import annotations

import logging

from app.application.adapters.runners import ExecutionResult, TaskRunner
from app.application.services.agents.agent import AgentService
from app.domain.entities.task import Task

logger = logging.getLogger(__name__)

OUTPUT_LOG_PREVIEW_MAX_LENGTH = 1000


class AgentTaskRunner(TaskRunner):
    """Run a source-agnostic Task through its configured agent with structured output."""

    def __init__(self, agent_service: AgentService) -> None:
        self._agent_service = agent_service

    def run(self, task: Task) -> ExecutionResult:
        try:
            output = self._agent_service.run_task(task).get_or_throw()
            output_preview = repr(output)
            if len(output_preview) > OUTPUT_LOG_PREVIEW_MAX_LENGTH:
                output_preview = (
                    output_preview[:OUTPUT_LOG_PREVIEW_MAX_LENGTH] + "... [truncated]"
                )
            logger.info(
                "Task %s execution succeeded; output_preview=%s",
                task.id,
                output_preview,
            )
            return ExecutionResult(status="SUCCEEDED", output=output)
        except Exception as e:
            logger.exception("Task %s execution failed", task.id)
            return ExecutionResult(status="FAILED", error=str(e))
