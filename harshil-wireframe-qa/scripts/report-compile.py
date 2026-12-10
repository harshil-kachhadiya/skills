#!/usr/bin/env python3
"""
Compile a final QA report from a manual defects list, a role-coverage log, and the optional
static-scanner outputs (spec-trace.py / a11y-scan.py --json).

Usage:
    python scripts/report-compile.py --defects FILE.yaml --coverage FILE.yaml
        [--spec-trace trace.json] [--a11y a11y.json]
        [--project "Name"] [--date "2026-12-10"] [--expected-roles officer,citizen]
        [--out docs/qa/final-qa-report.md] [--json]

--defects and --coverage are required: a report with no record of what was actually walked
through and found would claim testing that did not happen (rule: never claim a test passed
unless it ran). Accepts .yaml or .json for both (PyYAML needed for .yaml).

Gate: "Ready to demo" only if every one of these holds —
  - no OPEN defect at severity critical or major
  - every coverage entry has every check true
  - every id in --expected-roles (if given) has a coverage entry
  - --spec-trace, if given, has zero ERROR-level findings
  - --a11y, if given, has zero ERROR-level findings
Otherwise "Needs fixes", and the report lists exactly which of the above failed.

Exit code: 0 = Ready to demo, 1 = Needs fixes, 2 = bad invocation.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from qalib import SEVERITY_RANK, load_yaml_or_json  # noqa: E402

REQUIRED_CHECKS = ["crud", "permissions_enforced", "altz", "pagination", "toast", "theme_toggle", "responsive"]
DEFECT_REQUIRED = {"id", "title", "severity", "role", "page", "repro", "expected", "actual", "status"}


def parse_args(argv: list[str]) -> dict:
    out = {"json": False}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--json":
            out["json"] = True
            i += 1
            continue
        if a.startswith("--") and i + 1 < len(argv):
            out[a[2:]] = argv[i + 1]
            i += 2
            continue
        raise ValueError(f"Bad argument: {a}")
    return out


def load_findings_json(path: str | None) -> dict | None:
    if not path:
        return None
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data


def validate_defects(defects: list) -> list[str]:
    problems = []
    seen_ids = set()
    for i, d in enumerate(defects):
        missing = DEFECT_REQUIRED - set(d.keys())
        if missing:
            problems.append(f"defects[{i}]: missing field(s) {sorted(missing)}")
            continue
        if d["severity"] not in SEVERITY_RANK:
            problems.append(f"defects[{i}] ({d['id']}): bad severity '{d['severity']}' — must be one of {list(SEVERITY_RANK)}")
        if d["status"] not in ("open", "fixed", "wontfix"):
            problems.append(f"defects[{i}] ({d['id']}): bad status '{d['status']}' — must be open/fixed/wontfix")
        if d["id"] in seen_ids:
            problems.append(f"duplicate defect id: {d['id']}")
        seen_ids.add(d["id"])
    return problems


def build_report(args: dict) -> tuple[str, bool, list[str]]:
    defects_data = load_yaml_or_json(Path(args["defects"]))
    coverage_data = load_yaml_or_json(Path(args["coverage"]))
    defects = defects_data.get("defects", []) if isinstance(defects_data, dict) else defects_data
    coverage = coverage_data.get("coverage", []) if isinstance(coverage_data, dict) else coverage_data

    problems = validate_defects(defects)
    if problems:
        raise ValueError("Invalid defects file:\n  " + "\n  ".join(problems))

    spec_trace = load_findings_json(args.get("spec-trace"))
    a11y = load_findings_json(args.get("a11y"))
    expected_roles = [r.strip() for r in args.get("expected-roles", "").split(",") if r.strip()]

    open_defects = [d for d in defects if d["status"] == "open"]
    by_severity = {s: [d for d in open_defects if d["severity"] == s] for s in SEVERITY_RANK}

    blockers: list[str] = []
    if by_severity["critical"]:
        blockers.append(f"{len(by_severity['critical'])} open critical defect(s)")
    if by_severity["major"]:
        blockers.append(f"{len(by_severity['major'])} open major defect(s)")

    coverage_gaps = []
    covered_roles = {c["role"] for c in coverage}
    for c in coverage:
        checks = c.get("checks", {})
        failed = [k for k in REQUIRED_CHECKS if not checks.get(k)]
        if failed:
            coverage_gaps.append(f"{c['role']}: not checked — {', '.join(failed)}")
    missing_roles = [r for r in expected_roles if r not in covered_roles]
    if coverage_gaps:
        blockers.append(f"{len(coverage_gaps)} role(s) with incomplete coverage")
    if missing_roles:
        blockers.append(f"{len(missing_roles)} expected role(s) never walked: {', '.join(missing_roles)}")

    spec_errors = sum(len(v) for v in (spec_trace or {}).get("errors", {}).values())
    if spec_trace and spec_errors:
        blockers.append(f"{spec_errors} spec-traceability error(s)")
    a11y_errors = sum(len(v) for v in (a11y or {}).get("errors", {}).values())
    if a11y and a11y_errors:
        blockers.append(f"{a11y_errors} accessibility error(s)")

    ready = not blockers
    project = args.get("project", "(unnamed project)")
    date = args.get("date", "(date not supplied)")

    lines = [f"# Final QA Report — {project}", "", f"Date: {date}", ""]
    lines += ["## Executive summary", ""]
    lines.append(f"**Verdict: {'Ready to demo' if ready else 'Needs fixes'}**")
    lines.append("")
    if blockers:
        lines.append("Blocking:")
        for b in blockers:
            lines.append(f"- {b}")
    else:
        lines.append("No blocking defects, no coverage gaps, no unresolved static-scan errors.")
    lines.append("")
    lines.append(
        f"Open defects by severity — critical: {len(by_severity['critical'])}, "
        f"major: {len(by_severity['major'])}, minor: {len(by_severity['minor'])}, "
        f"cosmetic: {len(by_severity['cosmetic'])}. "
        f"(fixed: {sum(1 for d in defects if d['status']=='fixed')}, "
        f"wontfix: {sum(1 for d in defects if d['status']=='wontfix')})"
    )
    lines.append("")

    if spec_trace is not None:
        lines += ["## Spec traceability", ""]
        if not spec_trace.get("errors") and not spec_trace.get("warnings"):
            lines.append("Clean — build matches spec.yaml on pages, roles and permissions checked.")
        else:
            for title, group in (("Errors", spec_trace.get("errors", {})), ("Warnings", spec_trace.get("warnings", {}))):
                for rule, items in group.items():
                    lines.append(f"**{title[:-1] if title.endswith('s') else title} — {rule}** ({len(items)})")
                    for item in items:
                        lines.append(f"- {item}")
        lines.append("")

    if a11y is not None:
        lines += ["## Accessibility (static scan)", ""]
        if not a11y.get("errors") and not a11y.get("warnings"):
            lines.append("Clean on the rules this scan can check. Manual keyboard and screen-reader checks are still required — see references/accessibility-checklist.md.")
        else:
            for title, group in (("Errors", a11y.get("errors", {})), ("Warnings", a11y.get("warnings", {}))):
                for rule, items in group.items():
                    lines.append(f"**{title[:-1] if title.endswith('s') else title} — {rule}** ({len(items)})")
                    for item in items:
                        lines.append(f"- {item}")
        lines.append("")

    lines += ["## Defects", ""]
    if not defects:
        lines.append("None recorded.")
    else:
        for sev in SEVERITY_RANK:
            group = [d for d in defects if d["severity"] == sev]
            if not group:
                continue
            lines.append(f"### {sev.capitalize()}")
            for d in group:
                lines.append(f"- **{d['id']} [{d['status']}]** {d['title']} — role `{d['role']}`, page `{d['page']}`")
                lines.append(f"  - Repro: {d['repro']}")
                lines.append(f"  - Expected: {d['expected']}")
                lines.append(f"  - Actual: {d['actual']}")
            lines.append("")

    lines += ["## Role coverage", ""]
    lines.append("| Role | Pages walked | " + " | ".join(REQUIRED_CHECKS) + " |")
    lines.append("|---|---|" + "---|" * len(REQUIRED_CHECKS))
    for c in coverage:
        checks = c.get("checks", {})
        row = " | ".join("yes" if checks.get(k) else "NO" for k in REQUIRED_CHECKS)
        lines.append(f"| {c['role']} | {', '.join(c.get('pages_walked', []))} | {row} |")
    if missing_roles:
        lines.append("")
        lines.append(f"Never walked at all: {', '.join(missing_roles)}")
    lines.append("")

    return "\n".join(lines), ready, blockers


def main(argv: list[str]) -> int:
    try:
        args = parse_args(argv)
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    if "defects" not in args or "coverage" not in args:
        print(__doc__)
        return 2
    try:
        report, ready, blockers = build_report(args)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2

    if args.get("json"):
        print(json.dumps({"ready": ready, "blockers": blockers}, indent=2))
    out_path = args.get("out")
    if out_path:
        Path(out_path).parent.mkdir(parents=True, exist_ok=True)
        Path(out_path).write_text(report, encoding="utf-8")
        print(f"Wrote {out_path} — {'Ready to demo' if ready else 'Needs fixes'}")
    else:
        print(report)

    return 0 if ready else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
