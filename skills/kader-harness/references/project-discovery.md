# Project Discovery Reference

Project-level `.kader` content — sub-agents, skills, commands, custom tools
and custom callbacks — is discovered from the harness' **project directory**,
not from the process working directory.

## Table of contents

- [Resolution API](#resolution-api)
- [Who sets what](#who-sets-what)
- [What is project-scoped](#what-is-project-scoped)
- [Priority order](#priority-order)

## Resolution API

```python
from kader.harness import find_closest_kader_dir, resolve_project_kader_dir

resolve_project_kader_dir(project_dir)                # project_dir/.kader
resolve_project_kader_dir(project_dir, walk_up=True)  # closest ancestor .kader

harness.project_kader_dir                             # resolved .kader dir (instance)
```

- `walk_up_project_dir = False` (default): strictly `<project_dir>/.kader`.
- `walk_up_project_dir = True`: closest ancestor `.kader` walking up from
  `project_dir` — useful in monorepos where the `.kader` lives above the
  package you run from.

## Who sets what

| Harness | `project_dir` | `walk_up_project_dir` | Effect |
|---|---|---|---|
| `KaderApp` / `kader chat` | `Path.cwd()` | `False` | exactly `<cwd>/.kader`, no walk-up |
| `YamlHarness` | the YAML file's directory | `True` | `kader run --yaml path/to/harness.yaml` carries its own `.kader` wherever you launch it from |
| Custom harness | default unless you set it | default `False` | set both class attributes before `super().__init__()` |

## What is project-scoped

Everything project-scoped resolves through `harness.project_kader_dir`:

- workflow `subagents_dirs` and `skills_dirs`
- `/skills` and `/commands` listings
- special command execution
- `load_tools_from_settings()` project directory
  (`<project>/.kader/custom/tools/`) — a project custom tool's
  `requirements.txt` (v2.20.0+) installs into `<project>/.kader/.venv/` (vs
  `~/.kader/venv/` for user-level tool packages)
- `load_callbacks_from_settings()` project directory
  (`<project>/.kader/custom/callbacks/`)

Project-level content is **always enabled**; the matching user-level
content (`~/.kader/...`) must be enabled in `settings.json`.

## Priority order

For every content type, project wins over user:

```
./.kader/subagents/   >  ~/.kader/subagents/
./.kader/skills/      >  ~/.kader/skills/   (then ~/.agents, ./.agents)
./.kader/commands/    >  ~/.kader/commands/
./.kader/custom/tools/ > ~/.kader/custom/tools/
```

Within skills, the full order is: `~/.kader/skills` → `./.kader/skills` →
`~/.agents/skills` → `./.agents/skills` (first match wins per name) — see
the kader-agents skill's skills-system reference.
