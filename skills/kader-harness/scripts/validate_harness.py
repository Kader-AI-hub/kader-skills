#!/usr/bin/env python3
"""Validate a Kader harness YAML file without running it.

Wraps kader.harness.yaml_harness.load_harness_config, which raises
HarnessConfigError listing every problem at once (unknown key, wrong type,
unknown provider, missing file, malformed YAML).

Usage:
    python validate_harness.py path/to/harness.yaml [more.yaml ...]

Exit code 0 = all files valid, 1 = at least one invalid.
"""

from __future__ import annotations

import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1

    try:
        from kader.harness import load_harness_config
    except ImportError:
        try:
            from kader.harness.yaml_harness import load_harness_config
        except ImportError as exc:
            print(f"error: cannot import kader.harness ({exc})", file=sys.stderr)
            print("install Kader first: uv tool install kader", file=sys.stderr)
            return 1

    failures = 0
    for raw in sys.argv[1:]:
        path = Path(raw)
        try:
            config = load_harness_config(path)
        except Exception as exc:  # HarnessConfigError + import/parse issues
            failures += 1
            print(f"INVALID  {path}")
            for line in str(exc).splitlines():
                print(f"         {line}")
            continue

        print(f"OK       {path}")
        # Show the effective identity so mistakes are visible at a glance.
        name = getattr(config, "name", None) or path.stem
        main_spec = getattr(config, "main_agent", None)
        sub_spec = getattr(config, "sub_agent", None)
        if main_spec is not None:
            effort = getattr(main_spec, "thinking_effort", None)
            print(f"         planner={main_spec.provider}:{main_spec.model}"
                  + (f" effort={effort}" if effort else ""))
        if sub_spec is not None:
            effort = getattr(sub_spec, "thinking_effort", None)
            print(f"         executor={sub_spec.provider}:{sub_spec.model}"
                  + (f" effort={effort}" if effort else ""))
        print(f"         name={name}")

    if failures:
        print(f"\n{failures} of {len(sys.argv) - 1} file(s) invalid")
        return 1
    print(f"\nall {len(sys.argv) - 1} file(s) valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
