---
name: kader-core
description: "Core concepts of the Kader agent framework (python package `kader`, v2.x) — LLM providers, the tool system, memory/sessions, callbacks, and configuration (~/.kader, settings.json, env keys, agent YAML). Use when building with Kader and you need to (1) create or configure an LLM provider, (2) write a custom tool or pick built-in tools, (3) manage conversation memory, sessions, checkpoints or compression, (4) hook logging/monitoring into agent execution via callbacks, (5) set API keys, settings.json fields or ~/.kader layout, or (6) load an agent from YAML. NOT for: agent types and the planner/subagent workflow (use kader-agents), or the harness/CLI/YAML-runner runtime (use kader-harness); NOT for non-Kader frameworks."
---

# Kader Core

Build blocks of the `kader` package: providers → tools → agents, wrapped by
memory and callbacks, configured through `~/.kader`.

## Concept map

```
BaseAgent (kader.agent) ── uses ──> BaseLLMProvider (kader.providers)
      │                                    │
      ├── tools: BaseTool subclasses (kader.tools)
      ├── memory: conversation managers + sessions (kader.memory)
      └── callbacks: lifecycle hooks (kader.callbacks)
                        ▲
        configuration: ~/.kader/settings.json + .env + YAML
```

Install: `uv tool install kader` (or `uv sync` in a clone). Python 3.11+.

## Minimal canonical example

```python
from kader.agent import BaseAgent
from kader.providers import OllamaProvider, Message
from kader.tools import ReadFileTool

agent = BaseAgent(
    name="Assistant",
    system_prompt="You are a helpful coding assistant.",
    tools=[ReadFileTool()],
    provider=OllamaProvider(model="llama3.2"),
    interrupt_before_tool=True,
)

response = agent.invoke("Summarize README.md")   # also: stream(), await ainvoke()
print(response.content)
```

## Core facts worth knowing inline

- **Provider names** (the `provider:` half of `provider:model`): `ollama`,
  `google`, `mistral`, `anthropic`, `openai`, `moonshot`, `zai`, `openrouter`,
  `opencode`, `opencode_go`, `groq`. Default: `ollama`.
- **API keys** go in `~/.kader/.env` (`GEMINI_API_KEY`, `ANTHROPIC_API_KEY`,
  `OLLAMA_API_KEY`, …) or via `/connect` (which also offers the Tavily
  web-search service). Never hardcode, echo, or paste key
  values anywhere — reference variable names only; providers read keys from
  the environment and check scripts report set/unset, never values. The
  file is owner-only (`0600`) inside a `0700` `~/.kader`.
- **Three skills in this pack**: this skill = building blocks;
  `kader-agents` = agent types, planner/executor, subagents, commands,
  skills; `kader-harness` = runtime, settings precedence, YAML runner, CLI.
- **Turn budget** (`max_turns`, default `10`) is a `settings.json` key here;
  the harness and sub-agent layers that override it are covered by the
  kader-agents / kader-harness skills.

## Reference index — read a file when…

| Read | When you need… |
|---|---|
| [references/providers.md](references/providers.md) | provider classes and params, `Message` helpers, factory names, reasoning-effort mapping, model catalog, pricing |
| [references/tools.md](references/tools.md) | built-in tool list, web-tool backends (Tavily/Ollama), the `ask_user` tool, `BaseTool`/`ParameterSchema`/`ToolResult` API, custom tools, `agent.json` targeting, gitignore filtering, load locations |
| [references/memory.md](references/memory.md) | `AgentState`, `FileSessionManager`, sliding-window conversation managers, `ToolOutputCompressor`, `ContextAggregator`, `Checkpointer`, on-disk session layout |
| [references/callbacks.md](references/callbacks.md) | `BaseCallback`/`ToolCallback`/`LLMCallback`, events, execution order, argument/result transforms, settings-driven callback loading |
| [references/configuration.md](references/configuration.md) | `~/.kader` tree, env var table, credential rules (`.env` owner-only), `settings.json` schema and entry shapes (`max_turns`), `BaseAgent.from_yaml()`, provider YAML blocks |

## Bundled resources

- `scripts/check_setup.py` — run `python scripts/check_setup.py` to verify
  Python ≥3.11, `kader` import, factory providers, which API keys are set
  (presence only) and the `~/.kader` layout.
- `assets/agent.yaml` — copy as a starting point for `BaseAgent.from_yaml()`.
- `assets/custom_tool/` — copy into `.kader/custom/tools/datetime_tool/` for
  a working custom tool (`__init__.py` + `agent.json`).

## Docs

- Guide: https://kader-ai-hub.github.io/kader/guide/
- Core framework: https://kader-ai-hub.github.io/kader/core-framework/
- Repo: https://github.com/Kader-AI-hub/kader
