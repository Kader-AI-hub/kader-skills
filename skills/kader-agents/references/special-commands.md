# Special Commands Reference

Special commands are user-defined command agents invoked from the CLI as
`/<command-name>`. Loaded by `kader.tools.CommandLoader`.

## Table of contents

- [File formats](#file-formats)
- [File format (frontmatter + body)](#file-format-frontmatter--body)
- [Loading](#loading)
- [Invoking from the CLI](#invoking-from-the-cli)
- [Example: lint-test with sub-commands](#example-lint-test-with-sub-commands)
- [Memory persistence](#memory-persistence)

## File formats

Commands load from (project first, then user):

- `./.kader/commands/` (higher priority)
- `~/.kader/commands/`

Three layouts:

```
# Option 1 — directory (can carry templates/ and assets/)
~/.kader/commands/mycommand/
├── CONTENT.md
├── templates/
└── assets/

# Option 2 — simple file
~/.kader/commands/mycommand.md

# Option 3 — directory with sub-commands
~/.kader/commands/mycommand/
├── CONTENT.md           # /mycommand
├── subcommand1.md       # /mycommand/subcommand1
├── subcommand2.md       # /mycommand/subcommand2
├── templates/           # shared
└── assets/
```

## File format (frontmatter + body)

```yaml
---
description: Lint and test the codebase
---

# Lint and Test Agent

You are specialized in maintaining code quality.

## Instructions

1. Run linting: uv run ruff check .
2. Run tests: uv run pytest -v
3. Report results
```

`description` (frontmatter) is what `/commands` shows; the body is the
instruction prompt executed by an `AgentTool`.

## Loading

```python
from kader.tools import CommandLoader

loader = CommandLoader()
command = loader.load_command("lint-test")
print(command.name, command.description, command.content, command.base_dir)

all_commands = loader.list_commands()
description = loader.get_description()   # formatted listing for prompts
```

## Invoking from the CLI

```
/lint-test                     # run the main command
/lint-test run full check      # with arguments
/mycommand/subcommand1         # sub-command
/commands                      # list all available commands
```

## Example: lint-test with sub-commands

`.kader/commands/lint-test/CONTENT.md`:

```yaml
---
description: Lint and test the codebase
---

You are a Lint and Test Agent. Run linting and tests when requested.

## Instructions

1. uv run ruff check .
2. uv run ruff format --check .
3. uv run pytest -v
4. Report results
```

Sub-command `.kader/commands/lint-test/format.md` runs
`/lint-test/format` and shares the directory's `templates/` + `assets/`.

A ready template ships in this skill's `assets/command-CONTENT.md`.

## Memory persistence

Command executions are saved per session:

```
~/.kader/memory/sessions/<session-id>/executors/<command-name>-<uuid>/conversation.json
```

## Subagents vs special commands (quick rule)

Use a **sub-agent** when the planner should delegate automatically during a
workflow; use a **special command** when the user explicitly wants a
one-shot `/name` invocation from the CLI.
