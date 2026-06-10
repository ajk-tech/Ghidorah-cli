"""Tests for tool layer."""
import pytest
import json
from pathlib import Path
from unittest.mock import patch, MagicMock


# --- Tool: file ---
class TestFileTool:
    def setup_method(self):
        from agentcli.tools.file_tool import FileTool
        self.tool = FileTool()

    def test_read_existing_file(self, tmp_path):
        f = tmp_path / "test.txt"
        f.write_text("hello world")
        result = self.tool.execute("read", {"path": str(f)})
        assert result.success
        assert "hello world" in result.output

    def test_read_missing_file(self, tmp_path):
        result = self.tool.execute("read", {"path": str(tmp_path / "missing.txt")})
        assert not result.success

    def test_write_and_read(self, tmp_path):
        with patch("agentcli.tools.file_tool.get_config", return_value={"agent": {"workspace": str(tmp_path)}}):
            path = str(tmp_path / "out.txt")
            wr = self.tool.execute("write", {"path": path, "content": "data"})
            assert wr.success
            rd = self.tool.execute("read", {"path": path})
            assert "data" in rd.output

    def test_search(self, tmp_path):
        (tmp_path / "a.py").write_text("def foo():\n    pass")
        (tmp_path / "b.py").write_text("class Bar:\n    pass")
        result = self.tool.execute("search", {"pattern": "def foo", "directory": str(tmp_path), "glob": "*.py"})
        assert result.success
        assert "a.py" in result.output


# --- Tool: directory ---
class TestDirectoryTool:
    def setup_method(self):
        from agentcli.tools.directory_tool import DirectoryTool
        self.tool = DirectoryTool()

    def test_list(self, tmp_path):
        (tmp_path / "file.txt").write_text("x")
        result = self.tool.execute("list", {"path": str(tmp_path)})
        assert result.success
        assert "file.txt" in result.output

    def test_tree(self, tmp_path):
        (tmp_path / "sub").mkdir()
        (tmp_path / "sub" / "f.txt").write_text("y")
        result = self.tool.execute("tree", {"path": str(tmp_path)})
        assert result.success
        assert "sub" in result.output

    def test_create_remove(self, tmp_path):
        new_dir = tmp_path / "newdir"
        cr = self.tool.execute("create", {"path": str(new_dir)})
        assert cr.success and new_dir.exists()
        rm = self.tool.execute("remove", {"path": str(new_dir)})
        assert rm.success and not new_dir.exists()


# --- Tool: shell ---
class TestShellTool:
    def setup_method(self):
        from agentcli.tools.shell_tool import ShellTool
        self.tool = ShellTool()

    def test_echo(self):
        result = self.tool.execute("execute", {"command": "echo hello"})
        assert result.success
        assert "hello" in result.output

    def test_invalid_command(self):
        result = self.tool.execute("execute", {"command": "nonexistent_cmd_xyz"})
        assert not result.success

    def test_timeout(self):
        result = self.tool.execute("execute", {"command": "sleep 10", "timeout": 1})
        assert not result.success
        assert "timed out" in result.error.lower()


# --- Tool: system ---
class TestSystemTool:
    def setup_method(self):
        from agentcli.tools.system_tool import SystemTool
        self.tool = SystemTool()

    def test_cpu(self):
        result = self.tool.execute("cpu", {})
        assert result.success
        assert "CPU" in result.output

    def test_memory(self):
        result = self.tool.execute("memory", {})
        assert result.success
        assert "RAM" in result.output

    def test_disk(self):
        result = self.tool.execute("disk", {"path": "/"})
        assert result.success
        assert "Total" in result.output


# --- Tool: search ---
class TestSearchTool:
    def setup_method(self):
        from agentcli.tools.search_tool import SearchTool
        self.tool = SearchTool()

    def test_grep_match(self, tmp_path):
        (tmp_path / "code.py").write_text("import os\nimport sys\nprint('hello')")
        result = self.tool.execute("grep", {"pattern": "import", "directory": str(tmp_path), "glob": "*.py"})
        assert result.success
        assert "import" in result.output

    def test_grep_no_match(self, tmp_path):
        (tmp_path / "code.py").write_text("x = 1")
        result = self.tool.execute("grep", {"pattern": "NOTFOUND_XYZ", "directory": str(tmp_path)})
        assert result.success
        assert "No matches" in result.output

    def test_find(self, tmp_path):
        (tmp_path / "hello.py").touch()
        result = self.tool.execute("find", {"pattern": "*.py", "directory": str(tmp_path)})
        assert result.success
        assert "hello.py" in result.output
