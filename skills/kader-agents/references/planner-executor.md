# Planner-Executor Workflow Reference

`PlannerExecutorWorkflow` (kader.workflows) is Kader's multi-agent pattern:
a **planner** (PlanningAgent) decomposes the task, then delegates to
**executors** and **sub-agents**.

## Table of contents

- [How it works](#how-it-works)
- [Constructor](#constructor)
- [Running](#running)
- [Custom tools in the workflow](#custom-tools-in-the-workflow)
- [Todo-based continuation](#todo-based-continuation)
- [Context aggregation](#context-aggregation)

## How it works

1. Planner (PlanningAgent) breaks the task into a plan with `TodoTool`.
2. Each step is delegated: general work → the built-in `executor`
   (an `AgentTool` wrapping a ReActAgent), specialized work → a named
   sub-agent (YAML-defined; see the subagents reference).
3. Sub-agent output is compressed, checkpointed and merged into the
   session's `checkpoint.md` via `ContextAggregator`.
4. The planner receives a summary and continues until the TODO list is done.

The planner also gets the built-in `ask_user` tool (since v2.19.0): it can
put a decision to the user instead of guessing. It is planner-only —
sub-agents never get it — and a custom planner tool named `ask_user`
takes precedence over the built-in one. See the kader-core skill →
*Ask user tool*.

The harness applies todo-based continuation between user messages — see the
kader-harness skill.

## Constructor

```python
from pathlib import Path
from kader.workflows import PlannerExecutorWorkflow
from kader.providers import OllamaProvider

workflow = PlannerExecutorWorkflow(
    name="my_workflow",
    provider=OllamaProvider(model="llama3.2"),
    interrupt_before_tool=True,

    # custom subagent directories (project .kader is added by the harness)
    subagents_dirs=[Path("./custom_subagents")],

    # settings-driven enable/disable for user-level sub-agents
    enabled_subagents=[
        {"name": "code-reviewer", "enabled": "true"},
        {"name": "research-agent", "enabled": "false"},
    ],

    skills_dirs=None,        # custom skill dirs for sub-agents
    use_default_executor=True,   # False = delegate only to your sub-agents
    max_turns=None,           # turn budget; None = settings.json / agent default
    max_tool_calls=None,      # tool-call budget (v2.20.0+); same rule
)
```

| Param | Purpose |
|---|---|
| `name` | workflow/session identity used for persistence |
| `provider` | LLM for planner/executors |
| `subagents_dirs` | extra subagent YAML directories |
| `enabled_subagents` | `{"name", "enabled"}` gates for user-level subagents |
| `skills_dirs` | custom skill directories for sub-agents |
| `use_default_executor` | register the built-in general-purpose `executor` |
| `max_turns` | turn budget for the planner, built-in executor and every sub-agent (`None` → settings.json → `10`); a sub-agent's own YAML `max_turns` still wins for that sub-agent only |
| `max_tool_calls` | tool-call budget per run of the planner and each sub-agent (`None` → settings.json → `50`); inherited, overridden and validated like `max_turns` |

## Running

```python
result = workflow.run("Review the code in src/ and research test frameworks")
# or: await workflow.arun(...)
```

`run()` is sync, `arun()` async; both return the final response string and
can never be the literal `"None"`: a run that exhausts its turn or tool-call
budget ends with a summary of current progress (see agent-types → *Turn
limits and exhaustion*).

## Custom tools in the workflow

The workflow builds `custom_tools` = planner + executor tools **plus** tools
targeted at `"subagent"` (deduped) and hands them to every sub-agent it
creates. So a sub-agent YAML can simply list a custom tool under `tools:` —
names are resolved from the default registry first, then from these custom
tools. Unknown names are skipped with a warning.

A tool with `{"agent": "subagent"}` in its `agent.json` is loaded for the
workflow but never registered with the planner or executors: that is how one
tool goes to exactly one sub-agent.

## Todo-based continuation

The harness reads the planner's current TODO list before each message; while
items remain `not-started`/`in-progress` it prefixes a `PENDING TODO` block
and sends `continue` (up to three attempts) until the plan is resolved. The
block is rebuilt from disk each call, so it disappears once the list is
closed. This prevents an old plan from silently derailing a later request.

## Context aggregation

Each sub-agent run creates:

```
~/.kader/memory/sessions/<session-id>/executors/
├── <agent-name>-<uuid>/
│   ├── conversation.json   # sub-agent history
│   └── checkpoint.md       # sub-agent action summary
└── checkpoint.md           # aggregated context for the planner
```

`ContextAggregator` merges the individual checkpoints into the session
checkpoint automatically — the planner always sees prior sub-agent results.
