#!/usr/bin/env python3
"""Check that a Kader environment is ready for development.

Verifies (without printing any secret values):
  1. Python version
  2. that `kader` imports and its version
  3. which LLM providers the factory knows
  4. which provider API keys are set in the environment / ~/.kader/.env
  5. that ~/.kader exists (config, memory, skills dirs)

Usage:
    python check_setup.py

Exit code 0 = environment usable (at least one provider key or local
Ollama), 1 = something actionable is missing.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

API_KEY_VARS = [
    "OLLAMA_API_KEY",
    "GEMINI_API_KEY",
    "MISTRAL_API_KEY",
    "ANTHROPIC_API_KEY",
    "OPENAI_API_KEY",
    "MOONSHOT_API_KEY",
    "ZAI_API_KEY",
    "OPENROUTER_API_KEY",
    "OPENCODE_API_KEY",
    "OPENCODE_GO_API_KEY",
    "GROQ_API_KEY",
]


def load_env_file(path: Path) -> dict[str, str]:
    """Parse KEY=VALUE lines from a .env file (no external deps)."""
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip().strip("\"'")
    return values


def main() -> int:
    problems: list[str] = []

    # 1. Python
    py = sys.version_info
    print(f"Python: {py.major}.{py.minor}.{py.micro}")
    if py < (3, 11):
        problems.append("Kader requires Python 3.11+")

    # 2. kader import
    try:
        import kader

        print(f"kader: import OK (module __version__={kader.__version__})")
    except ImportError as exc:
        print(f"kader: NOT importable ({exc})")
        problems.append("Install Kader: `uv tool install kader` or `uv sync` in a clone")
        _report_keys({})
        return 1

    # 3. providers known to the factory
    try:
        from kader.providers import LLMProviderFactory

        names = sorted(LLMProviderFactory.PROVIDERS)
        print(f"providers: {', '.join(names)}")
    except Exception as exc:  # noqa: BLE001 - report any factory problem
        print(f"providers: FAILED to list ({exc})")
        problems.append("LLMProviderFactory could not be loaded")

    # 4. API keys (presence only, never values)
    env_file_values = load_env_file(Path.home() / ".kader" / ".env")
    _report_keys(env_file_values)

    # 5. ~/.kader layout
    kader_dir = Path.home() / ".kader"
    if kader_dir.is_dir():
        print(f"config dir: {kader_dir} (present)")
        for sub in ("skills", "commands", "subagents", "memory"):
            print(f"  - {sub}/: {'yes' if (kader_dir / sub).is_dir() else 'no'}")
    else:
        print(f"config dir: {kader_dir} (missing — created on first kader import)")

    if problems:
        print("\nProblems:")
        for p in problems:
            print(f"  ! {p}")
        return 1

    print("\nEnvironment looks usable.")
    return 0


def _report_keys(env_file_values: dict[str, str]) -> None:
    print("api keys (set / unset only):")
    for var in API_KEY_VARS:
        in_env = bool(os.environ.get(var))
        in_file = var in env_file_values
        state = "set" if (in_env or in_file) else "unset"
        where = "env" if in_env else (".env" if in_file else "-")
        print(f"  - {var}: {state} ({where})")

    # Web tools backend — value-based, matching kader.tools.web: the .env
    # template ships TAVILY_API_KEY='' and an empty value means Ollama.
    tavily = (os.environ.get("TAVILY_API_KEY") or "").strip() or env_file_values.get(
        "TAVILY_API_KEY", ""
    ).strip()
    backend = "Tavily" if tavily else "Ollama (default)"
    note = "TAVILY_API_KEY set" if tavily else "TAVILY_API_KEY unset"
    print(f"  web backend: {backend} ({note})")


if __name__ == "__main__":
    sys.exit(main())
