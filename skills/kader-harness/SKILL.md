---
name: kader-harness
description: "The Kader harness runtime — BaseHarness class attributes and settings precedence, the HarnessUI protocol for custom/headless UIs, project .kader discovery, YAML harnesses (kader run --yaml, validation, PlainUI safety, `max_turns`/`max_tool_calls` budgets), custom tool requirements.txt install approval, and the full CLI reference (incl. `kader doctor`). Use when you need to (1) build or subclass a harness, (2) implement a custom or headless UI, (3) pin models/persistence/interrupt/turn/tool-call-limit behavior in code or YAML, (4) run/validate a harness from a YAML file, (5) understand where project .kader content is discovered from, or (6) look up kader CLI commands, slash commands or session behavior. NOT for: provider/tool/memory/callback/config fundamentals (kader-core) or agent types, sub-agents, commands and skills authoring (kader-agents)."
---

# Kader Harness

The runtime shell around a workflow: settings, sessions, commands, the
conversation loop — with every user interaction behind `HarnessUI`.

## Concept map

```
BaseHarness (kader.harness.base)
   ├── settings: ~/.kader/settings.json  (precedence: code > settings)
   ├── sessions: ~/.kader/memory/sessions/ + lock file
   ├── workflow: PlannerExecutorWorkflow (planner, executors, sub-agents)
   ├── commands: /models /sessions /cost /skills /commands /refresh …
   ├── conversation loop + todo-based continuation
   └── HarnessUI protocol ──> terminal CLI (KaderApp) | headless | PlainUI
```

Terminal UI = `cli/app.py KaderApp`, re-exported as
`kader.harness.terminal.KaderApp`. Importing `kader.harness` never imports
`cli`.

## Minimal canonical example — headless harness

```python
import asyncio
from kader.harness import BaseHarness

class MyHarness(BaseHarness):
    name = "my_harness"
    use_persistence = False

    def __init__(self):
        self.ui = MyUI()          # FULL HarnessUI — assign before super()
        super().__init__()

response = asyncio.run(MyHarness().arun("Summarize the repository"))
```

## Core facts worth knowing inline

- **Precedence**: explicit code/YAML values beat `settings.json` and are
  never written back; omitted keys keep their settings value (and stay
  changeable via `/models`). `max_turns` and `max_tool_calls` follow the
  same rule, with a sub-agent's own YAML value winning for that sub-agent only.
- **Mandatory UI**: all `HarnessUI` methods are wired at construction — a
  partial UI raises `AttributeError`. `ui.can_ask()` also gates custom tool
  `requirements.txt` installs (skipped with a warning when nobody can
  answer, unless `auto_install_tool_deps: true`).
- **Project discovery**: content resolves from the harness' `project_dir`,
  not the process cwd; `YamlHarness` uses the YAML file's directory with
  walk-up enabled.
- **YAML runner**: `kader run --yaml f.yaml "task"`; strict validation
  lists all errors at once; `PlainUI` rejects tool calls when stdin is not
  a terminal.
- **`use_default_executor: false`** → planner delegates only to your
  sub-agents (falls back to built-in if you have none).

## Reference index — read a file when…

| Read | When you need… |
|---|---|
| [references/base-harness.md](references/base-harness.md) | class attribute table (`max_turns`, `max_tool_calls`), precedence rule, construction order, command handlers, todo continuation, default-executor matrix, custom tool package installs |
| [references/harness-ui.md](references/harness-ui.md) | every `HarnessUI` method with signatures (incl. `can_ask`), construction requirement, minimal headless implementation, PlainUI safety notes |
| [references/project-discovery.md](references/project-discovery.md) | `resolve_project_kader_dir`/`find_closest_kader_dir`, who sets `project_dir`/`walk_up`, what is project-scoped (incl. tool venvs), priority order |
| [references/yaml-harness.md](references/yaml-harness.md) | full `ALLOWED_KEYS` schema (incl. `max_turns`, `max_tool_calls`), precedence/pinning, `HarnessConfigError` validation, `build_yaml_harness`/`run_yaml_harness`, PlainUI banner and `can_ask` |
| [references/cli-reference.md](references/cli-reference.md) | core CLI commands with flags (incl. `kader doctor`), interactive slash commands, shortcuts, session files and background task logs/reaping, model/provider management |

## Bundled resources

- `scripts/validate_harness.py` — lint without running:

  ```bash
  python scripts/validate_harness.py path/to/harness.yaml
  # prints OK/INVALID per file + resolved planner/executor, exit 1 on errors
  ```

- `assets/harness.yaml` — copy-next-to-your-`.kader/` reviewer harness
  template (run with `kader run --yaml harness.yaml "task"`).
- `assets/headless_harness.py` — runnable `BaseHarness` + full
  `HeadlessUI` skeleton; run `python headless_harness.py "your task"`.

## Docs

- Harness: https://kader-ai-hub.github.io/kader/core-framework/harness/
- CLI: https://kader-ai-hub.github.io/kader/cli/
- Repo: https://github.com/Kader-AI-hub/kader (examples:
  `examples/harness_headless.py`, `examples/harness_yaml/`)
