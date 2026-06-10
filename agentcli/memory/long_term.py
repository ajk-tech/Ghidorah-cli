from __future__ import annotations
import json
from pathlib import Path
from datetime import datetime, timezone
from typing import Any


class LongTermMemory:
    def __init__(self, path: str | Path = "./memory/long_term.json") -> None:
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._data: dict[str, Any] = self._load()

    def _load(self) -> dict[str, Any]:
        if self._path.exists():
            try:
                return json.loads(self._path.read_text())
            except json.JSONDecodeError:
                return {}
        return {}

    def _save(self) -> None:
        self._path.write_text(json.dumps(self._data, indent=2))

    def set(self, key: str, value: Any) -> None:
        self._data[key] = value
        self._save()

    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)

    def append_task(self, task: dict) -> None:
        tasks = self._data.setdefault("tasks", [])
        task["recorded_at"] = datetime.now(timezone.utc).isoformat()
        tasks.append(task)
        self._save()

    def get_tasks(self) -> list[dict]:
        return self._data.get("tasks", [])

    def set_preference(self, key: str, value: Any) -> None:
        prefs = self._data.setdefault("preferences", {})
        prefs[key] = value
        self._save()

    def get_preference(self, key: str, default: Any = None) -> Any:
        return self._data.get("preferences", {}).get(key, default)

    def add_summary(self, summary: str, session_id: str) -> None:
        summaries = self._data.setdefault("summaries", [])
        summaries.append({
            "session_id": session_id,
            "summary": summary,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        self._save()

    def get_summaries(self) -> list[dict]:
        return self._data.get("summaries", [])

    def all(self) -> dict:
        return dict(self._data)
