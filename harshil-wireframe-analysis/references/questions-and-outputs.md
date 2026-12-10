# Questions, Assumptions, Outputs and Change Requests

## Contents
1. When to ask
2. How to write a question
3. Asking: one batch
4. Unattended or no answer
5. Applying answers
6. Assumptions log
7. Rendering and the summary message
8. Hand-off to the build skill
9. Change requests

## 1. When to ask

Ask only when the answer changes a role, a status, a transition, a permission boundary, data visibility, a calculation, a threshold, or the tier. Do not ask about colours, layout, icons, chart types, technology (unless the repository conflicts with the request), or anything the documents already state.

## 2. How to write a question

- One decision per question, answerable with "yes" (accept default) or a short rule.
- Quote or cite what the document says and what it leaves open.
- Always give a proposed default — the most conservative reading consistent with the documents.
- Record in `questions` with `blocks` = the ids it affects, so the impact is clear.

Good: "Q3. The SRS (§4.4) escalates cases after 15 days but does not say what the District Health Officer can do. Default: send back to the department with directions. OK?"
Bad: "What should happen with escalations?"

## 3. Asking: one batch

- Ask all open questions once, numbered, in a single message (use AskUserQuestion when available: up to 4 per card, most important first; put the rest in the same message as text).
- Sort by impact: workflow and roles first, then permissions and data scope, then reports and fields.
- Continue analysis work while waiting; nothing in the build needs to wait on low-impact questions.
- Never re-ask something already answered in documents or chat.

## 4. Unattended or no answer

If the user is not available (scheduled run, "just proceed", no reply), apply each default: set question `status: defaulted`, add or update an assumption covering it, and continue. List defaulted items at the top of the summary.

## 5. Applying answers

1. Set `status: answered` and `answer`.
2. Update the affected spec parts; replace assumption sources with `CHAT §<date>` or the new document reference.
3. Mark covering assumptions `confirmed` or `rejected`.
4. Re-run validate and render.

## 6. Assumptions log

Every decision not backed by a document: `{id, text, reason, impact, status}`. Rejected assumptions stay in the log (history) with status `rejected`, and the spec is changed. The build's final report lists open assumptions.

## 7. Rendering and the summary message

```bash
python scripts/validate-spec.py docs/analysis/spec.yaml
python scripts/render-docs.py docs/analysis/spec.yaml --out docs/analysis --summary
```

The chat summary (short, scannable) contains:
1. One-line description of the system and its pattern.
2. Roles (internal and public).
3. Counts: pages, workflows/transitions, entities/masters, reports; complexity points (relative size only).
4. The most important workflow in one sentence.
5. Open questions (the numbered batch) — or defaulted items if unattended.
6. Risks: requirements that look large or vague (e.g. "integration with all state systems").
7. Recommended tier and next step.

Deliver the rendered folder (send files or publish per the environment); the spec itself is the deliverable for downstream skills.

## 8. Hand-off to the build skill

`harshil-wireframe-skill` starts by reading `docs/analysis/spec.yaml`. Before hand-off:
- validator 0 errors,
- open questions either answered or defaulted (build may start with defaulted ones, listed),
- `project.tier` set,
- every internal role has dashboard KPIs and a demo profile.

## 9. Change requests

1. `cp docs/analysis/spec.yaml docs/analysis/history/spec.v<N>.yaml`
2. Edit the spec with the change, citing the new source (`MAIL §2027-01-15`, `MOM3 #4`).
3. `python scripts/validate-spec.py docs/analysis/spec.yaml`
4. `python scripts/diff-spec.py docs/analysis/history/spec.v<N>.yaml docs/analysis/spec.yaml --out docs/analysis/change-<N+1>.md`
5. Re-render docs; give the user the change report: what changed and which pages, dashboards, seed data and tests the build must revisit.
