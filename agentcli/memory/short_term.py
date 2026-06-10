from __future__ import annotations
from collections import deque
from dataclasses import dataclass, field
from typing import Any
from datetime import datetime, timezone


@dataclass
class Message:
    role: str  # user | assistant | system | tool
    content: str
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    tool_name: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp,
            "tool_name": self.tool_name,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Message":
        return cls(
            role=d["role"],
            content=d["content"],
            timestamp=d.get("timestamp", ""),
            tool_name=d.get("tool_name"),
            metadata=d.get("metadata", {}),
        )


class ShortTermMemory:
    def __init__(self, limit: int = 20) -> None:
        self._buffer: deque[Message] = deque(maxlen=limit)
        self.limit = limit

    def add(self, role: str, content: str, **kwargs: Any) -> Message:
        msg = Message(role=role, content=content, **kwargs)
        self._buffer.append(msg)
        return msg

    def get_messages(self) -> list[Message]:
        return list(self._buffer)

    def get_chat_history(self) -> list[dict]:
        """Return messages in llama_cpp chat format."""
        return [{"role": m.role, "content": m.content} for m in self._buffer
                if m.role in ("user", "assistant", "system")]

    def clear(self) -> None:
        self._buffer.clear()

    def to_list(self) -> list[dict]:
        return [m.to_dict() for m in self._buffer]

    def load_from_list(self, data: list[dict]) -> None:
        self._buffer.clear()
        for item in data[-self.limit:]:
            self._buffer.append(Message.from_dict(item))

    def summarize_context(self) -> str:
        """Lightweight rolling summary for context compression."""
        lines = []
        for m in self._buffer:
            prefix = m.role.upper()
            if m.tool_name:
                prefix = f"TOOL({m.tool_name})"
            lines.append(f"{prefix}: {m.content[:200]}")
        return "\n".join(lines)
