from dataclasses import dataclass
from typing import Any, Literal


@dataclass
class ExecutionResult:
    status: Literal["SUCCEEDED", "FAILED"]
    output: dict[str, Any] | None = None
    error: str | None = None

