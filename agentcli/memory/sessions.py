from __future__ import annotations
import json
import uuid
from pathlib import Path
from datetime import datetime, timezone
from agentcli.memory.short_term import ShortTermMemory


class SessionManager:
    def __init__(self, sessions_dir: str | Path = "./memory/sessions") -> None:
        self._dir = Path(sessions_dir)
        self._dir.mkdir(parents=True, exist_ok=True)
        self.session_id: str = str(uuid.uuid4())
        self.created_at: str = datetime.now(timezone.utc).isoformat()
        self.memory = ShortTermMemory()
        self._observations: list[dict] = []
        self._task_history: list[dict] = []

    def _path(self, sid: str) -> Path:
        return self._dir / f"{sid}.json"

    def save(self) -> Path:
        data = {
            "session_id": self.session_id,
            "created_at": self.created_at,
            "saved_at": datetime.now(timezone.utc).isoformat(),
            "messages": self.memory.to_list(),
            "observations": self._observations,
            "task_history": self._task_history,
        }
        path = self._path(self.session_id)
        path.write_text(json.dumps(data, indent=2))
        return path

    def load(self, session_id: str) -> bool:
        path = self._path(session_id)
        if not path.exists():
            return False
        data = json.loads(path.read_text())
        self.session_id = data["session_id"]
        self.created_at = data.get("created_at", "")
        self.memory.load_from_list(data.get("messages", []))
        self._observations = data.get("observations", [])
        self._task_history = data.get("task_history", [])
        return True

    def list_sessions(self) -> list[dict]:
        sessions = []
        for p in sorted(self._dir.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True):
            try:
                data = json.loads(p.read_text())
                sessions.append({
                    "id": data.get("session_id", p.stem),
                    "created_at": data.get("created_at", ""),
                    "saved_at": data.get("saved_at", ""),
                    "messages": len(data.get("messages", [])),
                })
            except Exception:
                pass
        return sessions

    def new_session(self) -> None:
        self.session_id = str(uuid.uuid4())
        self.created_at = datetime.now(timezone.utc).isoformat()
        self.memory.clear()
        self._observations.clear()
        self._task_history.clear()

    def add_observation(self, tool: str, action: str, result: str, success: bool) -> None:
        self._observations.append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "tool": tool,
            "action": action,
            "result": result[:5000],
            "success": success,
        })

    def add_task(self, task: dict) -> None:
        self._task_history.append({**task, "timestamp": datetime.now(timezone.utc).isoformat()})
