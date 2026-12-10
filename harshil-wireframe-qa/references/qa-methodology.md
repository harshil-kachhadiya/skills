# QA Methodology

## Contents
1. What this skill is testing
2. The three layers
3. Picking a mode
4. What "done" means
5. Working without a spec.yaml
6. Working on a wireframe this skill family didn't build
7. Regression re-checks

## 1. What this skill is testing

A wireframe built by `harshil-wireframe-skill` (or anything similar) has no real backend: every record lives in browser storage, every workflow transition is a client-side state change, every permission check is a UI guard, not a security boundary. That changes what "testing" means:

- There is no API to hit with a test runner. The only way to know a button works is to click it.
- "Functional correctness" mostly means: does the UI let a role do what its permissions say, and refuse what they don't; does a workflow action actually change status/history/notifications/audit together; does data created on one page show up everywhere it should.
- "Security" is out of scope by definition — frontend permission checks are not security (the build skill says so, and this skill repeats it rather than pretending otherwise).

## 2. The three layers

1. **Static** (`spec-trace.py`, `a11y-scan.py`, and the build skill's own `validate-project.py` if it applies) — fast, repeatable, but regex-based: it finds *candidates*, not confirmed defects. Read references/spec-traceability.md and references/accessibility-checklist.md for exactly what each one can and cannot see.
2. **Functional walkthrough** (a browser tool, driven by you) — the only layer that proves a control actually works, for a specific role, right now. See references/functional-checklist.md.
3. **Visual/accessibility manual pass** (screenshots + keyboard + contrast) — the only layer that catches what no regex can: does it actually look right, can a keyboard-only user actually finish a task. See references/responsive-visual-review.md and references/accessibility-checklist.md.

A report built from layer 1 alone is not a QA report, it's a lint result. All three layers feed `report-compile.py` (static scans as `--spec-trace`/`--a11y` JSON, layers 2–3 as `defects.yaml` + `coverage.yaml`).

## 3. Picking a mode

Use SKILL.md's Modes table. Default to Full QA review unless the person has clearly scoped the ask down to "just check accessibility" or "just check it matches the spec" — in that case say so back to them before skipping the walkthrough, so they know the resulting report only covers what they asked for.

## 4. What "done" means

Not "I clicked around and it seemed fine." Done means: every role on the qa-plan was walked (coverage.yaml has no `false`), every static finding was triaged (confirmed into defects.yaml or dismissed with a reason), and `report-compile.py` ran and printed a verdict you then acted on or reported honestly.

## 5. Working without a spec.yaml

Most builds will have one if they came from `harshil-wireframe-analysis`. If not, skip `spec-trace.py` (there's nothing to diff against) and derive the walkthrough plan directly from the build: read `config/roles.ts`, `config/routes.ts`, `config/permissions.ts` (or their equivalents) to get the role list, page list and permission matrix, and use those as the qa-plan's source of truth instead of a spec. Note in the final report that this was a build-only review with no external spec to check against — that is a real limitation, not a detail to leave out.

## 6. Working on a wireframe this skill family didn't build

Nothing here requires `harshil-wireframe-skill` to have built the project. If the config-file conventions differ (routes/roles/permissions live somewhere else, or in a different shape), `spec-trace.py` will say so via `config-file-not-found` rather than silently finding nothing — read its output, and if needed point it at the right files or fall back to a manual qa-plan built by reading the code yourself. `a11y-scan.py` works on any `.tsx`/`.jsx`/`.html`/`.vue` source regardless of who wrote it.

## 7. Regression re-checks

After fixes land, re-run Phase 2's scans and re-walk only the roles/pages that changed or had open defects — walking everything again from scratch is wasted effort once most of a build is already proven. Re-run `report-compile.py` with the updated `defects.yaml` (open defects marked `fixed` or `wontfix` with a reason) and compare the new blockers list against the previous report's; say plainly what moved and what is still open.
