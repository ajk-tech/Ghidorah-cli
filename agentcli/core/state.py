from __future__ import annotations
from enum import Enum, auto
from dataclasses import dataclass, field
from typing import Any


class AgentState(Enum):
    IDLE = auto()
    PLANNING = auto()
    EXECUTING = auto()
    OBSERVING = auto()
    REASONING = auto()
    COMPLETED = auto()
    FAILED = auto()


VALID_TRANSITIONS: dict[AgentState, set[AgentState]] = {
    AgentState.IDLE:      {AgentState.PLANNING, AgentState.FAILED},
    AgentState.PLANNING:  {AgentState.EXECUTING, AgentState.COMPLETED, AgentState.FAILED},
    AgentState.EXECUTING: {AgentState.OBSERVING, AgentState.FAILED},
    AgentState.OBSERVING: {AgentState.REASONING, AgentState.COMPLETED, AgentState.FAILED},
    AgentState.REASONING: {AgentState.PLANNING, AgentState.EXECUTING, AgentState.COMPLETED, AgentState.FAILED},
    AgentState.COMPLETED: {AgentState.IDLE},
    AgentState.FAILED:    {AgentState.IDLE},
}


@dataclass
class StateMachine:
    state: AgentState = AgentState.IDLE
    history: list[AgentState] = field(default_factory=list)
    context: dict[str, Any] = field(default_factory=dict)

    def transition(self, new_state: AgentState) -> None:
        allowed = VALID_TRANSITIONS.get(self.state, set())
        if new_state not in allowed:
            raise ValueError(f"Invalid transition: {self.state} → {new_state}")
        self.history.append(self.state)
        self.state = new_state

    def reset(self) -> None:
        self.state = AgentState.IDLE
        self.history.clear()
        self.context.clear()

    def is_terminal(self) -> bool:
        return self.state in (AgentState.COMPLETED, AgentState.FAILED)
