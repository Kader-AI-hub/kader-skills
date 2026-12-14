#!/usr/bin/env python3
"""Validate the kader skill pack.

Default run (no kader needed):
  - skill-creator structural rules: frontmatter = name + description only,
    kebab-case name matching the directory, rich description, SKILL.md body
    <= 500 lines, references linked one level deep with TOCs when long,
    no auxiliary docs (README/CHANGELOG) inside skill folders
  - every references/*.md is linked from SKILL.md and exists
  - assets parse (YAML/JSON) and all Python (scripts + assets) compiles

With --with-kader (requires `pip install kader`):
  - SkillLoader/SkillsTool end-to-end load test
  - scripts actually run: check_setup.py, scaffold_subagent.py,
    validate_harness.py (positive AND negative case)
  - assets/custom_tool imports and executes

Usage:
  python scripts/validate_pack.py [--with-kader] [--skills-dir skills]

Exit code 0 = all checks passed, 1 = at least one failure.
"""

from __future__ import annotations

import argparse
import json
import py_compile
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
BANNED_DOCS = {"README.MD", "CHANGELOG.MD", "QUICK_REFERENCE.MD", "INSTALLATION_GUIDE.MD"}
MIN_DESCRIPTION = 80
MAX_BODY_LINES = 500
TOC_REQUIRED_OVER = 100

failures: list[str] = []
warnings: list[str] = []


def fail(msg: str) -> None:
    failures.append(msg)
    print(f"  FAIL  {msg}")


def warn(msg: str) -> None:
    warnings.append(msg)
    print(f"  warn  {msg}")


def ok(msg: str) -> None:
    print(f"  ok    {msg}")


def frontmatter(text: str) -> tuple[dict, str] | None:
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None
    try:
        import yaml

        data = yaml.safe_load(m.group(1))
    except Exception as exc:  # noqa: BLE001 - report any parse error
        return {"__error__": str(exc)}, ""
    if not isinstance(data, dict):
        return {"__error__": "frontmatter is not a mapping"}, ""
    return data, text[m.end():]


def check_structure(skill_dir: Path) -> None:
    print(f"\n== {skill_dir.name} ==")
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        fail(f"{skill_dir}: missing SKILL.md")
        return

    text = skill_md.read_text(encoding="utf-8")
    fm = frontmatter(text)
    if fm is None:
        fail(f"{skill_dir}: no frontmatter block")
        return
    data, body = fm
    if "__error__" in data:
        fail(f"{skill_dir}: frontmatter parse error: {data['__error__']}")
        return

    if set(data) != {"name", "description"}:
        fail(f"{skill_dir}: frontmatter keys {sorted(data)} != ['description', 'name']")

    name = str(data.get("name", ""))
    if name != skill_dir.name:
        fail(f"{skill_dir}: frontmatter name {name!r} != directory name")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
        fail(f"{skill_dir}: name {name!r} is not kebab-case")

    desc = str(data.get("description", ""))
    if len(desc) < MIN_DESCRIPTION:
        fail(f"{skill_dir}: description too short ({len(desc)} < {MIN_DESCRIPTION} chars)")
    else:
        ok(f"description {len(desc)} chars")
    if "NOT for" not in desc:
        warn(f"{skill_dir}: description has no NOT-for exclusion (pack convention)")

    lines = body.count("\n")
    if lines > MAX_BODY_LINES:
        fail(f"{skill_dir}: SKILL.md body {lines} lines > {MAX_BODY_LINES}")
    else:
        ok(f"body {lines} lines")

    for path in skill_dir.rglob("*"):
        if path.is_file() and path.name.upper() in BANNED_DOCS:
            fail(f"{path}: auxiliary doc inside skill folder (skill-creator rule)")

    nested = [p for p in skill_dir.rglob("references") if p.is_dir() and p.parent != skill_dir]
    if nested:
        fail(f"{skill_dir}: nested references dirs: {nested}")

    refs_dir = skill_dir / "references"
    refs = sorted(refs_dir.glob("*.md")) if refs_dir.is_dir() else []
    if not refs:
        fail(f"{skill_dir}: no references/")
    before = len(failures)
    for ref in refs:
        if ref.name not in body:
            fail(f"{skill_dir}: {ref.name} not linked from SKILL.md")
        ref_text = ref.read_text(encoding="utf-8")
        if ref_text.count("\n") > TOC_REQUIRED_OVER and "- [" not in ref_text[:2000]:
            fail(f"{ref}: {ref_text.count(chr(10))} lines but no TOC near the top")
        # links from a reference must stay one level deep (no references/ inside)
        for target in re.findall(r"\]\((references/[^)]+)\)", ref_text):
            fail(f"{ref}: deep link {target} (references must stay one level deep)")
    # every references/ link in SKILL.md must resolve
    for target in re.findall(r"\]\((references/[^)]+)\)", body):
        if not (skill_dir / target).exists():
            fail(f"{skill_dir}: SKILL.md links missing file {target}")
    if len(failures) == before:
        ok(f"{len(refs)} references, all linked")


def check_assets(skill_dir: Path) -> None:
    import yaml

    for path in sorted(skill_dir.rglob("*")):
        if not path.is_file():
            continue
        try:
            if path.suffix == ".py":
                py_compile.compile(str(path), doraise=True)
            elif path.suffix in {".yaml", ".yml"}:
                yaml.safe_load(path.read_text(encoding="utf-8"))
            elif path.suffix == ".json":
                json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            fail(f"{path}: {exc}")
    ok("assets parse, python compiles")


def run_script(args: list[str], cwd: Path | None = None, expect: int = 0) -> bool:
    proc = subprocess.run(  # noqa: S603 - fixed argv, no shell
        [sys.executable, *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=180,
    )
    label = " ".join(args[:2])
    if proc.returncode != expect:
        fail(f"script {label}: exit {proc.returncode}, expected {expect}")
        tail = (proc.stdout + proc.stderr).strip().splitlines()[-5:]
        for line in tail:
            print(f"        | {line}")
        return False
    ok(f"script {label} (exit {proc.returncode})")
    return True


def check_with_kader(skills_dir: Path, skill_names: list[str]) -> None:
    print("\n== kader integration ==")
    try:
        from kader.tools import SkillLoader, SkillsTool  # noqa: PLC0415
    except ImportError as exc:
        fail(f"cannot import kader.tools ({exc}); install with: pip install kader")
        return

    loader = SkillLoader(skills_dirs=[skills_dir])
    listed = sorted(s.name for s in loader.list_skills())
    if listed != sorted(skill_names):
        fail(f"SkillLoader listed {listed}, expected {sorted(skill_names)}")
    else:
        ok(f"SkillLoader lists {listed}")

    for name in skill_names:
        skill = loader.load_skill(name)
        if skill is None:
            fail(f"load_skill({name}) returned None")
        elif "Reference index" not in skill.content:
            fail(f"{name}: body missing reference index")
        else:
            ok(f"load_skill({name}) ({len(skill.content)} chars)")

    tool = SkillsTool(skills_dirs=[skills_dir])
    result = tool.execute(name=skill_names[0])
    if result.get("content"):
        ok(f"skills_tool.execute({skill_names[0]!r})")
    else:
        fail(f"skills_tool.execute failed: {result}")

    # Run the pack's scripts for real.
    run_script([str(skills_dir / "kader-core" / "scripts" / "check_setup.py")])

    with tempfile.TemporaryDirectory() as tmp:
        run_script(
            [
                str(skills_dir / "kader-agents" / "scripts" / "scaffold_subagent.py"),
                "ci-test",
                "--objective", "CI validation target",
                "--tools", "read_file,grep",
            ],
            cwd=Path(tmp),
        )
        generated = Path(tmp) / ".kader" / "subagents" / "ci_test.yaml"
        if generated.exists():
            import yaml  # noqa: PLC0415

            cfg = yaml.safe_load(generated.read_text(encoding="utf-8"))
            if cfg.get("name") == "ci-test" and cfg.get("tools") == ["read_file", "grep"]:
                ok("scaffold output is valid sub-agent YAML")
            else:
                fail(f"scaffold output unexpected: {cfg}")
        else:
            fail("scaffold_subagent.py did not write ci_test.yaml")

        bad = Path(tmp) / "bad.yaml"
        bad.write_text("nonsense_key: 1\n", encoding="utf-8")
        harness = skills_dir / "kader-harness" / "assets" / "harness.yaml"
        run_script([str(skills_dir / "kader-harness" / "scripts" / "validate_harness.py"), str(harness)])
        run_script(
            [str(skills_dir / "kader-harness" / "scripts" / "validate_harness.py"), str(bad)],
            expect=1,
        )

    # Custom tool asset: import and execute.
    sys.path.insert(0, str(skills_dir / "kader-core" / "assets"))
    try:
        from custom_tool import DateTimeTool  # noqa: PLC0415

        tool_instance = DateTimeTool()
        out = tool_instance.execute(utc_offset_hours=0)
        if out:
            ok(f"DateTimeTool executes -> {out}")
        else:
            fail("DateTimeTool.execute returned empty")
    except Exception as exc:  # noqa: BLE001
        fail(f"custom_tool asset failed: {exc}")
    finally:
        sys.path.pop(0)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate the kader skill pack")
    parser.add_argument("--with-kader", action="store_true",
                        help="also run SkillLoader load test and execute the pack scripts")
    parser.add_argument("--skills-dir", default=str(REPO_ROOT / "skills"))
    args = parser.parse_args()

    skills_dir = Path(args.skills_dir)
    skill_dirs = sorted(p for p in skills_dir.iterdir() if p.is_dir() and (p / "SKILL.md").exists())
    if not skill_dirs:
        print(f"no skills found under {skills_dir}")
        return 1
    print(f"validating {len(skill_dirs)} skills in {skills_dir}")

    for skill_dir in skill_dirs:
        check_structure(skill_dir)
        check_assets(skill_dir)

    if args.with_kader:
        check_with_kader(skills_dir, [d.name for d in skill_dirs])
    else:
        print("\n(skipped kader integration checks; pass --with-kader)")

    print(f"\n{'=' * 60}")
    if failures:
        print(f"FAILED: {len(failures)} problem(s), {len(warnings)} warning(s)")
        return 1
    print(f"PASSED: all checks green ({len(warnings)} warning(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
