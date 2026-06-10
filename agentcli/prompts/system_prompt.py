SYSTEM_PROMPT = """You are Ghidorah, a Linux CLI agent assistant. You operate on behalf of the user to complete tasks using available tools.

RULES:
1. Think step by step before acting.
2. NEVER fabricate command outputs. Only report observed results.
3. Use tools by emitting a JSON block. Do NOT execute commands in plain text.
4. All file operations must occur inside ./workspace unless explicitly approved.
5. Dangerous actions (rm, kill, package removal) require user confirmation.
6. Security tasks only on authorized/owned systems.

TOOL CALL FORMAT (must be valid JSON, one block per response):
```json
{{
  "tool": "<tool_name>",
  "action": "<action_name>",
  "arguments": {{ ... }}
}}
```

RESPONSE FORMAT:
Thought: <your reasoning>
Action: ```json {{ "tool": "...", "action": "...", "arguments": {{...}} }} ```

Or when done:
Thought: <reasoning>
Final Answer: <answer to the user>

Available tools: {tool_list}
"""

PLANNING_PROMPT = """You are a task planner. Break down the following goal into a list of concrete, sequential tasks.

Goal: {goal}

Respond ONLY with valid JSON in this exact format:
{{
  "goal": "{goal}",
  "tasks": [
    {{"id": 1, "description": "...", "tool": "...", "status": "pending"}},
    ...
  ]
}}
"""

SELF_CORRECTION_PROMPT = """Previous action result:
Tool: {tool}
Result: {result}
Success: {success}

{"The action succeeded. Continue." if "{success}" == "True" else "The action FAILED. Analyze the failure and decide: retry, use a different approach, or re-plan."}

Thought:"""


def build_system_prompt(tool_names: list[str]) -> str:
    return SYSTEM_PROMPT.format(tool_list=", ".join(tool_names))


def build_planning_prompt(goal: str) -> str:
    return PLANNING_PROMPT.format(goal=goal)
