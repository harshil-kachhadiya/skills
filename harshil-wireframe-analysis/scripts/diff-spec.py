#!/usr/bin/env python3
"""
Compare two versions of a spec and list what changed plus the build impact.
Use for change requests: copy spec.yaml to spec.v<N>.yaml before editing, then diff.

Usage:
    python scripts/diff-spec.py OLD_SPEC NEW_SPEC [--json] [--out FILE.md]

Reports added / removed / changed: roles, entities and fields, workflows (states, transitions),
pages, permission cells, reports, notifications, integrations, questions, assumptions.
Impact lists the pages, dashboards, seed data, tests and docs the build must revisit.
Exit code: 0 = compared (with or without differences), 2 = bad invocation.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import speclib as S

L = S.as_list


def diff_maps(old: dict, new: dict) -> dict:
    added = sorted(set(new) - set(old))
    removed = sorted(set(old) - set(new))
    changed = sorted(k for k in set(old) & set(new) if old[k] != new[k])
    return {"added": added, "removed": removed, "changed": changed}


def field_changes(old_e: dict, new_e: dict) -> dict:
    return diff_maps(S.by_id(old_e.get("fields")), S.by_id(new_e.get("fields")))


def perm_cells(spec: dict) -> dict:
    out = {}
    for role, pmap in (spec.get("permissions") or {}).items():
        for page, acts in (pmap or {}).items():
            out[f"{role}.{page}"] = sorted(L(acts))
    return out


def compare(old: dict, new: dict) -> dict:
    res: dict = {}
    res["project"] = sorted(k for k in set(old.get("project") or {}) | set(new.get("project") or {}) if (old.get("project") or {}).get(k) != (new.get("project") or {}).get(k))
    res["roles"] = diff_maps(S.by_id(old.get("roles")), S.by_id(new.get("roles")))
    oe, ne = S.by_id(old.get("entities")), S.by_id(new.get("entities"))
    res["entities"] = diff_maps(oe, ne)
    res["fields"] = {eid: field_changes(oe[eid], ne[eid]) for eid in res["entities"]["changed"]}
    ow, nw = S.by_id(old.get("workflows")), S.by_id(new.get("workflows"))
    res["workflows"] = diff_maps(ow, nw)
    res["workflowDetail"] = {}
    for wid in res["workflows"]["changed"]:
        res["workflowDetail"][wid] = {
            "states": diff_maps(ow[wid].get("states") or {}, nw[wid].get("states") or {}),
            "transitions": diff_maps(S.by_id(ow[wid].get("transitions")), S.by_id(nw[wid].get("transitions"))),
        }
    res["pages"] = diff_maps(S.by_id(old.get("pages"), "key"), S.by_id(new.get("pages"), "key"))
    oc, nc = perm_cells(old), perm_cells(new)
    res["permissions"] = {"added": sorted(set(nc) - set(oc)), "removed": sorted(set(oc) - set(nc)),
                          "changed": [f"{k}: {oc[k]} → {nc[k]}" for k in sorted(set(oc) & set(nc)) if oc[k] != nc[k]]}
    for sec in ("reports", "notifications", "integrations", "questions", "assumptions", "demoProfiles"):
        res[sec] = diff_maps(S.by_id(old.get(sec)), S.by_id(new.get(sec)))
    res["story"] = sorted(k for k in S.STORY_KEYS if (old.get("story") or {}).get(k) != (new.get("story") or {}).get(k))
    res["impact"] = impact(old, new, res)
    return res


def impact(old: dict, new: dict, d: dict) -> list[str]:
    out: list[str] = []
    pages_new = S.by_id(new.get("pages"), "key")
    pages_old = S.by_id(old.get("pages"), "key")
    all_pages = {**pages_old, **pages_new}

    def pages_for_entity(eid):
        return sorted(k for k, p in all_pages.items() if p.get("entity") == eid)

    def pages_for_workflow(wid):
        return sorted(k for k, p in all_pages.items() if p.get("workflow") == wid)

    for r in d["roles"]["added"]:
        out.append(f"New role '{r}': dashboard component, navigation, permission column, demo profile(s), role-journey E2E test, landing 'roles' section")
    for r in d["roles"]["removed"]:
        out.append(f"Removed role '{r}': delete its dashboard, demo profiles, permission column, tests; check workflow transitions and notifications that named it")
    for r in d["roles"]["changed"]:
        out.append(f"Changed role '{r}': review its dashboard KPIs, data scope filters and home route")
    for e in d["entities"]["added"]:
        out.append(f"New entity '{e}': model type, seed data, repository, pages")
    for e in d["entities"]["removed"]:
        out.append(f"Removed entity '{e}': model, seed, repository, pages {pages_for_entity(e)}, references from other entities")
    for e, fc in d["fields"].items():
        if fc["added"] or fc["removed"] or fc["changed"]:
            out.append(f"Entity '{e}' fields +{fc['added']} -{fc['removed']} ~{fc['changed']}: forms, validation schema, seed data, table columns, exports, Alt+Z pools; pages {pages_for_entity(e)}")
    for w in d["workflows"]["added"] + d["workflows"]["removed"]:
        out.append(f"Workflow '{w}' added/removed: workflow definition, Workflow Guide, landing workflow section, seed histories, tests")
    for w, wd in d["workflowDetail"].items():
        out.append(f"Workflow '{w}' states {wd['states']} transitions {wd['transitions']}: regenerate definition, guide diagram, status badges, seed histories (must stay legal), dashboards counting these states, notification events; pages {pages_for_workflow(w)}")
    for p in d["pages"]["added"]:
        out.append(f"New page '{p}': route, navigation entry, permission row, breadcrumbs, tests")
    for p in d["pages"]["removed"]:
        out.append(f"Removed page '{p}': route, navigation, permission row, links from dashboards/related pages")
    for p in d["pages"]["changed"]:
        out.append(f"Changed page '{p}': review route/type/actions/purpose")
    if any(d["permissions"].values()):
        out.append(f"Permission cells changed ({sum(len(v) for v in d['permissions'].values())}): config/permissions.ts, permission tests, nav snapshots per role")
    for sec in ("reports", "notifications", "integrations"):
        if any(d[sec].values()):
            out.append(f"{sec.capitalize()} changed {d[sec]}: definitions, seed data, tests")
    if d["story"]:
        out.append(f"Landing story changed {d['story']}: landing copy")
    if d["project"]:
        out.append(f"Project settings changed {d['project']}: review tier/pattern/languages implications")
    if any(d["demoProfiles"].values()):
        out.append("Demo profiles changed: demo login panel and seed users")
    out.append("Always: re-run validate-spec.py, render-docs.py, then the build's tests")
    return out


def to_markdown(d: dict, old: str, new: str) -> str:
    lines = [f"# Spec change report\n", f"`{old}` → `{new}`\n", "## Changes\n"]
    for sec in ("roles", "entities", "workflows", "pages", "reports", "notifications", "integrations", "questions", "assumptions", "demoProfiles"):
        v = d[sec]
        if any(v.values()):
            lines.append(f"- **{sec}**: added {v['added']} · removed {v['removed']} · changed {v['changed']}")
    for e, fc in d["fields"].items():
        if any(fc.values()):
            lines.append(f"- **fields of {e}**: added {fc['added']} · removed {fc['removed']} · changed {fc['changed']}")
    for w, wd in d["workflowDetail"].items():
        lines.append(f"- **workflow {w}**: states {wd['states']} · transitions {wd['transitions']}")
    if any(d["permissions"].values()):
        lines.append(f"- **permissions**: added {d['permissions']['added']} · removed {d['permissions']['removed']} · changed {d['permissions']['changed']}")
    if d["story"]:
        lines.append(f"- **story**: {d['story']}")
    if d["project"]:
        lines.append(f"- **project**: {d['project']}")
    if len(lines) == 3:
        lines.append("_No differences._")
    lines.append("\n## Build impact\n")
    lines += [f"- {x}" for x in d["impact"]]
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    out_file = None
    if "--out" in argv:
        i = argv.index("--out")
        if i + 1 >= len(argv):
            print("--out needs a file path")
            return 2
        out_file = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 2:
        print(__doc__)
        return 2
    d = compare(S.load_spec(args[0]), S.load_spec(args[1]))
    if "--json" in argv:
        print(json.dumps(d, indent=2, ensure_ascii=False))
    else:
        md = to_markdown(d, args[0], args[1])
        print(md)
        if out_file:
            Path(out_file).write_text(md, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
