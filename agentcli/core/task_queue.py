from __future__ import annotations
from collections import deque
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any


class TaskStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


@dataclass
class Task:
    id: int
    description: str
    tool: str = ""
    arguments: dict[str, Any] = field(default_factory=dict)
    status: TaskStatus = TaskStatus.PENDING
    result: str = ""
    error: str = ""
    retries: int = 0
    max_retries: int = 2

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "description": self.description,
            "tool": self.tool,
            "status": self.status.value,
            "result": self.result,
            "error": self.error,
        }


class TaskQueue:
    def __init__(self) -> None:
        self._queue: deque[Task] = deque()
        self._completed: list[Task] = []
        self._paused: bool = False
        self._counter: int = 0

    def enqueue(self, description: str, tool: str = "", arguments: dict | None = None) -> Task:
        self._counter += 1
        task = Task(id=self._counter, description=description, tool=tool,
                    arguments=arguments or {})
        self._queue.append(task)
        return task

    def enqueue_task(self, task: Task) -> None:
        self._queue.append(task)

    def dequeue(self) -> Task | None:
        if self._paused or not self._queue:
            return None
        return self._queue.popleft()

    def peek(self) -> Task | None:
        return self._queue[0] if self._queue else None

    def complete(self, task: Task, result: str = "") -> None:
        task.status = TaskStatus.COMPLETED
        task.result = result
        self._completed.append(task)

    def fail(self, task: Task, error: str = "") -> None:
        task.status = TaskStatus.FAILED
        task.error = error
        self._completed.append(task)

    def cancel_all(self) -> None:
        while self._queue:
            t = self._queue.popleft()
            t.status = TaskStatus.CANCELLED
            self._completed.append(t)

    def pause(self) -> None:
        self._paused = True

    def resume(self) -> None:
        self._paused = False

    def is_empty(self) -> bool:
        return len(self._queue) == 0

    def all_tasks(self) -> list[Task]:
        return list(self._queue) + self._completed

    def pending_tasks(self) -> list[Task]:
        return list(self._queue)

    def summary(self) -> str:
        lines = []
        for t in self._completed:
            status_sym = "✓" if t.status == TaskStatus.COMPLETED else "✗"
            lines.append(f"  {status_sym} [{t.id}] {t.description[:60]}")
        for t in self._queue:
            lines.append(f"  ⋯ [{t.id}] {t.description[:60]}")
        return "\n".join(lines)
