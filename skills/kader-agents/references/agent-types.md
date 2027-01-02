# Agent Types Reference

All agents live in `kader.agent` and subclass `BaseAgent`.

## Table of contents

- [BaseAgent](#baseagent)
- [Invocation methods](#invocation-methods)
- [ReActAgent](#reactagent)
- [PlanningAgent](#planningagent)
- [Turn limits and exhaustion](#turn-limits-and-exhaustion)
- [Choosing an agent](#choosing-an-agent)
- [YAML loading](#yaml-loading)

## BaseAgent

Foundation class: tool execution loop, conversation management, session
persistence.

```python
from kader.agent import BaseAgent
from kader.providers import OllamaProvider, Message

agent = BaseAgent(
    name="MyAgent",
    system_prompt="You are a helpful assistant.",
    tools=[],                        # list[BaseTool] | ToolRegistry | None
    provider=OllamaProvider(model="llama3.2"),
    use_persistence=True,            # save conversation to disk
    interrupt_before_tool=True,      # confirm before each tool run
    retry_attempts=3,
    callbacks=[],                    # kader.callbacks instances
    skills_dirs=None,                # custom skill dirs (default discovery)
    max_turns=10,                    # LLM iterations before exhaustion
    max_tool_calls=50,               # tool calls before exhaustion (v2.20.0+)
)
```

Key parameters:

| Parameter | Type | Default | Purpose |
|---|---|---|---|
| `name` | str | required | agent name |
| `system_prompt` | str \| PromptBase | required | instructions |
| `tools` | list[BaseTool] \| ToolRegistry \| None | None | tool set |
| `provider` | BaseLLMProvider | None | LLM backend |
| `use_persistence` | bool | False | persist sessions |
| `interrupt_before_tool` | bool | True | tool confirmation |
| `retry_attempts` | int | 3 | LLM call retries |
| `max_turns` | int | 10 | LLM iterations in the tool loop before the run counts as exhausted |
| `max_tool_calls` | int | 50 | tool calls one run may execute before the run counts as exhausted |
| `callbacks` | list[BaseCallback] | None | lifecycle hooks |
| `skills_dirs` | list[Path] | None | skill discovery dirs |

## Invocation methods

```python
response = agent.invoke("What is Python?")            # sync
for chunk in agent.stream("Tell me a story"):         # streaming
    print(chunk.content, end="", flush=True)
response = await agent.ainvoke("What is asyncio?")    # async
```

`response.content` holds the text; `response.reasoning_content` holds the
thinking trace when the model returns one.

## ReActAgent

Reasoning + Acting: interleaves reasoning traces with actions. Best for
single-step tool usage.

```python
from kader.agent import ReActAgent
from kader.providers import OllamaProvider
from kader.tools import ReadFileTool, TodoTool

react_agent = ReActAgent(
    name="ReActBot",
    tools=[ReadFileTool(), TodoTool()],     # required positional-style
    provider=OllamaProvider(model="llama3.2"),
    interrupt_before_tool=True,
)
response = react_agent.invoke("Read example.py and list its tasks")
```

If `system_prompt` is omitted, a `ReActAgentPrompt` template is built from
the tool list automatically.

## PlanningAgent

Breaks complex tasks into plans and executes them step by step via
`TodoTool` (auto-registered if missing).

```python
from kader.agent import PlanningAgent
from kader.providers import OllamaProvider
from kader.tools import TodoTool

planner = PlanningAgent(
    name="PlannerBot",
    tools=[TodoTool()],
    provider=OllamaProvider(model="llama3.2"),
    use_persistence=True,
)
response = planner.invoke(
    "Create a Python web project: 1. Flask app, 2. routes, 3. tests"
)
```

The PlanningAgent will: analyze the request → create a plan with TodoTool →
execute each step → update task status as it completes.

If `system_prompt` is omitted, a `PlanningAgentPrompt` template is used.

## Turn limits and exhaustion

Two independent budgets bound `invoke`/`ainvoke` — `stream`/`astream` use a
different path and are unaffected by either:

- **`max_turns`** — default `DEFAULT_MAX_TURNS = 10`. One **turn** is one LLM
  request inside the tool loop: `retry_attempts` retries and tool executions
  do **not** count as turns.
- **`max_tool_calls`** (v2.20.0+) — default `DEFAULT_MAX_TOOL_CALLS = 50`.
  Counts the tool calls one run executes, because one turn can hold several
  tool calls and `max_turns` alone does not bound the work a run can do.

```python
from kader.agent import DEFAULT_MAX_TURNS, DEFAULT_MAX_TOOL_CALLS  # 10, 50

agent = ReActAgent(name="worker", tools=[...], max_turns=25, max_tool_calls=100)
```

Tool-call budget rules:

- A call **over** the budget is **not executed** (and the user is not asked
  to confirm it). The model receives
  `Tool budget exhausted (50 of 50 used) — summarize current progress and finish.`
  as that call's tool result. Calls earlier in the same turn have already run.
- **Using exactly the budget is fine** — only asking for one more call ends
  the run.
- Calls that **fail count too**. Delegating to a sub-agent counts as **one**
  call for the planner, and the sub-agent has its own budget.

When either budget runs out before the model gives a final tool-free answer,
the run is closed explicitly — **`invoke`/`ainvoke` never return `None`**:

1. A warning is logged (agent name, counts, session id).
2. An instruction is injected asking the model to summarise the work done,
   state the limit was reached and say the task can be continued —
   `MAX_TURNS_INSTRUCTION` for `max_turns`, `MAX_TOOL_CALLS_INSTRUCTION`
   (also overridable on a subclass) for `max_tool_calls`.
3. One extra **tool-free** request fetches that summary — tools are
   withheld and the request sits outside the budgets.
4. The summary — or a static fallback if that request fails — is persisted
   as the closing assistant message and returned.

A wrap-up response that still carries tool calls is never executed: each
pending call gets a synthetic tool result so the persisted session stays
resumable. Reword the instruction per agent without touching the loop:

```python
class MyAgent(BaseAgent):
    MAX_TURNS_INSTRUCTION = "…your wording with {max_turns}…"
    MAX_TOOL_CALLS_INSTRUCTION = "…your wording with {max_tool_calls}…"
```

Invalid budgets raise `ValueError` in code (config layers validate first,
so a malformed value never silently removes a limit). For agents built
from configuration each budget resolves by source — first layer that
declares one wins:

| Priority | Source | Applies to |
|---|---|---|
| 1 | sub-agent YAML `max_turns` / `max_tool_calls` | that sub-agent only |
| 2 | harness YAML / harness class attribute | planner and every sub-agent |
| 3 | `settings.json` `max_turns` / `max_tool_calls` | global default |
| 4 | `DEFAULT_MAX_TURNS` (`10`) / `DEFAULT_MAX_TOOL_CALLS` (`50`) | fallback |

## Choosing an agent

| Agent type | Use case |
|---|---|
| `BaseAgent` | simple tasks, custom workflows |
| `ReActAgent` | single-step tool usage, reasoning + acting |
| `PlanningAgent` | complex multi-step tasks, project scaffolding |

For multi-agent delegation (planner → executors/sub-agents), use
`PlannerExecutorWorkflow` — see the planner-executor reference.

## YAML loading

```yaml
# agent.yaml
name: ConfiguredAgent
system_prompt: "You are configured via YAML."
tools: [read_file, write_file, todo_tool]
provider: {provider: ollama, model: llama3.2}
persistence: true
retry_attempts: 3
```

```python
agent = BaseAgent.from_yaml("agent.yaml")
```

Defaults from source: `persistence` defaults to `True` in `from_yaml`
(`data.get("persistence", True)`), `retry_attempts` to 3, provider block
parsed via the factory. Listing `execute_command` in `tools:` also pulls in
its background companions `check_task` and `list_tasks`. `BaseAgent.from_yaml`
does not read `max_turns`/`max_tool_calls` from this YAML (those budgets are
set via the constructor or sub-agent/harness YAML). A ready template ships in
the kader-core skill's `assets/agent.yaml`.
