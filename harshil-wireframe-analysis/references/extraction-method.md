# Extraction Method

## Contents
1. Order of work
2. Project and story
3. Roles and org hierarchy
4. Entities, fields and masters
5. Workflows
6. Pages and modules
7. Permissions and data scope
8. Standard capabilities (`source: standard`)
9. Reports, notifications, integrations
10. Dashboards and KPIs
11. Demo profiles
12. Never invent
13. Quality bar

## 1. Order of work

Fill `docs/analysis/spec.yaml` (copy `templates/spec.template.yaml`) in this order; each step feeds the next:

project → sources → orgUnits → roles → entities (transactional, then masters) → workflows → pages → permissions → reports → notifications → integrations → dashboards (inside roles) → story → demoProfiles → questions → assumptions.

Run `python scripts/validate-spec.py docs/analysis/spec.yaml` after workflows, after permissions, and at the end. Fix errors as they appear rather than at the end.

## 2. Project and story

- `name`: the client's name for the system, verbatim.
- `pattern`: classify with references/domain-patterns.md §1. It changes what the build emphasises.
- `tier`: `pitch` for tender demos or proofs (landing, Workflow Guide, one main workflow, dashboards); `full` otherwise. If unclear, it is a question.
- `problem`, `objectives`: from BRD / RFP background. No invented metrics.
- `story`: answer each of the 11 keys in one or two plain sentences, from the documents. For non-approval systems, answer with the real core loop (e.g. "afterSubmit: the coordinator confirms seats up to capacity").

## 3. Roles and org hierarchy

- Every actor in the documents becomes a role; external systems are `type: external-system`.
- `public` type = people who act without an account (citizen, applicant before registration). The reserved pseudo-role `public` (anyone) is never declared.
- Merge two actors only if responsibilities, scope and dashboard would be identical. Split one actor if the document gives them different powers at different levels (State Admin vs District Admin).
- `orgUnits.levels`: the client's hierarchy from top to bottom (state → district → taluka → office). `scope` uses these level names, or `own` / `assigned` / `all`.
- An administering role that the document does not name → assumption + question.

## 4. Entities, fields and masters

- Transactional entity = has a lifecycle or is created by users repeatedly (application, claim, nomination, invoice).
- Master = lookup referenced by dropdowns (district, category, course, cost centre). Only create masters actually referenced by fields, or rule/config masters used by guards and calculations (budgets, approval limits, SLA tables) — give those `usedIn: [workflow or report ids]`. The validator warns on unused ones.
- System entity = users, notifications, audit — only list when their fields matter.
- Fields: take labels verbatim from sample forms; types from the field type list in spec-format.md; validations from the document (lengths, formats, ranges). Mark `sensitive: true` for personal identifiers, health details, bank data, Aadhaar (masked in demo data).
- `dependsOn` for cascades (district → hospital, state → district).
- `autofill` only when the label is ambiguous for the Alt+Z engine (e.g. "Contact" → phone).
- Money fields: `type: money` (stored in paise by the build).
- If the document has no field list for a form the workflow needs, list the minimum fields under an assumption and ask.

## 5. Workflows

One workflow per entity lifecycle. Steps:
1. Copy status names verbatim into `states` (UPPER_SNAKE_CASE keys, labels in client wording). If the document gives no status list, derive from the described steps and ask to confirm.
2. Mark kinds: one `start`, `final-success` / `final-failure` for ends, `waiting` when the record waits for an outside party (applicant correction, payment), `parallel` for joint approvals.
3. For each described step, add a transition: who (roles), from, to, button label (`action`), `kind`, required inputs, notifications, guard (plain words), source.
4. Automatic rules are `trigger: system` without roles: time-based (escalation after N days, auto-close, deemed approval) use `after: { days, from: createdAt | enteredState | <a date/datetime field id on the entity> }` — use the field-id anchor when the requirement's clock genuinely runs from a stored date (a due date, a scheduled date), not from when the record was created or entered its state; event-based (waitlist promotion when a seat frees, certification when feedback is submitted, child records closing when the parent completes) use `when: "<workflow>.<transition>"` or a short event description.
5. Routing patterns (thresholds, parallel, maker-checker, send-back, delegation): encode per domain-patterns.md §3.
6. Run the validator: it finds unreachable states, dead ends, missing reasons on reject/return, and actors without edit rights.

Rejection, return, reopen, cancel and withdrawal exist **only** if the document says so. If an approval step has no described rejection path, ask (the validator warns).

## 6. Pages and modules

- Modules = business capabilities (Grievance, Nomination, Budget), not CRUD groups.
- Per transactional entity: list + detail (+ form/wizard if created inside the app). Detail and form pages set `parent` to the list.
- Public pages: landing, workflow guide, public forms and tracking, login — `public: true`.
- Choose types for real needs only: `calendar` for scheduled things, `grid` for attendance/marks, `board` when moving items through stages is the job, `wizard` for long staged forms.
- Each page: purpose in one sentence that a client would recognise, actions (workflow transition ids, `export`, `submit`), related pages, source.

## 7. Permissions and data scope

- Matrix: role → page key → actions. View is implied by add/edit/delete but must be written.
- Workflow actors need `edit` on the workflow's `pageKey` (validator checks).
- Masters: usually only the administering role has add/edit/delete; others view if they need lookups shown.
- Data scope lives on the role (`scope`), not in the matrix.
- Do not list child pages or public pages in the matrix.

## 8. Standard capabilities (`source: standard`)

These may be included without a document reference, adapted to the domain: landing, workflow guide, login/OTP/forgot/reset (`auth`), role dashboards, users, permission matrix, audit log, notifications centre, profile, report index, settings, system pages (401/403/404/500/maintenance). Anything else needs a document reference or an assumption.

## 9. Reports, notifications, integrations

- Reports: one entry per named report; `question` = what decision it supports; measures and dimensions from the document's format; audience must have view on its page. If none are named, derive 2–4 from role KPIs as assumptions.
- Notifications: event = `<workflow id>.<transition id>` where possible; recipients are roles or `requester` / `assignee` / `owner`; channels other than inApp are simulated.
- Integrations: every external system with a `simulation` describing how the wireframe fakes it (deterministic results, visible "Simulated" label).

## 10. Dashboards and KPIs

For each internal role, ask: what does this role act on, monitor and report on? Then:
- 2–5 KPIs, each with a `definition` computable from records ("grievances in FORWARDED for my department").
- `queue`: the role's main work list.
- Charts: each with the business `question` it answers and a type (line, bar, donut, stacked-bar, area).
- Roles without action work (monitoring cells) get comparison dashboards; requester roles get personal dashboards.
If two roles end up with identical KPIs, the analysis is too shallow or the roles should merge.

## 11. Demo profiles

At least one per internal role (and optionally per public role), with a realistic regional name, designation, org unit and a `story` that guarantees something to act on at first login ("2 items breaching SLA"). No placeholder names.

## 12. Never invent

Roles, status names, approval levels, thresholds, SLA days, amounts, rejection paths, integrations, regulatory claims, report formats. When the domain obviously needs something absent, it becomes a question with a proposed default — not a silent decision. Standard capabilities (§8) are the only exception.

## 13. Quality bar

- Validator: 0 errors; warnings either fixed or explained in an assumption.
- Every row traceable; every assumption has impact stated.
- Domain-adaptation check (domain-patterns.md §6) answered.
- A colleague reading only the rendered docs could explain the system to the client.
