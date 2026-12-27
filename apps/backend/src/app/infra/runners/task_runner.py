from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal


@dataclass
class ExecutionResult:
    status: Literal["SUCCEEDED", "FAILED"]
    output: dict[str, Any] | None = None
    error: str | None = None


class TaskRunner:
    async def run(self, task_id: str, override_input: dict | None = None) -> ExecutionResult:
        # Minimal placeholder: real task execution will be implemented later.
        return ExecutionResult(
            status="SUCCEEDED",
            output={"dispatched": True, "target_type": "task", "target_id": str(task_id), "input": override_input or {}},
        )
