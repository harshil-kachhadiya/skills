# Handoff Methodology

## Contents
1. Why four generators instead of one
2. The spec is the single source — not the code, not memory
3. Picking a mode
4. Regenerating after a spec change
5. What this skill is not

## 1. Why four generators instead of one

A demo script, a tour, a traceability matrix and an API contract look unrelated, but they all answer the same question from a different direction: "does the build match what was asked for, and can someone else now act on it." Each reads the exact same `spec.yaml` so that answer stays consistent across all four — a page added to the spec shows up in the demo script's scenes, the tour's steps, the matrix's rows, and the contract's paths the next time each generator runs, with no hand-sync step to forget.

## 2. The spec is the single source — not the code, not memory

Every generator here reads only `spec.yaml`. None of them inspect the built frontend's source the way `harshil-wireframe-qa`'s `spec-trace.py` does — that cross-check already happened in QA (Phase 0 depends on it having happened). If the build and the spec have drifted, fix that in QA first; this skill assumes they already agree and generates handoff material from the spec's own authority.

## 3. Picking a mode

Default to Full handoff. Narrow it only when the person has clearly asked for one piece — "just give me the OpenAPI spec," "I need a demo script for tomorrow" — and say which mode you ran so they know the other three weren't produced.

## 4. Regenerating after a spec change

If `harshil-wireframe-analysis`'s `diff-spec.py` was run on a change request, its "Build impact" list tells you what changed; regenerate only the handoff artifacts that section implies are affected (a new page affects the tour and matrix; a new workflow transition affects the demo script and the contract; a role rename affects all four) rather than treating every spec edit as a full redo by default — but a full redo is always safe if unsure which artifacts are affected.

## 5. What this skill is not

Not a build tool (it writes no application code), not a QA tool (it trusts Phase 0's answer rather than re-testing), and not a backend generator (rule 1 in SKILL.md) — it is a packaging step for work already done elsewhere in this skill family.
