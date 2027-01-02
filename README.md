# kader-skills

[![skills.sh](https://skills.sh/b/Kader-AI-hub/kader-skills)](https://skills.sh/Kader-AI-hub/kader-skills)
[![validate](https://github.com/Kader-AI-hub/kader-skills/actions/workflows/validate.yml/badge.svg)](https://github.com/Kader-AI-hub/kader-skills/actions/workflows/validate.yml)

Skill pack for the [Kader](https://github.com/Kader-AI-hub/kader) agent
framework — three skills that teach an AI agent Kader's API on demand,
sourced from the official docs (https://kader-ai-hub.github.io/kader/) and
verified against the source.

Also on [skills.sh as a pack](https://skills.sh/p/RFgH14EPtC85x1LC).

## Skills

| Skill | Covers |
|---|---|
| [`skills/kader-core`](skills/kader-core/SKILL.md) | providers, tool system (incl. background tasks & tool `requirements.txt`), memory/sessions, callbacks, configuration (`~/.kader`, settings.json, env keys, agent YAML) |
| [`skills/kader-agents`](skills/kader-agents/SKILL.md) | BaseAgent/ReAct/Planning (incl. `max_turns` / `max_tool_calls` limits), Planner-Executor workflow, YAML sub-agents, special commands, the skills system |
| [`skills/kader-harness`](skills/kader-harness/SKILL.md) | BaseHarness (incl. budget precedence), HarnessUI protocol, project `.kader` discovery, YAML harnesses, tool dependency installs, CLI reference (incl. `kader doctor`) |

Each skill follows the progressive-disclosure anatomy: lean `SKILL.md` +
`references/` (deep dives) + `scripts/` (runnable helpers) + `assets/`
(copy-ready templates).

## Install

All three skills in one command (via the
[skills.sh pack](https://skills.sh/p/RFgH14EPtC85x1LC)):

```bash
npx skills add https://skills.sh/p/RFgH14EPtC85x1LC
```

Or install individual skills straight from this repo:

```bash
npx skills add Kader-AI-hub/kader-skills --skill kader-core   # or --skill kader-agents / kader-harness
npx skills add Kader-AI-hub/kader-skills                      # all three, no pack needed
```

Both install into `./.agents/skills/`, a directory Kader discovers
automatically — verify with `/skills` inside the CLI, or:

```bash
npx skills list        # what's installed
npx skills find kader  # search the skills.sh catalog
npx skills update      # pull latest versions
```

### Manual copy

Copy the skills into any Kader-discovered directory (priority order):

```bash
# project-level (this repo, always enabled)
mkdir -p .kader && cp -r skills/* .kader/skills/

# or user-level
mkdir -p ~/.kader/skills && cp -r skills/* ~/.kader/skills/

# or cross-harness (.agents works with Kader and other tools)
mkdir -p .agents/skills && cp -r skills/* .agents/skills/
```

Verify inside Kader: `/skills`, or in Python:

```python
from kader.tools import SkillLoader
[s.name for s in SkillLoader().list_skills()]
```

Packaged `.skill` zips (built with `package_skill.py`) land in
`skills/dist/` and are gitignored — rebuild them any time.

## Validation

CI runs this on every push/PR (`.github/workflows/validate.yml`) and weekly
against the latest Kader on PyPI; run the same thing locally:

```bash
python scripts/validate_pack.py                # structural rules + asset parsing
python scripts/validate_pack.py --with-kader   # + SkillLoader load test + script runs
```

Skill-creator's own tooling (if installed):

```bash
python /path/to/skill-creator/scripts/quick_validate.py skills/kader-core
```

## Source of truth

- Docs: `kader/docs/` in the reference clone → published at
  https://kader-ai-hub.github.io/kader/
- READMEs: `kader/README.md`, `kader/harness/README.md`, …
- Code: `kader/**/*.py` wins whenever docs drift (pack targets Kader v2.20.x)
