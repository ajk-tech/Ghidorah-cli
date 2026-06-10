from __future__ import annotations
import importlib
import pkgutil
from typing import Any
from agentcli.tools.base import BaseTool, ToolCall, ToolResult


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> BaseTool | None:
        return self._tools.get(name)

    def all(self) -> dict[str, BaseTool]:
        return dict(self._tools)

    def names(self) -> list[str]:
        return list(self._tools.keys())

    def execute(self, call: ToolCall) -> ToolResult:
        tool = self.get(call.tool)
        if tool is None:
            return ToolResult(tool=call.tool, action=call.action, success=False,
                              output="", error=f"Unknown tool: {call.tool}")
        return tool.execute(call.action, call.arguments)

    def auto_discover(self) -> None:
        """Import all tool modules in agentcli/tools/ and register instances."""
        import agentcli.tools as pkg
        for _finder, name, _ispkg in pkgutil.iter_modules(pkg.__path__):
            if name in ("base", "registry"):
                continue
            try:
                mod = importlib.import_module(f"agentcli.tools.{name}")
                for attr_name in dir(mod):
                    attr = getattr(mod, attr_name)
                    if (isinstance(attr, type)
                            and issubclass(attr, BaseTool)
                            and attr is not BaseTool
                            and attr.name):
                        self.register(attr())
            except Exception as e:
                print(f"[registry] Failed to load tool module '{name}': {e}")


_registry: ToolRegistry | None = None


def get_registry() -> ToolRegistry:
    global _registry
    if _registry is None:
        _registry = ToolRegistry()
        _registry.auto_discover()
    return _registry
