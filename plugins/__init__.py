"""Plugin loader for Ghidorah-CLI."""
from __future__ import annotations
import importlib.util
import json
from pathlib import Path
from agentcli.tools.base import BaseTool
from agentcli.tools.registry import ToolRegistry


def load_plugins(registry: ToolRegistry, plugins_dir: str | Path = "./plugins") -> list[str]:
    """Load all plugins from the plugins directory. Returns list of loaded plugin names."""
    loaded = []
    base = Path(plugins_dir)
    if not base.exists():
        return loaded
    for plugin_dir in base.iterdir():
        if not plugin_dir.is_dir():
            continue
        manifest_path = plugin_dir / "manifest.json"
        plugin_path = plugin_dir / "plugin.py"
        if not manifest_path.exists() or not plugin_path.exists():
            continue
        try:
            manifest = json.loads(manifest_path.read_text())
            name = manifest.get("name", plugin_dir.name)
            if not manifest.get("enabled", True):
                continue
            spec = importlib.util.spec_from_file_location(name, plugin_path)
            mod = importlib.util.module_from_spec(spec)  # type: ignore
            spec.loader.exec_module(mod)  # type: ignore
            for attr_name in dir(mod):
                attr = getattr(mod, attr_name)
                if (isinstance(attr, type) and issubclass(attr, BaseTool)
                        and attr is not BaseTool and attr.name):
                    registry.register(attr())
                    loaded.append(attr.name)
        except Exception as e:
            print(f"[plugins] Failed to load '{plugin_dir.name}': {e}")
    return loaded
