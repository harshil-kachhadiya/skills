# Traceability Matrix

## Contents
1. What gets a row
2. Status values
3. Why workflows aren't a category (transitions are)
4. Open questions and assumptions
5. Feeding an RFP response

## 1. What gets a row

Every objective, role, entity, workflow transition, page, and report in `spec.yaml` — each with its own `source` field, which is what this matrix is actually checking the presence and shape of. This mirrors exactly what `harshil-wireframe-analysis`'s own validator requires of the spec (every item traces to a document, a recorded assumption, or `standard`); this matrix is that same requirement, rendered as a deliverable instead of a validation error.

## 2. Status values

| Status | Meaning |
|---|---|
| Addressed | `source` cites a document, e.g. `"RFP-2026-004 §4.1"` |
| Assumption | `source` is an assumption id (`A-n`) — a stated risk, not a document citation; see §4 |
| Standard | `source` is the literal `standard` — a standard enterprise capability (login, 404 page, audit log), not something the requirement document specified |
| **Unsourced** | no `source` at all — this is the one status that should never reach a handoff; see §4's framing and SKILL.md rule 4 |

## 3. Why workflows aren't a category (transitions are)

A workflow object in `spec.yaml` (`§7` of `spec-format.md`) carries no `source` field of its own — only its individual transitions do. Tracing "the workflow" as one row would either fabricate a source for the whole thing or require picking one transition's source arbitrarily. Instead each transition is its own row (`workflowId.transitionId`), which is also more useful to a reader: a reviewer checking "where did the escalation rule come from" wants the escalate transition's citation, not the workflow's.

## 4. Open questions and assumptions

These are listed separately from the sourced-item table because they aren't about *whether* something has a source — they're already-acknowledged gaps. An assumption (`A-n`) cited as a `source` elsewhere in the spec is addressed there and also surfaced here in its own section so a reviewer sees the full list of standing risks in one place, not scattered across rows. An open question blocks nothing structurally (the matrix still generates), but handing off a package with unanswered questions still in it is a decision to flag explicitly (SKILL.md Phase 3), not to bury in a appendix nobody reads.

## 5. Feeding an RFP response

If `rfp-proposal-prep` or `rfp-query-prep` is installed and the person is assembling an actual bid document, hand the generated CSV (`--csv=`) to that skill rather than re-keying the same rows into its own format — the `category`/`id`/`item`/`source`/`status` columns are the raw material a compliance matrix needs; let that skill decide its own presentation.
