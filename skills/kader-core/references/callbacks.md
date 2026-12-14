# Callbacks Reference

Callbacks hook into agent execution for logging, monitoring, argument
transformation and result modification. Package: `kader.callbacks`.

## Table of contents

- [Callback classes](#callback-classes)
- [Registration and execution order](#registration-and-execution-order)
- [CallbackContext and events](#callbackcontext-and-events)
- [Built-in callbacks](#built-in-callbacks)
- [Transforming arguments and results](#transforming-arguments-and-results)
- [Async support](#async-support)
- [User-level / project-level callbacks](#user-level--project-level-callbacks)

## Callback classes

| Base class | Fires on | Filter |
|---|---|---|
| `BaseCallback` | agent start/end | — |
| `ToolCallback` | before/after tool execution | `tool_names` list (None = all) |
| `LLMCallback` | before/after LLM calls | `model_names` list (None = all) |

```python
from kader.callbacks import BaseCallback, ToolCallback, LLMCallback, CallbackContext

class MyCallback(BaseCallback):
    def on_agent_start(self, context: CallbackContext) -> None:
        print(f"Agent {context.agent_name} starting!")

    def on_agent_end(self, context: CallbackContext) -> None:
        print(f"Agent {context.agent_name} finished!")

class MyToolCallback(ToolCallback):
    def on_tool_before(self, context, tool_name: str, arguments: dict) -> dict:
        print(f"Calling {tool_name} with {arguments}")
        return arguments            # return modified arguments

    def on_tool_after(self, context, tool_name: str, arguments: dict, result):
        print(f"{tool_name} returned: {result}")
        return result               # return modified result

class MyLLMCallback(LLMCallback):
    def on_llm_start(self, context, messages: list, config) -> tuple:
        return messages, config     # return modified messages, config

    def on_llm_end(self, context, messages: list, response):
        return response             # return modified response
```

## Registration and execution order

Pass callbacks to any agent via `callbacks=[...]`:

```python
from kader.agent import BaseAgent

agent = BaseAgent(
    name="my_agent",
    system_prompt="You are a helpful assistant.",
    callbacks=[LoggingToolCallback(), LoggingLLMCallback(), AgentEventsCallback()],
)
response = agent.invoke("Hello!")
```

Order for multiple callbacks (registered order within each event):

1. `on_agent_start` — beginning of `invoke()`/`ainvoke()`
2. `on_llm_start` — before each LLM call
3. `on_llm_end` — after each LLM call
4. `on_tool_before` — before each tool execution
5. `on_tool_after` — after each tool execution
6. `on_agent_end` — end of `invoke()`/`ainvoke()`

## CallbackContext and events

```python
@dataclass
class CallbackContext:
    event: CallbackEvent   # triggering event
    agent_name: str
    extra: dict            # additional context data
```

| Event | When |
|---|---|
| `CallbackEvent.AGENT_START` | agent starts execution |
| `CallbackEvent.AGENT_END` | agent finishes execution |
| `CallbackEvent.LLM_START` | before LLM invocation |
| `CallbackEvent.LLM_END` | after LLM invocation |
| `CallbackEvent.TOOL_BEFORE` | before tool execution |
| `CallbackEvent.TOOL_AFTER` | after tool execution |

## Built-in callbacks

```python
from kader.callbacks import LoggingToolCallback, LoggingLLMCallback

LoggingToolCallback(tool_names=["read_file", "write_file"])   # console tool logs
LoggingLLMCallback(model_names=["mistral-vibe-cli"])          # console LLM logs
```

## Transforming arguments and results

```python
class TransformCallback(ToolCallback):
    def on_tool_before(self, context, tool_name, arguments):
        arguments["_callback"] = f"Modified by {context.agent_name}"
        return arguments

    def on_tool_after(self, context, tool_name, arguments, result):
        result.content = f"[MODIFIED] {result.content}"
        return result
```

## Async support

All callbacks work with both sync and async agent methods (`invoke()` and
`ainvoke()`).

## User-level / project-level callbacks

- Project: `./.kader/custom/callbacks/` — always enabled
- User: `~/.kader/custom/callbacks/` — must be listed in
  `~/.kader/settings.json` → `"callbacks": [{ "name": ..., "enabled": ... }]`
- Loaded by `kader.harness.callbacks.load_callbacks_from_settings()`;
  reload at runtime with the `/refresh` CLI command.

Enabling a user-level callback is a single `settings.json` entry edit —
reversible by removing the entry (see configuration.md → *Scope and
reversibility*).
