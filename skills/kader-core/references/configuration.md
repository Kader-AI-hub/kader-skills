# Configuration Reference

Kader configures through environment variables, `~/.kader/` files and YAML
agent files.

## Table of contents

- [The ~/.kader directory](#the-kader-directory)
- [Environment variables](#environment-variables)
- [settings.json](#settingsjson)
- [Scope and reversibility](#scope-and-reversibility)
- [YAML agent configuration](#yaml-agent-configuration)
- [Provider blocks in YAML](#provider-blocks-in-yaml)

## The ~/.kader directory

Created automatically on first import of `kader`:

```
~/.kader/
├── .env                   # Environment variables (API keys)
├── settings.json          # User preferences (models, tools, subagents...)
├── memory/                # Memory and session storage
│   └── sessions/          # Saved conversation sessions
├── skills/                # User-level skills
├── commands/              # User-level special commands
├── subagents/             # User-level sub-agents
├── custom/
│   ├── callbacks/         # User-level callbacks
│   └── tools/             # User-level custom tools
├── venv/                  # Packages of user-level custom tools (v2.20.0+)
└── KADER.md               # Agent instructions file
```

Override the location with `KADER_DIR`.

Project-level equivalents live in `<project>/.kader/` (subagents, skills,
commands, custom tools/callbacks) — project content is always enabled;
user-level content must be enabled in `settings.json`.

## Environment variables

| Variable | Purpose | Required |
|---|---|---|
| `KADER_DIR` | config directory (default `~/.kader`) | no |
| `OLLAMA_API_KEY` | Ollama Cloud | for cloud models |
| `GEMINI_API_KEY` | Google Gemini | for Google provider |
| `MISTRAL_API_KEY` | Mistral | for Mistral |
| `ANTHROPIC_API_KEY` | Anthropic Claude | for Anthropic |
| `OPENAI_API_KEY` | OpenAI | for OpenAI |
| `MOONSHOT_API_KEY` | Moonshot (Kimi) | for Moonshot |
| `ZAI_API_KEY` | Z.ai (GLM) | for Z.ai |
| `OPENROUTER_API_KEY` | OpenRouter | for OpenRouter |
| `OPENCODE_API_KEY` | OpenCode | for OpenCode |
| `OPENCODE_GO_API_KEY` | OpenCode Go (subscription) | for OpenCode Go |
| `GROQ_API_KEY` | Groq | for Groq |
| `TAVILY_API_KEY` | Tavily — switches the `web_search`/`web_fetch` backend (https://app.tavily.com) | no — web tools use Ollama when unset |

Set keys interactively with `/connect` (CLI) or `kader connect`, or edit
`~/.kader/.env` directly. Both menus offer every provider **plus the
Tavily web-search service** (`kader connect -p tavily`) — after connecting
Tavily, `web_search` / `web_fetch` use Tavily instead of Ollama (empty
value counts as unset; see tools.md → *Web tools*).
`<PROVIDER>_BASE_URL` overrides endpoints for OpenAI-compatible
providers.

Credential handling rules — keys stay out of the agent's context:

- Reference keys **by variable name only**. Never write a key value into a
  prompt, generated output, settings file, YAML config, or source code —
  providers resolve keys from the environment (`~/.kader/.env`) when no
  `api_key` argument is passed.
- Never echo, print, log, or paste key values into the conversation; tools
  and scripts report only whether each key is **set or unset** (see
  `scripts/check_setup.py`).
- Keep `~/.kader/.env` out of version control; commit `.env` files never.
- `~/.kader/.env` is owner-only (`0600`) inside a `0700` `~/.kader`;
  permissions are tightened automatically at every startup (since
  v2.19.0), so keys are never readable by other accounts on a shared
  machine.
- Rotating a key = replace the value in `~/.kader/.env` (or `/connect`),
  not pasting it anywhere else.

## settings.json

`~/.kader/settings.json`, created on first run; managed by
`kader.harness.settings.KaderSettings`:

```json
{
  "main-agent": {"provider": "ollama", "model": "glm-5:cloud"},
  "sub-agent": {"provider": "ollama", "model": "glm-5:cloud"},
  "auto-update": false,
  "callbacks": [],
  "tools": [],
  "subagents": [],
  "use_persistence": false,
  "interrupt_before_tool": true,
  "max_turns": 10,
  "max_tool_calls": 50,
  "auto_install_tool_deps": false
}
```

| Field | Description | Default |
|---|---|---|
| `main-agent` | Planner block: `provider`, `model`, `thinking-effort` | `ollama` / `glm-5:cloud` |
| `sub-agent` | Executor block: same shape | `ollama` / `glm-5:cloud` |
| `auto-update` | upgrade on startup (`uv tool upgrade kader`) | `false` |
| `callbacks` | user-level callbacks to enable | `[]` |
| `tools` | user-level custom tools to enable | `[]` |
| `subagents` | user-level subagents to enable | `[]` |
| `use_persistence` | default for harnesses that don't set it in code | `false` |
| `interrupt_before_tool` | default for harnesses that don't set it in code | `true` |
| `max_turns` | LLM iterations allowed in an agent's tool loop before the run is closed with a summary (when a harness or sub-agent does not set it) | `10` |
| `max_tool_calls` | tool calls one agent run may execute before it is closed with a summary (same rule) | `50` |
| `auto_install_tool_deps` | install packages declared in custom tools' `requirements.txt` without asking (installing runs package code — only enable for trusted tools) | `false` |

Both budgets (`max_turns`, `max_tool_calls`) must be positive integers; a
bad value is ignored with a warning and the default is kept (never a silently
removed limit). Precedence, highest first: sub-agent YAML value (that
sub-agent only) → harness YAML / harness class attribute (planner and all
sub-agents) → this `settings.json` value → `10` / `50`. See the kader-agents
skill → *Turn limits and exhaustion*. For `auto_install_tool_deps` and tool
`requirements.txt`, see tools.md → *Custom tools that need extra packages*.

Thinking effort values: `none` · `minimal` · `low` · `medium` · `high` ·
`xhigh` · `max`. Unsupported levels clamp to the nearest supported one (with
a warning); omitting the key uses the model's own default.

Entry shapes for the three lists:

```json
{
  "callbacks": [{"name": "my_callback", "enabled": "true"}],
  "tools":     [{"name": "my_tool", "enabled": "true", "agent": "executor"}],
  "subagents": [{"name": "code-reviewer", "enabled": "false"}]
}
```

- `name`: for callbacks/tools, the file stem in `~/.kader/custom/...` (or
  `module.ClassName` for tools); for subagents, the YAML name/file stem.
- `enabled`: `"true"` / `"false"` (strings). Unlisted entries are skipped.
- `agent` (tools only): `planner` | `executor` | `both` | `subagent`.

Legacy flat keys (`main-agent-provider`, `main-agent-model`,
`sub-agent-provider`, `sub-agent-model`) are still read with a warning and
migrated to blocks on first start.

Harness overrides: a harness class or harness YAML may pin `use_persistence`,
`interrupt_before_tool`, `max_turns`, `max_tool_calls` and the agent blocks —
programmatic values win over settings and are never written back (see
kader-harness skill).

## Scope and reversibility

Every operation in this section works on two plain-text files the user owns:
`~/.kader/settings.json` and `~/.kader/.env`.

- Each documented change — enabling a callback or tool in `settings.json`,
  writing an API key with `/connect` or `kader connect`, switching a model —
  rewrites **only its own entry**; unrelated settings are never deleted.
  Undo is simply re-editing, removing the entry, or restoring the file;
  `kader init` recreates sane defaults from scratch.
- These are ordinary personal configuration files: no OS services, startup
  items, system-wide settings or elevated privileges are involved at any
  point, and no change causes irreversible loss of operational state —
  Kader re-reads them on start-up or `/refresh`.

## YAML agent configuration

`BaseAgent` loads from YAML:

```yaml
# agent.yaml
name: ConfiguredAgent
system_prompt: "You are configured via YAML."
tools:
  - read_file
  - write_file
provider:
  provider: ollama
  model: llama3.2
persistence: true
retry_attempts: 3
interrupt_before_tool: true
```

```python
agent = BaseAgent.from_yaml("agent.yaml")
```

## Provider blocks in YAML

```yaml
# Ollama local
provider: {provider: ollama, model: llama3.2, base_url: "http://localhost:11434", timeout: 120}

# Ollama Cloud
provider: {provider: ollama, model: minimax-m2.5, base_url: "https://ollama.com"}

# Google
provider: {provider: google, model: gemini-2.0-flash, temperature: 0.7, max_tokens: 2048}

# Anthropic
provider: {provider: anthropic, model: claude-3-5-sonnet-20241022, temperature: 0.7}

# OpenAI-compatible (API key resolves from OPENAI_API_KEY in ~/.kader/.env)
provider: {provider: openai, model: gpt-4o, base_url: "https://api.openai.com/v1"}
```
