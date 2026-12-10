#!/usr/bin/env python3
"""
Static accessibility scan of frontend source (.tsx/.jsx/.html/.vue).

Usage:
    python scripts/a11y-scan.py PROJECT_ROOT [--json] [--strict] [--max-per-rule N]

Regex-based, not a browser or a full HTML/JSX parser — it catches common, unambiguous
misses and nothing more. It is a *finding* list, not a defect list: verify each one (and
the live keyboard/screen-reader checks this script cannot do at all) before writing it
into the QA report. See references/accessibility-checklist.md for what this script does
NOT catch, and what to check by hand instead.

Rules (id - level - what):
  img-missing-alt            ERROR  <img>/<Image> with no alt attribute
  icon-button-no-label       ERROR  a <button> whose only content is an icon, with no aria-label/aria-labelledby
  clickable-div              ERROR  <div onClick=...> with no role and no tabIndex — not keyboard reachable
  missing-lang               ERROR  <html> tag with no lang attribute
  input-missing-label        WARN   <input>/<Input> with no aria-label, no aria-labelledby, and no matching <label htmlFor>
  outline-none-no-replacement WARN  outline-none / outline: none used in a file with no focus-visible style anywhere in it
  heading-skip                WARN  a page file's headings jump down more than one level (e.g. h2 straight to h4)

Exit code: 0 = no errors (and no warnings with --strict), 1 = findings, 2 = bad invocation.
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

SKIP_DIRS = {"node_modules", ".next", "dist", "build", "out", "coverage", ".git", ".turbo", ".vercel", "playwright-report", "test-results", ".cache", "storybook-static"}
SCAN_EXT = {".tsx", ".jsx", ".html", ".vue"}
TEST_PATH = re.compile(r"(^|/)(__tests__|tests?|e2e|cypress|__mocks__|fixtures)(/|$)|\.(test|spec|stories)\.[jt]sx?$", re.I)
PAGE_FILE = re.compile(r"(^|/)app/.*/page\.tsx$|(^|/)pages/.*\.tsx$", re.I)

IMG_TAG = re.compile(r"<(?:img|Image)\b([^>]*?)/?>", re.S)
ALT_ATTR = re.compile(r"\balt\s*=")
BUTTON_TAG = re.compile(r"<button\b([^>]*)>(.*?)</button>", re.S)
ARIA_LABEL_ATTR = re.compile(r"\baria-label(?:ledby)?\s*=")
ICON_ONLY = re.compile(r"^<(?:\w*Icon\w*)\b[^<>]*/?\s*>(?:</\w*Icon\w*>)?$", re.S)
DIV_ONCLICK = re.compile(r"<div\b([^>]*\bonClick\s*=[^>]*)>", re.S)
ROLE_ATTR = re.compile(r"\brole\s*=")
TABINDEX_ATTR = re.compile(r"\btabIndex\s*=")
HTML_TAG = re.compile(r"<html\b([^>]*)>", re.S)
LANG_ATTR = re.compile(r"\blang\s*=")
LABEL_FOR = re.compile(r"<label\b[^>]*\bhtmlFor\s*=\s*[\"']([\w-]+)[\"']", re.S)
INPUT_TAG = re.compile(r"<(?:input|Input|TextField)\b([^>]*?)/?>", re.S)
INPUT_ID = re.compile(r"\bid\s*=\s*[\"']([\w-]+)[\"']")
OUTLINE_NONE = re.compile(r"outline-none\b|outline\s*:\s*none\b")
FOCUS_VISIBLE = re.compile(r"focus-visible")
HEADING_TAG = re.compile(r"<h([1-6])\b")

LEVEL = {
    "img-missing-alt": "ERROR",
    "icon-button-no-label": "ERROR",
    "clickable-div": "ERROR",
    "missing-lang": "ERROR",
    "input-missing-label": "WARN",
    "outline-none-no-replacement": "WARN",
    "heading-skip": "WARN",
}


def line_of(text: str, index: int) -> int:
    return text.count("\n", 0, index) + 1


def iter_files(root: Path):
    for p in root.rglob("*"):
        if any(part in SKIP_DIRS for part in p.relative_to(root).parts):
            continue
        if p.is_file() and p.suffix.lower() in SCAN_EXT:
            yield p


def scan(root: Path) -> dict[str, list[str]]:
    findings: dict[str, list[str]] = defaultdict(list)

    for f in iter_files(root):
        rel = f.relative_to(root).as_posix()
        if TEST_PATH.search(rel):
            continue
        try:
            text = f.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue

        for m in IMG_TAG.finditer(text):
            if not ALT_ATTR.search(m.group(1)):
                findings["img-missing-alt"].append(f"{rel}:{line_of(text, m.start())}: {m.group(0)[:100]}")

        for m in BUTTON_TAG.finditer(text):
            attrs, inner = m.group(1), m.group(2).strip()
            if ARIA_LABEL_ATTR.search(attrs):
                continue
            if ICON_ONLY.match(inner):
                findings["icon-button-no-label"].append(f"{rel}:{line_of(text, m.start())}: icon-only button, no aria-label")

        for m in DIV_ONCLICK.finditer(text):
            attrs = m.group(1)
            if not (ROLE_ATTR.search(attrs) and TABINDEX_ATTR.search(attrs)):
                findings["clickable-div"].append(f"{rel}:{line_of(text, m.start())}: {m.group(0)[:100]}")

        for m in HTML_TAG.finditer(text):
            if not LANG_ATTR.search(m.group(1)):
                findings["missing-lang"].append(f"{rel}:{line_of(text, m.start())}: <html> has no lang attribute")

        label_ids = set(LABEL_FOR.findall(text))
        for m in INPUT_TAG.finditer(text):
            attrs = m.group(1)
            if ARIA_LABEL_ATTR.search(attrs):
                continue
            id_m = INPUT_ID.search(attrs)
            if id_m and id_m.group(1) in label_ids:
                continue
            findings["input-missing-label"].append(f"{rel}:{line_of(text, m.start())}: {m.group(0)[:100]}")

        if OUTLINE_NONE.search(text) and not FOCUS_VISIBLE.search(text):
            findings["outline-none-no-replacement"].append(f"{rel}: outline-none/outline:none with no focus-visible style anywhere in the file")

        if PAGE_FILE.search(rel):
            prev_level = None
            for m in HEADING_TAG.finditer(text):
                level = int(m.group(1))
                if prev_level is not None and level > prev_level + 1:
                    findings["heading-skip"].append(f"{rel}:{line_of(text, m.start())}: h{prev_level} to h{level} (skips a level)")
                prev_level = level

    return findings


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    flags = {a.split("=")[0]: (a.split("=")[1] if "=" in a else True) for a in argv if a.startswith("--")}
    max_per_rule = int(flags.get("--max-per-rule", 20)) if flags.get("--max-per-rule") is not True else 20
    if len(args) != 1:
        print(__doc__)
        return 2
    root = Path(args[0]).resolve()
    if not root.is_dir():
        print(f"Not a directory: {root}", file=sys.stderr)
        return 2

    findings = scan(root)
    errors = {k: v for k, v in findings.items() if LEVEL[k] == "ERROR" and v}
    warnings = {k: v for k, v in findings.items() if LEVEL[k] == "WARN" and v}

    if "--json" in flags:
        print(json.dumps({"root": str(root), "errors": errors, "warnings": warnings}, indent=2, ensure_ascii=False))
    else:
        print(f"Project: {root}\n")
        for title, group in (("ERRORS", errors), ("WARNINGS", warnings)):
            for rule, items in group.items():
                print(f"[{LEVEL[rule]}] {rule} ({len(items)})")
                for item in items[:max_per_rule]:
                    print(f"    {item}")
                if len(items) > max_per_rule:
                    print(f"    ... {len(items) - max_per_rule} more")
        passed = [r for r in LEVEL if r not in findings or not findings[r]]
        print(f"\nPassed rules: {', '.join(passed) if passed else 'none'}")
        print(f"Summary: {sum(map(len, errors.values()))} error(s) in {len(errors)} rule(s), {sum(map(len, warnings.values()))} warning(s) in {len(warnings)} rule(s)")

    if errors or ("--strict" in flags and warnings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
