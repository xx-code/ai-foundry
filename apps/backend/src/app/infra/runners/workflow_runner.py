from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal


@dataclass
class ExecutionResult:
    status: Literal["SUCCEEDED", "FAILED"]
    output: dict[str, Any] | None = None
    error: str | None = None


class WorkflowRunner:
    async def run(self, workflow_id: str, initial_state: dict | None = None) -> ExecutionResult:
        # Minimal placeholder: real workflow execution will be implemented later.
        return ExecutionResult(
            status="SUCCEEDED",
            output={
                "dispatched": True,
                "target_type": "workflow",
                "target_id": str(workflow_id),
                "input": initial_state or {},
            },
        )
