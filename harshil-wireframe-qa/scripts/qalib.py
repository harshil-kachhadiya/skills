"""Shared helpers for harshil-wireframe-qa scripts. Standard library only; PyYAML used if present."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

SEVERITIES = ["critical", "major", "minor", "cosmetic"]
SEVERITY_RANK = {s: i for i, s in enumerate(SEVERITIES)}


def load_yaml_or_json(path: Path) -> Any:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        return json.loads(text)
    try:
        import yaml  # type: ignore
    except ImportError as e:
        raise RuntimeError(
            f"{path}: PyYAML not installed and file is not .json. "
            f"Install with 'pip install pyyaml' or save as {path.stem}.json."
        ) from e
    return yaml.safe_load(text)


def strip_js_comments(text: str) -> str:
    """Remove // and /* */ comments without touching strings well enough for our regex scans.
    Not a full tokenizer — good enough for config files written in the plain style this skill
    family uses (no comments embedded inside string literals containing // or /*)."""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"(?m)(^|\s)//.*$", "", text)
    return text


def split_top_level(block_text: str) -> list[str]:
    """block_text must start with '{' and end with the matching '}'. Returns the comma-separated
    top-level segments inside it (depth-aware: commas inside nested {}, [], (), or strings do not split)."""
    if not (block_text.startswith("{") and block_text.endswith("}")):
        raise ValueError("split_top_level expects a block starting with '{' and ending with '}'")
    inner = block_text[1:-1]
    segments: list[str] = []
    depth = 0
    cur: list[str] = []
    in_str: str | None = None
    i = 0
    n = len(inner)
    while i < n:
        c = inner[i]
        if in_str:
            cur.append(c)
            if c == "\\" and i + 1 < n:
                cur.append(inner[i + 1])
                i += 2
                continue
            if c == in_str:
                in_str = None
            i += 1
            continue
        if c in "\"'`":
            in_str = c
            cur.append(c)
            i += 1
            continue
        if c in "{[(":
            depth += 1
            cur.append(c)
            i += 1
            continue
        if c in "}])":
            depth -= 1
            cur.append(c)
            i += 1
            continue
        if c == "," and depth == 0:
            segments.append("".join(cur))
            cur = []
            i += 1
            continue
        cur.append(c)
        i += 1
    tail = "".join(cur).strip()
    if tail:
        segments.append(tail)
    return segments


_KEY_RE = re.compile(r"""^\s*(?:\.\.\.\w+\s*$)|^\s*['"]?([A-Za-z_$][\w$-]*)['"]?\s*:\s*(.*)$""", re.S)


def top_level_entries(block_text: str) -> dict[str, str]:
    """Parse the top-level key: value entries of an object-literal block (see split_top_level).
    Spread entries (...x) are ignored. Returns {key: raw_value_text_stripped}."""
    entries: dict[str, str] = {}
    for seg in split_top_level(block_text):
        m = _KEY_RE.match(seg)
        if m and m.group(1):
            entries[m.group(1)] = m.group(2).strip().rstrip(",").strip()
    return entries


def extract_balanced_block(text: str, open_from: int) -> tuple[str, int] | None:
    """From the first '{' at/after open_from, return (block_text_incl_braces, index_after_block)."""
    i = text.find("{", open_from)
    if i == -1:
        return None
    depth = 0
    in_str: str | None = None
    j = i
    n = len(text)
    while j < n:
        c = text[j]
        if in_str:
            if c == "\\":
                j += 2
                continue
            if c == in_str:
                in_str = None
            j += 1
            continue
        if c in "\"'`":
            in_str = c
            j += 1
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return text[i : j + 1], j + 1
        j += 1
    return None


def extract_named_const_block(text: str, name_pattern: str) -> str | None:
    """Find `export const <NAME> = { ... }` where NAME matches name_pattern (regex, no anchors)
    and return the balanced {...} block text, or None if not found."""
    m = re.search(rf"export\s+const\s+({name_pattern})\s*(?::\s*[^=]+)?=\s*", text)
    if not m:
        return None
    result = extract_balanced_block(text, m.end())
    return result[0] if result else None


def quoted_list_items(raw_value: str) -> list[str]:
    """Extract quoted string items from a raw array literal text like "['view', 'edit']"."""
    return re.findall(r"""['"]([^'"]+)['"]""", raw_value)


def find_source_file(project_root: Path, filename_pattern: str) -> Path | None:
    matches = sorted(project_root.rglob(filename_pattern))
    matches = [m for m in matches if "node_modules" not in m.parts and ".next" not in m.parts]
    return matches[0] if matches else None
