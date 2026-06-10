from __future__ import annotations
import shutil
from pathlib import Path
from typing import Any
from agentcli.tools.base import BaseTool, ToolResult


def _tree(path: Path, prefix: str = "", max_depth: int = 3, depth: int = 0) -> list[str]:
    if depth > max_depth:
        return [prefix + "..."]
    lines = []
    try:
        entries = sorted(path.iterdir(), key=lambda e: (e.is_file(), e.name))
    except PermissionError:
        return [prefix + "[permission denied]"]
    for i, entry in enumerate(entries):
        connector = "└── " if i == len(entries) - 1 else "├── "
        lines.append(prefix + connector + entry.name + ("/" if entry.is_dir() else ""))
        if entry.is_dir():
            ext = "    " if i == len(entries) - 1 else "│   "
            lines.extend(_tree(entry, prefix + ext, max_depth, depth + 1))
    return lines


class DirectoryTool(BaseTool):
    name = "directory"
    description = "List files, view tree, create and remove directories"

    def actions(self) -> list[str]:
        return ["list", "tree", "create", "remove"]

    def execute(self, action: str, arguments: dict[str, Any]) -> ToolResult:
        try:
            return getattr(self, f"_do_{action}")(arguments)
        except AttributeError:
            return self._err(action, f"Unknown action: {action}")
        except Exception as e:
            return self._err(action, str(e))

    def _do_list(self, args: dict) -> ToolResult:
        path = Path(args.get("path", "."))
        if not path.exists():
            return self._err("list", f"Path not found: {path}")
        entries = []
        for e in sorted(path.iterdir(), key=lambda x: (x.is_file(), x.name)):
            kind = "DIR " if e.is_dir() else "FILE"
            size = f"{e.stat().st_size:>10}" if e.is_file() else "          "
            entries.append(f"{kind} {size}  {e.name}")
        return self._ok("list", "\n".join(entries) or "(empty)")

    def _do_tree(self, args: dict) -> ToolResult:
        path = Path(args.get("path", "."))
        max_depth = int(args.get("max_depth", 3))
        if not path.exists():
            return self._err("tree", f"Path not found: {path}")
        lines = [str(path)] + _tree(path, max_depth=max_depth)
        return self._ok("tree", "\n".join(lines))

    def _do_create(self, args: dict) -> ToolResult:
        path = Path(args["path"])
        path.mkdir(parents=True, exist_ok=True)
        return self._ok("create", f"Created: {path}")

    def _do_remove(self, args: dict) -> ToolResult:
        path = Path(args["path"])
        if not path.exists():
            return self._err("remove", f"Not found: {path}")
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()
        return self._ok("remove", f"Removed: {path}")
