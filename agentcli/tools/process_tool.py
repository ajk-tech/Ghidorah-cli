from __future__ import annotations
from typing import Any
import psutil
from agentcli.tools.base import BaseTool, ToolResult


class ProcessTool(BaseTool):
    name = "process"
    description = "List processes, get process info, and kill processes (requires confirmation)"
    requires_approval = True

    def actions(self) -> list[str]:
        return ["list", "info", "kill"]

    def execute(self, action: str, arguments: dict[str, Any]) -> ToolResult:
        try:
            return getattr(self, f"_do_{action}")(arguments)
        except AttributeError:
            return self._err(action, f"Unknown action: {action}")
        except Exception as e:
            return self._err(action, str(e))

    def _do_list(self, args: dict) -> ToolResult:
        limit = int(args.get("limit", 20))
        name_filter = args.get("filter", "").lower()
        procs = []
        for p in psutil.process_iter(["pid", "name", "status", "cpu_percent", "memory_info"]):
            try:
                info = p.info
                if name_filter and name_filter not in info["name"].lower():
                    continue
                mem_mb = (info["memory_info"].rss / 1024 / 1024) if info["memory_info"] else 0
                procs.append(f"PID {info['pid']:>6}  {info['name']:<25}  {info['status']:<10}  {mem_mb:.1f}MB")
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        return self._ok("list", "\n".join(procs[:limit]) or "No processes found")

    def _do_info(self, args: dict) -> ToolResult:
        pid = int(args["pid"])
        try:
            p = psutil.Process(pid)
            info = p.as_dict(attrs=["pid", "name", "status", "cmdline", "cpu_percent",
                                     "memory_info", "create_time", "username"])
            mem_mb = (info["memory_info"].rss / 1024 / 1024) if info.get("memory_info") else 0
            lines = [
                f"PID:     {info['pid']}",
                f"Name:    {info['name']}",
                f"User:    {info.get('username', 'N/A')}",
                f"Status:  {info['status']}",
                f"Memory:  {mem_mb:.1f} MB",
                f"CPU:     {info['cpu_percent']}%",
                f"CMD:     {' '.join(info.get('cmdline') or [])}",
            ]
            return self._ok("info", "\n".join(lines))
        except psutil.NoSuchProcess:
            return self._err("info", f"Process {pid} not found")
        except psutil.AccessDenied:
            return self._err("info", f"Access denied for PID {pid}")

    def _do_kill(self, args: dict) -> ToolResult:
        pid = int(args["pid"])
        signal = args.get("signal", "TERM")
        try:
            p = psutil.Process(pid)
            if signal == "KILL":
                p.kill()
            else:
                p.terminate()
            return self._ok("kill", f"Sent {signal} to PID {pid}")
        except psutil.NoSuchProcess:
            return self._err("kill", f"Process {pid} not found")
        except psutil.AccessDenied:
            return self._err("kill", f"Access denied for PID {pid}")
