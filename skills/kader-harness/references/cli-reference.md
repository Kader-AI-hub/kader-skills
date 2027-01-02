# CLI Reference

Two faces: the **core CLI** (one-shot commands) and the **interactive CLI**
(full conversational session).

## Table of contents

- [Core CLI](#core-cli)
- [Interactive CLI](#interactive-cli)
- [Keyboard shortcuts](#keyboard-shortcuts)
- [Sessions](#sessions)
- [Model and provider management](#model-and-provider-management)

## Core CLI

| Command | Description |
|---|---|
| `kader` | launch the interactive AI coding agent |
| `kader chat -q "query"` | one-shot query, **no** session persistence |
| `kader init` | initialize `.kader/` and generate `KADER.md` from the codebase |
| `kader model` | show/switch LLM models (`--agent main\|sub`) |
| `kader sessions` | list saved sessions, resume one (`--resume <id>`) |
| `kader run --yaml FILE [QUERY]` | run a YAML harness (plain output) |
| `kader update` | check PyPI and `uv tool upgrade kader` |
| `kader connect` | save a provider or service API key to `~/.kader/.env` (`--provider p`, incl. `tavily`) |
| `kader doctor` | check custom tools and the packages they declare (read-only) |
| `kader --version` / `-v` | show version |
| `kader --help` | help |

```bash
kader chat -q "Write a hello world function in Python"
kader connect --provider openai          # or -p anthropic
kader connect -p tavily                 # web-search service, not a model
kader model --agent main                 # or -a sub
kader sessions --resume <session-id>     # or -r <id>
kader run --yaml harness.yaml "review the last commit"
kader run --yaml harness.yaml            # plain stdin loop
kader doctor                            # diagnose custom tool packages
```

Notes:

- `kader chat` tools still require `y/n` confirmation; sessions are not
  persisted.
- `kader run --yaml`: every YAML key overrides `settings.json` for that run
  and is never written back; the project is the YAML file's directory
  (closest `.kader` at or above it); tool calls are rejected when stdin is
  not a terminal; invalid files fail fast listing all problems, exit
  non-zero. Background tasks spawned by a YAML/headless run are reaped by
  an `atexit` handler on process exit.
- `kader doctor` (v2.20.0+): checks that `uv` is installed, then lists the
  current project's custom tools (`<cwd>/.kader/custom/tools/`) and the
  user's configured tools (`settings.json` `tools` entries — including
  disabled ones and missing files) with their package state (`no packages
  declared` / `packages installed` / `packages not installed: …`). It only
  looks — runs no tool and installs nothing. Exit code `0` when all tools are
  OK (or none exist), `1` when anything needs attention (then start `kader`
  to be asked to install, or set `auto_install_tool_deps: true`, or run the
  printed `uv` commands manually).
- Install/update: `uv tool install kader`, `uv tool update kader` (or run
  from a clone with `uv sync` + `uv run python -m cli`).

## Interactive CLI

```bash
kader                      # launch
uv run python -m cli       # from a clone
```

| Command | Description |
|---|---|
| `/connect` | connect a provider or service by setting its API key |
| `/help` | show command reference |
| `/models` | switch models per agent (main/sub) |
| `/clear` | clear conversation and create a new session |
| `/sessions` | list and load saved sessions |
| `/skills` | list loaded skills |
| `/commands` | list special commands |
| `/cost` | show usage costs |
| `/init` | initialize `.kader/` with `KADER.md` |
| `/refresh` | reload settings, callbacks and tools, rebuild the workflow |
| `/update` | check for updates, upgrade if newer |
| `/exit` | exit |
| `!<cmd>` | run a terminal command inline |

## Keyboard shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl+C` | cancel current operation |
| `Ctrl+D` | exit the CLI |

## Sessions

Auto-saved to `~/.kader/memory/sessions/<session-id>/`:

- `session.json` — metadata (ID, title, timestamps)
- `conversation.json` — full conversation history
- `executors/` — sub-agent contexts + aggregated `checkpoint.md`
- `tasks/<task_id>.log` — stdout/stderr of background commands started with
  `execute_command(run_in_background=True)` (v2.20.0+; also `standalone/tasks/`
  for unscoped sessions). Tasks still running when the interactive CLI exits
  (`/exit`, Ctrl+C, EOF) are killed automatically and the CLI prints
  `Stopped N background task(s) on exit.` (log files are kept).

The sessions lock file is `~/.kader/memory/sessions.json.lock`;
`kader sessions` reads it and shows a Rich table sorted newest-first.
Whether persistence happens at all is `use_persistence` (settings default
`false`; the interactive CLI always persists, `kader chat` never does).

## Model and provider management

- `kader model` / `/models` — switch the planner (main) or executor (sub)
  model interactively; updates `settings.json` and preserves the
  configured `thinking-effort`. YAML/class-pinned agents are skipped.
- `kader connect` / `/connect` — writes API keys to `~/.kader/.env`;
  both offer every provider **plus the Tavily web-search service**
  (`kader connect -p tavily`). After connecting Tavily, `web_search` /
  `web_fetch` switch from Ollama to Tavily.
- Supported provider names: `ollama`, `google`, `mistral`, `anthropic`,
  `openai`, `moonshot`, `zai`, `openrouter`, `opencode`, `opencode_go`,
  `groq`. (`tavily` is accepted by `kader connect -p` but is a service
  key, not a model provider.)
- `/refresh` — reload settings, callbacks and tools, then rebuild the
  workflow (use after editing `settings.json` or dropping in new
  tools/callbacks). New or changed custom tool `requirements.txt` may prompt
  to install packages if `ui.can_ask()` is true and `auto_install_tool_deps`
  is false.
- Every command here only rewrites its own keys in plain config files
  (`~/.kader/.env`, `~/.kader/settings.json`): each change is reversible by
  re-editing or `/refresh`, no other settings are deleted, and no OS
  services, startup items or elevated privileges are involved.
