# BaseHarness Reference

`kader.harness.base.BaseHarness` is the UI-agnostic runtime shell around a
workflow: settings, sessions, commands and the conversation loop.

## Table of contents

- [Class attributes](#class-attributes)
- [Precedence rule](#precedence-rule)
- [Construction](#construction)
- [Built-in command handlers](#built-in-command-handlers)
- [Conversation loop](#conversation-loop)
- [Default executor](#default-executor)
- [Custom tool package installs](#custom-tool-package-installs)

## Class attributes

| Attribute | Default | Meaning |
|---|---|---|
| `name` | `"kader_harness"` | workflow/session identity used for persistence |
| `executor_names` | `["executor"]` | compatibility only; not used by the workflow |
| `use_persistence` | `None` → settings.json (`false`) | persist conversations to disk |
| `interrupt_before_tool` | `None` → settings.json (`true`) | require tool confirmation |
| `max_turns` | `None` → settings.json (`10`) | turn budget for the planner and every sub-agent (a sub-agent's own YAML `max_turns` wins for that sub-agent) |
| `max_tool_calls` | `None` → settings.json (`50`) | tool calls one run of the planner or of a sub-agent may execute (same rule; v2.20.0+) |
| `main_agent` | `None` → settings.json | planner block: `AgentModelSpec(provider, model, thinking_effort)` |
| `sub_agent` | `None` → settings.json | executor block, same shape |
| `main_agent_provider` / `main_agent_model` | `None` → settings | legacy flat planner shorthands |
| `sub_agent_provider` / `sub_agent_model` | `None` → settings | legacy flat executor shorthands |
| `memory_dir` | `None` (`~/.kader/memory`) | where sessions are stored |
| `valid_agent_ids` | `None` (Kader CLI ids) | agent ids accepted when scanning sessions |
| `project_dir` | `None` → `Path.cwd()` | root of the harness' project |
| `walk_up_project_dir` | `False` | `False`: `<project_dir>/.kader`; `True`: closest ancestor `.kader` |
| `use_default_executor` | `True` | give the planner the built-in general-purpose `executor` |

## Precedence rule

The `None`-able attributes (`use_persistence`, `interrupt_before_tool`,
`max_turns`, `max_tool_calls`, both
agent blocks and their flat shorthands) resolve at start-up and again on
`_refresh_settings()`:

1. **Programmatic** — explicit value on the harness class or instance wins
   (this is what a harness YAML file sets).
2. **Settings** — otherwise the value comes from `~/.kader/settings.json`.

For `max_turns` and `max_tool_calls` one layer sits above both: a sub-agent's
own YAML value overrides the harness value **for that sub-agent only**. The
budgets reach `/command` and `/init` agents too — they follow the
harness/settings value. Exhausted runs return a summary of current progress,
never `None` (see kader-agents skill → *Turn limits and exhaustion*).

Agent blocks resolve **field by field**: a declared `thinking_effort` does
not pin the model, and a declared flat `main_agent_provider` wins over the
provider of a declared `main_agent` block (the block keeps its effort).

Declared values are **never written back** to settings, so `/models` and
`_refresh_settings()` only ever change settings-driven values.

```python
from kader.harness import BaseHarness
from kader.harness.settings import AgentModelSpec

class PinnedHarness(BaseHarness):
    main_agent = AgentModelSpec(
        provider="google", model="gemini-4-neon", thinking_effort="medium"
    )
    # sub_agent stays None → settings.json
```

Pinning either agent's provider/model pins that whole agent: `/models` then
offers only the settings-driven agents (none when both are pinned). When
`/models` does switch, the configured `thinking_effort` is preserved.

## Construction

Assign the UI **before** calling `super().__init__()` — the harness wires UI
callbacks while building the workflow, so a partial UI fails at construction:

```python
from kader.harness import BaseHarness

class MyHarness(BaseHarness):
    name = "my_harness"
    use_persistence = True
    interrupt_before_tool = True

    def __init__(self, session_id=None):
        self.ui = MyUI()          # full HarnessUI implementation
        super().__init__(session_id)
```

See the harness-ui reference for the mandatory protocol methods.

## Built-in command handlers

| Member | Purpose |
|---|---|
| `arun(message)` | run the workflow (with todo continuation), return response |
| `_handle_chat(message)` | guarded chat turn: prints messages, titles sessions, handles errors |
| `_handle_models()` / `_handle_cost()` / `_handle_skills()` / `_handle_commands()` | built-in command handlers |
| `_handle_list_sessions()` / `_load_session_by_id(id)` | session management |
| `_get_special_command(input)` / `_handle_special_command(...)` | user `/<commands>` via `AgentTool` |
| `_handle_terminal_command(cmd)` | `!cmd` shell passthrough |
| `_refresh_settings()` | reload settings, re-resolve overrides, rebuild workflow |
| `workflow` / `session_id` | active workflow and session id |

## Conversation loop

`arun(message)` runs one turn, then applies **todo-based continuation**:
while the planner's TODO list is incomplete, the harness sends `continue`
(up to three attempts) until the plan is done.

Before sending anything to the planner (the user's message and every
`continue`), the harness reads the planner's TODO list. If it holds
`not-started`/`in-progress` items, they are prefixed to the message as a
`PENDING TODO` block telling the planner to resume or close the list out
(mark only what was genuinely done; delete the list when it no longer
applies). The block is rebuilt from disk on each call, so it disappears once
resolved — that is what keeps an old plan from silently derailing a later,
unrelated request.

## Default executor

With `use_default_executor = True` (default) the planner also gets a
built-in general-purpose `executor` sub-agent for tasks no specialized
sub-agent fits. Exact behavior from the source:

- **Flag on (default)**: built-in `executor` is registered. A sub-agent
  named `executor` is then skipped (name collision — `registry.register`
  raises and is swallowed), so the built-in wins.
- **Flag off + ≥1 discovered sub-agent**: the built-in is not registered at
  all; the planner delegates only to your sub-agents.
- **Flag off + no sub-agents**: warning logged
  (`use_default_executor=False but no sub-agents are available ...`) and the
  built-in is created anyway — a planner with no delegation target could
  not act.
- The planner prompt follows the registry: it never points at an absent
  `executor` tool.

Harness setting only — never read from or written to `settings.json`.

## Custom tool package installs

When the workflow is built (`_create_workflow`, also on `_refresh_settings()`),
`load_tools_from_settings` passes an install-approval callback to the tool
loader:

- A tool with a `requirements.txt` (which requires it to be in its own
  directory with `__init__.py`) gets its packages installed into
  `~/.kader/venv/` (user-level tools) or `<project>/.kader/.venv/`
  (project-level tools) via `uv` — see kader-core skill → *Custom tools that
  need extra packages*.
- Approval is automatic only when `settings.json` has
  `"auto_install_tool_deps": true`. Otherwise the harness asks through the UI
  **only if `self.ui.can_ask()` returns `True`** — listing the exact package
  lines. Refusals (and non-answerable UIs) are remembered in
  `self._declined_installs` for that session so the same tool isn't re-asked
  on every workflow rebuild; it is asked again on the next start or when
  `requirements.txt` changes.
- When the user cannot be asked or says no, the tool is skipped with a
  warning (via `ui.print_system_message`) — Kader and the rest of the harness
  keep working.
