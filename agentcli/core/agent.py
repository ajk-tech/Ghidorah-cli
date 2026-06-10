from __future__ import annotations
import json
import re
import time
import logging
from typing import Iterator, Callable, Any
from pathlib import Path
from datetime import datetime, timezone

from agentcli.core.state import AgentState, StateMachine
from agentcli.core.model import get_model
from agentcli.core.planner import Planner
from agentcli.core.executor import Executor, _parse_tool_call
from agentcli.core.task_queue import TaskQueue, TaskStatus
from agentcli.memory.sessions import SessionManager
from agentcli.memory.long_term import LongTermMemory
from agentcli.tools.registry import get_registry
from agentcli.tools.base import ToolResult
from agentcli.prompts.system_prompt import build_system_prompt
from agentcli.config import get_config

logger = logging.getLogger(__name__)


class Agent:
    def __init__(self, approval_cb: Callable[[str, str, dict], bool] | None = None) -> None:
        self._cfg = get_config()
        self._model = get_model()
        self._registry = get_registry()
        self._session = SessionManager(self._cfg["memory"].get("session_dir", "./memory/sessions"))
        self._long_term = LongTermMemory(self._cfg["memory"].get("long_term_file", "./memory/long_term.json"))
        self._sm = StateMachine()
        self._planner = Planner(self._llm_call)
        self._executor = Executor(self._registry, approval_cb)
        self._max_iter = self._cfg["agent"].get("max_iterations", 10)
        self._log_dir = Path(self._cfg["logging"].get("dir", "./logs"))
        self._log_dir.mkdir(parents=True, exist_ok=True)
        self._sys_prompt = build_system_prompt(self._registry.names())

    # ------------------------------------------------------------------ #
    # Internal helpers
    # ------------------------------------------------------------------ #

    def _llm_call(self, user_content: str, stream: bool = False) -> str:
        messages = [{"role": "system", "content": self._sys_prompt}]
        messages += self._session.memory.get_chat_history()
        messages.append({"role": "user", "content": user_content})
        return self._model.chat(messages)

    def _llm_stream(self, user_content: str) -> Iterator[str]:
        messages = [{"role": "system", "content": self._sys_prompt}]
        messages += self._session.memory.get_chat_history()
        messages.append({"role": "user", "content": user_content})
        yield from self._model.chat_stream(messages)

    def _log_event(self, event: dict) -> None:
        event["timestamp"] = datetime.now(timezone.utc).isoformat()
        log_file = self._log_dir / f"{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.jsonl"
        with open(log_file, "a") as f:
            f.write(json.dumps(event) + "\n")

    def _observe(self, tool: str, action: str, result: ToolResult) -> str:
        obs = f"Tool: {tool}.{action}\nSuccess: {result.success}\nOutput: {result.output or result.error}"
        self._session.add_observation(tool, action, result.output or result.error, result.success)
        self._log_event({
            "type": "tool_call", "tool": tool, "action": action,
            "success": result.success, "output": (result.output or result.error)[:500],
        })
        return obs

    # ------------------------------------------------------------------ #
    # Public interface
    # ------------------------------------------------------------------ #

    def chat(self, user_input: str, stream_cb: Callable[[str], None] | None = None) -> str:
        """Simple conversational turn (no planning)."""
        self._session.memory.add("user", user_input)
        self._log_event({"type": "user_input", "content": user_input})

        if stream_cb:
            response = ""
            for token in self._llm_stream(user_input):
                stream_cb(token)
                response += token
        else:
            response = self._llm_call(user_input)

        self._session.memory.add("assistant", response)
        self._log_event({"type": "assistant_response", "content": response[:500]})
        self._session.save()
        return response

    def run(self, goal: str, stream_cb: Callable[[str], None] | None = None) -> str:
        """Full ReAct agentic loop: plan → execute → observe → reason → answer."""
        self._sm.reset()
        self._sm.transition(AgentState.PLANNING)
        self._session.memory.add("user", goal)
        self._log_event({"type": "goal", "content": goal})

        observations: list[str] = []
        final_answer = ""

        try:
            for iteration in range(self._max_iter):
                # PLAN
                if self._sm.state == AgentState.PLANNING:
                    plan_prompt = (
                        f"Goal: {goal}\n"
                        + (f"Previous observations:\n" + "\n".join(observations[-3:]) if observations else "")
                        + "\nThink step by step. If you need to use a tool, emit a JSON tool call. "
                          "If the goal is complete, write 'Final Answer: <answer>'."
                    )
                    raw = self._llm_call(plan_prompt)
                    if stream_cb:
                        stream_cb(raw)
                    self._log_event({"type": "reasoning", "iteration": iteration, "content": raw[:500]})

                    # Check for final answer
                    fa_match = re.search(r"Final Answer:\s*(.+)", raw, re.DOTALL | re.IGNORECASE)
                    if fa_match:
                        final_answer = fa_match.group(1).strip()
                        self._sm.transition(AgentState.COMPLETED)
                        break

                    # Check for tool call
                    call = _parse_tool_call(raw)
                    if call:
                        self._sm.transition(AgentState.EXECUTING)
                    else:
                        # Model is just reasoning, continue
                        observations.append(f"Thought: {raw[:300]}")
                        self._sm.transition(AgentState.REASONING)
                        self._sm.transition(AgentState.PLANNING)
                        continue

                # EXECUTE
                if self._sm.state == AgentState.EXECUTING:
                    result = self._executor.execute_call(call)  # type: ignore[possibly-undefined]
                    obs = self._observe(call.tool, call.action, result)
                    observations.append(obs)
                    self._session.memory.add("assistant", f"[Tool: {call.tool}.{call.action}]")
                    self._session.memory.add("system", f"Observation: {result.output or result.error}")
                    self._sm.transition(AgentState.OBSERVING)

                # OBSERVE / REASON
                if self._sm.state == AgentState.OBSERVING:
                    self._sm.transition(AgentState.REASONING)
                    self._sm.transition(AgentState.PLANNING)

            else:
                # Max iterations reached
                self._sm.transition(AgentState.COMPLETED)
                final_answer = "Max iterations reached. " + (observations[-1] if observations else "No result.")

        except Exception as e:
            logger.exception("Agent loop error")
            self._sm.transition(AgentState.FAILED)
            final_answer = f"Agent error: {e}"

        if not final_answer:
            final_answer = observations[-1] if observations else "Task complete."

        self._session.memory.add("assistant", final_answer)
        self._long_term.append_task({"goal": goal, "result": final_answer[:200]})
        self._session.save()
        self._log_event({"type": "final_answer", "content": final_answer[:500]})
        return final_answer

    def resume_session(self, session_id: str) -> bool:
        return self._session.load(session_id)

    def list_sessions(self) -> list[dict]:
        return self._session.list_sessions()

    def new_session(self) -> None:
        self._session.new_session()

    def get_state(self) -> AgentState:
        return self._sm.state
