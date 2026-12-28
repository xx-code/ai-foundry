from app.application.adapters.dto.tool import Tool

from app.application.adapters.dto.mcp_client_tool import McpServerInfoDto
from app.application.adapters.mcp_client_tool import McpClientTool
from app.application.services.dto.user_mcp_tool import UserMcpServerCredDto
from app.domain.enums.mcp_client import McpClientApp, McpClientAuthType
from app.infra.tools.agni_mcp import AgniMcpClientTool
from app.infra.tools.demo_mcp import DemoMcpClientTool


class SystemMcpClientTool(McpClientTool):
    def __init__(
                self,
                agni_url: str,
                agni_auth_endpoint: str
            ) -> None:
        self._agni_url = agni_url
        self._agni_auth_endpoint = agni_auth_endpoint
        super().__init__()

    def list_mcp_server_info(self) -> list[McpServerInfoDto]:
        servers = [
            McpServerInfoDto(
                app=McpClientApp.DEMO_APP,
                auth_type=McpClientAuthType.NONE
            ),
            McpServerInfoDto(
                app=McpClientApp.AGNI_APP,
                auth_type=McpClientAuthType.API_KEY,
            ),
        ]

        return servers

    def get_mcp_tool(self, mcp_tool_app: McpClientApp, cred: UserMcpServerCredDto | None = None) -> Tool | None:
        if mcp_tool_app == McpClientApp.AGNI_APP:
            api_key = {
                "apiToken": cred.api_key} if cred and cred.api_key else None
            tool = AgniMcpClientTool(
                mcp_server_url=self._agni_url,
                mcp_auth_endpoint=self._agni_auth_endpoint,
                api_key=api_key,
            )
        elif mcp_tool_app == McpClientApp.DEMO_APP:
            return DemoMcpClientTool()
        try:
            tool.refresh_description_with_tools()
        except Exception as exc:
            # Ne bloque pas le chat si le serveur MCP est temporairement down
            print(f"Warning: could not prefetch Agni MCP tools: {exc}")
        return tool
