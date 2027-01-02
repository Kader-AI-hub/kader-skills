# Subagents Reference

Subagents are YAML-defined specialized agents the planner delegates to. Each
becomes an `AgentTool` registered in the planner's tool registry.

## Table of contents

- [File locations and formats](#file-locations-and-formats)
- [YAML schema](#yaml-schema)
- [Discovery and registration](#discovery-and-registration)
- [Tool and skills isolation](#tool-and-skills-isolation)
- [Execution flow](#execution-flow)
- [User-level enable/disable](#user-level-enabledisable)
- [Lifecycle and reversibility](#lifecycle-and-reversibility)
- [Disabling the built-in executor](#disabling-the-built-in-executor)
- [Programmatic usage](#programmatic-usage)
- [Example subagents](#example-subagents)
- [Subagents vs special commands](#subagents-vs-special-commands)
- [Memory and persistence](#memory-and-persistence)

## File locations and formats

- `./.kader/subagents/` — project-level, **always enabled**
- `~/.kader/subagents/` — user-level, gated by `settings.json`

Two formats:

```
~/.kader/subagents/code_reviewer.yaml          # flat file
~/.kader/subagents/code_reviewer/template.yaml # directory + template
```

## YAML schema

```yaml
name: code-reviewer
objective: >
  Use for code review tasks: analyzing code quality, finding bugs,
  suggesting improvements, reviewing pull requests
system_prompt: |
  You are an expert code reviewer.
  ## Focus areas
  - Code quality and readability
  - Bug detection and edge cases
  ## Approach
  1. Read the code thoroughly before reviewing
  2. Explain WHY something should change, not just WHAT
tools:
  - read_file
  - read_directory
  - grep
  - glob
skills:            # optional: skills this sub-agent may load (absent = none)
  - my-skill
max_turns: 8       # optional: turn budget (absent = inherit harness/settings)
max_tool_calls: 20 # optional: tool-call budget (same inheritance rule)
```

| Field | Description |
|---|---|
| `name` | unique id (kebab-case); becomes the tool name the planner calls |
| `objective` | shown to the planner so it can pick the right sub-agent |
| `system_prompt` | behavior, instructions, constraints |
| `tools` | **non-empty = strict allowlist** (exactly these — plus `check_task` and `list_tasks` when `execute_command` is listed — nothing else); empty/omitted = every standard tool |
| `skills` | skills it may load; absent/empty = no skills tool at all |
| `max_turns` | turn budget for this sub-agent's tool loop (one LLM iteration per turn; default `10`). Absent = inherit the harness/settings budget; a value here wins **for this sub-agent only**. Non-positive/non-integer values are ignored with a warning |
| `max_tool_calls` | tool calls one run of this sub-agent may execute (default `50`). Inherited, overridden and validated exactly like `max_turns` |

## Discovery and registration

1. On workflow creation, `SubagentLoader` scans the subagent directories.
2. User-level entries are filtered against `settings.json` (`subagents`).
3. Each config becomes an `AgentTool` via
   `AgentTool.from_subagent_config()`.
4. The tool is registered with the planner under the sub-agent's name.
5. The planner's system prompt lists all available sub-agents + objectives.

## Tool and skills isolation

Each sub-agent builds its **own** tool registry; the shared default registry
is only read from, so tools never leak between agents.

- `tools: [a, b]` → exactly `a` and `b` — no `read_file`, no shell, no web
  unless listed. **One exception**: listing `execute_command` also grants
  its background companions `check_task` and `list_tasks` so the sub-agent
  can inspect background tasks it starts. Listing `skills_tool` here grants
  nothing: skills are controlled by `skills`.
- `tools: []` / omitted → every standard tool (filesystem, shell, web) plus
  custom tools named per the allowlist rule.
- `skills:` absent → no skills tool; `skills: [name, …]` → a skills tool
  restricted to those names (unknown names ignored).
- The built-in `executor` and `/command` agents have no allowlist: full
  standard tool set, every skill.

## Execution flow

1. Planner picks a sub-agent by `objective`.
2. Planner calls it as a tool (e.g. `code-reviewer`).
3. `AgentTool` spawns a `ReActAgent` with the sub-agent's system prompt,
   tools, provider and budgets (`max_turns`, `max_tool_calls`; own YAML wins,
   else the workflow/harness budget).
4. The sub-agent runs with isolated memory.
5. Output is compressed, checkpointed and aggregated into the session.
6. The planner receives a summary and continues.

## User-level enable/disable

```json
{
  "subagents": [
    { "name": "code-reviewer", "enabled": "true" },
    { "name": "research-agent", "enabled": "false" }
  ]
}
```

- `name` matches the YAML `name` field (or file stem); `enabled` is the
  string `"true"`/`"false"`.
- Unlisted user-level sub-agents are **skipped**.
- Project-level sub-agents ignore settings — always enabled.

## Lifecycle and reversibility

Sub-agent state is plain files — every change is local and reversible:

- **Uninstall** = delete the YAML file (and drop its `settings.json` entry
  if user-level). Nothing else references it; the planner's prompt is
  rebuilt from disk on the next run.
- The scaffold script writes only the one file it targets; `--force`
  overwrites **only that generated file**, never other sub-agents or any
  other config.
- No OS services, startup items, system-wide settings or elevated
  privileges are involved at any point — `.kader/subagents/` is ordinary
  project/personal data.

## Disabling the built-in executor

Set `use_default_executor: false` (harness YAML) or
`use_default_executor = False` (harness class) so the planner delegates only
to your own sub-agents:

- With ≥1 enabled sub-agent, the built-in `executor` is not registered at all.
- With none, a warning is logged and the built-in `executor` is created
  anyway (a planner with no delegation target could not act).
- With the default (`true`), a sub-agent named `executor` is skipped in
  favour of the built-in; with `false`, that name is free for yours.
- The planner prompt follows the registry: it never points at an absent
  `executor` tool.

Harness-setting only — never read from or written to `settings.json`.

## Programmatic usage

```python
from kader.workflows.subagents import SubagentLoader, SubagentConfig

loader = SubagentLoader()                       # or custom dirs / priority_dir
configs = loader.list_subagents()
config = loader.load_subagent("code-reviewer")
print(config.name, config.objective, config.tools, config.skills)
description = loader.get_description()          # formatted for LLM prompts

config = SubagentConfig(
    name="test-agent",
    objective="Use for running tests and analyzing results",
    system_prompt="You are a testing specialist...",
    tools=["execute_command", "read_file"],     # strict allowlist
    skills=["my-skill"],                        # None/[] = none
    max_turns=8,                                # None = inherit workflow budget
    max_tool_calls=20,                          # None = inherit workflow budget
)
```

## Example subagents

```yaml
name: research-agent
objective: "Use for web research, information gathering, fact-checking"
system_prompt: |
  You are a research specialist. Gather accurate, up-to-date information.
  - Use web_search to find sources, web_fetch to read full articles
  - Synthesize across sources and always cite them
  - Highlight conflicting information
tools:
  - web_search
  - web_fetch
```

Copy-ready templates: the kader-agents skill's `assets/subagent.yaml`.

## Subagents vs special commands

| Aspect | Subagents | Special commands |
|---|---|---|
| Invocation | called by the planner as a tool | invoked from CLI as `/<name>` |
| Configuration | YAML: system prompt + tools | `CONTENT.md`: plain instructions |
| When used | part of automated workflow | user-initiated ad-hoc tasks |
| Visibility | internal delegation | explicit CLI invocation |

## Memory and persistence

Each execution creates isolated files (see execution flow above);
`ContextAggregator` merges individual `checkpoint.md` files into the
session's aggregated checkpoint so the planner can access prior results.
