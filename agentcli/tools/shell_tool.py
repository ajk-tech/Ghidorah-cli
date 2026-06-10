from __future__ import annotations
import subprocess
import shlex
from typing import Any
from agentcli.tools.base import BaseTool, ToolResult

DANGEROUS_PATTERNS = ["rm -rf", "rm -f /", "chmod 777", "> /dev/", "mkfs", "dd if="]


def _is_dangerous(cmd: str) -> bool:
    return any(pat in cmd for pat in DANGEROUS_PATTERNS)


class ShellTool(BaseTool):
    name = "shell"
    description = "Execute shell commands and capture output"
    requires_approval = False  # approval checked at executor level for dangerous cmds

    def actions(self) -> list[str]:
        return ["execute"]

    def execute(self, action: str, arguments: dict[str, Any]) -> ToolResult:
        if action != "execute":
            return self._err(action, f"Unknown action: {action}")

        command = arguments.get("command", "").strip()
        if not command:
            return self._err(action, "No command provided")

        timeout = int(arguments.get("timeout", 120))
        dangerous = _is_dangerous(command)

        try:
            result = subprocess.run(
                shlex.split(command),
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=arguments.get("cwd", None),
            )
            output = result.stdout.strip()
            stderr = result.stderr.strip()
            combined = output + (f"\n[stderr]: {stderr}" if stderr else "")
            success = result.returncode == 0
            if not success and not combined:
                combined = f"Exit code: {result.returncode}"
            return ToolResult(
                tool=self.name, action=action, success=success,
                output=combined, error=stderr if not success else "",
            )
        except subprocess.TimeoutExpired:
            return self._err(action, f"Command timed out after {timeout}s")
        except FileNotFoundError as e:
            return self._err(action, f"Command not found: {e}")
        except Exception as e:
            return self._err(action, str(e))
