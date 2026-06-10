"""Example plugin - disabled by default (see manifest.json)."""
from agentcli.tools.base import BaseTool, ToolResult
from typing import Any


class EchoTool(BaseTool):
    name = "echo"
    description = "Example plugin tool that echoes input"

    def actions(self) -> list[str]:
        return ["echo"]

    def execute(self, action: str, arguments: dict[str, Any]) -> ToolResult:
        message = arguments.get("message", "")
        return self._ok("echo", message)
