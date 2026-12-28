from typing import Any

from langchain.tools import BaseTool


class Tool(BaseTool):
    def list_tool(self) -> list[dict[str, Any]]:
        raise NotImplementedError(f"{self.name} does not expose a tool catalog")
