# Handoff Checklist

## Contents
1. The gate
2. Before you package anything
3. What goes out together
4. After handoff

## 1. The gate

Handoff is ready only when all of:
- `harshil-wireframe-qa`'s final report says Ready to demo, **or** the person has explicitly accepted handing off with named open defects (in which case those defects travel with the package, not just in your memory of the conversation).
- `traceability-gen.py` reports zero `Unsourced` rows.
- `openapi-gen.py` exits 0 (generated document passed real validation).
- Every internal role has either a demo script scene or a stated reason it doesn't (e.g. "view-only role, nothing dynamic to show").

If any of these isn't true, say so in the handoff checklist rather than silently shipping fewer than four complete artifacts.

## 2. Before you package anything

- Re-run all four generators against the **current** `spec.yaml` — don't hand off an artifact generated from an older version even if nothing *seems* to have changed since.
- Skim the demo script and matrix once by eye for anything that reads oddly (a workflow path that technically validates but tells a confusing story, a matrix row whose `label` text got truncated) — the generators are deterministic, not infallible; they'll faithfully turn a messy spec into a messy artifact.
- Confirm the tour's `data-tour` attributes were actually added to the app (references/guided-tour-design.md §2) — a tour-steps file with nothing to attach to is silently useless at runtime (the engine just warns and skips every step).

## 3. What goes out together

Hand over all of: the demo script, the tour integration notes (which pages need `data-tour`, and where to wire `startTour`), the traceability matrix (Markdown and/or CSV), the OpenAPI contract, and the QA verdict from Phase 0 — as one package, not scattered across separate messages where the recipient might only see some of them. State explicitly, every time (SKILL.md rule 6): frontend permission checks are not security, and the OpenAPI contract assumes the real backend enforces authorization itself.

## 4. After handoff

If the backend team implements against the contract and finds a gap (a field type that doesn't fit their ORM, a transition that needs a field this skill didn't anticipate), that's feedback for the *spec*, not a reason to hand-patch the generated OpenAPI file — regenerate from a corrected spec so the contract, the frontend, and the traceability matrix stay in agreement (references/handoff-methodology.md §2).
