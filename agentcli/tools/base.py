from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any
from pydantic import BaseModel


class ToolCall(BaseModel):
    tool: str
    action: str
    arguments: dict[str, Any] = {}


class ToolResult(BaseModel):
    tool: str
    action: str
    success: bool
    output: str
    error: str = ""


class BaseTool(ABC):
    name: str = ""
    description: str = ""
    requires_approval: bool = False

    @abstractmethod
    def execute(self, action: str, arguments: dict[str, Any]) -> ToolResult:
        ...

    def actions(self) -> list[str]:
        return []

    def _result(self, tool: str, action: str, success: bool, output: str, error: str = "") -> ToolResult:
        return ToolResult(tool=tool, action=action, success=success, output=output, error=error)

    def _ok(self, action: str, output: str) -> ToolResult:
        return self._result(self.name, action, True, output)

    def _err(self, action: str, error: str) -> ToolResult:
        return self._result(self.name, action, False, "", error)
