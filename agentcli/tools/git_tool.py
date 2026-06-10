from __future__ import annotations
import subprocess
from typing import Any
from agentcli.tools.base import BaseTool, ToolResult


class GitTool(BaseTool):
    name = "git"
    description = "Git operations: status, commit, branch, checkout, pull, push"

    def actions(self) -> list[str]:
        return ["status", "commit", "branch", "checkout", "pull", "push", "log", "diff"]

    def execute(self, action: str, arguments: dict[str, Any]) -> ToolResult:
        try:
            return getattr(self, f"_do_{action}")(arguments)
        except AttributeError:
            return self._err(action, f"Unknown action: {action}")
        except Exception as e:
            return self._err(action, str(e))

    def _run(self, args: list[str], cwd: str | None = None) -> tuple[bool, str]:
        try:
            r = subprocess.run(["git"] + args, capture_output=True, text=True, timeout=30, cwd=cwd)
            out = (r.stdout + r.stderr).strip()
            return r.returncode == 0, out
        except subprocess.TimeoutExpired:
            return False, "Git command timed out"
        except FileNotFoundError:
            return False, "git not found in PATH"

    def _cwd(self, args: dict) -> str | None:
        return args.get("cwd") or args.get("path")

    def _do_status(self, args: dict) -> ToolResult:
        ok, out = self._run(["status"], cwd=self._cwd(args))
        return (self._ok if ok else self._err)("status", out)

    def _do_commit(self, args: dict) -> ToolResult:
        message = args.get("message", "Update")
        ok, out = self._run(["commit", "-m", message], cwd=self._cwd(args))
        return (self._ok if ok else self._err)("commit", out)

    def _do_branch(self, args: dict) -> ToolResult:
        name = args.get("name")
        cmd = ["branch", name] if name else ["branch", "-a"]
        ok, out = self._run(cmd, cwd=self._cwd(args))
        return (self._ok if ok else self._err)("branch", out)

    def _do_checkout(self, args: dict) -> ToolResult:
        branch = args.get("branch", "")
        create = args.get("create", False)
        cmd = ["checkout", "-b", branch] if create else ["checkout", branch]
        ok, out = self._run(cmd, cwd=self._cwd(args))
        return (self._ok if ok else self._err)("checkout", out)

    def _do_pull(self, args: dict) -> ToolResult:
        remote = args.get("remote", "origin")
        branch = args.get("branch", "")
        cmd = ["pull", remote] + ([branch] if branch else [])
        ok, out = self._run(cmd, cwd=self._cwd(args))
        return (self._ok if ok else self._err)("pull", out)

    def _do_push(self, args: dict) -> ToolResult:
        remote = args.get("remote", "origin")
        branch = args.get("branch", "")
        cmd = ["push", remote] + ([branch] if branch else [])
        ok, out = self._run(cmd, cwd=self._cwd(args))
        return (self._ok if ok else self._err)("push", out)

    def _do_log(self, args: dict) -> ToolResult:
        n = str(args.get("n", 10))
        ok, out = self._run(["log", f"--oneline", f"-{n}"], cwd=self._cwd(args))
        return (self._ok if ok else self._err)("log", out)

    def _do_diff(self, args: dict) -> ToolResult:
        ok, out = self._run(["diff", "--stat"], cwd=self._cwd(args))
        return (self._ok if ok else self._err)("diff", out)
