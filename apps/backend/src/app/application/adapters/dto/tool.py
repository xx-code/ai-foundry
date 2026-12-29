from typing import Any, ClassVar

from langchain.tools import BaseTool


class Tool(BaseTool):
    """Base class for tools that may dispatch to a remote tool catalog (e.g. MCP)."""

    tool_name_arg: ClassVar[str | None] = None
    """Arg that selects a remote tool when this tool is a catalog dispatcher."""

    @property
    def mcp_tool_catalog(self) -> list[dict[str, Any]]:
        return []

    @property
    def available_tool_names(self) -> frozenset[str]:
        return frozenset(
            entry["name"]
            for entry in self.mcp_tool_catalog
            if isinstance(entry, dict) and isinstance(entry.get("name"), str)
        )

    def list_tool(self) -> list[dict[str, Any]]:
        raise NotImplementedError(f"{self.name} does not expose a tool catalog")
