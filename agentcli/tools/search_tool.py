from __future__ import annotations
import re
from pathlib import Path
from typing import Any
from agentcli.tools.base import BaseTool, ToolResult


class SearchTool(BaseTool):
    name = "search"
    description = "Grep-like recursive file content and filename search"

    def actions(self) -> list[str]:
        return ["grep", "find"]

    def execute(self, action: str, arguments: dict[str, Any]) -> ToolResult:
        try:
            return getattr(self, f"_do_{action}")(arguments)
        except AttributeError:
            return self._err(action, f"Unknown action: {action}")
        except Exception as e:
            return self._err(action, str(e))

    def _do_grep(self, args: dict) -> ToolResult:
        pattern = args.get("pattern", "")
        directory = Path(args.get("directory", "."))
        glob = args.get("glob", "**/*")
        case_sensitive = args.get("case_sensitive", True)
        max_results = int(args.get("max_results", 100))

        try:
            flags = 0 if case_sensitive else re.IGNORECASE
            regex = re.compile(pattern, flags)
        except re.error as e:
            return self._err("grep", f"Invalid regex: {e}")

        results = []
        for f in directory.glob(glob):
            if not f.is_file():
                continue
            try:
                for i, line in enumerate(f.read_text(errors="replace").splitlines(), 1):
                    if regex.search(line):
                        results.append(f"{f}:{i}: {line.strip()}")
                        if len(results) >= max_results:
                            break
            except Exception:
                pass
            if len(results) >= max_results:
                break

        output = "\n".join(results) if results else "No matches found"
        if len(results) >= max_results:
            output += f"\n[truncated at {max_results} results]"
        return self._ok("grep", output)

    def _do_find(self, args: dict) -> ToolResult:
        pattern = args.get("pattern", "*")
        directory = Path(args.get("directory", "."))
        file_type = args.get("type", "")  # "f" | "d" | ""
        max_results = int(args.get("max_results", 200))

        results = []
        try:
            for p in directory.glob(f"**/{pattern}"):
                if file_type == "f" and not p.is_file():
                    continue
                if file_type == "d" and not p.is_dir():
                    continue
                results.append(str(p))
                if len(results) >= max_results:
                    break
        except Exception as e:
            return self._err("find", str(e))

        output = "\n".join(results) if results else "No files found"
        return self._ok("find", output)
