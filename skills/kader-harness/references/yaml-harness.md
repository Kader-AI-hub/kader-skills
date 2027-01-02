# YAML Harness Reference

The same harness can be described in a YAML file instead of Python and run
with plain-text output (no Rich, no prompt_toolkit, no menus).

## Table of contents

- [Running](#running)
- [Schema](#schema)
- [Precedence and pinning](#precedence-and-pinning)
- [Validation](#validation)
- [PlainUI behavior](#plainui-behavior)
- [Programmatic API](#programmatic-api)

## Running

```bash
kader run --yaml harness.yaml "fix the tests"   # one-shot query
kader run --yaml harness.yaml                   # plain stdin loop
```

## Schema

```yaml
name: reviewer                      # defaults to the file stem
use_persistence: false              # omitted keys fall back to settings.json
interrupt_before_tool: true
max_turns: 12                       # turn budget: harness YAML wins over settings.json
max_tool_calls: 40                  # tool calls one agent run may execute
use_default_executor: true          # false = only your own sub-agents
executor_names: [executor]          # optional (currently not used)
memory_dir: ~/.kader/memory         # optional, ~ expanded
valid_agent_ids: [reviewer]         # optional, defaults to name + name_planner

# One block per agent: provider, model and thinking effort together
main_agent:
  provider: google
  model: gemini-4-neon
  thinking_effort: medium           # optional: none|minimal|low|medium|high|xhigh|max
sub_agent:                          # optional
  provider: ollama
  model: glm-5:cloud
  thinking_effort: low
```

Complete allowed-key list from `kader.harness.yaml_harness.ALLOWED_KEYS`:

```
name, executor_names, memory_dir, valid_agent_ids, use_persistence,
interrupt_before_tool, max_turns, max_tool_calls, use_default_executor,
main_agent, sub_agent, main_agent_provider, main_agent_model,
sub_agent_provider, sub_agent_model
```

- Boolean keys: `use_persistence`, `interrupt_before_tool`,
  `use_default_executor`.
- Int keys: `max_turns`, `max_tool_calls` — must be a positive integer
  (bool/float/strings rejected with `HarnessConfigError`).
- String keys: `name`, `memory_dir`. List keys: `executor_names`,
  `valid_agent_ids`.
- Agent-block sub-keys: `provider`, `model`, `thinking_effort`.
- Legacy flat keys (`main_agent_provider`, `main_agent_model`,
  `sub_agent_provider`, `sub_agent_model`) are still accepted (deprecated);
  a declared block wins over them.

## Precedence and pinning

Every key is a programmatic override: the YAML wins over
`~/.kader/settings.json` and is **never written back** there. Keys you leave
out keep their settings value (and therefore stay changeable with `/models`,
which skips YAML-pinned agents). A block may declare only `thinking_effort` —
the model then still comes from `settings.json`.

`max_turns` and `max_tool_calls` declared here are the budgets for the
planner and for every sub-agent; a sub-agent's own YAML then wins for that
sub-agent only.

## Validation

`load_harness_config(path)` validates strictly and raises
`HarnessConfigError` listing **every** problem at once — unknown key, wrong
type, unknown provider, missing file, malformed YAML. `kader run` prints the
message and exits non-zero.

```python
from kader.harness import build_yaml_harness, run_yaml_harness

harness = build_yaml_harness("harness.yaml")            # validates + builds
asyncio.run(run_yaml_harness("harness.yaml", "fix the tests"))
```

Lint a file without running it:

```bash
python scripts/validate_harness.py path/to/harness.yaml   # from this skill
```

## PlainUI behavior

`PlainUI` (the runner's UI) confirms tool calls with `y/n` on stdin and
**rejects** them when stdin is not a terminal, so a piped/CI run never
executes tools unattended. `PlainUI.can_ask()` is true only when stdin is an
interactive terminal (`isatty()` and input not exhausted), so custom tools
whose `requirements.txt` packages are not yet installed are **skipped with a
warning** on non-interactive runs unless `"auto_install_tool_deps": true` is
set in `settings.json` (see base-harness → *Custom tool package installs*).
`PlainUI` also strips Rich markup when printing (escaped `\[` is kept as
`[`).

It prints `>>>`/`<<<` turns,
`-> tool`/`<- tool` lines and plain tables, plus a banner:

```
[harness] examples/harness_yaml/reviewer.yaml
[harness] project=/…/examples/harness_yaml (.kader=/…/examples/harness_yaml/.kader)
[harness] planner=google:gemini-2.5-pro executor=ollama:glm-5:cloud
[harness] persistence=False interrupt_before_tool=True
[harness] max_turns=12 max_tool_calls=40
[harness] default_executor=True
```

## Programmatic API

```python
from kader.harness import build_yaml_harness, run_yaml_harness

# build: validate + instantiate (raises HarnessConfigError on problems)
harness = build_yaml_harness("harness.yaml")

# run: one-shot or stdin loop, plain output
await run_yaml_harness("harness.yaml", "optional query")
```

A complete example config ships in this skill's `assets/harness.yaml`
(mirrors the repo's `examples/harness_yaml/reviewer.yaml`).
