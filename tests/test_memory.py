"""Tests for memory layer."""
import pytest
import json
from pathlib import Path


class TestShortTermMemory:
    def setup_method(self):
        from agentcli.memory.short_term import ShortTermMemory
        self.mem = ShortTermMemory(limit=5)

    def test_add_and_get(self):
        self.mem.add("user", "hello")
        msgs = self.mem.get_messages()
        assert len(msgs) == 1
        assert msgs[0].role == "user"
        assert msgs[0].content == "hello"

    def test_limit(self):
        for i in range(10):
            self.mem.add("user", f"msg {i}")
        assert len(self.mem.get_messages()) == 5
        assert self.mem.get_messages()[-1].content == "msg 9"

    def test_chat_history_format(self):
        self.mem.add("user", "hi")
        self.mem.add("assistant", "hello")
        hist = self.mem.get_chat_history()
        assert hist == [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "hello"}]

    def test_clear(self):
        self.mem.add("user", "x")
        self.mem.clear()
        assert self.mem.get_messages() == []

    def test_serialize_deserialize(self):
        self.mem.add("user", "test")
        data = self.mem.to_list()
        from agentcli.memory.short_term import ShortTermMemory
        new_mem = ShortTermMemory()
        new_mem.load_from_list(data)
        assert new_mem.get_messages()[0].content == "test"


class TestLongTermMemory:
    def test_set_get(self, tmp_path):
        from agentcli.memory.long_term import LongTermMemory
        lt = LongTermMemory(tmp_path / "lt.json")
        lt.set("key", "value")
        assert lt.get("key") == "value"

    def test_preferences(self, tmp_path):
        from agentcli.memory.long_term import LongTermMemory
        lt = LongTermMemory(tmp_path / "lt.json")
        lt.set_preference("theme", "dark")
        assert lt.get_preference("theme") == "dark"

    def test_tasks(self, tmp_path):
        from agentcli.memory.long_term import LongTermMemory
        lt = LongTermMemory(tmp_path / "lt.json")
        lt.append_task({"goal": "do something", "result": "done"})
        tasks = lt.get_tasks()
        assert len(tasks) == 1
        assert tasks[0]["goal"] == "do something"

    def test_persistence(self, tmp_path):
        from agentcli.memory.long_term import LongTermMemory
        path = tmp_path / "lt.json"
        lt = LongTermMemory(path)
        lt.set("x", 42)
        lt2 = LongTermMemory(path)
        assert lt2.get("x") == 42


class TestSessionManager:
    def test_save_load(self, tmp_path):
        from agentcli.memory.sessions import SessionManager
        sm = SessionManager(tmp_path)
        sm.memory.add("user", "hello")
        sm.save()
        sid = sm.session_id

        sm2 = SessionManager(tmp_path)
        assert sm2.load(sid)
        msgs = sm2.memory.get_messages()
        assert len(msgs) == 1
        assert msgs[0].content == "hello"

    def test_list_sessions(self, tmp_path):
        from agentcli.memory.sessions import SessionManager
        sm = SessionManager(tmp_path)
        sm.save()
        sessions = sm.list_sessions()
        assert len(sessions) == 1
