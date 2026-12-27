# Tools Reference

Tools extend agents beyond text generation. All tools live in `kader.tools`
and subclass `BaseTool`.

## Table of contents

- [Built-in tools](#built-in-tools)
- [Web tools](#web-tools)
- [Ask user tool](#ask-user-tool)
- [ToolResult and ParameterSchema](#toolresult-and-parameterschema)
- [Custom tools](#custom-tools)
- [Agent targeting for custom tools](#agent-targeting-for-custom-tools)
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
| `CommandExecutorTool` | Run a shell command | `execute(command="ls -la")` |
| `WebSearchTool` / `WebFetchTool` | Web search / fetch | `execute(query=..., limit=5)` / `execute(url=...)` |
| `TodoTool` | Task lists for planners | `execute(action="create", todo_id=..., items=[...])` |
| `AskUserTool` | put a decision to the user | `execute(questions=[...], choices=[...])` |
| `SkillsTool` | Load a skill by name | `execute(name="python-expert")` |
| `AgentTool` | Spawn a sub-agent | see the kader-agents skill |

`TodoTool` actions: `create`, `update`, `read`. Items carry
`{"id", "content", "status"}` with status `pending` / `in-progress` /
`completed`.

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
`__init__.py` + `agent.json`).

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
