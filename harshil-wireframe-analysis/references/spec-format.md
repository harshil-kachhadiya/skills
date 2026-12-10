# spec.yaml Format Reference (specVersion 1)

## Contents
1. Location, versions and conventions
2. Top-level sections
3. project
4. sources, orgUnits
5. roles
6. entities and fields
7. workflows
8. pages
9. permissions
10. reports, notifications, integrations
11. story, demoProfiles
12. questions, assumptions
13. How downstream skills use the spec

## 1. Location, versions and conventions

- Path: `docs/analysis/spec.yaml` in the project (JSON accepted: `spec.json`).
- Before a change request edit, copy to `docs/analysis/history/spec.v<N>.yaml`, then edit, then run `diff-spec.py`.
- Ids: snake_case (roles, entities, fields, workflows, transitions, reports); page keys camelCase; state keys UPPER_SNAKE_CASE; question ids `Q1`; assumption ids `A-1`.
- `source`: `"<source id> §<location>"` (also `p.`, `page`, `sec`, `annex`, `clause`, `#`), an assumption id, or `standard` (standard page types only).
- Lists may be written inline `[a, b]` or block style.
- YAML trap: unquoted `yes`, `no`, `on`, `off`, `true`, `false` become booleans. Quote such values (`options: ["Yes", "No"]`); the validator flags boolean keys and options. Automatic-transition events use the key `when:` (not `on:`) for this reason.
- Template with comments: `templates/spec.template.yaml`. Complete example: `examples/healthcare-grievance.spec.yaml`.

## 2. Top-level sections

| Key | Required | Purpose |
|---|---|---|
| specVersion | yes | always `1` |
| project | yes | identity, pattern, tier, languages, scope |
| sources | yes | documents read |
| orgUnits | if scopes use hierarchy | `levels` top → bottom |
| roles | yes | actors |
| entities | yes | data model |
| workflows | when lifecycles exist | state machines |
| pages | yes | page inventory |
| permissions | yes | role × page actions |
| reports, notifications, integrations | when present | |
| story | full tier: yes | landing narrative |
| demoProfiles | yes (≥ 1 per internal role) | demo logins |
| questions, assumptions | as needed | open points |

## 3. project

| Key | Values |
|---|---|
| name, shortName, client, domain, summary, operator, beneficiaries, problem | text (name, domain, summary, problem required) |
| pattern | approval-chain · lifecycle · case-management · registry · scheduling · mixed |
| tier | pitch · full |
| objectives | `[{id, text, measure, source}]` |
| scope | `{in: [...], out: [...]}` |
| languages | `[en, gu, hi ...]`, first is default |
| accessibility | e.g. "GIGW 3.0 / WCAG 2.2 AA" |
| brandInputs | what exists to derive the visual design from |
| stack | `{existing: bool, framework, notes}` |

## 4. sources, orgUnits

`sources: [{id, title, file, pages}]` — `id` and `title` required.
`orgUnits: {levels: [state, district, ...]}`.

## 5. roles

| Key | Notes |
|---|---|
| id, label, description | required |
| type | internal (default) · public · external-system |
| scope | own · assigned · all · an orgUnits level (internal roles) |
| home | page key opened after login (public roles: their main public page) |
| responsibilities | `{creates, actsOn, approves, monitors}` lists |
| dashboard | `{kpis: [{label, definition}], queue, charts: [{question, type}]}` — required for internal roles in full tier |
| source | required |

## 6. entities and fields

Entity: `id, label, kind (transactional|master|system), idPrefix, refFormat?, workflow?, usedIn?, fields, relations?, source`.
`usedIn`: for rule/config masters that no form field references (budgets, approval limits, SLA tables, holiday calendars) — list the workflow, report or page ids whose guards or calculations use them.

Field keys:

| Key | Notes |
|---|---|
| id, label, type | required; type ∈ text, textarea, richtext, number, money, email, tel, date, datetime, time, select, multiselect, radio, checkbox, boolean, file, reference |
| required, unique | booleans |
| options | fixed list for select/multiselect/radio |
| ref | entity id for reference (and for select/multiselect backed by a master) |
| validation | `min, max, minLength, maxLength, pattern, step, accept, maxSizeMb` (`max: today` allowed for dates) |
| dependsOn | field id in the same entity (cascades) |
| autofill | Alt+Z kind hint (fullName, phone, email, pincode, amount, description, ...) |
| sensitive | true → masked in demo data and exports |
| source | recommended |

Relations: `[{to, type: many-to-one|one-to-many|many-to-many|one-to-one, via}]`.

## 7. workflows

`{id, label, entity, pageKey, initial, states, transitions}`

State: `{label, kind, owner?, slaDays?, description, parallel?: {approvers: [roles], quorum: all|any|N}}`; kind ∈ start, active, waiting, parallel, final-success, final-failure.

Transition:

| Key | Notes |
|---|---|
| id, action, kind, from, to, source | required; `from` may be a list |
| kind | submit · forward · approve · reject · return · resubmit · escalate · complete · reopen · cancel · issue |
| roles | role ids, or `public`; required unless `trigger: system` |
| trigger, after, when | `trigger: system` plus either `after: {days: N, from: createdAt\|enteredState\|<field id>}` (time-based: escalation, auto-close, deemed approval, or N days after a stored date/datetime field — e.g. a due date — on the workflow's entity) or `when: "<event>"` (event-based: "batch_lifecycle.complete_batch", "feedback submitted", "a confirmed seat is withdrawn"); system transitions have no `roles` |
| requires | reason · assignee · attachment · remarks (reject/return must include reason) |
| guard | plain-language condition ("amount ≤ L1 limit ₹5 lakh", "actor is not the requester") |
| notify | roles or requester · assignee · owner |

`issue` vs `forward` vs `return`: `issue` is handing physical/tracked custody of something to the requester (equipment checkout, key/card issuance) — not routing the record to another approver (`forward`) and not sending it back for revision (`return`). The physical item coming back is ordinarily its own `complete` transition to a final state, not `return` — `return` means "rejected back to the actor for changes," the same meaning as a reject-and-resubmit loop.

## 8. pages

`{key, label, route, type, module, purpose, public?, entity?, workflow?, parent?, actions?, related?, source}`.
Types: landing, guide, public-form, public-track, auth, dashboard, list, detail, form, wizard, master, report, report-index, calendar, board, grid, settings, permissions, users, cms, audit, notifications, profile, system.
Access: `public: true` or via `permissions`; child pages (`parent`) inherit.

## 9. permissions

```yaml
permissions:
  <role id>:
    <page key>: [view, add, edit, delete]
```
Internal roles only. No public or child pages.

## 10. reports, notifications, integrations

- Report: `{id, pageKey (type report), title, audience, question, dimensions, measures, filters, exports: [xlsx|pdf|csv], source}`.
- Notification: `{id, event ("<workflow>.<transition>" or free text), recipients, channels: [inApp|email|sms|whatsapp], message, source}`.
- Integration: `{id, system, purpose, simulation, source}`.

## 11. story, demoProfiles

Story keys: what, why, problems, users, afterSubmit, receives, reviews, decides, next, completion, reports.
Demo profile: `{id, name, designation, orgUnit, role, story}`.

## 12. questions, assumptions

- Question: `{id, question, default, blocks: [ids], status: open|answered|defaulted, answer}`.
  `defaulted` = user did not answer and the default was applied (record which assumption covers it).
- Assumption: `{id, text, reason, impact, status: open|confirmed|rejected}`.

## 13. How downstream skills use the spec

| Spec part | harshil-wireframe-skill (build) | harshil-wireframe-qa | harshil-wireframe-handoff |
|---|---|---|---|
| project.tier, pattern | scope of build, emphasis | which checks apply | demo length |
| roles, dashboard | role dashboards, nav, demo login cards | per-role journeys, nav snapshots | demo script per role |
| entities, fields | models, forms, validation, seed data, Alt+Z pools | form tests | API contract DTOs |
| workflows | engine definitions, Workflow Guide, timeline, seed histories | transition tests | walkthrough steps |
| pages | routes, navigation | route coverage | traceability matrix |
| permissions | config/permissions.ts | permission tests, 403 checks | API authorisation notes |
| reports | report definitions | totals vs dashboards | report demo |
| story | landing copy | landing review | pitch narrative |
| sources | — | traceability | RFP compliance matrix |
| questions, assumptions | final report "open assumptions" | report | client sign-off list |
