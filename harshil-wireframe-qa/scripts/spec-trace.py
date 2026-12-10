#!/usr/bin/env python3
"""
Cross-check a built wireframe's routes/roles/permissions against docs/analysis/spec.yaml
(produced by the harshil-wireframe-analysis skill).

Usage:
    python scripts/spec-trace.py SPEC_PATH PROJECT_ROOT [--json] [--strict]

Static, regex-based parse of config/routes.ts, config/roles.ts, config/permissions.ts
(or the first files matching those names anywhere under PROJECT_ROOT). This is a heuristic
parser, not a TypeScript compiler: it expects the plain `export const X = {...} as const`
style this skill family writes. If extraction looks wrong, read the source yourself before
reporting a finding as a real defect — see references/spec-traceability.md.

If spec.yaml has no entry for a project (no docs/analysis/spec.yaml exists), do not run this
script — there is nothing to trace against. Review the build's own internal consistency
instead (see references/spec-traceability.md §"No spec.yaml").

Rules (id - level - what):
  config-file-not-found        WARN   routes.ts / roles.ts / permissions.ts not found under the project root
  spec-page-missing-in-build   ERROR  a spec page key has no matching route in the build
  build-page-undocumented      WARN   a build route has no matching page key in the spec
  spec-role-missing-in-build   ERROR  a spec internal role id has no match in the build's role ids
  build-role-undocumented      WARN   a build role id has no match in the spec
  missing-permission-entry     ERROR  spec has role x page permissions the build does not declare at all
  permission-mismatch          ERROR  build's action set for a role x page differs from the spec's
  undocumented-permission-entry WARN  build declares a role x page permission the spec never mentions

Exit code: 0 = no errors (and no warnings with --strict), 1 = findings, 2 = bad invocation.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from qalib import (  # noqa: E402
    extract_named_const_block,
    find_source_file,
    load_yaml_or_json,
    quoted_list_items,
    strip_js_comments,
    top_level_entries,
)

SYSTEM_PAGE_ALLOW = {
    "notFound", "error", "unauthorized", "forbidden", "serverError", "badGateway",
    "serviceUnavailable", "maintenance", "offline", "401", "403", "404", "500", "502", "503",
}

LEVEL = {
    "config-file-not-found": "WARN",
    "spec-page-missing-in-build": "ERROR",
    "build-page-undocumented": "WARN",
    "spec-role-missing-in-build": "ERROR",
    "build-role-undocumented": "WARN",
    "missing-permission-entry": "ERROR",
    "permission-mismatch": "ERROR",
    "undocumented-permission-entry": "WARN",
}


def as_list(x):
    return x if isinstance(x, list) else ([] if x is None else [x])


def extract_build_pages(routes_text: str) -> set[str]:
    block = extract_named_const_block(strip_js_comments(routes_text), r"\w*ROUTES\w*")
    if not block:
        return set()
    return set(top_level_entries(block).keys())


def extract_build_roles(roles_text: str) -> set[str]:
    text = strip_js_comments(roles_text)
    block = extract_named_const_block(text, r"\w*ROLE(?:S|_IDS)\w*")
    if block:
        # Shape A: object map { officer: {...}, citizen: {...} } -> keys are role ids.
        # Resolved as soon as this shape matches, so we never also mine the nested
        # label/home string values below (which would false-positive as "role ids").
        entries = top_level_entries(block)
        if entries:
            return set(entries.keys())
        # Shape B: flat array literal ['officer', 'citizen', ...] -> quoted items.
        ids = set(quoted_list_items(block))
        if ids:
            return ids
    # Shape C fallback: array of role objects, or no named const found at all —
    # scan the whole file for explicit id: 'x' fields. Known limitation: this will
    # also match an unrelated `id:` field if one exists in the same file; verify
    # before treating a finding built from this fallback as a real defect.
    import re
    return set(re.findall(r"""\bid\s*:\s*['"]([\w-]+)['"]""", text))


def extract_build_permissions(perm_text: str) -> dict[str, dict[str, list[str]]]:
    block = extract_named_const_block(strip_js_comments(perm_text), r"\w*PERMISSION\w*")
    result: dict[str, dict[str, list[str]]] = {}
    if not block:
        return result
    for role, role_block in top_level_entries(block).items():
        role_block = role_block.strip()
        if not (role_block.startswith("{") and role_block.endswith("}")):
            continue
        pages: dict[str, list[str]] = {}
        for page, raw in top_level_entries(role_block).items():
            pages[page] = sorted(quoted_list_items(raw))
        result[role] = pages
    return result


def trace(spec: dict, project_root: Path) -> dict[str, list[str]]:
    findings: dict[str, list[str]] = defaultdict(list)

    routes_file = find_source_file(project_root, "routes.ts")
    roles_file = find_source_file(project_root, "roles.ts")
    perm_file = find_source_file(project_root, "permissions.ts")
    for label, f in (("routes.ts", routes_file), ("roles.ts", roles_file), ("permissions.ts", perm_file)):
        if f is None:
            findings["config-file-not-found"].append(label)

    build_pages = extract_build_pages(routes_file.read_text(encoding="utf-8")) if routes_file else set()
    build_roles = extract_build_roles(roles_file.read_text(encoding="utf-8")) if roles_file else set()
    build_perms = extract_build_permissions(perm_file.read_text(encoding="utf-8")) if perm_file else {}

    spec_pages = {p["key"] for p in as_list(spec.get("pages")) if isinstance(p, dict) and "key" in p}
    spec_roles_all = {r["id"] for r in as_list(spec.get("roles")) if isinstance(r, dict) and "id" in r}
    spec_roles_internal = {
        r["id"] for r in as_list(spec.get("roles"))
        if isinstance(r, dict) and "id" in r and r.get("type", "internal") == "internal"
    }
    spec_perms: dict[str, dict[str, list[str]]] = {}
    for role, pages in (spec.get("permissions") or {}).items():
        spec_perms[role] = {page: sorted(as_list(actions)) for page, actions in (pages or {}).items()}

    if routes_file:
        for key in sorted(spec_pages - build_pages):
            findings["spec-page-missing-in-build"].append(f"{key}  (spec page not found in {routes_file.name})")
        for key in sorted(build_pages - spec_pages - SYSTEM_PAGE_ALLOW):
            findings["build-page-undocumented"].append(f"{key}  (route in {routes_file.name}, no matching spec page)")

    if roles_file:
        for rid in sorted(spec_roles_internal - build_roles):
            findings["spec-role-missing-in-build"].append(f"{rid}  (spec role not found in {roles_file.name})")
        for rid in sorted(build_roles - spec_roles_all):
            findings["build-role-undocumented"].append(f"{rid}  (role in {roles_file.name}, not in spec)")

    if perm_file:
        for role, pages in spec_perms.items():
            if role not in build_roles and role not in build_perms:
                continue  # already reported as spec-role-missing-in-build
            build_role_perms = build_perms.get(role, {})
            for page, actions in pages.items():
                if page not in build_role_perms:
                    findings["missing-permission-entry"].append(f"{role} x {page}: spec wants {actions}, not declared in build")
                elif build_role_perms[page] != actions:
                    findings["permission-mismatch"].append(
                        f"{role} x {page}: spec={actions} build={build_role_perms[page]}"
                    )
        for role, pages in build_perms.items():
            spec_role_pages = spec_perms.get(role, {})
            for page in pages:
                if page not in spec_role_pages:
                    findings["undocumented-permission-entry"].append(f"{role} x {page}: declared in build, not in spec permissions")

    return findings


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    flags = {a for a in argv if a.startswith("--")}
    if len(args) != 2:
        print(__doc__)
        return 2
    spec_path, project_root = Path(args[0]), Path(args[1])
    if not spec_path.is_file():
        print(f"Not a file: {spec_path}", file=sys.stderr)
        return 2
    if not project_root.is_dir():
        print(f"Not a directory: {project_root}", file=sys.stderr)
        return 2

    try:
        spec = load_yaml_or_json(spec_path)
    except Exception as e:
        print(f"Could not load spec: {e}", file=sys.stderr)
        return 2

    findings = trace(spec, project_root)
    errors = {k: v for k, v in findings.items() if LEVEL[k] == "ERROR" and v}
    warnings = {k: v for k, v in findings.items() if LEVEL[k] == "WARN" and v}

    if "--json" in flags:
        print(json.dumps({"spec": str(spec_path), "project": str(project_root), "errors": errors, "warnings": warnings}, indent=2, ensure_ascii=False))
    else:
        print(f"Spec: {spec_path}\nProject: {project_root}\n")
        for title, group in (("ERRORS", errors), ("WARNINGS", warnings)):
            for rule, items in group.items():
                print(f"[{LEVEL[rule]}] {rule} ({len(items)})")
                for item in items:
                    print(f"    {item}")
        passed = [r for r in LEVEL if r not in findings or not findings[r]]
        print(f"\nPassed rules: {', '.join(passed) if passed else 'none'}")
        print(f"Summary: {sum(map(len, errors.values()))} error(s) in {len(errors)} rule(s), {sum(map(len, warnings.values()))} warning(s) in {len(warnings)} rule(s)")

    if errors or ("--strict" in flags and warnings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
