# Intake and Discovery

## Contents
1. Source register
2. Reading documents completely
3. Document types and what to take from each
4. Conflicts between documents
5. Existing repository discovery
6. Inputs that are not documents
7. Intake checklist

## 1. Source register

Before extracting anything, list every input in `sources` of the spec: a short id (`SRS`, `RFP`, `BRD`, `MOM1`, `MAIL`, `BRIEF`), title, file name, page count. Every later `source:` value cites one of these ids plus a location (`SRS §4.2`, `RFP p.37`, `MOM1 #5`). If the user explains something in chat, register it as `CHAT` with the date (`CHAT §2026-12-10`) so it is still traceable.

## 2. Reading documents completely

Read each document end to end before extracting; requirements are scattered (role in §2, its form fields in an annexure, its SLA in a schedule table).

| File | How to read (use the companion skill if installed) |
|---|---|
| PDF | `pdf-reading` skill: inventory pages first, extract text; rasterise pages with tables, forms or flowcharts and look at them |
| Scanned PDF / images | rasterise and read visually; note low-confidence values as questions |
| .docx | `docx` skill (text + tables + tracked changes) |
| .xlsx (field lists, masters, user lists) | `xlsx` skill; treat sheets as field or master definitions |
| Very large files (> ~150 pages, big logs) | `headroom` skill: outline first, then read every section that mentions roles, forms, status, approval, report, SLA, notification, integration, user, master |
| Tender / RFP | `rfp-analyser` skill first for scope, deliverables and annexures, then read the functional scope sections yourself |

Do not skip annexures, sample forms, screenshots of the legacy system, or "Scope of Work" tables — they usually hold field lists, status names and report formats.

Keep running notes per document with locations: `SRS p.12 §3.4 — "Nodal Officer may return the application to the applicant for correction"`. These notes become `source` values.

## 3. Document types and what to take from each

| Document | Usually contains | Watch for |
|---|---|---|
| RFP / tender | modules list, user types, high-level workflow, reports list, integrations, non-functional (GIGW, languages, hosting), SLAs | marketing language ("state-of-the-art"); evaluation criteria are not features |
| SRS / FRS | use cases, field tables, status lists, validation, business rules | use-case actors = roles; preconditions = guards |
| BRD | objectives, current process, pain points | good for `problem`, `story`, objectives |
| Minutes of meeting / emails | decisions overriding the documents | date them; newer decisions win |
| Legacy screenshots / forms | real field names, labels, codes, report columns | keep the client's wording |
| Government orders / circulars | eligibility rules, SLA days, approval authority, amount limits | cite clause numbers |

## 4. Conflicts between documents

- Newer signed-off decision wins (MOM after SRS). Record the older text and the decision in an assumption or question.
- Same document contradicting itself → question with both readings quoted.
- Never silently merge two status lists or two approval chains.

## 5. Existing repository discovery

If the work extends an existing codebase, inspect before writing the spec and fill `project.stack`:

| Check | Where |
|---|---|
| Framework, router | `package.json`, `app/` or `pages/` folders, `angular.json`, `vite.config.*` |
| Styling and component library | tailwind config, MUI/Ant/shadcn folders |
| State, icons, charts, tests | dependencies; `playwright.config.*`, `vitest.config.*` |
| Existing routes and pages | list them; mark working / stub; map to spec page keys |
| Existing data models / mock data | reuse entity and field names where they match the requirement |
| Existing roles/permissions code | keep role ids if already used |

Existing names win over new ones when they mean the same thing (avoid renaming working code). Record differences in `project.stack.notes`.

## 6. Inputs that are not documents

- A verbal brief in chat: register as `CHAT`, extract the same way; expect more questions.
- A competitor or reference site: use for vocabulary only; never copy its workflows as requirements.
- A previous project spec (similar domain): may suggest questions, never answers. Every fact still needs a source from this project.

## 7. Intake checklist

- [ ] Every input listed in `sources` with an id
- [ ] Every document read completely (annexures included); scanned pages looked at
- [ ] Notes kept with locations
- [ ] Conflicts listed
- [ ] Repository inspected (if any) and `project.stack` filled
- [ ] Tender inputs passed through `rfp-analyser` when installed
