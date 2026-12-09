# Requirement Analysis

## Contents
1. Goal of this phase
2. Discovery checklist (existing repository)
3. Reading the requirement
4. Extraction procedure
5. Standard capabilities (allowed without explicit mention)
6. What must never be invented
7. Clarification questions
8. Assumptions log
9. Output artefacts
10. Domain-adaptation check

## 1. Goal of this phase

Produce a written, traceable specification before any code. Everything later — routes, permissions, seed data, landing copy, dashboards — is generated from these documents, so errors here multiply.

## 2. Discovery checklist (existing repository)

Run and record answers in `docs/analysis/project-analysis.md` §Technical constraints:

| Check | How |
|---|---|
| Framework & version | `package.json` dependencies (`next`, `react`, `vite`, `@angular/core`, `vue`) |
| Router | `app/` (Next App Router), `pages/`, `react-router` config |
| Language | `tsconfig.json` present? `strict`? |
| Styling | `tailwind.config.*`, CSS modules, styled-components, MUI theme |
| Component library | shadcn `components/ui`, MUI, Ant, Radix |
| State | zustand, redux, jotai, context |
| Icons | lucide-react, heroicons, MUI icons |
| Charts | recharts, chart.js, echarts |
| Tests | vitest/jest config, `playwright.config.*` |
| Package manager | lockfile: `pnpm-lock.yaml`, `yarn.lock`, `package-lock.json`, `bun.lockb` |
| Existing routes & pages | list them; mark working vs stub |

Rule: adopt what exists. Introduce a new library only when nothing in the repo covers the need, and write the reason in the analysis.

## 3. Reading the requirement

Read the full document before extracting. Requirement documents (SRS/BRD/RFP scope) usually scatter one workflow across several sections — a role in §2, its form fields in an annexure, its SLA in §7. Note page numbers/section ids as you go; they become the `Source` column.

## 4. Extraction procedure

Work in this order; each step feeds the next.

1. **Business overview** — one paragraph: who operates the system, for whom, what outcome. Plus 3–6 measurable objectives if stated.
2. **Actors** — every human role and every external system. Distinguish *public/unauthenticated* actors (citizen, applicant before registration) from authenticated roles.
3. **Entities** — nouns with lifecycles or that are referenced by others (Grievance, Claim, Batch, Invoice, Department). For each: key fields, owner role, relationships (1–N, N–N).
4. **Statuses** — exact status list per entity, verbatim from the document. If no list is given, this is a clarification question.
5. **Transitions** — for each status change: from, to, actor role, condition, required data (e.g. rejection reason), notification, SLA.
6. **Modules** — group pages by business capability, not by CRUD.
7. **Page inventory** — use `templates/page-inventory-template.md`. Every page has an owning module, roles, permission key, actions, data dependencies, links to other pages.
8. **Masters** — lookup entities referenced by dropdowns (Department, Category, Hospital, Course, Cost Centre). Only those the transactional pages actually reference.
9. **Forms** — every field: label, type, required, validation (length, regex, range, date bounds), source (master/free), dependency (e.g. District depends on State).
10. **Reports** — each named report: dimensions, measures, filters, audience role, export format.
11. **Notifications** — trigger event, recipients (role or specific party), channel (in-app/email/SMS — email/SMS simulated).
12. **Integrations** — external systems (payment gateway, DigiLocker, SSO, SMS gateway, ERP). In a wireframe these are simulated adapters with visible "Simulated" labelling.
13. **Non-functional** — languages (bilingual UI?), accessibility standard (WCAG 2.1 AA / GIGW for Indian government), browser support, data retention.

## 5. Standard capabilities (allowed without explicit mention)

These are enterprise baseline and may be built even if the document is silent. They must still be adapted to the domain:

- Login, logout, forgot/reset password, profile, session timeout warning.
- User, Role and Permission masters with page-level View/Add/Edit/Delete.
- Audit log of create/update/delete/status/permission/login events.
- Notifications centre (in-app) for events the document already describes.
- Light/dark theme, Alt + Z autofill, error and loading pages.
- Global search across the main transactional entity.

## 6. What must never be invented

- Roles not in the document (no "Super Admin" unless an administering role exists or system administration is clearly needed — if added, list it under Assumptions).
- Approval levels, escalation tiers, SLA durations, amount thresholds.
- Status names. Do not convert "Disposed" into "Closed" or "Resolved".
- Workflow branches (e.g. "send back for correction") not described.
- Regulatory claims (HIPAA, ISO certification) on the landing page.
- Integrations or features to make the landing page look fuller.

When the domain obviously needs something absent (e.g. no rejection path described for an approval), that is a question, not a decision.

## 7. Clarification questions

Ask once, in one batch, numbered, each with a proposed default so the user can answer "yes" quickly:

> 3. Can a Department Officer reject a grievance, or only forward/resolve? *Default if no answer: only Nodal Officer can reject, with mandatory reason.*

Ask only when the answer changes: a role, a status, a transition, a permission boundary, data visibility ("does an officer see only their department's records?"), or a calculation. Do not ask about colours, layout, icons, chart types, or anything resolvable by the standards in this skill.

## 8. Assumptions log

Every unconfirmed decision goes in `docs/analysis/project-analysis.md` §Assumptions with: id, assumption, reason, impact if wrong, status (Open/Confirmed/Rejected). The final report lists Open assumptions.

## 9. Output artefacts

Written to `docs/analysis/` in the project:

| File | Template |
|---|---|
| project-analysis.md | templates/project-analysis-template.md |
| role-matrix.md | templates/role-matrix-template.md |
| page-inventory.md | templates/page-inventory-template.md |
| workflow-inventory.md | templates/workflow-inventory-template.md |
| permission-matrix.md | templates/permission-matrix-template.md |

These are then encoded as code: `config/roles.ts`, `config/routes.ts`, `config/permissions.ts`, `workflow/definitions/*.ts`. The markdown and code must agree — QA checks this.

## 10. Domain-adaptation check

Before leaving Phase 2, answer in writing:

- What makes this system different from a generic request/approval app? (e.g. batch scheduling, claim adjudication against policy limits, multi-level budget authority.)
- Which 3 numbers does each role look at first every morning? These become dashboard KPIs.
- What is the single most important workflow? Build it first.
- Is there a workflow at all? Some systems (registries, scheduling, catalogues) are not approval-centred; do not force a submit/approve/reject flow on them.

If two different projects would produce the same answers, the analysis is too shallow — go back to the document.
