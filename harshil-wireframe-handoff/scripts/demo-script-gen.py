#!/usr/bin/env python3
"""
Generate a per-role, timed live-demo script from docs/analysis/spec.yaml.

Usage:
    python scripts/demo-script-gen.py SPEC_PATH [--out=docs/handoff/demo-script.md] [--json]

Deterministic: the same spec always produces the same script (steps follow the spec's own
role/page/workflow order, not a random or LLM-written narrative). Fill in your own delivery —
this is the beat sheet, not the patter.

Warns (does not fail) when:
  - a demoProfile's role has no page with a workflow it can act on (nothing to demo but static pages)
  - an internal role has no demoProfile at all (cannot be scripted)
  - no page is marked public: true (no public-visitor section to generate)

Exit code: 0 always for a loadable spec (this is a generator, not a validator); 2 = bad invocation.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from hlib import as_list, entity_by_id, page_by_key  # noqa: E402
from hlib import load_yaml_or_json  # noqa: E402

STEP_MINUTES = {"login": 0.5, "navigate": 0.5, "transition": 1.0, "report": 1.0, "public": 1.0, "note": 0.0}


def format_trigger(transition: dict, spec: dict | None = None, entity_id: str | None = None) -> str:
    after = transition.get("after")
    if isinstance(after, dict) and "days" in after:
        src = after.get("from", "enteredState")
        if src not in ("createdAt", "enteredState") and spec is not None and entity_id is not None:
            ent = entity_by_id(spec, entity_id) or {}
            fdef = next((f for f in as_list(ent.get("fields")) if f.get("id") == src), None)
            if fdef and fdef.get("label"):
                src = fdef["label"].lower()
        return f"{after['days']} day(s) after {src}"
    when = transition.get("when")
    if when:
        return str(when)
    return "a system condition"


def workflow_for_page(spec: dict, page: dict) -> dict | None:
    wf_id = page.get("workflow")
    if not wf_id:
        return None
    for w in as_list(spec.get("workflows")):
        if w.get("id") == wf_id:
            return w
    return None


def walk_workflow_path(workflow: dict, role: str) -> tuple[list[dict], list[dict]]:
    """Returns (human_path, system_notes). human_path is an ordered list of transitions this
    role can perform, walked from `initial` by always taking the first role-eligible transition
    out of the current state (a simple, deterministic demo path — not every possible path)."""
    states = workflow.get("states", {}) or {}
    transitions = as_list(workflow.get("transitions"))
    state = workflow.get("initial")
    human_path: list[dict] = []
    system_notes: list[dict] = []
    visited = set()
    while state and state not in visited:
        visited.add(state)
        outgoing = [t for t in transitions if state in (t.get("from") if isinstance(t.get("from"), list) else [t.get("from")])]
        human = [t for t in outgoing if role in as_list(t.get("roles"))]
        system = [t for t in outgoing if t.get("trigger") == "system"]
        for t in system:
            if t not in system_notes:
                system_notes.append(t)
        if not human:
            break
        chosen = human[0]
        human_path.append(chosen)
        state = chosen.get("to")
        kind = (states.get(state) or {}).get("kind")
        if kind in ("final-success", "final-failure"):
            break
    return human_path, system_notes


def build_script(spec: dict) -> dict:
    roles = {r["id"]: r for r in as_list(spec.get("roles")) if "id" in r}
    internal_role_ids = {rid for rid, r in roles.items() if r.get("type", "internal") == "internal"}
    profiles = as_list(spec.get("demoProfiles"))
    permissions = spec.get("permissions") or {}
    warnings: list[str] = []

    roles_with_profile = {p["role"] for p in profiles if "role" in p}
    for rid in sorted(internal_role_ids - roles_with_profile):
        warnings.append(f"internal role '{rid}' has no demoProfile — cannot be scripted")

    scenes: list[dict] = []
    for profile in profiles:
        rid = profile.get("role")
        role = roles.get(rid, {})
        steps: list[dict] = []
        steps.append({"kind": "login", "text": f"Log in as {profile.get('name', rid)} ({profile.get('username', rid)})"})
        home = role.get("home")
        if home:
            hp = page_by_key(spec, home)
            steps.append({"kind": "navigate", "text": f"Land on {(hp or {}).get('label', home)}"})

        role_pages = permissions.get(rid, {})
        had_workflow = False
        for page_key, actions in role_pages.items():
            page = page_by_key(spec, page_key)
            if not page:
                continue
            wf = workflow_for_page(spec, page)
            if not wf:
                if page.get("type") in ("report", "report-index"):
                    steps.append({"kind": "report", "text": f"Open the {page.get('label', page_key)} report and drill into one data point"})
                continue
            had_workflow = True
            steps.append({"kind": "navigate", "text": f"Open {page.get('label', page_key)}, select a record in its starting status"})
            path, system_notes = walk_workflow_path(wf, rid)
            for t in path:
                req = as_list(t.get("requires"))
                extra = f" (enter {', '.join(req)})" if req else ""
                steps.append({"kind": "transition", "text": f"Perform '{t.get('action', t.get('id'))}'{extra} — moves to {t.get('to')}"})
            for n in system_notes:
                when = format_trigger(n, spec, wf.get("entity"))
                steps.append({"kind": "note", "text": f"Mention: the system will auto-'{n.get('action', n.get('id'))}' ({when}) if nobody acts"})
        if not had_workflow:
            warnings.append(f"role '{rid}' has no permitted page tied to a workflow — nothing dynamic to demo for this role")

        minutes = round(sum(STEP_MINUTES.get(s["kind"], 0.5) for s in steps), 1)
        scenes.append({"role": rid, "label": role.get("label", rid), "steps": steps, "minutes": minutes})

    public_pages = [p for p in as_list(spec.get("pages")) if p.get("public")]
    public_scene = None
    if public_pages:
        steps = []
        story = spec.get("story")
        if story:
            steps.append({"kind": "note", "text": "Open the landing page and read the one-paragraph story aloud"})
        for p in public_pages:
            steps.append({"kind": "public", "text": f"Open {p.get('label', p.get('key'))} ({p.get('type')}) — no login required"})
        minutes = round(sum(STEP_MINUTES.get(s["kind"], 0.5) for s in steps), 1)
        public_scene = {"steps": steps, "minutes": minutes}
    else:
        warnings.append("no page is marked public: true — no public-visitor section generated")

    return {"project": (spec.get("project") or {}).get("name", "(unnamed project)"), "scenes": scenes, "public_scene": public_scene, "warnings": warnings}


def render_markdown(script: dict) -> str:
    lines = [f"# Demo Script — {script['project']}", ""]
    total = sum(s["minutes"] for s in script["scenes"]) + (script["public_scene"]["minutes"] if script["public_scene"] else 0)
    lines.append(f"Estimated total runtime: ~{total:.1f} minutes across {len(script['scenes']) + (1 if script['public_scene'] else 0)} scene(s).")
    lines.append("")
    if script["public_scene"]:
        lines.append(f"## Scene 0 — Public visitor (~{script['public_scene']['minutes']:.1f} min)")
        lines.append("")
        for s in script["public_scene"]["steps"]:
            lines.append(f"- {s['text']}")
        lines.append("")
    for i, scene in enumerate(script["scenes"], 1):
        lines.append(f"## Scene {i} — {scene['label']} (~{scene['minutes']:.1f} min)")
        lines.append("")
        for s in scene["steps"]:
            lines.append(f"- {s['text']}")
        lines.append("")
    if script["warnings"]:
        lines.append("## Generator warnings")
        lines.append("")
        for w in script["warnings"]:
            lines.append(f"- {w}")
        lines.append("")
    return "\n".join(lines)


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

    script = build_script(spec)
    if flags.get("--json"):
        print(json.dumps(script, indent=2, ensure_ascii=False))
        return 0
    md = render_markdown(script)
    out = flags.get("--out")
    if isinstance(out, str):
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(md, encoding="utf-8")
        print(f"Wrote {out} ({len(script['scenes'])} scene(s), {len(script['warnings'])} warning(s))")
    else:
        print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
