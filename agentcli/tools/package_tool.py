from __future__ import annotations
import subprocess
from typing import Any
from agentcli.tools.base import BaseTool, ToolResult


class PackageTool(BaseTool):
    name = "package"
    description = "APT and pip package management (install/remove require confirmation)"
    requires_approval = True

    def actions(self) -> list[str]:
        return ["apt_list", "apt_install", "apt_remove", "apt_search",
                "pip_list", "pip_install", "pip_remove", "pip_show"]

    def execute(self, action: str, arguments: dict[str, Any]) -> ToolResult:
        try:
            return getattr(self, f"_do_{action}")(arguments)
        except AttributeError:
            return self._err(action, f"Unknown action: {action}")
        except Exception as e:
            return self._err(action, str(e))

    def _run(self, cmd: list[str], timeout: int = 60) -> tuple[bool, str]:
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            out = (r.stdout + r.stderr).strip()
            return r.returncode == 0, out
        except subprocess.TimeoutExpired:
            return False, f"Timeout after {timeout}s"
        except FileNotFoundError:
            return False, f"Command not found: {cmd[0]}"

    def _do_apt_list(self, args: dict) -> ToolResult:
        ok, out = self._run(["dpkg", "--get-selections"])
        return (self._ok if ok else self._err)("apt_list", out)

    def _do_apt_install(self, args: dict) -> ToolResult:
        pkg = args.get("package", "")
        if not pkg:
            return self._err("apt_install", "No package specified")
        ok, out = self._run(["apt-get", "install", "-y", pkg], timeout=120)
        return (self._ok if ok else self._err)("apt_install", out)

    def _do_apt_remove(self, args: dict) -> ToolResult:
        pkg = args.get("package", "")
        ok, out = self._run(["apt-get", "remove", "-y", pkg], timeout=60)
        return (self._ok if ok else self._err)("apt_remove", out)

    def _do_apt_search(self, args: dict) -> ToolResult:
        pkg = args.get("package", "")
        ok, out = self._run(["apt-cache", "search", pkg])
        return (self._ok if ok else self._err)("apt_search", out)

    def _do_pip_list(self, args: dict) -> ToolResult:
        ok, out = self._run(["pip", "list"])
        return (self._ok if ok else self._err)("pip_list", out)

    def _do_pip_install(self, args: dict) -> ToolResult:
        pkg = args.get("package", "")
        if not pkg:
            return self._err("pip_install", "No package specified")
        ok, out = self._run(["pip", "install", pkg], timeout=120)
        return (self._ok if ok else self._err)("pip_install", out)

    def _do_pip_remove(self, args: dict) -> ToolResult:
        pkg = args.get("package", "")
        ok, out = self._run(["pip", "uninstall", "-y", pkg])
        return (self._ok if ok else self._err)("pip_remove", out)

    def _do_pip_show(self, args: dict) -> ToolResult:
        pkg = args.get("package", "")
        ok, out = self._run(["pip", "show", pkg])
        return (self._ok if ok else self._err)("pip_show", out)
