---
name: harshil-wireframe-qa
description: Reviews and tests an enterprise wireframe or demo app (Next.js/React/TypeScript; built with harshil-wireframe-skill or by anyone else) for functional correctness, permission enforcement, accessibility and visual quality, compiling one graded report with a ready-to-demo/needs-fixes gate. When docs/analysis/spec.yaml exists, statically cross-checks routes/roles/permissions against it. Drives a role-by-role functional walkthrough, a responsive/visual pass, and a static accessibility scan, rolling defects and coverage into the report. Use when asked to test, QA, review, audit, sign off, or report on a wireframe, prototype, demo app or admin portal; to check a build against its spec or permission matrix; to run an accessibility or responsive pass; or to decide if a build is ready to demo.
---

# Enterprise Wireframe QA

Turns "is this build any good" into a run, not a guess: static checks, a real role-by-role walkthrough, an accessibility pass, and one report that says Ready to demo or Needs fixes and why.

Philosophy: **a test that didn't run isn't a pass.** Every claim in the final report traces to something this skill, or the person running it, actually did.

## Modes

| Mode | When |
|---|---|
| Full QA review | Default. A build to certify before a demo or handoff. Runs every phase below. |
| Spec-traceability only | Only "does the build match spec.yaml" is wanted — Phase 1–2, skip 3–7. |
| Accessibility-only pass | Only an a11y check is wanted — Phase 1, 2 (a11y-scan.py only), 5, skip the rest. |
| Regression re-check | Re-run after fixes. Re-run the same scans, re-walk only what changed or was previously open, diff the new report's defect list against the previous one. |

## Not for

Backend/API testing, load/performance testing, or security penetration testing — this reviews frontend behavior only (see rule 7). Not for a project with no UI yet — there is nothing to walk.

## Reference map — read before the matching phase

| Phase / task | Read first |
|---|---|
| Overall approach, which mode fits | [references/qa-methodology.md](references/qa-methodology.md) |
| 1–2 Spec vs build cross-check, or its absence | [references/spec-traceability.md](references/spec-traceability.md) |
| 4 Role-by-role functional walkthrough | [references/functional-checklist.md](references/functional-checklist.md) |
| 5 Accessibility pass (static + manual) | [references/accessibility-checklist.md](references/accessibility-checklist.md) |
| 6 Responsive & visual pass | [references/responsive-visual-review.md](references/responsive-visual-review.md) |
| 7–8 Severity, triage, the gate | [references/severity-and-gating.md](references/severity-and-gating.md) |

Templates (copy into the project's `docs/qa/` folder and fill in as you go — not after the fact):
[qa-plan](templates/qa-plan-template.md) ·
[defects](templates/defects-template.yaml) ·
[coverage](templates/coverage-template.yaml)

## Companion skills — use when installed

Before the matching phase, check the available-skills list. Load a present companion with the Skill tool and follow it alongside this skill; continue without it if absent.

| Phase | Companion skill (if listed) | Use it for |
|---|---|---|
| 1 | `harshil-wireframe-analysis` | reading/interpreting `docs/analysis/spec.yaml` if traceability is wanted |
| 2 | `harshil-wireframe-skill` | its own `validate-project.py`, if the build was made with it — run that instead of re-deriving its build-time rules here |
| 1 | `headroom` | a very large codebase to scope before scanning |
| 4, 6 | `webapp-testing`, `built-in-browser` or `chrome-browser` | the actual click-through, screenshots, console/network errors |
| 5, 6 | `dataviz` | the contrast-ratio validator, for exact token hex values if charts/dashboards are in scope |

Record which companions were actually used in the final report (rule 9).

## Execution workflow

Track these phases as a task list. Do not skip to the report.

### Phase 1 — Scope
Find the project root. Look for `docs/analysis/spec.yaml` (or `.json`) — if present, this is a full spec-traceability review; if absent, read spec-traceability.md §"No spec.yaml" and treat the build's own routes/roles/permissions as the baseline instead. Check whether `harshil-wireframe-skill` was used to build it (its reference files or `validate-project.py` present under `scripts/` is a tell) — if so, note to run that script too in Phase 2. Get the project running (dev server or the static export) so a browser tool can reach it.

### Phase 2 — Static scans
If the project was built with `harshil-wireframe-skill`, run its `validate-project.py <project-root>` first and fix/record anything it finds — do not re-check those rules here. Then, if `spec.yaml` exists, run `python scripts/spec-trace.py <spec.yaml> <project-root> --json` and save the output. Always run `python scripts/a11y-scan.py <project-root> --json` and save the output. Every finding from both is a thing to verify in Phases 4–7, not an automatic defect (rule 5).

### Phase 3 — QA plan
Fill `templates/qa-plan-template.md` into `docs/qa/qa-plan.md`: one section per role, every page that role can reach, and for each page what to exercise (from `spec.yaml`'s `demoProfiles`/`permissions`/`pages` if present, else from the build's own role and permission config). This is the walkthrough script for Phase 4 — do not improvise it live.

### Phase 4 — Functional walkthrough
Using a browser tool, log in as each demo profile and walk every page on the qa-plan per functional-checklist.md: full CRUD where permitted, permission-gated controls actually hidden/disabled where not, Alt+Z autofill, pagination incl. Go-to-page, toasts, workflow actions and their effect on status/history/notifications/audit, reports/exports, reset-to-seed. Log every defect found straight into `docs/qa/defects.yaml` (schema: templates/defects-template.yaml) with a concrete repro — and log what you actually covered into `docs/qa/coverage.yaml` (templates/coverage-template.yaml) as you go, not reconstructed afterward from memory (rule 1).

### Phase 5 — Accessibility (manual)
Do the checks the static scan cannot: full keyboard-only task completion, a screen-reader spot check, 200% zoom, `prefers-reduced-motion`, and (with `dataviz`'s validator, if installed) the real contrast ratio of the design tokens actually used — per accessibility-checklist.md. Log defects the same way as Phase 4.

### Phase 6 — Responsive & visual
Screenshot each breakpoint (360/768/1024/1440) per responsive-visual-review.md; look for overlap, clipped text, horizontal scroll on mobile, broken images, dark-mode contrast. Log defects the same way.

### Phase 7 — Triage
Go through every static-scan finding from Phase 2 and confirm each as a real defect (add it to `defects.yaml` with its real severity) or dismiss it with a one-line reason in the report — never drop it silently (rule 5). Assign severity by actual impact per severity-and-gating.md, not by how it will make the report look (rule 3).

### Phase 8 — Compile report
Run:
```
python scripts/report-compile.py --defects docs/qa/defects.yaml --coverage docs/qa/coverage.yaml \
  --spec-trace <phase-2 spec-trace.json, if any> --a11y <phase-2 a11y.json> \
  --project "<name>" --date "<today>" --expected-roles <comma-separated internal role ids> \
  --out docs/qa/final-qa-report.md
```
Read the verdict it prints (exit code 0 = Ready to demo, 1 = Needs fixes). Act on it — don't present a "Needs fixes" build as ready, and don't hide the blockers list.

### Phase 9 — Reset
Reset demo data to seed so the project is left clean for whoever opens it next.

## Non-negotiable rules

1. Never mark a role or page as covered (a `true` in `coverage.yaml`) without actually exercising it with a tool in this session. Reading the source is not a substitute for the walkthrough.
2. Never tell the user a build is ready to demo when `report-compile.py` says Needs fixes. Report the verdict and the blockers plainly.
3. Severity reflects actual impact, not how it reads — a role bypassing its own permission wall is Critical however small the click that triggered it.
4. Every defect needs a concrete repro: the exact role, page and action. "Something feels off" is not a defect entry.
5. `spec-trace.py` and `a11y-scan.py` are regex-based static scanners, not a compiler or a browser — every finding is something to verify, never an automatic defect. A finding you judge to be noise still gets one line in the report saying why, not silent removal.
6. If the project was built with `harshil-wireframe-skill`, run its own `validate-project.py` rather than re-implementing its build-time rules here.
7. Review frontend behavior only. If the app under review has a real backend — anyone's, in any language, including .NET — do not test, audit, or change it; treat it as a black box and say so is out of scope.
8. Do not claim a test ran if it did not. Do not soften a "Needs fixes" verdict into "mostly ready" when reporting back.
9. Record which companion skills were actually used in the final report.

## Maintaining this skill

After editing, run `python scripts/validate-skill.py` (it also runs `scripts/tests/test_scripts.py` against the bundled fixtures in `evals/fixtures/`) and re-check [evals/scenarios.md](evals/scenarios.md).

## Required tools

- Python 3.8+ for `scripts/` (standard library only; PyYAML used if present, for `.yaml` inputs — `.json` works with no dependency).
- A browser tool (`built-in-browser`, `chrome-browser`, or a `webapp-testing`-style skill) to actually reach the running project for Phases 4 and 6 — this skill's own scripts never drive a browser.

Scripts — **run**, do not read:
- `python scripts/spec-trace.py <spec.yaml> <project-root> [--json] [--strict]` — static cross-check of the build's routes/roles/permissions against the spec.
- `python scripts/a11y-scan.py <project-root> [--json] [--strict]` — static accessibility scan.
- `python scripts/report-compile.py --defects <file> --coverage <file> [--spec-trace <json>] [--a11y <json>] [--expected-roles a,b] --out <file.md>` — compiles the final graded report; exit code is the gate result.
- `python scripts/validate-skill.py [skill-dir]` — validates this skill's own structure and runs its test suite.
