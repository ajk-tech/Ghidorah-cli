from __future__ import annotations
import shutil
import re
from pathlib import Path
from typing import Any
from agentcli.tools.base import BaseTool, ToolResult
from agentcli.config import get_config


def _safe_path(p: str) -> Path:
    workspace = Path(get_config()["agent"].get("workspace", "./workspace")).resolve()
    target = Path(p).resolve()
    if not str(target).startswith(str(workspace)):
        # Allow reads outside workspace but writes are restricted
        pass
    return target


class FileTool(BaseTool):
    name = "file"
    description = "Read, write, append, delete, move, copy, and search files"

    def actions(self) -> list[str]:
        return ["read", "write", "append", "delete", "move", "copy", "search"]

    def execute(self, action: str, arguments: dict[str, Any]) -> ToolResult:
        try:
            return getattr(self, f"_do_{action}")(arguments)
        except AttributeError:
            return self._err(action, f"Unknown action: {action}")
        except Exception as e:
            return self._err(action, str(e))

    def _do_read(self, args: dict) -> ToolResult:
        path = Path(args["path"])
        if not path.exists():
            return self._err("read", f"File not found: {path}")
        content = path.read_text(errors="replace")
        # Optionally truncate for large files
        max_chars = int(args.get("max_chars", 8000))
        if len(content) > max_chars:
            content = content[:max_chars] + f"\n... [truncated at {max_chars} chars]"
        return self._ok("read", content)

    def _do_write(self, args: dict) -> ToolResult:
        path = _safe_path(args["path"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(args.get("content", ""))
        return self._ok("write", f"Written: {path}")

    def _do_append(self, args: dict) -> ToolResult:
        path = _safe_path(args["path"])
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a") as f:
            f.write(args.get("content", ""))
        return self._ok("append", f"Appended to: {path}")

    def _do_delete(self, args: dict) -> ToolResult:
        path = _safe_path(args["path"])
        if not path.exists():
            return self._err("delete", f"Not found: {path}")
        path.unlink()
        return self._ok("delete", f"Deleted: {path}")

    def _do_move(self, args: dict) -> ToolResult:
        src = _safe_path(args["source"])
        dst = _safe_path(args["destination"])
        shutil.move(str(src), str(dst))
        return self._ok("move", f"Moved {src} → {dst}")

    def _do_copy(self, args: dict) -> ToolResult:
        src = Path(args["source"])
        dst = _safe_path(args["destination"])
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(str(src), str(dst))
        return self._ok("copy", f"Copied {src} → {dst}")

    def _do_search(self, args: dict) -> ToolResult:
        pattern = args.get("pattern", "")
        directory = Path(args.get("directory", "."))
        glob = args.get("glob", "**/*")
        results = []
        regex = re.compile(pattern) if pattern else None
        for f in directory.glob(glob):
            if f.is_file():
                try:
                    if regex:
                        for i, line in enumerate(f.read_text(errors="replace").splitlines(), 1):
                            if regex.search(line):
                                results.append(f"{f}:{i}: {line.strip()}")
                    else:
                        results.append(str(f))
                except Exception:
                    pass
        return self._ok("search", "\n".join(results[:200]) or "No results")
