# HarnessUI Protocol Reference

All user interaction goes through `kader.harness.ui.HarnessUI`, so the same
harness logic backs the terminal CLI, a TUI, a web/API server or a headless
runner.

## Table of contents

- [The protocol](#the-protocol)
- [Construction requirement](#construction-requirement)
- [Minimal headless implementation](#minimal-headless-implementation)
- [Behavioral notes](#behavioral-notes)

## The protocol

Implement **every** method (the harness calls them all):

**Output**

| Method | Signature / behavior |
|---|---|
| `print_raw(*args, **kwargs)` | unstyled passthrough |
| `print_user_message(message)` | echo the user turn |
| `print_assistant_message(message, model_name=None, usage_cost=None, session_title=None)` | assistant turn |
| `print_system_message(message, style="kader.info")` | system info line |
| `print_panel(title, body, border_style="cyan")` | boxed panel |
| `print_table(title, columns, rows)` | tabular output |
| `clear()` | clear the view |

**Progress**

| Method | Behavior |
|---|---|
| `start_spinner()` / `stop_spinner()` | busy indication |

**Agent-thread callbacks (required at construction)**

| Method | Behavior |
|---|---|
| `confirm_tool(message) -> tuple[bool, str \| None]` | `(True, None)` = approve; `(False, reason)` = reject |
| `direct_execution(message, tool_name, tool_args=None)` | announce a tool run |
| `tool_execution_result(tool_name, success, result, tool_args=None)` | report a tool outcome |
| `display_tool_content(tool_name, tool_args)` | show what a tool is about to do |
| `command_output(output)` | stream command output |
| `command_input() -> str \| None` | extra input for a command |
| `subagent_start(agent_name)` / `subagent_end(agent_name)` | sub-agent entry/exit markers |

**Harness-loop input**

| Method | Behavior |
|---|---|
| `can_ask() -> bool` | can `choice`/`prompt` be answered right now? Must **not** block; `False` = nobody there |
| `async choice(message, options)` | numbered selection; return `None` to cancel |
| `async prompt(text) -> str` | free-text input |

## Construction requirement

A **full** implementation is mandatory. `BaseHarness` wires
`ui.command_output`, `ui.command_input`, `ui.subagent_start/end`,
`confirm_tool`, `direct_execution` and `tool_execution_result` while
building the workflow — a partial UI raises `AttributeError` at
construction. Assign `self.ui = ...` before `super().__init__()`.

## Minimal headless implementation

```python
import asyncio
from kader.harness import BaseHarness

class HeadlessUI:
    def print_raw(self, *args, **kwargs): print(*args)
    def print_user_message(self, message): print(f">>> {message}")
    def print_assistant_message(self, message, model_name=None,
                                usage_cost=None, session_title=None):
        print(f"<<< {message}")
    def print_system_message(self, message, style="kader.info"): print(message)
    def print_panel(self, title, body, border_style="cyan"): print(title, body)
    def print_table(self, title, columns, rows): print(title, rows)
    def clear(self): pass
    def start_spinner(self): pass
    def stop_spinner(self): pass
    def confirm_tool(self, message): return (True, None)   # auto-approve
    def direct_execution(self, message, tool_name, tool_args=None): pass
    def tool_execution_result(self, tool_name, success, result, tool_args=None): pass
    def display_tool_content(self, tool_name, tool_args): pass
    def command_output(self, output): print(output, end="")
    def command_input(self): return None
    def subagent_start(self, agent_name): pass
    def subagent_end(self, agent_name): pass
    def can_ask(self): return False              # nobody there to answer
    async def choice(self, message, options): return None
    async def prompt(self, text): return ""

class MyHarness(BaseHarness):
    name = "my_harness"
    use_persistence = False        # throwaway harness
    valid_agent_ids = set()        # keep out of the sessions lock file

    def __init__(self):
        self.ui = HeadlessUI()
        super().__init__()

response = asyncio.run(MyHarness().arun("Summarize the repository"))
```

A complete runnable file ships in this skill's `assets/headless_harness.py`
and in the Kader repo: `examples/harness_headless.py`.

## Behavioral notes

- `confirm_tool` returning `(True, None)` auto-approves every tool — never
  do that for shell/write tools in production UIs.
- `PlainUI` (the `kader run --yaml` runner) **rejects** tool calls when
  stdin is not a terminal, so piped/CI runs never execute tools
  unattended.
- `can_ask()` gates the planner's `ask_user` tool (kader-core skill):
  when it returns `False`, questions come back `(unanswered)` instead of
  blocking — the model then proceeds with stated assumptions. Return
  `False` in headless UIs and once piped stdin is exhausted.
- Sub-agent markers (`subagent_start/end`) are what render the
  `[⚙] Executor Started` distinction in the CLI.
