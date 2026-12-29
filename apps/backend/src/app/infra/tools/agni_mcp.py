import asyncio
import concurrent.futures
import json
import logging
import time
from typing import Any, ClassVar, Type

from fastmcp import Client
from fastmcp.client.auth import BearerAuth
from app.application.adapters.dto.tool import Tool
from pydantic import BaseModel, Field, PrivateAttr
import requests

logger = logging.getLogger(__name__)


class AgniMcpCallInput(BaseModel):
    tool_name: str = Field(
        description="Name of the MCP tool to call on the Spring Boot server.")
    args: dict[str, Any] = Field(
        default_factory=dict, description="Arguments object for the MCP tool.")


class AgniMcpClientTool(Tool):
    name: str = "agni_finance_mcp"
    description: str = (
        "Connects via FastMCP to Agni, a personal finance tracking app focused on "
        "intentional spending, expense logs, and visual spending-habit analysis. "
        "Use it to discover and call available Agni MCP tools."
    )
    args_schema: Type[BaseModel] = AgniMcpCallInput
    tool_name_arg: ClassVar[str] = "tool_name"

    mcp_server_url: str = Field(
        description="MCP server URL (SSE or Streamable HTTP endpoint).")
    mcp_auth_endpoint: str = Field(
        default="/auth", description="Auth endpoint to exchange api_key for a Bearer token.")
    api_key: dict[str, Any] | None = Field(
        default=None,
        description="Auth payload like {'api_token': '...'} or None for open access.",
    )

    _cached_token: str | None = PrivateAttr(default=None)
    _mcp_tool_catalog: list[dict[str, Any]] = PrivateAttr(default_factory=list)

    @property
    def mcp_tool_catalog(self) -> list[dict[str, Any]]:
        return list(self._mcp_tool_catalog)

    def _auth(self) -> str | None:
        if self.api_key is None:
            logger.debug(
                "agni.mcp.auth.skipped reason=open_access url=%s", self.mcp_auth_endpoint)
            return None
        if self._cached_token:
            logger.debug("agni.mcp.auth.cache_hit url=%s",
                         self.mcp_auth_endpoint)
            return self._cached_token

        start = time.perf_counter()
        keys_present = list(self.api_key.keys())
        logger.info("agni.mcp.auth.start url=%s payload_keys=%s",
                    self.mcp_auth_endpoint, keys_present)
        try:
            res = requests.post(self.mcp_auth_endpoint,
                                json=self.api_key, timeout=15)
            res.raise_for_status()
            data = res.json()
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000
            status = getattr(getattr(exc, "response", None),
                             "status_code", None)
            logger.error(
                "agni.mcp.auth.failed url=%s status=%s elapsed_ms=%.1f error=%s",
                self.mcp_auth_endpoint,
                status,
                elapsed_ms,
                exc,
            )
            raise

        token = data.get("token") or data.get("access_token")
        if not token:
            logger.error("agni.mcp.auth.missing_token url=%s keys=%s",
                         self.mcp_auth_endpoint, list(data.keys()))
            raise ValueError(f"Auth response missing token: {data}")

        self._cached_token = token
        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.info("agni.mcp.auth.success url=%s elapsed_ms=%.1f",
                    self.mcp_auth_endpoint, elapsed_ms)
        return self._cached_token

    def _build_client(self, token: str | None) -> Client:
        if token:
            return Client(self.mcp_server_url, auth=BearerAuth(token))
        return Client(self.mcp_server_url)

    def _run_coro_sync(self, coro: Any) -> Any:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(coro)

        logger.debug("agni.mcp.loop.worker_thread url=%s", self.mcp_server_url)
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(asyncio.run, coro).result()

    def _format_tools_catalog(tools: list[dict[str, Any]]) -> str:
        lines = []
        for t in tools:
            schema = t.get("inputSchema") or {}
            req = schema.get("required", [])
            props = schema.get("properties", {})
            schema_str = json.dumps(props, default=str)
            lines.append(
                f"- {t.get('name')}: {t.get('description', '')} | "
                f"required={req} | schema={schema_str}"
            )
        return "\n".join(lines)

    async def _list_tools_async(self, token: str | None) -> list[dict[str, Any]]:
        start = time.perf_counter()
        logger.info("agni.mcp.tools.list.start url=%s authenticated=%s",
                    self.mcp_server_url, bool(token))
        try:
            async with self._build_client(token) as client:
                tools = await client.list_tools()
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000
            logger.error("agni.mcp.tools.list.failed url=%s elapsed_ms=%.1f error=%s",
                         self.mcp_server_url, elapsed_ms, exc)
            raise

        catalog: list[dict[str, Any]] = []
        for t in tools:
            catalog.append(
                {
                    "name": getattr(t, "name", None),
                    "description": getattr(t, "description", ""),
                    "inputSchema": getattr(t, "input_schema", None) or getattr(t, "inputSchema", None),
                }
            )
        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.info(
            "agni.mcp.tools.list.success url=%s count=%d elapsed_ms=%.1f",
            self.mcp_server_url,
            len(catalog),
            elapsed_ms,
        )
        return catalog

    def list_tools(self) -> list[dict[str, Any]]:
        token = self._auth()
        return self._run_coro_sync(self._list_tools_async(token))

    def list_tool(self) -> list[dict[str, Any]]:
        return self.list_tools()

    def refresh_description_with_tools(self) -> str:
        """Fetch tools from Spring Boot MCP and append their schemas to this tool's description."""
        tools = self.list_tools()
        self._mcp_tool_catalog = tools
        formatted = json.dumps(tools, default=str)
        base_desc = self.description.split("\n\nAvailable MCP tools:")[0]
        self.description = f"{base_desc}\n\nAvailable MCP tools:\n{formatted}"
        logger.info("agni.mcp.description.refreshed tool=%s count=%d",
                    self.name, len(tools))
        return self.description

    async def _call_mcp(self, tool_name: str, args: dict[str, Any], token: str | None) -> str:
        start = time.perf_counter()
        arg_keys = list(args.keys())
        logger.info("agni.mcp.call.start tool_name=%s arg_keys=%s",
                    tool_name, arg_keys)
        try:
            async with self._build_client(token) as client:
                if tool_name in ("list_tools", "__list_tools__"):
                    tools = await client.list_tools()
                    catalog = [
                        {
                            "name": getattr(t, "name", None),
                            "description": getattr(t, "description", ""),
                            "inputSchema": getattr(t, "inputSchema", None) or getattr(t, "input_schema", None),
                        }
                        for t in tools
                    ]
                    self._mcp_tool_catalog = catalog
                    elapsed_ms = (time.perf_counter() - start) * 1000
                    logger.info(
                        "agni.mcp.call.success tool_name=%s mode=catalog count=%d elapsed_ms=%.1f",
                        tool_name,
                        len(catalog),
                        elapsed_ms,
                    )
                    return json.dumps(catalog, default=str)

                result = await client.call_tool(name=tool_name, arguments=args)
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000
            logger.error(
                "agni.mcp.call.failed tool_name=%s elapsed_ms=%.1f error=%s",
                tool_name,
                elapsed_ms,
                exc,
            )
            raise

        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.info(
            "agni.mcp.call.success tool_name=%s elapsed_ms=%.1f", tool_name, elapsed_ms)

        if isinstance(result, str):
            return result
        try:
            return json.dumps(result, default=str)
        except TypeError:
            return str(result)

    def _run(self, tool_name: str, args: dict[str, Any] | None = None) -> str:
        payload_args = args or {}
        token = self._auth()
        coro = self._call_mcp(tool_name=tool_name,
                              args=payload_args, token=token)
        return self._run_coro_sync(coro)

    async def _arun(self, tool_name: str, args: dict[str, Any] | None = None) -> str:
        payload_args = args or {}
        token = await asyncio.to_thread(self._auth)
        return await self._call_mcp(tool_name=tool_name, args=payload_args, token=token)
