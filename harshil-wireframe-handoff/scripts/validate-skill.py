#!/usr/bin/env python3
"""
Validate the structure of this skill (or any Agent Skill directory).
Also runs this skill's own unit test suite (scripts/tests/test_scripts.py) when present.
Does NOT run the Node/Playwright tour-engine tests (assets/tour/*.test.*) — those need a JS
toolchain this script does not assume is present; run them separately, see SKILL.md.

Usage:
    python scripts/validate-skill.py [SKILL_DIR] [--json]

Checks (ERROR fails the run, WARN does not):
  ERROR  SKILL.md missing, or frontmatter missing/unparseable
  ERROR  name: missing, >64 chars, not lowercase-hyphen, contains reserved word, XML tags
  ERROR  description: missing/empty, >1024 chars, XML tags
  ERROR  name does not match the directory name
  ERROR  a relative link in SKILL.md points to a file that does not exist
  ERROR  a required reference/template/script file is missing or effectively empty
  ERROR  a markdown file has no substantive content (only headings)
  ERROR  backslash paths in links
  ERROR  the Python unit test suite does not pass
  WARN   SKILL.md body over 500 lines (official recommendation)
  WARN   reference file over 100 lines without a "Contents" section
  WARN   a reference file is not linked from SKILL.md (it would never be discovered)
  WARN   TODO/TBD/lorem placeholders in skill files

Exit code: 0 = no errors, 1 = errors found, 2 = bad invocation.
Standard library only; uses PyYAML when installed for stricter frontmatter parsing.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

NAME_MAX = 64
DESC_MAX = 1024
BODY_LINES_MAX = 500
TOC_THRESHOLD = 100
MIN_CONTENT_LINES = 8
RESERVED = ("anthropic", "claude")

REQUIRED_FILES = [
    "references/handoff-methodology.md",
    "references/demo-script-design.md",
    "references/guided-tour-design.md",
    "references/traceability-matrix.md",
    "references/openapi-contract.md",
    "references/handoff-checklist.md",
    "templates/demo-script-template.md",
    "templates/handoff-checklist-template.md",
    "evals/scenarios.md",
    "scripts/hlib.py",
    "scripts/demo-script-gen.py",
    "scripts/traceability-gen.py",
    "scripts/openapi-gen.py",
    "scripts/tour-steps-gen.py",
    "scripts/validate-skill.py",
    "scripts/tests/test_scripts.py",
    "assets/tour/tour-engine.ts",
    "assets/tour/tour-engine.pure.test.ts",
    "assets/tour/tour-engine.browser.test.mjs",
]


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.passed: list[str] = []

    def err(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)

    def ok(self, msg: str) -> None:
        self.passed.append(msg)


def parse_frontmatter(text: str) -> tuple[dict | None, str, int]:
    if not text.startswith("---"):
        return None, text, 1
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?", text, re.S)
    if not m:
        return None, text, 1
    raw = m.group(1)
    body = text[m.end():]
    start = text[: m.end()].count("\n") + 1
    try:
        import yaml  # type: ignore

        data = yaml.safe_load(raw)
        return (data if isinstance(data, dict) else None), body, start
    except ImportError:
        pass
    except Exception:
        return None, body, start
    data: dict[str, str] = {}
    for line in raw.splitlines():
        km = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if km:
            data[km.group(1)] = km.group(2).strip().strip("'\"")
    return data, body, start


def substantive_lines(text: str) -> int:
    count = 0
    in_front = text.startswith("---")
    for i, line in enumerate(text.splitlines()):
        s = line.strip()
        if in_front:
            if i > 0 and s == "---":
                in_front = False
            continue
        if not s or s.startswith("#") or re.fullmatch(r"[-|:\s]+", s):
            continue
        count += 1
    return count


def validate(skill_dir: Path) -> Report:
    r = Report()
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        r.err("SKILL.md not found")
        return r
    text = skill_md.read_text(encoding="utf-8")
    fm, body, _ = parse_frontmatter(text)
    if fm is None:
        r.err("SKILL.md: YAML frontmatter missing or unparseable (must start with --- and end with ---)")
        return r
    r.ok("frontmatter parsed")

    name = fm.get("name")
    if not isinstance(name, str) or not name:
        r.err("frontmatter: `name` missing")
    else:
        if len(name) > NAME_MAX:
            r.err(f"name: {len(name)} chars > {NAME_MAX}")
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
            r.err(f"name '{name}': only lowercase letters, digits and single hyphens allowed")
        for word in RESERVED:
            if word in name:
                r.err(f"name contains reserved word '{word}'")
        if re.search(r"<[^>]+>", name):
            r.err("name contains XML tags")
        if name != skill_dir.resolve().name:
            r.err(f"name '{name}' does not match directory '{skill_dir.resolve().name}'")
        if not r.errors:
            r.ok(f"name '{name}' valid")

    desc = fm.get("description")
    if not isinstance(desc, str) or not desc.strip():
        r.err("frontmatter: `description` missing or empty")
    else:
        if len(desc) > DESC_MAX:
            r.err(f"description: {len(desc)} chars > {DESC_MAX}")
        if re.search(r"<[^>]+>", desc):
            r.err("description contains XML tags")
        if not re.search(r"\b[Uu]se (when|for|this)\b", desc):
            r.warn("description does not say when to use the skill ('Use when ...')")
        r.ok(f"description {len(desc)} chars")

    body_lines = body.count("\n") + 1
    if body_lines > BODY_LINES_MAX:
        r.warn(f"SKILL.md body {body_lines} lines > recommended {BODY_LINES_MAX}")
    else:
        r.ok(f"SKILL.md body {body_lines} lines")

    links = re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", body)
    linked: set[str] = set()
    for link in links:
        if re.match(r"^[a-z]+://", link):
            continue
        if "\\" in link:
            r.err(f"SKILL.md link uses backslashes: {link}")
            continue
        linked.add(link)
        if not (skill_dir / link).exists():
            r.err(f"SKILL.md links to missing file: {link}")
    for s in re.findall(r"`(?:python3? |node )?((?:scripts|assets)/[\w./-]+)", body):
        linked.add(s)
        if not (skill_dir / s).exists():
            r.err(f"SKILL.md mentions missing file: {s}")
    r.ok(f"{len(linked)} links/paths checked in SKILL.md")

    for rel in REQUIRED_FILES:
        p = skill_dir / rel
        if not p.is_file():
            r.err(f"required file missing: {rel}")
        elif p.stat().st_size < 150:
            r.err(f"required file effectively empty: {rel}")

    for md in sorted(skill_dir.rglob("*.md")):
        rel = md.relative_to(skill_dir).as_posix()
        content = md.read_text(encoding="utf-8")
        if substantive_lines(content) < MIN_CONTENT_LINES:
            r.err(f"{rel}: fewer than {MIN_CONTENT_LINES} substantive lines (stub/headings only)")
        n = content.count("\n") + 1
        if rel.startswith("references/"):
            if n > TOC_THRESHOLD and not re.search(r"^#+\s*Contents\b", content, re.M):
                r.warn(f"{rel}: {n} lines but no 'Contents' section")
            if rel not in linked:
                r.warn(f"{rel}: not linked from SKILL.md")
        if re.search(r"\b(TODO|TBD|FIXME)\b|lorem ipsum", content, re.I) and rel != "SKILL.md":
            if re.search(r"^\s*(?:[-*]\s*)?(TODO|TBD|FIXME)\b", content, re.M):
                r.warn(f"{rel}: contains TODO/TBD/FIXME markers")

    for py in sorted((skill_dir / "scripts").glob("*.py")):
        try:
            compile(py.read_text(encoding="utf-8"), str(py), "exec")
        except SyntaxError as e:
            r.err(f"{py.name}: syntax error line {e.lineno}: {e.msg}")
    r.ok("scripts compile")

    test_file = skill_dir / "scripts" / "tests" / "test_scripts.py"
    if test_file.is_file():
        res = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", str(skill_dir / "scripts" / "tests"), "-v"],
            capture_output=True, text=True, cwd=str(skill_dir),
        )
        if res.returncode != 0:
            r.err("unit test suite failed:\n" + res.stderr[-1500:])
        else:
            n_tests = res.stderr.count(" ... ok")
            r.ok(f"unit test suite passes ({n_tests} test(s))")
    else:
        r.warn("no scripts/tests/test_scripts.py found — generators are untested")

    return r


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    as_json = "--json" in argv
    if len(args) > 1:
        print(__doc__)
        return 2
    skill_dir = Path(args[0]).resolve() if args else Path(__file__).resolve().parent.parent
    if not skill_dir.is_dir():
        print(f"Not a directory: {skill_dir}", file=sys.stderr)
        return 2
    rep = validate(skill_dir)
    if as_json:
        print(json.dumps({"errors": rep.errors, "warnings": rep.warnings, "passed": rep.passed}, indent=2))
    else:
        for m in rep.passed:
            print(f"  PASS  {m}")
        for m in rep.warnings:
            print(f"  WARN  {m}")
        for m in rep.errors:
            print(f"  ERROR {m}")
        print(f"\n{len(rep.errors)} error(s), {len(rep.warnings)} warning(s)")
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
