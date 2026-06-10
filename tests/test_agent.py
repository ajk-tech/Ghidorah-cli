"""Tests for agent loop, state machine, task queue, planner, executor."""
import pytest
from unittest.mock import MagicMock, patch


class TestStateMachine:
    def setup_method(self):
        from agentcli.core.state import StateMachine, AgentState
        self.sm = StateMachine()
        self.AgentState = AgentState

    def test_initial_state(self):
        assert self.sm.state == self.AgentState.IDLE

    def test_valid_transition(self):
        self.sm.transition(self.AgentState.PLANNING)
        assert self.sm.state == self.AgentState.PLANNING

    def test_invalid_transition(self):
        with pytest.raises(ValueError):
            self.sm.transition(self.AgentState.COMPLETED)  # IDLE -> COMPLETED invalid

    def test_history_tracks(self):
        self.sm.transition(self.AgentState.PLANNING)
        assert self.AgentState.IDLE in self.sm.history

    def test_reset(self):
        self.sm.transition(self.AgentState.PLANNING)
        self.sm.reset()
        assert self.sm.state == self.AgentState.IDLE
        assert self.sm.history == []


class TestTaskQueue:
    def setup_method(self):
        from agentcli.core.task_queue import TaskQueue, TaskStatus
        self.q = TaskQueue()
        self.TaskStatus = TaskStatus

    def test_enqueue_dequeue(self):
        t = self.q.enqueue("do something")
        assert not self.q.is_empty()
        dequeued = self.q.dequeue()
        assert dequeued.description == "do something"
        assert self.q.is_empty()

    def test_pause_resume(self):
        self.q.enqueue("task")
        self.q.pause()
        assert self.q.dequeue() is None
        self.q.resume()
        assert self.q.dequeue() is not None

    def test_complete(self):
        t = self.q.enqueue("task")
        _ = self.q.dequeue()
        self.q.complete(t, "done")
        assert t.status == self.TaskStatus.COMPLETED

    def test_fail(self):
        t = self.q.enqueue("task")
        _ = self.q.dequeue()
        self.q.fail(t, "error msg")
        assert t.status == self.TaskStatus.FAILED
        assert t.error == "error msg"

    def test_cancel_all(self):
        self.q.enqueue("t1")
        self.q.enqueue("t2")
        self.q.cancel_all()
        assert self.q.is_empty()


class TestPlanner:
    def test_parse_valid_json(self):
        from agentcli.core.planner import Planner

        def mock_llm(prompt):
            return '''```json
{
  "goal": "test goal",
  "tasks": [
    {"id": 1, "description": "Step one", "tool": "shell", "status": "pending"},
    {"id": 2, "description": "Step two", "tool": "file", "status": "pending"}
  ]
}
```'''

        planner = Planner(mock_llm)
        queue = planner.create_plan("test goal")
        tasks = queue.all_tasks()
        assert len(tasks) == 2
        assert tasks[0].description == "Step one"

    def test_fallback_single_task(self):
        from agentcli.core.planner import Planner
        planner = Planner(lambda p: "no json here")
        queue = planner.create_plan("do something")
        assert len(queue.all_tasks()) == 1


class TestExecutor:
    def test_unknown_tool(self):
        from agentcli.core.executor import Executor
        from agentcli.tools.registry import ToolRegistry
        from agentcli.tools.base import ToolCall

        registry = ToolRegistry()
        executor = Executor(registry, approval_cb=None)
        call = ToolCall(tool="ghost", action="do", arguments={})

        with patch("agentcli.core.executor.get_config", return_value={"agent": {"safety_mode": "full-auto"}}):
            result = executor.execute_call(call)
        assert not result.success
        assert "Unknown tool" in result.error

    def test_parse_tool_call(self):
        from agentcli.core.executor import _parse_tool_call
        text = '```json\n{"tool": "shell", "action": "execute", "arguments": {"command": "ls"}}\n```'
        call = _parse_tool_call(text)
        assert call is not None
        assert call.tool == "shell"
        assert call.action == "execute"
        assert call.arguments["command"] == "ls"

    def test_parse_tool_call_no_match(self):
        from agentcli.core.executor import _parse_tool_call
        assert _parse_tool_call("just some text") is None
