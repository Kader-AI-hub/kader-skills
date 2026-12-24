---
name: kader-agents
description: "Working with Kader's agents and multi-agent delegation — BaseAgent/ReActAgent/PlanningAgent (incl. turn limits: `max_turns`, exhaustion summaries), the Planner-Executor workflow, YAML sub-agents (discovery, strict tool allowlists, skills gating, per-agent turn budgets), special CLI commands (CONTENT.md), and the agent skills system (SKILL.md format, discovery priority, skills_tool). Use when you need to (1) create or subclass an agent or tune its turn budget, (2) run the planner/executor workflow, (3) define, enable, debug or scaffold a sub-agent, (4) delegate a task to a specialized agent, (5) add a /special-command, or (6) author, install, list or gate a skill. NOT for: providers/tools/memory/callbacks/config fundamentals (kader-core) or the harness runtime, settings precedence, YAML runner and CLI (kader-harness)."
---

# Kader Agents

Agent types, the planner/executor delegation pattern, sub-agents, special
commands and the skills system.

## Concept map

```
BaseAgent ──┬── ReActAgent        (reason + act, single-step tools)
            └── PlanningAgent     (plan with TodoTool, execute steps)

PlannerExecutorWorkflow
   planner (PlanningAgent)
      ├── executor        built-in general-purpose AgentTool
      └── sub-agents      YAML-defined, isolated tools/memory/skills
                              ▲ discovered by SubagentLoader

CLI: /command → CommandLoader (CONTENT.md)     agents: skills_tool → SkillLoader
```

## Minimal canonical example — a sub-agent the planner can call

Create `.kader/subagents/code_reviewer.yaml` (project = always enabled):

```yaml
name: code-reviewer
objective: "Use for code review tasks: quality, bugs, improvements"
system_prompt: |
  You are an expert code reviewer. Explain WHY before WHAT.
tools:            # non-empty = strict allowlist, nothing else
  - read_file
  - read_directory
  - grep
  - glob
```

The planner discovers it on workflow start, sees `objective` in its prompt,
and invokes `code-reviewer` as a tool. Output is checkpointed into the
session automatically.

## Core facts worth knowing inline

- **Agent choice**: `BaseAgent` simple/custom · `ReActAgent` reasoning +
  acting · `PlanningAgent` multi-step plans (auto-registers `TodoTool`).
- **Invocation**: `.invoke()` / `.stream()` / `await .ainvoke()`;
  `BaseAgent.from_yaml("agent.yaml")`.
- **Sub-agent gates**: `tools:` non-empty = strict allowlist; `skills:`
  absent = no skills (putting `skills_tool` in `tools:` grants nothing).
  User-level sub-agents must be enabled in `settings.json`; project-level
  ones are always on.
- **Turn budget**: `max_turns` (default `DEFAULT_MAX_TURNS = 10`) bounds the
  tool loop; an exhausted run is closed with a "max turns reached" summary,
  never `None`. Precedence: sub-agent YAML → harness YAML → `settings.json`
  → 10.
- **`use_default_executor: false`** makes the planner delegate only to your
  sub-agents (harness setting, not settings.json).
- **Sub-agent vs command**: planner-delegated workflow unit vs user-invoked
  `/<name>` from the CLI.

## Reference index — read a file when…

| Read | When you need… |
|---|---|
| [references/agent-types.md](references/agent-types.md) | BaseAgent/ReAct/Planning params and defaults, invoke/stream/ainvoke, turn limits & exhaustion (`max_turns`), choosing an agent, `from_yaml` |
| [references/planner-executor.md](references/planner-executor.md) | `PlannerExecutorWorkflow` constructor (`max_turns` propagation), run/arun, the planner's `ask_user` tool, custom-tool wiring, todo continuation, checkpoint aggregation |
| [references/subagents.md](references/subagents.md) | YAML schema and fields (`max_turns`), discovery/registration, allowlist + skills isolation, enable/disable, `use_default_executor`, `SubagentLoader`/`SubagentConfig`, examples |
| [references/special-commands.md](references/special-commands.md) | CONTENT.md formats (file/directory/sub-commands), `CommandLoader`, `/<name>` invocation, session persistence |
| [references/skills-system.md](references/skills-system.md) | SKILL.md format, discovery dirs & priority, `SkillLoader`/`SkillsTool`, sub-agent `skills:` gating, CLI `/skills`, authoring checklist |

## Bundled resources

- `scripts/scaffold_subagent.py` — generate a valid sub-agent YAML:

  ```bash
  python scripts/scaffold_subagent.py code-reviewer \
      --objective "Use for code review tasks" \
      --tools read_file,grep,glob            # --user for ~/.kader/subagents/
  ```

  (`--skills a,b` gates skills; `--force` overwrites only the generated
  file.)
- `assets/subagent.yaml` — copy into `.kader/subagents/` as a starting
  point.
- `assets/command-CONTENT.md` — copy to `~/.kader/commands/lint-test.md`
  for an immediately usable `/<name>` command.

## Docs

- Subagents: https://kader-ai-hub.github.io/kader/core-framework/subagents/
- Agents: https://kader-ai-hub.github.io/kader/core-framework/agents/
- Repo: https://github.com/Kader-AI-hub/kader
