# Agent Types Reference

All agents live in `kader.agent` and subclass `BaseAgent`.

## Table of contents

- [BaseAgent](#baseagent)
- [Invocation methods](#invocation-methods)
- [ReActAgent](#reactagent)
- [PlanningAgent](#planningagent)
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
parsed via the factory. A ready template ships in the kader-core skill's
`assets/agent.yaml`.
