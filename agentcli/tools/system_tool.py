from __future__ import annotations
import platform
import socket
import time
from datetime import timedelta
from typing import Any
import psutil
from agentcli.tools.base import BaseTool, ToolResult


class SystemTool(BaseTool):
    name = "system"
    description = "CPU, memory, disk, uptime, hostname, OS information"

    def actions(self) -> list[str]:
        return ["cpu", "memory", "disk", "uptime", "hostname", "info", "all"]

    def execute(self, action: str, arguments: dict[str, Any]) -> ToolResult:
        try:
            if action == "all":
                parts = [
                    self._do_info(arguments).output,
                    self._do_cpu(arguments).output,
                    self._do_memory(arguments).output,
                    self._do_disk(arguments).output,
                    self._do_uptime(arguments).output,
                ]
                return self._ok("all", "\n\n".join(parts))
            return getattr(self, f"_do_{action}")(arguments)
        except AttributeError:
            return self._err(action, f"Unknown action: {action}")
        except Exception as e:
            return self._err(action, str(e))

    def _do_cpu(self, args: dict) -> ToolResult:
        percent = psutil.cpu_percent(interval=1)
        freq = psutil.cpu_freq()
        count = psutil.cpu_count()
        lines = [
            f"CPU Usage:  {percent}%",
            f"Cores:      {count}",
        ]
        if freq:
            lines.append(f"Frequency:  {freq.current:.0f} MHz")
        return self._ok("cpu", "\n".join(lines))

    def _do_memory(self, args: dict) -> ToolResult:
        vm = psutil.virtual_memory()
        sw = psutil.swap_memory()
        lines = [
            f"RAM Total:  {vm.total / 1e9:.2f} GB",
            f"RAM Used:   {vm.used / 1e9:.2f} GB ({vm.percent}%)",
            f"RAM Free:   {vm.available / 1e9:.2f} GB",
            f"Swap Total: {sw.total / 1e9:.2f} GB",
            f"Swap Used:  {sw.used / 1e9:.2f} GB ({sw.percent}%)",
        ]
        return self._ok("memory", "\n".join(lines))

    def _do_disk(self, args: dict) -> ToolResult:
        path = args.get("path", "/")
        usage = psutil.disk_usage(path)
        lines = [
            f"Path:   {path}",
            f"Total:  {usage.total / 1e9:.2f} GB",
            f"Used:   {usage.used / 1e9:.2f} GB ({usage.percent}%)",
            f"Free:   {usage.free / 1e9:.2f} GB",
        ]
        return self._ok("disk", "\n".join(lines))

    def _do_uptime(self, args: dict) -> ToolResult:
        uptime_secs = time.time() - psutil.boot_time()
        return self._ok("uptime", f"Uptime: {timedelta(seconds=int(uptime_secs))}")

    def _do_hostname(self, args: dict) -> ToolResult:
        return self._ok("hostname", socket.gethostname())

    def _do_info(self, args: dict) -> ToolResult:
        uname = platform.uname()
        lines = [
            f"OS:       {uname.system} {uname.release}",
            f"Version:  {uname.version}",
            f"Machine:  {uname.machine}",
            f"Hostname: {uname.node}",
            f"Python:   {platform.python_version()}",
        ]
        return self._ok("info", "\n".join(lines))
