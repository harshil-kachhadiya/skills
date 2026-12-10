---
name: harshil-wireframe-handoff
description: Prepares a QA'd enterprise wireframe (built with harshil-wireframe-skill, from spec.yaml made by harshil-wireframe-analysis) for a live demo and handoff to a backend/dev team. Generates a timed per-role demo script, an in-app guided tour and per-role tour steps, a requirement-traceability matrix (every role/entity/workflow/page mapped to its RFP/BRD source, open questions and assumptions called out), and a validated, backend-agnostic OpenAPI 3.0 contract from the data model and workflow transitions — spec only, never backend/server code. Use when asked to prepare a demo, demo script, or walkthrough for a wireframe; add a guided tour or onboarding walkthrough; produce a traceability matrix, RTM, or compliance matrix for an RFP response; or generate an OpenAPI/Swagger contract for the team building the real backend.
---

# Enterprise Wireframe Demo & Handoff

Turns a QA'd wireframe into the package other people act on: a script to present it, a tour so it explains itself, a matrix proving every requirement was addressed, and a contract the backend team can actually build against.

Philosophy: **everything here is generated from spec.yaml, not written freehand** — so it stays exactly as accurate as the spec, and a spec change regenerates all four outputs instead of leaving three of them stale.

## Modes

| Mode | Produces |
|---|---|
| Full handoff package | Demo script + tour steps + traceability matrix + OpenAPI contract (default) |
| Demo prep only | Demo script + tour steps — for a presentation, nothing for the dev team |
| Compliance/RTM only | Traceability matrix only — for an RFP response, feeds `rfp-proposal-prep` if installed |
| Contract only | OpenAPI contract only — for a backend team that already has everything else |

All four need `docs/analysis/spec.yaml` (from `harshil-wireframe-analysis`) — there's nothing to hand off without it. If it doesn't exist, say so and point back to that skill rather than improvising a spec here.

## Not for

Writing or scaffolding the backend itself, in any language or framework — see rule 1. Not a substitute for `harshil-wireframe-qa`: hand off a build that's still "Needs fixes" and say so plainly, don't quietly skip to packaging it as if QA passed.

## Reference map — read before the matching phase

| Phase / task | Read first |
|---|---|
| Overall approach, picking a mode | [references/handoff-methodology.md](references/handoff-methodology.md) |
| 1 Demo script | [references/demo-script-design.md](references/demo-script-design.md) |
| 2 Guided tour | [references/guided-tour-design.md](references/guided-tour-design.md) |
| 3 Traceability matrix | [references/traceability-matrix.md](references/traceability-matrix.md) |
| 4 OpenAPI contract | [references/openapi-contract.md](references/openapi-contract.md) |
| 5 Final check before handing anything off | [references/handoff-checklist.md](references/handoff-checklist.md) |

Templates (copy into the project's `docs/handoff/` folder):
[demo-script](templates/demo-script-template.md) (manual fallback if a spec section is thin) ·
[handoff-checklist](templates/handoff-checklist-template.md)

## Companion skills — use when installed

| Phase | Companion skill (if listed) | Use it for |
|---|---|---|
| all | `harshil-wireframe-analysis` | interpreting `spec.yaml` / `spec-format.md` if a field's meaning is unclear |
| 0 | `harshil-wireframe-qa` | confirming the build is actually Ready to demo before you package anything (rule 2) |
| 2 | `built-in-browser`, `chrome-browser`, or a `webapp-testing`-style skill | wiring `data-tour` attributes into the real app and taking a screenshot of the tour mid-run to sanity-check placement |
| 3 | `rfp-proposal-prep`, `rfp-query-prep` | feeding the generated traceability matrix into an actual bid response or pre-bid query list |
| 3 | `xlsx` | turning the generated CSV matrix into a formatted workbook, if the recipient wants `.xlsx` specifically |
| 1, 3, 4 | `docs`, `pptx` | turning the generated Markdown demo script or matrix into a doc/deck, if the recipient wants that format specifically |

## Execution workflow

Track these phases as a task list.

### Phase 0 — Confirm readiness
If `harshil-wireframe-qa` was run (its final report exists under `docs/qa/`), read its verdict. If it says Needs fixes, tell the user before producing anything else — a demo script and a contract for a build that isn't ready just moves the problem downstream (rule 2). If no QA report exists, say that plainly too; don't assume Ready.

### Phase 1 — Demo script
```
python scripts/demo-script-gen.py docs/analysis/spec.yaml --out=docs/handoff/demo-script.md
```
Read references/demo-script-design.md and the generator's own warnings (an internal role with no `demoProfile`, a role with nothing dynamic to show) — fix the spec or fill the gap by hand per templates/demo-script-template.md, don't ship a script with an unscripted role.

### Phase 2 — Guided tour
```
python scripts/tour-steps-gen.py docs/analysis/spec.yaml --out=config/tour-steps.ts
```
Copy `assets/tour/tour-engine.ts` into the project (e.g. `src/tour/tour-engine.ts`) once, adjust the generated file's import path if your layout differs. The generator tells you which pages became steps; it is the project's job (not this script's) to add `data-tour="<pageKey>"` to each page's nav link or anchor element — say this explicitly to whoever wires it in, per references/guided-tour-design.md.

### Phase 3 — Traceability matrix
```
python scripts/traceability-gen.py docs/analysis/spec.yaml --out=docs/handoff/traceability-matrix.md --csv=docs/handoff/traceability-matrix.csv
```
Exit code 1 means something is Unsourced — that is not a formatting detail, go back and add a `source` in the spec (or an assumption) before calling the matrix done. With `--strict`, exit 1 also flags remaining open questions/assumptions — decide with the user whether those block handoff or travel with it as known gaps (say which, either way).

### Phase 4 — OpenAPI contract
```
python scripts/openapi-gen.py docs/analysis/spec.yaml --out=docs/handoff/openapi.yaml
```
Exit code 1 means the generated document itself failed OpenAPI validation — that is a bug in this skill's generator, not something to patch by hand in the output; report it rather than hand-fixing the YAML. If `openapi-spec-validator` isn't installed, the script says so on stderr and only ran its own structural checks — install it (`pip install openapi-spec-validator`) for the real one before treating a clean run as proof.

### Phase 5 — Final check
Fill templates/handoff-checklist-template.md per references/handoff-checklist.md and hand over all four artifacts together with the QA report from Phase 0, not separately — a recipient with the contract but not the QA status, or the demo script but not the open-questions list, has an incomplete picture.

## Non-negotiable rules

1. **No backend, ever, from this skill either.** The OpenAPI output is a specification document, not an implementation — it never ships, implies, or scaffolds a server, a database, or project files in any language, including .NET. Say this explicitly when handing the contract over: it's the shape of the API, not the API.
2. Never pass along a build QA marked "Needs fixes" as if it were ready — Phase 0 is not optional, and its answer goes in the handoff, not just in your own head.
3. Every artifact is generated from `spec.yaml`, not hand-authored from scratch — if the spec is wrong or thin, fix the spec (or file it as an open question) rather than quietly patching only the generated output.
4. An `Unsourced` row in the traceability matrix is a defect in the spec, not a cosmetic gap — do not ship a matrix with one unresolved.
5. A demo script never invents a narrative step the spec doesn't support — every scene step traces to a real page, role, permission, or transition in `spec.yaml`.
6. State plainly, every time: frontend permission checks are not security, and the OpenAPI contract assumes the real backend enforces authorization itself — this skill's output does not.
7. Record which companion skills were actually used.

## Maintaining this skill

After editing, run `python scripts/validate-skill.py` (runs `scripts/tests/test_scripts.py` against `evals/fixtures/sample-spec.yaml`). The tour engine has its own, separate Node-based tests, not run by the Python suite:
```
npx tsx assets/tour/tour-engine.pure.test.ts          # pure logic, no browser
node assets/tour/tour-engine.browser.test.mjs         # full DOM/interaction, needs esbuild + Playwright
```
Re-check [evals/scenarios.md](evals/scenarios.md) after a generator change.

## Required tools

- Python 3.8+ for `scripts/` (standard library only; PyYAML used if present for `.yaml` input/output — `.json` works with no dependency).
- `openapi-spec-validator` (optional but strongly recommended) for real OpenAPI validation in Phase 4 — `pip install openapi-spec-validator`.
- Node 18+, `esbuild`, and `playwright` (optional) only to re-run the tour engine's own tests after editing `assets/tour/tour-engine.ts` — not needed to use the generators.

Scripts — **run**, do not read:
- `python scripts/demo-script-gen.py <spec.yaml> [--out=FILE.md] [--json]`
- `python scripts/tour-steps-gen.py <spec.yaml> [--out=FILE.ts] [--json]`
- `python scripts/traceability-gen.py <spec.yaml> [--out=FILE.md] [--csv=FILE.csv] [--strict] [--json]`
- `python scripts/openapi-gen.py <spec.yaml> [--out=FILE.yaml] [--json]`
- `python scripts/validate-skill.py [skill-dir]` — validates this skill's own structure and runs its Python test suite.
