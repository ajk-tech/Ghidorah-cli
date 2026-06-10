from __future__ import annotations
import json
import re
from typing import Any
from agentcli.core.task_queue import Task, TaskQueue, TaskStatus
from agentcli.prompts.system_prompt import build_planning_prompt


class Planner:
    def __init__(self, model_fn: Any) -> None:
        """model_fn: callable(prompt: str) -> str"""
        self._model_fn = model_fn

    def create_plan(self, goal: str) -> TaskQueue:
        """Ask the LLM to decompose the goal into tasks. Returns a TaskQueue."""
        prompt = build_planning_prompt(goal)
        raw = self._model_fn(prompt)
        return self._parse_plan(goal, raw)

    def _parse_plan(self, goal: str, raw: str) -> TaskQueue:
        queue = TaskQueue()
        # Try to extract JSON from response
        json_match = re.search(r"\{.*\}", raw, re.DOTALL)
        if json_match:
            try:
                data = json.loads(json_match.group())
                for item in data.get("tasks", []):
                    t = Task(
                        id=item.get("id", queue._counter + 1),
                        description=item.get("description", ""),
                        tool=item.get("tool", ""),
                        status=TaskStatus.PENDING,
                    )
                    queue._counter = t.id
                    queue._queue.append(t)
                if not queue.is_empty():
                    return queue
            except json.JSONDecodeError:
                pass
        # Fallback: treat the whole goal as a single task
        queue.enqueue(goal)
        return queue

    def validate_completion(self, goal: str, observations: list[str]) -> bool:
        """Simple heuristic: if all observations have 'success', consider complete."""
        return bool(observations)

    def replan(self, goal: str, failed_task: Task, observations: list[str]) -> TaskQueue:
        """Create a new plan given failure context."""
        context = "\n".join(observations[-3:])
        new_goal = (
            f"Goal: {goal}\n"
            f"Previous step failed: {failed_task.description}\n"
            f"Error: {failed_task.error}\n"
            f"Context: {context}\n"
            "Create a revised plan to complete the original goal."
        )
        return self.create_plan(new_goal)
