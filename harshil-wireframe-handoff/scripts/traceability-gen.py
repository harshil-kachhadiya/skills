#!/usr/bin/env python3
"""
Generate a requirement-traceability matrix from docs/analysis/spec.yaml: every objective and
every sourced item (roles, entities, workflows, pages, reports) mapped back to its source
citation, plus every open question/assumption still outstanding.

Usage:
    python scripts/traceability-gen.py SPEC_PATH [--out=docs/handoff/traceability-matrix.md] [--csv=FILE.csv] [--json]

Status per row:
  Addressed   source cites a document (e.g. "RFP-2026-004 §4.1")
  Assumption  source is an assumption id (A-n) — still a stated risk, not a document citation
  Standard    source is the literal "standard" (a standard enterprise capability, not requirement-specific)
  Unsourced   no source field at all — ERROR-level in --strict: nothing should reach handoff unsourced

Exit code: 0 = no Unsourced rows (or no findings with --strict), 1 = Unsourced rows found
(or open questions/assumptions remain with --strict), 2 = bad invocation.
"""
from __future__ import annotations

import csv
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from hlib import as_list, load_yaml_or_json  # noqa: E402

def _workflow_transitions(spec: dict) -> list[dict]:
    """Workflows themselves carry no `source` in spec-format.md §7 — only their transitions do
    (§7, Transition table). So traceability is tracked per transition, labeled with its workflow."""
    rows = []
    for wf in as_list(spec.get("workflows")):
        for t in as_list(wf.get("transitions")):
            rows.append({
                "id": f"{wf.get('id', '?')}.{t.get('id', '?')}",
                "label": f"{wf.get('label', wf.get('id', '?'))} → {t.get('action', t.get('id', '?'))}",
                "source": t.get("source"),
            })
    return rows


# (category label, getter -> list of {id/key, label-ish key, source}, id key, label key)
CATEGORIES = [
    ("objectives", lambda spec: as_list((spec.get("project") or {}).get("objectives")), "id", "text"),
    ("roles", lambda spec: as_list(spec.get("roles")), "id", "label"),
    ("entities", lambda spec: as_list(spec.get("entities")), "id", "label"),
    ("workflow transitions", _workflow_transitions, "id", "label"),
    ("pages", lambda spec: as_list(spec.get("pages")), "key", "label"),
    ("reports", lambda spec: as_list(spec.get("reports")), "id", "title"),
]


def classify_source(source) -> str:
    if not source:
        return "Unsourced"
    if source == "standard":
        return "Standard"
    if isinstance(source, str) and source.strip().upper().startswith("A-"):
        return "Assumption"
    return "Addressed"


def build_matrix(spec: dict) -> dict:
    rows = []
    for category, getter, id_key, label_key in CATEGORIES:
        for item in getter(spec):
            if not isinstance(item, dict):
                continue
            rows.append({
                "category": category,
                "id": item.get(id_key, "?"),
                "label": item.get(label_key, item.get(id_key, "?")),
                "source": item.get("source"),
                "status": classify_source(item.get("source")),
            })

    open_questions = [q for q in as_list(spec.get("questions")) if (q.get("status") or "open") == "open"]
    open_assumptions = [a for a in as_list(spec.get("assumptions")) if (a.get("status") or "open") == "open"]
    unsourced = [r for r in rows if r["status"] == "Unsourced"]

    return {
        "project": (spec.get("project") or {}).get("name", "(unnamed project)"),
        "rows": rows,
        "open_questions": open_questions,
        "open_assumptions": open_assumptions,
        "unsourced": unsourced,
        "counts": {s: sum(1 for r in rows if r["status"] == s) for s in ("Addressed", "Assumption", "Standard", "Unsourced")},
    }


def render_markdown(m: dict) -> str:
    lines = [f"# Requirement Traceability Matrix — {m['project']}", ""]
    c = m["counts"]
    lines.append(f"{c['Addressed']} addressed · {c['Assumption']} assumption-based · {c['Standard']} standard capability · {c['Unsourced']} UNSOURCED")
    lines.append("")
    lines.append("| Category | Id | Item | Source | Status |")
    lines.append("|---|---|---|---|---|")
    for r in m["rows"]:
        lines.append(f"| {r['category']} | {r['id']} | {r['label']} | {r['source'] or '—'} | {r['status']} |")
    lines.append("")
    lines.append(f"## Open questions ({len(m['open_questions'])})")
    lines.append("")
    if m["open_questions"]:
        for q in m["open_questions"]:
            lines.append(f"- **{q.get('id', '?')}**: {q.get('question', '')}")
    else:
        lines.append("None.")
    lines.append("")
    lines.append(f"## Open assumptions ({len(m['open_assumptions'])})")
    lines.append("")
    if m["open_assumptions"]:
        for a in m["open_assumptions"]:
            lines.append(f"- **{a.get('id', '?')}**: {a.get('text', '')} (source: {a.get('source', '—')})")
    else:
        lines.append("None.")
    lines.append("")
    return "\n".join(lines)


def render_csv(m: dict) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["category", "id", "item", "source", "status"])
    for r in m["rows"]:
        w.writerow([r["category"], r["id"], r["label"], r["source"] or "", r["status"]])
    return buf.getvalue()


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    flags = {a.split("=")[0]: (a.split("=")[1] if "=" in a else True) for a in argv if a.startswith("--")}
    if len(args) != 1:
        print(__doc__)
        return 2
    spec_path = Path(args[0])
    if not spec_path.is_file():
        print(f"Not a file: {spec_path}", file=sys.stderr)
        return 2
    try:
        spec = load_yaml_or_json(spec_path)
    except Exception as e:
        print(f"Could not load spec: {e}", file=sys.stderr)
        return 2

    m = build_matrix(spec)

    if flags.get("--json"):
        print(json.dumps(m, indent=2, ensure_ascii=False))
    else:
        md = render_markdown(m)
        out = flags.get("--out")
        if isinstance(out, str):
            Path(out).parent.mkdir(parents=True, exist_ok=True)
            Path(out).write_text(md, encoding="utf-8")
            print(f"Wrote {out}")
        else:
            print(md)
        csv_out = flags.get("--csv")
        if isinstance(csv_out, str):
            Path(csv_out).parent.mkdir(parents=True, exist_ok=True)
            Path(csv_out).write_text(render_csv(m), encoding="utf-8")
            print(f"Wrote {csv_out}")

    strict = "--strict" in flags
    if m["unsourced"]:
        return 1
    if strict and (m["open_questions"] or m["open_assumptions"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
