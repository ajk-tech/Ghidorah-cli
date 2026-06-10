from __future__ import annotations
import subprocess
import shutil
from typing import Any
from agentcli.tools.base import BaseTool, ToolResult

# Tools that require explicit confirmation before running
CONFIRMATION_REQUIRED = {"nmap", "nikto", "tcpdump"}


class SecurityTool(BaseTool):
    name = "security"
    description = (
        "Authorized security assessment tools: nmap, nikto, whois, dig, nslookup, "
        "traceroute, ss, netstat, openssl, curl, wget, hash utilities. "
        "Network scanning requires confirmation."
    )
    requires_approval = True

    def actions(self) -> list[str]:
        return [
            "nmap", "nikto", "whatweb", "whois", "dig", "nslookup",
            "traceroute", "tcpdump", "ss", "netstat", "curl", "wget",
            "openssl", "md5sum", "sha256sum", "sha1sum",
        ]

    def execute(self, action: str, arguments: dict[str, Any]) -> ToolResult:
        if action not in self.actions():
            return self._err(action, f"Unknown security action: {action}")
        if not shutil.which(action):
            return self._err(action, f"Tool '{action}' not found in PATH. Install it first.")
        try:
            return self._run_tool(action, arguments)
        except Exception as e:
            return self._err(action, str(e))

    def _run_tool(self, tool: str, args: dict) -> ToolResult:
        target = args.get("target", "")
        extra_args = args.get("args", [])
        if isinstance(extra_args, str):
            extra_args = extra_args.split()

        timeout = int(args.get("timeout", 300))

        cmd_map: dict[str, list[str]] = {
            "nmap":       ["nmap", "-p-", "-T4", "--open"] + extra_args + ([target] if target else []),
            "nikto":      ["nikto", "-h", target] + extra_args,
            "whatweb":    ["whatweb", target] + extra_args,
            "whois":      ["whois", target],
            "dig":        ["dig", target] + extra_args,
            "nslookup":   ["nslookup", target],
            "traceroute": ["traceroute", target],
            "tcpdump":    ["tcpdump"] + extra_args + (["-i", target] if target else []),
            "ss":         ["ss"] + (extra_args or ["-tulnp"]),
            "netstat":    ["netstat"] + (extra_args or ["-tulnp"]),
            "curl":       ["curl"] + extra_args + ([target] if target else []),
            "wget":       ["wget", "--spider", target] + extra_args,
            "openssl":    ["openssl"] + extra_args + ([target] if target else []),
            "md5sum":     ["md5sum", target],
            "sha256sum":  ["sha256sum", target],
            "sha1sum":    ["sha1sum", target],
        }

        cmd = cmd_map.get(tool, [tool] + extra_args)
        cmd = [c for c in cmd if c]  # strip empty strings

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            output = (result.stdout + result.stderr).strip()
            return ToolResult(
                tool=self.name, action=tool,
                success=result.returncode == 0,
                output=output or "(no output)",
                error=result.stderr.strip() if result.returncode != 0 else "",
            )
        except subprocess.TimeoutExpired:
            return self._err(tool, f"Timed out after {timeout}s")
        except FileNotFoundError:
            return self._err(tool, f"{tool} not found")
