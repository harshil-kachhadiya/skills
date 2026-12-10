# Evaluation Scenarios

Phase 2 (requirement analysis) is now owned by `harshil-wireframe-analysis` when it's installed — its own `evals/scenarios.md` carries the healthcare-grievance / training-management / capex-approval analysis checkpoints and three checked-in reference `spec.yaml` files. Re-run those there, not here, when checking analysis quality.

This file is for what's actually this skill's own job: given a `spec.yaml` (or a brief, if the analysis skill isn't installed), does Phases 3–12 produce a correct, distinct build — not whether the analysis itself is good.

## Scenario A — Build from a given spec.yaml (Phases 3–9)

Take `harshil-wireframe-analysis`'s `examples/healthcare-grievance.spec.yaml` as input (skip Phase 2 entirely — spec already exists) and check:
1. Route keys, role ids and permission-matrix entries in the generated `config/routes.ts`/`roles.ts`/`permissions.ts` match the spec's `pages[].key` / `roles[].id` / permission matrix **exactly** — this is what Phase 3's note requires, and what `harshil-wireframe-qa`'s `spec-trace.py` depends on to find zero false defects.
2. Every workflow state/transition in the spec appears as a reachable UI action for an eligible role (no silently-dropped transition).
3. No placeholder data, no raw hex colors, no duplicate Table/Toast/Modal implementation (`validate-project.py` clean).
4. `dotnet-backend` check in `validate-project.py` stays clean — no backend artifact anywhere in the tree.

## Scenario B — Orchestration itself (the thing added 2026-12-10)

With all 3 companion skills installed, confirm by walkthrough:
1. Phase 2 actually calls `harshil-wireframe-analysis` rather than falling back to this skill's own templates, when a spec doesn't yet exist.
2. Given an **existing** `docs/analysis/spec.yaml` and a small change request ("add a Reject reason field"), Phase 2 treats it as a change request (calls the analysis skill's own revision flow) rather than redoing a full fresh analysis or silently skipping Phase 2 altogether.
3. Phase 11 actually calls `harshil-wireframe-qa` and the final report states *that* skill's verdict verbatim, not a self-graded one.
4. A build that `harshil-wireframe-qa` marks "Needs fixes" is never reported as "done" in Phase 11's own output.
5. Phase 12 is offered (one line, not built) once Phase 11 is Ready, and isn't built unless the user says yes.
6. With a companion **not** installed (uninstall one, retry), this skill falls back to its own reference for that phase and says so in the output — it does not block or silently skip the phase.

## Scenario C — Without any companion skills installed

Run a build end-to-end with none of the 3 companions available. Confirm: Phase 2 uses this skill's own templates, Phase 11 uses its own manual walkthrough, Phase 12 is never mentioned (nothing to offer), and the build is otherwise identical in quality to a build with companions present — the companions should improve rigor and save the user from invoking separate skills, not be load-bearing for basic correctness.

## Scoring record

| Date | Scenario | Score | Notes |
|---|---|---|---|
| — | A | — | not yet run |
| — | B | — | not yet run — the orchestration logic has only been read-reviewed, never exercised end-to-end |
| — | C | — | not yet run |
