# kader-skills

Skill pack for the [Kader](https://github.com/Kader-AI-hub/kader) agent
framework — three skills that teach an AI agent Kader's API on demand,
sourced from the official docs (https://kader-ai-hub.github.io/kader/) and
verified against the source.

## Skills

| Skill | Covers |
|---|---|
| [`skills/kader-core`](skills/kader-core/SKILL.md) | providers, tool system, memory/sessions, callbacks, configuration (`~/.kader`, settings.json, env keys, agent YAML) |
| [`skills/kader-agents`](skills/kader-agents/SKILL.md) | BaseAgent/ReAct/Planning, Planner-Executor workflow, YAML sub-agents, special commands, the skills system |
| [`skills/kader-harness`](skills/kader-harness/SKILL.md) | BaseHarness, HarnessUI protocol, project `.kader` discovery, YAML harnesses, CLI reference |

Each skill follows the progressive-disclosure anatomy: lean `SKILL.md` +
`references/` (deep dives) + `scripts/` (runnable helpers) + `assets/`
(copy-ready templates).

## Install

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

```bash
python /path/to/skill-creator/scripts/quick_validate.py skills/kader-core
python skills/kader-harness/scripts/validate_harness.py your-harness.yaml
python skills/kader-core/scripts/check_setup.py
```

## Source of truth

- Docs: `kader/docs/` in the reference clone → published at
  https://kader-ai-hub.github.io/kader/
- READMEs: `kader/README.md`, `kader/harness/README.md`, …
- Code: `kader/**/*.py` wins whenever docs drift (pack targets Kader v2.16.x)
