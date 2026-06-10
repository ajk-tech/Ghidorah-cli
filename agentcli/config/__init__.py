from __future__ import annotations
import os
from pathlib import Path
import yaml
from dotenv import load_dotenv

load_dotenv()

_DEFAULT_CONFIG = Path(__file__).parent / "config.yaml"


def load_config(path: str | Path | None = None) -> dict:
    cfg_path = Path(path) if path else _DEFAULT_CONFIG
    if not cfg_path.exists():
        raise FileNotFoundError(f"Config not found: {cfg_path}")
    with open(cfg_path) as f:
        cfg = yaml.safe_load(f)
    # Allow env overrides: GHIDORAH_MODEL_PATH etc.
    if env_model := os.getenv("GHIDORAH_MODEL_PATH"):
        cfg["model"]["path"] = env_model
    if env_threads := os.getenv("GHIDORAH_THREADS"):
        cfg["model"]["threads"] = int(env_threads)
    return cfg


_config: dict | None = None


def get_config() -> dict:
    global _config
    if _config is None:
        _config = load_config()
    return _config
