# Demo Script Design

## Contents
1. How demo-script-gen.py builds a scene
2. Reading the generator's warnings
3. What to add by hand
4. Timing and pacing
5. Delivering it

## 1. How demo-script-gen.py builds a scene

For each entry in `spec.yaml`'s `demoProfiles`, the generator builds one scene: log in, land on the role's `home` page (if set), then for every page that role has permission on, either a report drill-down beat (report-type pages) or — if the page is tied to a `workflow` — a walk of that workflow from its `initial` state, always taking the first transition the role is allowed to perform, stopping at a `final-success`/`final-failure` state. A `trigger: system` transition the role would otherwise hit is not something to click; it becomes a spoken note ("mention: the system will auto-X after N days") instead. A dedicated Scene 0 covers every `public: true` page for visitors who never log in, opening with the spec's `story` paragraph if one is present.

This produces *a* valid path through the workflow, not every possible path — demoing a reject/return loop or a parallel-approval quorum needs a second pass added by hand (§3), since the generator always takes the first eligible transition at each state.

## 2. Reading the generator's warnings

- `internal role 'X' has no demoProfile` — nobody can log in as that role; add one to `spec.yaml` before the demo, not just to the script.
- `role 'X' has no permitted page tied to a workflow` — the role only reaches static/master pages; either that's accurate (some roles genuinely only configure masters) or a permissions gap worth checking against the spec's own role `responsibilities`.
- `no page is marked public: true` — Scene 0 was skipped; confirm that's right for this project (an all-internal system has no public scene) rather than assuming a generator bug.

## 3. What to add by hand

The generator gives you the spine, not the whole performance. Add, per references/qa-methodology.md's spirit of "a test that didn't run isn't a pass":
- A second workflow pass for a reject/return/escalation path, if that's part of the story worth telling.
- Concrete, realistic demo values to reference in narration (an actual category name, a realistic subject line) rather than reading out seed IDs.
- Transition points between scenes ("now let's see the same record from the supervisor's side").
- Anything the spec's own `story` paragraph promises that isn't mechanically a page/workflow step (a tone, an emotional beat).

## 4. Timing and pacing

The generator's per-step estimate (login 0.5 min, navigation 0.5 min, a workflow action 1 min, a report 1 min) is a planning number, not a script to read at — a live demo always runs longer than the sum once you're actually talking. Treat the printed total as a floor, and rehearse once before trusting it for a scheduled slot.

## 5. Delivering it

The generated Markdown is the rehearsal script, not necessarily the leave-behind. If the person wants a deck or a one-page handout instead, say so and use `pptx`/`docs` (if installed) to reformat the same generated content rather than rewriting it from scratch.
