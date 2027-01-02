#!/usr/bin/env python3
"""Scaffold a Kader sub-agent YAML file.

Generates a valid subagent definition for `./.kader/subagents/` (project,
always enabled) or `~/.kader/subagents/` (user-level, gated by
settings.json).

Usage:
    python scaffold_subagent.py NAME --objective "..." [--prompt "..."]
        [--tools read_file,grep,glob] [--skills skill-a,skill-b]
        [--max-turns 8] [--max-tool-calls 20]
        [--project | --user] [--force]

Examples:
    python scaffold_subagent.py code-reviewer \
        --objective "Use for code review tasks" \
        --tools read_file,read_directory,grep,glob

    python scaffold_subagent.py research-agent \
        --objective "Use for web research and fact-checking" \
        --tools web_search,web_fetch --project
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

DEFAULT_TOOLS = ["read_file", "read_directory", "grep", "glob"]

SYSTEM_PROMPT_TEMPLATE = """You are a specialized Kader sub-agent named {name}.

## Objective
{objective}

## Approach
1. Read and understand the relevant context before acting.
2. Work only within the tools you have been given.
3. Return a concise, actionable summary of what you did and found.
"""

TEMPLATE_COMMENT = """\
# Kader sub-agent definition.
# Location: .kader/subagents/ (project, always enabled)
#           ~/.kader/subagents/ (user-level, enable via settings.json)
"""


def slugify(name: str) -> str:
    """Validate/normalize to kebab-case."""
    slug = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    if not slug:
        raise argparse.ArgumentTypeError(f"cannot derive a name from {name!r}")
    return slug


def positive_int(value: str) -> int:
    try:
        ivalue = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"{value!r} is not an integer") from exc
    if ivalue < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return ivalue


def render_yaml(
    name: str,
    objective: str,
    system_prompt: str,
    tools: list[str],
    skills: list[str] | None,
    max_turns: int | None = None,
    max_tool_calls: int | None = None,
) -> str:
    def block(text: str) -> str:
        # literal block scalar: indent every line, keep trailing newline
        return "|\n" + "".join(f"  {line}\n" for line in text.rstrip("\n").splitlines())

    lines = [TEMPLATE_COMMENT, f"name: {name}", "objective: >", ]
    lines += [f"  {line}" for line in objective.strip().splitlines()]
    lines += ["system_prompt: " + block(system_prompt)]

    if tools:
        lines.append("tools:")
        lines += [f"  - {t}" for t in tools]
    else:
        lines.append("tools: []   # empty = every standard tool")

    if skills:
        lines.append("skills:")
        lines += [f"  - {s}" for s in skills]

    if max_turns is not None:
        lines.append(f"max_turns: {max_turns}")
    if max_tool_calls is not None:
        lines.append(f"max_tool_calls: {max_tool_calls}")

    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Scaffold a Kader sub-agent YAML")
    parser.add_argument("name", type=slugify, help="sub-agent name (kebab-case)")
    parser.add_argument("--objective", required=True,
                        help="when the planner should use this sub-agent")
    parser.add_argument("--prompt", default=None,
                        help="full system prompt (default: generated template)")
    parser.add_argument("--tools", default=",".join(DEFAULT_TOOLS),
                        help="comma-separated tool allowlist; '' = all standard tools")
    parser.add_argument("--skills", default="",
                        help="comma-separated skill names it may load (default: none)")
    parser.add_argument("--max-turns", type=positive_int, default=None,
                        help="optional turn budget (default: inherit harness/settings)")
    parser.add_argument("--max-tool-calls", type=positive_int, default=None,
                        help="optional tool-call budget (default: inherit harness/settings)")
    parser.add_argument("--project", action="store_true",
                        help="write to ./.kader/subagents/ (default)")
    parser.add_argument("--user", action="store_true",
                        help="write to ~/.kader/subagents/")
    parser.add_argument("--force", action="store_true",
                        help="overwrite only the generated file (never touches other files)")
    args = parser.parse_args()

    if args.project and args.user:
        parser.error("--project and --user are mutually exclusive")

    target_dir = (
        Path.home() / ".kader" / "subagents"
        if args.user
        else Path.cwd() / ".kader" / "subagents"
    )
    target = target_dir / f"{args.name.replace('-', '_')}.yaml"

    if target.exists() and not args.force:
        print(f"error: {target} already exists (use --force to overwrite)", file=sys.stderr)
        return 1

    tools = [t.strip() for t in args.tools.split(",") if t.strip()]
    skills = [s.strip() for s in args.skills.split(",") if s.strip()] or None
    prompt = args.prompt or SYSTEM_PROMPT_TEMPLATE.format(
        name=args.name, objective=args.objective
    )

    target_dir.mkdir(parents=True, exist_ok=True)
    target.write_text(
        render_yaml(
            args.name, args.objective, prompt, tools, skills,
            max_turns=args.max_turns, max_tool_calls=args.max_tool_calls,
        ),
        encoding="utf-8",
    )
    print(f"wrote {target}")
    if not args.user:
        print("project-level: always enabled (no settings.json entry needed)")
    else:
        print('user-level: enable in ~/.kader/settings.json → "subagents"')
    return 0


if __name__ == "__main__":
    sys.exit(main())
