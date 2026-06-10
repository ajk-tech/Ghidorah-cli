# 🐉 Ghidorah-CLI

A production-quality, fully local AI agent for the Linux command line, powered by [llama-cpp-python](https://github.com/abetlen/llama-cpp-python) and the **Llama-3.2-1B-Instruct-Q4_K_M** GGUF model.

---

## Features

- **ReAct agentic loop** — Think → Select Tool → Execute → Observe → Reason → Answer
- **Multi-layer architecture** — UI → Session → Planner → Executor → Tools → Memory → Model
- **9 built-in tools** — shell, file, directory, process, system, package, git, search, security
- **Structured tool calling** — all actions via validated JSON (Pydantic schemas)
- **Safety modes** — `safe`, `interactive` (default), `full-auto`
- **Short & long-term memory** — JSON-persisted sessions and task history
- **Rich terminal UI** — streaming output, panels, progress, colored tables
- **Plugin system** — drop a `plugin.py` + `manifest.json` into `plugins/`
- **Security assessment module** — local auditing, authorized scanning, report generation

---

## Installation

```bash
git clone <repo> && cd Ghidorah-cli

python -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
```

### Download the model

```bash
mkdir -p models
# Using huggingface-hub:
pip install huggingface-hub
huggingface-cli download bartowski/Llama-3.2-1B-Instruct-GGUF \
    Llama-3.2-1B-Instruct-Q4_K_M.gguf \
    --local-dir ./models
```

---

## Quick Start

```bash
# Interactive chat
python main.py chat

# Run a one-shot task
python main.py task "List all Python files in the current directory"

# Full agentic run
python main.py run "Analyze this project structure and summarize what it does"

# List available tools
python main.py tools

# Show config
python main.py config

# Manage memory
python main.py memory
```

---

## Configuration

Edit `agentcli/config/config.yaml`:

```yaml
model:
  path: "./models/Llama-3.2-1B-Instruct-Q4_K_M.gguf"
  threads: 4
  context_size: 4096
  gpu_layers: 0          # set > 0 for GPU offloading
  temperature: 0.2
  max_tokens: 512

agent:
  max_iterations: 10
  safety_mode: "interactive"   # safe | interactive | full-auto
  workspace: "./workspace"

memory:
  short_term_limit: 20
  session_dir: "./memory/sessions"
  long_term_file: "./memory/long_term.json"
```

Override with environment variables:

```bash
export GHIDORAH_MODEL_PATH=/path/to/model.gguf
export GHIDORAH_THREADS=8
```

---

## Architecture

```
User Input
   ↓
CLI (Typer + Rich)
   ↓
SessionManager  ←→  ShortTermMemory
   ↓                    ↓
Agent (ReAct loop) ←→  LongTermMemory
   ↓
Planner → TaskQueue
   ↓
Executor
   ↓
ToolRegistry
   ↓
Tools: shell | file | directory | process | system | package | git | search | security
   ↓
Model (llama-cpp-python, GGUF)
```

---

## Safety Modes

| Mode | Behavior |
|------|----------|
| `safe` | Every action requires confirmation |
| `interactive` | Only dangerous actions require confirmation (default) |
| `full-auto` | No confirmation (use in trusted environments only) |

Dangerous actions that always require confirmation in `interactive` mode:
- `rm -rf`, `chmod`, process kill, package install/remove, network scans

---

## Plugin System

Create a plugin by adding a directory under `plugins/`:

```
plugins/
  my_plugin/
    manifest.json
    plugin.py
```

`manifest.json`:
```json
{
  "name": "my_plugin",
  "version": "1.0.0",
  "description": "My custom tool",
  "enabled": true
}
```

`plugin.py`:
```python
from agentcli.tools.base import BaseTool, ToolResult
from typing import Any

class MyTool(BaseTool):
    name = "my_tool"
    description = "Does something useful"

    def actions(self): return ["do_thing"]

    def execute(self, action: str, arguments: dict[str, Any]) -> ToolResult:
        return self._ok(action, "Done!")
```

---

## Tool Call Format

The agent emits structured JSON for every action:

```json
{
  "tool": "shell",
  "action": "execute",
  "arguments": {
    "command": "ls -la",
    "timeout": 10
  }
}
```

---

## Running Tests

```bash
pip install pytest
pytest tests/ -v
```

---

## Security Assessment

The security module wraps common Linux tools (nmap, nikto, whois, dig, ss, netstat, openssl, etc.) for **authorized** use only:

- Local host auditing
- Service and port inspection
- Log analysis
- TLS/certificate review
- Dependency auditing
- Security report generation (Markdown / JSON / HTML)

All network scanning actions require explicit confirmation.

---

## Logs

JSON-line logs are written to `./logs/YYYY-MM-DD.jsonl`:

```json
{"timestamp": "...", "type": "tool_call", "tool": "shell", "action": "execute", "success": true, "output": "..."}
```

---

## Requirements

- Python 3.12+
- Linux (tested on Ubuntu/Debian)
- 4–8 GB RAM (CPU-only)
- Optional: CUDA/Metal GPU for `n_gpu_layers > 0`
