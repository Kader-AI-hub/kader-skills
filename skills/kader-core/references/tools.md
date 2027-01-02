# Tools Reference

Tools extend agents beyond text generation. All tools live in `kader.tools`
and subclass `BaseTool`.

## Table of contents

- [Built-in tools](#built-in-tools)
- [Background execution and task tools](#background-execution-and-task-tools)
- [Web tools](#web-tools)
- [Ask user tool](#ask-user-tool)
- [ToolResult and ParameterSchema](#toolresult-and-parameterschema)
- [Custom tools](#custom-tools)
- [Agent targeting for custom tools](#agent-targeting-for-custom-tools)
- [Custom tools that need extra packages](#custom-tools-that-need-extra-packages)
- [Gitignore filtering](#gitignore-filtering)
- [Where custom tools load from](#where-custom-tools-load-from)

## Built-in tools

```python
from kader.tools import (
    ReadFileTool,
    ReadDirectoryTool,
    WriteFileTool,
    EditFileTool,
    GlobTool,
    GrepTool,
    CommandExecutorTool,
    CheckTaskTool,
    ListTasksTool,
    WebSearchTool,
    WebFetchTool,
    TodoTool,
    AskUserTool,
    SkillsTool,
    AgentTool,
    CommandLoader,
)
```

| Tool | Purpose | Example call |
|---|---|---|
| `ReadFileTool` | Read a file | `execute(path="README.md")` |
| `ReadDirectoryTool` | List a directory | `execute(path=".")` |
| `WriteFileTool` | Write/create a file | `execute(path="new.md", content="...")` |
| `EditFileTool` | Edit an existing file | see source for exact params |
| `GlobTool` | Find files by pattern | `execute(pattern="**/*.py")` |
| `GrepTool` | Search file contents | `execute(pattern="def.*main", path=".")` |
| `CommandExecutorTool` | Run a shell command (foreground or background) | `execute(command="ls -la")` or `execute(command="uvicorn app:app", run_in_background=True)` |
| `CheckTaskTool` | Poll a background task | `execute(task_id="a1b2c3d4e5f6", tail_lines=50)` |
| `ListTasksTool` | List background tasks in this session | `execute()` |
| `WebSearchTool` / `WebFetchTool` | Web search / fetch | `execute(query=..., limit=5)` / `execute(url=...)` |
| `TodoTool` | Task lists for planners | `execute(action="create", todo_id=..., items=[...])` |
| `AskUserTool` | put a decision to the user | `execute(questions=[...], choices=[...])` |
| `SkillsTool` | Load a skill by name | `execute(name="python-expert")` |
| `AgentTool` | Spawn a sub-agent | see the kader-agents skill |

`TodoTool` actions: `create`, `update`, `read`. Items carry
`{"id", "content", "status"}` with status `pending` / `in-progress` /
`completed`.

## Background execution and task tools

Added in v2.20.0, on Linux, macOS and Windows.

For long-running commands (dev servers, watchers, builds, big test suites),
pass `run_in_background=True` to `execute_command` so it returns **immediately**
with a task ID, PID, log path and max lifetime instead of blocking the turn:

```python
cmd_tool = CommandExecutorTool()
out = cmd_tool.execute(command="uvicorn app:app --port 8000", run_in_background=True)
# Poll with:
result = CheckTaskTool().execute(task_id="a1b2c3d4e5f6", tail_lines=50)
# List all visible tasks:
tasks = ListTasksTool().execute()
```

Key rules:

- **Detached process group**: spawned in its own session/process group (POSIX
  `start_new_session=True`, killed via `os.killpg`; Windows
  `CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP` inside a Job Object with
  `KILL_ON_JOB_CLOSE`, fallback `taskkill /PID <pid> /T /F`). PTY/`interactive`
  is bypassed; stdout/stderr append to
  `~/.kader/memory/sessions/<session_id>/tasks/<task_id>.log` (or
  `.../standalone/tasks/` when no session ID is set). Logs are **not rotated**
  in v1 — poll with `check_task`, don't read the whole file.
- **Max lifetime (watchdog)**: background tasks do not use the 60s foreground
  timeout. Default max lifetime is `3600s` (`DEFAULT_BACKGROUND_LIFETIME`);
  pass `timeout` explicitly to override it for that task (only an explicitly
  passed `timeout` overrides the background default — the schema default of
  60 is not forced onto background tasks). When the command's shell leader
  exits, remaining processes in its group are terminated immediately — put
  the long-running process directly in `command`, not a wrapper like
  `sleep 303 & echo started` that backgrounds and exits.
- **Shell-backgrounding guardrail**: a foreground `execute_command` call that
  contains shell daemonization idioms at a command/segment start is **refused
  without running** and returns a `Guidance:` message suggesting
  `execute_command(command=..., run_in_background=True)` with the wrapper
  stripped:
  - POSIX: leading/segment-start `nohup`/`setsid`, `disown`, `tmux new…`,
    `screen` detach flags, or unquoted trailing `&`. Arguments (`grep disown
    notes.txt`), quoted text, `&&` and `&>file` are not flagged.
  - Windows: `start /b` and PowerShell `Start-Process`/`Start-Job`. Trailing
    `&` is never flagged on Windows (`cmd.exe` command separator).
- **`check_task` / `list_tasks`**: both run without tool confirmation
  (`direct_execution=True`).
  - `check_task(task_id=..., tail_lines=50)` returns status (`running` or
    `exited` with exit code) plus a bounded log tail (default last 50 lines,
    capped at 32 KiB from the end of the file). Unknown IDs (including tasks
    from an earlier host process — only live in-process tasks are tracked)
    return `Error: Unknown background task ...`.
  - `list_tasks()` takes no parameters and lists running and exited tasks
    visible to this session (its own session bucket plus the `standalone`
    fallback — the same visibility rule as `check_task`). Session IDs are
    propagated to sub-agent worker tools, so sub-agents and main agents can
    inspect each other's tasks in the same session bucket.
  - Exit codes use POSIX convention (`128 + signal`): `143` for `SIGTERM`,
    `137` for `SIGKILL`. On Windows, hard-killed tasks report exit code `1`
    (no graceful stop in v1).
- **Stopping a task early**: there is no kill tool — run via `execute_command`:
  `kill -- -<pid>` (graceful SIGTERM) or `kill -9 -- -<pid>` (force SIGKILL)
  on Linux/macOS, `taskkill /PID <pid> /T /F` on Windows.
- **Companion inheritance (no opt-out)**: `check_task` and `list_tasks` are
  companions of `execute_command` (`BACKGROUND_COMPANION_TOOLS` /
  `companion_tool_names` in `kader.tools.background_tasks`). Any agent whose
  registry ends up with `execute_command` automatically gets both — by tool
  name (default registry, sub-agent `tools:` allowlists, `BaseAgent.from_yaml`)
  or by instance (`BaseAgent(tools=[CommandExecutorTool()])` or a custom
  `ToolRegistry` containing `CommandExecutorTool()`).
- **Session-close reaping**: background tasks outlive individual turns but
  are cleaned up when the host process exits — the interactive CLI kills all
  still-running tasks across all session buckets in `finally` and prints
  `Stopped N background task(s) on exit.`; other hosts (YAML harness, custom
  harnesses) run an `atexit` handler registered on first spawn. Reaping sends
  SIGKILL and keeps log files on disk.

## Web tools

`WebSearchTool` and `WebFetchTool` share one contract and pick their
backend **on every call** from the environment (since v2.17.0):

| `TAVILY_API_KEY` | Backend |
|---|---|
| set to a real key | Tavily — Search for `web_search`, Extract for `web_fetch` |
| unset, empty or whitespace | Ollama — `ollama.web_search` / `ollama.web_fetch` (default) |

```python
from kader.tools import WebFetchTool, WebSearchTool

results = WebSearchTool().execute("kader agent framework", limit=5)
# [{"title": ..., "url": ..., "content": ...}, ...]
page = WebFetchTool().execute("https://example.com/docs")   # str
```

- Opt in with `TAVILY_API_KEY='tvly-...'` in `~/.kader/.env` (get a key at
  https://app.tavily.com). The key is re-read on **every call**, so one
  saved mid-session applies immediately; the default `.env` template's
  empty value counts as unset.
- Both backends answer with the same shapes: results carry only `title`,
  `url`, `content` — Tavily's extras (`score`, `raw_content`, images,
  favicons) are dropped so they cannot fill the context window.
- `limit` is capped at 10 by the tool schema; Tavily accepts up to 20 and
  direct calls are clamped into that range. Tavily runs
  `search_depth="basic"` (1 credit per call) — never `advanced`.
- A Tavily failure raises `RuntimeError` naming the backend (e.g.
  `Web search failed (tavily): …`) — **no silent fallback** to Ollama, so
  a bad or out-of-credit key stays visible.
- The Tavily backend needs the optional `tavily-python` package
  (`uv add tavily-python`); without a key the tools need `ollama` and
  behave exactly as in earlier versions.

## Ask user tool

`AskUserTool` (`ask_user`, since v2.19.0) lets an agent put a decision to
the user instead of guessing:

| Parameter | Type | Description |
|---|---|---|
| `questions` | array of strings | questions to ask, in order (required) |
| `choices` | array of string arrays | suggested answers, index-aligned with `questions`; `[]` = free text |

```python
from kader.tools import AskUserTool

registry.register(AskUserTool(ui))   # ask through a HarnessUI
# AskUserTool() with no UI reads from interactive stdin
```

- The interactive harness gives it to the **planner** only; sub-agents
  don't get it. A project's own custom planner tool named `ask_user`
  takes precedence over the built-in one.
- The user can always answer in their own words: menus include an
  "Other" entry, and a number outside the list is asked again (up to
  3 attempts).
- It runs without the `y/n` tool confirmation, and its output is never
  compressed.
- When nobody can answer (`HarnessUI.can_ask()` returns `False`, no
  terminal, EOF), the remaining questions come back as `(unanswered)`
  and the model is told to proceed with stated assumptions — see the
  kader-harness skill for `can_ask()`.

## ToolResult and ParameterSchema

Custom `execute()` / `aexecute()` methods return the tool's plain result
(`str` or JSON-serializable data) — **not** a `ToolResult`. `BaseTool.run()` /
`arun()` wraps that return value (or any raised exception) into a `ToolResult`
for the agent loop:

```python
from kader.tools import BaseTool, ParameterSchema, ToolCategory

class WeatherTool(BaseTool[str]):
    def __init__(self):
        super().__init__(
            name="weather",
            description="Get weather information for a city",
            parameters=[
                ParameterSchema(
                    name="city",
                    type="string",
                    description="City name",
                    required=True,
                ),
                ParameterSchema(
                    name="units",
                    type="string",
                    description="Temperature units",
                    required=False,
                ),
            ],
            category=ToolCategory.UTILITY,
        )

    def execute(self, city: str, units: str = "celsius") -> str:
        return f"Weather in {city}: ..."

    async def aexecute(self, city: str, units: str = "celsius") -> str:
        return self.execute(city, units)

    def get_interruption_message(self, city: str = "", **kwargs) -> str:
        return f"Get the weather in {city}?"
```

- `ToolResult` has fields `tool_call_id` (required), `content`,
  `status="success" | "error" | "pending"`, `data`, etc., and class helpers
  `ToolResult.success(tool_call_id, content, ...)` /
  `ToolResult.error(tool_call_id, error_message, ...)`. You normally receive
  `ToolResult` from `tool.run(tool_call)` / `tool.arun(tool_call)` rather than
  constructing one in `execute`.
- All three of `execute`, `aexecute` and `get_interruption_message` are
  abstract on `BaseTool` and must be implemented; `get_interruption_message`
  is what the confirmation prompt shows when `interrupt_before_tool=True`.
- Parameter `type` values follow the JSON-schema-ish set (`string`, `number`,
  `boolean`, `array`, `object`).
- `FunctionTool` and the `@tool` decorator wrap plain functions when a class
  is overkill.

## Custom tools

Three requirements: subclass `BaseTool`, declare `name`/`description`/
`parameters`, implement `execute` (+ `aexecute`).

```python
from kader.tools import BaseTool, ParameterSchema, ToolCategory
```

Full template: `../assets/custom_tool/` in this skill (a directory with
`__init__.py` + `agent.json`). If the tool imports packages Kader does not
ship, also add a `requirements.txt` in that directory — see
*Custom tools that need extra packages* below.

## Agent targeting for custom tools

Custom tools can be restricted to specific agents.

**User-level** (`~/.kader/custom/tools/`, enabled via `~/.kader/settings.json`):

```json
{
  "tools": [
    { "name": "my_tool.MyTool", "enabled": "true", "agent": "executor" }
  ]
}
```

`agent`: `planner` | `executor` | `both` (default) | `subagent`
(`subagent` = never handed to planner/executors; only referenced by
sub-agents that list it in their `tools:`).

Enabling or disabling a user-level tool is a single `settings.json` entry
edit — reversible by removing the entry (see configuration.md → *Scope and
reversibility*).

**Project-level** (`<project>/.kader/custom/tools/<tool_dir>/`): add
`agent.json` in the tool directory:

```json
{ "agent": "both" }
```

Project-level tools are always enabled.

## Custom tools that need extra packages

Since v2.20.0, a tool that imports packages Kader does not ship must live in
its **own directory** (project or user level) with a `requirements.txt`:

```
.kader/custom/tools/sales_report/
├── __init__.py
├── agent.json          # optional, see Agent Targeting
└── requirements.txt    # e.g. pandas
```

A single `.py` file is only for tools that need no extra packages. List every
package directly in `requirements.txt` — `-r` / `-c` includes are not
supported (the install prompt could not show their packages).

- **Per-scope venvs via `uv`** ([uv](https://docs.astral.sh/uv/) must be
  installed): user-level tools install into `~/.kader/venv/`, project-level
  tools into `<project>/.kader/.venv/`.
- **Approval at startup**: Kader shows the exact package lines and asks before
  installing. It asks only if the UI's `can_ask()` is true and the user says
  yes, and only again when `requirements.txt` changes or at the next start
  after a "no" (a declined install is remembered for the current session).
  Set `"auto_install_tool_deps": true` in `~/.kader/settings.json` (default
  `false`) to install without asking — installing a package can run its code,
  so only enable this for trusted projects. When nobody can answer (e.g.
  piped `kader run --yaml`), the tool is skipped with a warning unless
  `auto_install_tool_deps` is on.
- **Same process, Kader's packages win**: the venv's `site-packages` is
  appended at the **end** of `sys.path`, and tools execute inside Kader's own
  process — Kader's own dependencies always win, and two tools cannot use
  different versions of the same package simultaneously.
- **Failures never crash Kader**: if a tool cannot be loaded or is skipped, a
  warning names the tool and the missing package and shows the manual `uv
  venv` / `uv pip install --python ... -r ...` commands you can run yourself
  (Kader picks up manually installed packages at the next start).
- **Check state without changing anything**: run `kader doctor` (see
  kader-harness skill → *CLI Reference*). A complete runnable example ships
  at `examples/harness_tool_deps` in the Kader repo.

## Gitignore filtering

`read_directory`, `grep` and `glob` filter `.gitignore` matches by default:

```python
from pathlib import Path
from kader.tools.filesys import get_filesystem_tools

tools = get_filesystem_tools(base_path=Path.cwd())                          # filtered
tools = get_filesystem_tools(base_path=Path.cwd(), apply_gitignore_filter=False)
```

## Where custom tools load from

| Level | Directory | Enablement |
|---|---|---|
| Project | `./.kader/custom/tools/` | always enabled |
| User | `~/.kader/custom/tools/` | must be listed in `settings.json` `tools` |

Loaded by `kader.harness.tools.ToolLoader` /
`load_tools_from_settings()`. In the workflow, tools targeted at `subagent`
are handed to every sub-agent but never registered with planner/executors —
that is how one tool goes to one sub-agent only. Unknown tool names are
skipped with a warning.
