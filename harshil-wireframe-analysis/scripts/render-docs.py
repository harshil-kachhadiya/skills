#!/usr/bin/env python3
"""
Render human-readable analysis documents from spec.yaml. The spec stays the single source of truth;
the generated files carry a "do not edit" banner and are regenerated after every spec change.

Usage:
    python scripts/render-docs.py SPEC [--out DIR] [--summary]

Writes (default DIR = folder of SPEC):
    README.md                    index + headline numbers
    01-project-analysis.md       overview, objectives, scope, sources, story, design inputs
    02-role-matrix.md            roles, scopes, responsibilities, dashboards, demo profiles
    03-page-inventory.md         pages by module with access, actions, sources; standard-page check
    04-workflow-inventory.md     states, transitions, Mermaid state diagrams
    05-permission-matrix.md      role × page V/A/E/D grid, data scopes
    06-data-model.md             entities, fields, masters, Mermaid ER diagram
    07-reports-notifications.md  reports, notifications, integrations
    08-questions-assumptions.md  open questions (ready to send) and assumptions log
--summary prints a short chat-ready summary instead of only the file list.
Run validate-spec.py first; rendering an invalid spec is refused.
"""
from __future__ import annotations

import importlib.util
import sys
from datetime import date
from pathlib import Path

import speclib as S

L = S.as_list
BANNER = "> Generated from `{spec}` by render-docs.py on {day}. Do not edit — change the spec and re-render.\n"


def esc(v) -> str:
    if v is None:
        return ""
    if isinstance(v, (list, tuple)):
        return ", ".join(esc(x) for x in v)
    if isinstance(v, dict):
        return "; ".join(f"{k}: {esc(x)}" for k, x in v.items())
    return str(v).replace("|", "\\|").replace("\n", " ")


def table(headers: list[str], rows: list[list]) -> str:
    if not rows:
        return "_None._\n"
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(esc(c) for c in row) + " |" for row in rows]
    return "\n".join(out) + "\n"


def mermaid_id(s: str) -> str:
    return "".join(ch if ch.isalnum() else "_" for ch in s)


def system_who(t) -> str:
    after = t.get("after") or {}
    if after.get("days"):
        return f"System, {after['days']} days after {'entering the state' if after.get('from') == 'enteredState' else 'creation'}"
    return f"System, when: {t.get('when')}"


def role_label(spec, rid):
    if rid == S.PUBLIC_ROLE:
        return "Public"
    return S.by_id(spec.get("roles")).get(rid, {}).get("label", rid)


def doc_project(spec):
    p = spec.get("project") or {}
    out = [f"# Project Analysis — {p.get('name')}\n", f"**Client:** {esc(p.get('client'))}  \n**Domain:** {esc(p.get('domain'))} · **Pattern:** {esc(p.get('pattern'))} · **Tier:** {esc(p.get('tier'))}  \n**Languages:** {esc(p.get('languages'))} · **Accessibility:** {esc(p.get('accessibility'))}\n"]
    out.append("## Overview\n")
    out.append(f"{esc(p.get('summary'))}\n\n- **Operator:** {esc(p.get('operator'))}\n- **Beneficiaries:** {esc(p.get('beneficiaries'))}\n- **Problem today:** {esc(p.get('problem'))}\n")
    out.append("## Objectives\n" + table(["Id", "Objective", "Measure", "Source"], [[o.get("id"), o.get("text"), o.get("measure"), o.get("source")] for o in L(p.get("objectives"))]))
    sc = p.get("scope") or {}
    out.append("## Scope\n**In scope**\n" + "".join(f"- {esc(x)}\n" for x in L(sc.get("in"))) + "\n**Out of scope**\n" + "".join(f"- {esc(x)}\n" for x in L(sc.get("out"))))
    out.append("## Source documents\n" + table(["Id", "Title", "File", "Pages"], [[s.get("id"), s.get("title"), s.get("file"), s.get("pages")] for s in L(spec.get("sources"))]))
    ou = (spec.get("orgUnits") or {}).get("levels")
    if ou:
        out.append(f"## Organisation hierarchy\n{' → '.join(map(str, ou))}\n")
    st = spec.get("story") or {}
    q = [("What is it?", "what"), ("Why does it exist?", "why"), ("What problems does it solve?", "problems"), ("Who uses it?", "users"),
         ("What happens after a request is submitted?", "afterSubmit"), ("Who receives it?", "receives"), ("Who reviews it?", "reviews"),
         ("Who decides?", "decides"), ("Where does it go next?", "next"), ("How is it completed?", "completion"), ("What reports exist?", "reports")]
    out.append("## Landing-page story (answers used by the build skill)\n" + table(["Question", "Answer"], [[a, st.get(k)] for a, k in q]))
    out.append("*Question 5 — what each role can do — is answered by 02-role-matrix.md.*\n")
    stack = p.get("stack") or {}
    out.append(f"## Technical context\n- Existing project: {esc(stack.get('existing'))}\n- Framework: {esc(stack.get('framework'))}\n- Notes: {esc(stack.get('notes'))}\n- Brand inputs: {esc(p.get('brandInputs'))}\n")
    return "\n".join(out)


def doc_roles(spec):
    out = ["# Role Matrix\n"]
    rows = [[r.get("id"), r.get("label"), r.get("type", "internal"), r.get("scope"), r.get("home"), r.get("description"), r.get("source")] for r in L(spec.get("roles"))]
    out.append(table(["Id", "Role", "Type", "Data scope", "Home", "Description", "Source"], rows))
    out.append("## Responsibilities\n")
    rr = []
    for r in L(spec.get("roles")):
        res = r.get("responsibilities") or {}
        rr.append([r.get("label"), res.get("creates"), res.get("actsOn"), res.get("approves"), res.get("monitors")])
    out.append(table(["Role", "Creates", "Acts on", "Approves", "Monitors"], rr))
    out.append("## Dashboard design per role\n")
    for r in S.internal_roles(spec):
        d = r.get("dashboard") or {}
        out.append(f"### {r.get('label')}\n")
        out.append(table(["KPI", "Definition"], [[k.get("label"), k.get("definition")] for k in L(d.get("kpis"))]))
        if d.get("queue"):
            out.append(f"**Work queue:** {esc(d.get('queue'))}\n")
        if L(d.get("charts")):
            out.append(table(["Question", "Chart"], [[c.get("question"), c.get("type")] for c in L(d.get("charts"))]))
    out.append("## Demo profiles\n" + table(["Id", "Name", "Designation", "Unit", "Role", "Story"], [[d.get("id"), d.get("name"), d.get("designation"), d.get("orgUnit"), role_label(spec, d.get("role")), d.get("story")] for d in L(spec.get("demoProfiles"))]))
    return "\n".join(out)


def doc_pages(spec):
    out = ["# Page Inventory\n"]
    pages = L(spec.get("pages"))
    modules: dict[str, list] = {}
    for p in pages:
        modules.setdefault(p.get("module", "other"), []).append(p)
    out.append(f"**{len(pages)} pages in {len(modules)} modules.**\n")
    for mod, ps in modules.items():
        out.append(f"## Module: {mod}\n")
        rows = []
        for p in ps:
            viewers = S.page_viewers(spec, p.get("key"))
            rows.append([p.get("key"), p.get("label"), p.get("route"), p.get("type"), ", ".join(role_label(spec, v) for v in viewers),
                         p.get("purpose"), p.get("entity"), p.get("actions"), p.get("parent") or p.get("related"), p.get("source")])
        out.append(table(["Key", "Page", "Route", "Type", "Who can view", "Purpose", "Entity", "Actions", "Parent / related", "Source"], rows))
    tier = (spec.get("project") or {}).get("tier", "full")
    present = {p.get("type") for p in pages}
    out.append(f"## Standard pages for tier '{tier}'\n" + "".join(f"- [{'x' if t in present else ' '}] {t}\n" for t in S.EXPECTED_BY_TIER.get(tier, [])))
    return "\n".join(out)


def doc_workflows(spec):
    out = ["# Workflow Inventory\n"]
    wfs = L(spec.get("workflows"))
    if not wfs:
        return out[0] + "\n_No workflows: this system has no stateful lifecycle in the requirement._\n"
    for wf in wfs:
        states = wf.get("states") or {}
        out.append(f"## {wf.get('label')} (`{wf.get('id')}`)\nEntity: `{wf.get('entity')}` · Actions gated by page `{wf.get('pageKey')}` · Initial: `{wf.get('initial')}`\n")
        out.append("### States\n" + table(["State", "Label", "Kind", "Owner", "SLA days", "Parallel", "Description"],
                   [[k, s.get("label"), s.get("kind"), role_label(spec, s.get("owner")) if s.get("owner") else "", s.get("slaDays"), s.get("parallel"), s.get("description")] for k, s in states.items()]))
        trs = L(wf.get("transitions"))
        out.append("### Transitions\n" + table(["Id", "From", "To", "Action", "Kind", "Who", "Requires", "Guard", "Notify", "Source"],
                   [[t.get("id"), t.get("from"), t.get("to"), t.get("action"), t.get("kind"),
                     system_who(t) if t.get("trigger") == "system" else ", ".join(role_label(spec, x) for x in L(t.get("roles"))),
                     t.get("requires"), t.get("guard"), t.get("notify"), t.get("source")] for t in trs]))
        lines = ["```mermaid", "stateDiagram-v2", f"    [*] --> {mermaid_id(str(wf.get('initial')))}"]
        for k, s in states.items():
            lines.append(f"    {mermaid_id(k)} : {str(s.get('label')).replace(':', ' -')}")
        for t in trs:
            who = "system" if t.get("trigger") == "system" else "/".join(role_label(spec, x) for x in L(t.get("roles")))
            for f in L(t.get("from")):
                label = f"{t.get('action')} ({who})".replace(":", " -").replace(";", ",")
                lines.append(f"    {mermaid_id(str(f))} --> {mermaid_id(str(t.get('to')))} : {label}")
        for k, s in states.items():
            if s.get("kind") in S.FINAL_KINDS:
                lines.append(f"    {mermaid_id(k)} --> [*]")
        lines.append("```")
        out.append("### Diagram\n" + "\n".join(lines) + "\n")
    return "\n".join(out)


def doc_permissions(spec):
    perms = spec.get("permissions") or {}
    roles = [r for r in L(spec.get("roles")) if r.get("type", "internal") == "internal"]
    out = ["# Permission Matrix\n", "V = view, A = add, E = edit, D = delete. Child pages inherit their parent. Public pages need no login.\n"]
    rows = []
    for p in L(spec.get("pages")):
        if p.get("parent"):
            continue
        if p.get("public"):
            rows.append([p.get("module"), p.get("key"), p.get("label")] + ["public"] * len(roles))
            continue
        cells = []
        for r in roles:
            acts = L((perms.get(r.get("id")) or {}).get(p.get("key")))
            cells.append(" ".join(a[0].upper() for a in ["view", "add", "edit", "delete"] if a in acts) or "—")
        rows.append([p.get("module"), p.get("key"), p.get("label")] + cells)
    out.append(table(["Module", "Key", "Page"] + [r.get("label") for r in roles], rows))
    out.append("## Data scope (row-level)\n" + table(["Role", "Scope"], [[r.get("label"), r.get("scope")] for r in roles]))
    out.append("\n> Frontend permission checks in the wireframe demonstrate behaviour only; a production backend must enforce the same matrix and scopes on every request.\n")
    return "\n".join(out)


def doc_data(spec):
    out = ["# Data Model\n"]
    ents = L(spec.get("entities"))
    for kind in ("transactional", "master", "system"):
        group = [e for e in ents if e.get("kind") == kind]
        if not group:
            continue
        out.append(f"## {kind.capitalize()} entities\n")
        for e in group:
            out.append(f"### {e.get('label')} (`{e.get('id')}`)\nId prefix `{esc(e.get('idPrefix'))}`" + (f" · Reference format `{e.get('refFormat')}`" if e.get("refFormat") else "") + (f" · Workflow `{e.get('workflow')}`" if e.get("workflow") else "") + f" · Source {esc(e.get('source'))}\n")
            out.append(table(["Field", "Label", "Type", "Required", "Validation", "Options / ref", "Depends on", "Sensitive", "Alt+Z kind"],
                       [[f.get("id"), f.get("label"), f.get("type"), "yes" if f.get("required") else "", f.get("validation"),
                         f.get("options") or f.get("ref"), f.get("dependsOn"), "yes" if f.get("sensitive") else "", f.get("autofill")] for f in L(e.get("fields"))]))
    lines = ["```mermaid", "erDiagram"]
    for e in ents:
        for f in L(e.get("fields")):
            if f.get("ref"):
                lines.append(f"    {mermaid_id(f['ref']).upper()} ||--o{{ {mermaid_id(e['id']).upper()} : \"{esc(f.get('label'))}\"")
    lines.append("```")
    if len(lines) > 3:
        out.append("## Relationships\n" + "\n".join(lines) + "\n")
    return "\n".join(out)


def doc_reports(spec):
    out = ["# Reports, Notifications and Integrations\n", "## Reports\n"]
    out.append(table(["Id", "Title", "Question", "Audience", "Dimensions", "Measures", "Filters", "Exports", "Source"],
               [[r.get("id"), r.get("title"), r.get("question"), ", ".join(role_label(spec, a) for a in L(r.get("audience"))), r.get("dimensions"), r.get("measures"), r.get("filters"), r.get("exports"), r.get("source")] for r in L(spec.get("reports"))]))
    out.append("## Notifications\n*Channels other than in-app are simulated in the wireframe.*\n\n" + table(["Id", "Event", "Recipients", "Channels", "Message", "Source"],
               [[n.get("id"), n.get("event"), n.get("recipients"), n.get("channels"), n.get("message"), n.get("source")] for n in L(spec.get("notifications"))]))
    out.append("## Integrations (simulated in the wireframe)\n" + table(["Id", "System", "Purpose", "Simulation", "Source"],
               [[i.get("id"), i.get("system"), i.get("purpose"), i.get("simulation"), i.get("source")] for i in L(spec.get("integrations"))]))
    return "\n".join(out)


def doc_questions(spec):
    qs = L(spec.get("questions"))
    open_q = [q for q in qs if q.get("status") == "open"]
    out = ["# Questions and Assumptions\n", f"## Open questions ({len(open_q)}) — send as one message\n"]
    if open_q:
        out.append("Reply with the number and 'yes' to accept the proposed default, or give the correct rule.\n")
        for q in open_q:
            out.append(f"{q.get('id')}. {esc(q.get('question'))}  \n   *Proposed default:* {esc(q.get('default'))}\n")
    else:
        out.append("_None._\n")
    out.append("## All questions\n" + table(["Id", "Question", "Default", "Blocks", "Status", "Answer"], [[q.get("id"), q.get("question"), q.get("default"), q.get("blocks"), q.get("status"), q.get("answer")] for q in qs]))
    out.append("## Assumptions log\n" + table(["Id", "Assumption", "Reason", "Impact if wrong", "Status"], [[a.get("id"), a.get("text"), a.get("reason"), a.get("impact"), a.get("status")] for a in L(spec.get("assumptions"))]))
    return "\n".join(out)


DOCS = [("01-project-analysis.md", doc_project), ("02-role-matrix.md", doc_roles), ("03-page-inventory.md", doc_pages),
        ("04-workflow-inventory.md", doc_workflows), ("05-permission-matrix.md", doc_permissions), ("06-data-model.md", doc_data),
        ("07-reports-notifications.md", doc_reports), ("08-questions-assumptions.md", doc_questions)]


def load_validator():
    path = Path(__file__).with_name("validate-spec.py")
    spec = importlib.util.spec_from_file_location("validate_spec", path)
    mod = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


def summary(spec, stats) -> str:
    p = spec.get("project") or {}
    pts = S.complexity(spec)
    roles = ", ".join(r.get("label") for r in S.internal_roles(spec))
    pub = [r.get("label") for r in L(spec.get("roles")) if r.get("type") == "public"]
    lines = [f"{p.get('name')} — {p.get('pattern')} system, tier {p.get('tier')}",
             f"Roles: {roles}" + (f"; public: {', '.join(pub)}" if pub else ""),
             f"Pages {stats['pages']} · workflows {stats['workflows']} ({stats['transitions']} transitions) · entities {stats['entities']} ({stats['masters']} masters) · reports {stats['reports']}",
             f"Complexity points {pts['total']} (pages {pts['pages']}, workflows {pts['workflows']}, integrations {pts['integrations']}, extra dashboards {pts['roleDashboards']}) — relative size; convert with your team's own velocity",
             f"Open questions {stats['openQuestions']} · open assumptions {stats['openAssumptions']}"]
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    out_dir = None
    if "--out" in argv:
        i = argv.index("--out")
        if i + 1 >= len(argv):
            print("--out needs a directory")
            return 2
        out_dir = Path(argv[i + 1])
        args = [a for a in args if a != argv[i + 1]]
    if len(args) != 1:
        print(__doc__)
        return 2
    spec_path = Path(args[0])
    spec = S.load_spec(spec_path)
    res, stats = load_validator().validate(spec)
    if res.errors:
        print(f"Refusing to render: spec has {len(res.errors)} error(s). Run validate-spec.py and fix them first.")
        for e in res.errors[:10]:
            print(f"  ERROR {e}")
        return 1
    out_dir = out_dir or spec_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    banner = BANNER.format(spec=spec_path.name, day=date.today().isoformat())
    written = []
    for name, fn in DOCS:
        (out_dir / name).write_text(banner + "\n" + fn(spec), encoding="utf-8")
        written.append(name)
    index = ["# Analysis — " + str((spec.get("project") or {}).get("name")), "", banner, "```", summary(spec, stats), "```", ""]
    index += [f"- [{n}]({n})" for n in written]
    if res.warnings:
        index += ["", f"## Validator warnings ({len(res.warnings)})", ""] + [f"- {w}" for w in res.warnings]
    (out_dir / "README.md").write_text("\n".join(index) + "\n", encoding="utf-8")
    print(f"Wrote {len(written) + 1} files to {out_dir}")
    if "--summary" in argv:
        print("\n" + summary(spec, stats))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
