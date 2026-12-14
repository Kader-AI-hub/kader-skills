# Tools Reference

Tools extend agents beyond text generation. All tools live in `kader.tools`
and subclass `BaseTool`.

## Table of contents

- [Built-in tools](#built-in-tools)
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
| `WebSearchTool` / `WebFetchTool` | Web search / fetch | provider keys required |
| `TodoTool` | Task lists for planners | `execute(action="create", todo_id=..., items=[...])` |
| `SkillsTool` | Load a skill by name | `execute(name="python-expert")` |
| `AgentTool` | Spawn a sub-agent | see the kader-agents skill |

`TodoTool` actions: `create`, `update`, `read`. Items carry
`{"id", "content", "status"}` with status `pending` / `in-progress` /
`completed`.

## ToolResult and ParameterSchema

```python
from kader.tools import BaseTool, ParameterSchema, ToolResult, ToolCategory

class WeatherTool(BaseTool):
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

    def execute(self, city: str, units: str = "celsius") -> ToolResult:
        return ToolResult(status="success", content=f"Weather in {city}: ...")

    async def aexecute(self, **kwargs):
        return self.execute(**kwargs)

    def get_interruption_message(self, **kwargs) -> str:
        return f"execute weather: {kwargs.get('city')}"
```

- `ToolResult(content=..., status="success" | "error", data=None)`; class
  helpers `ToolResult.success(...)` exist too.
- Provide both `execute` and `aexecute`; `get_interruption_message` is what
  the confirmation prompt shows when `interrupt_before_tool=True`.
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
