---
name: harshil-frontend-skill
description: Plans and builds premium, fully functional enterprise web application wireframes (React/Next.js/TypeScript by default) from a business requirement - requirement analysis, role matrix, page inventory, workflows, a domain-specific public landing page with a Workflow Guide, role-specific dashboards, page-level View/Add/Edit/Delete permissions, centralized design tokens with light/dark themes, a reusable table with Go-To-Page pagination, a global Alt+Z demo-data autofill engine, isolated realistic demo data, reports, masters, CMS, audit and QA. Use when the user asks to create, design, build, extend or review a wireframe, clickable prototype, demo application, admin panel, portal, SaaS product UI, dashboard suite or landing page for an enterprise or government system, or supplies an SRS, BRD, RFP scope or module list and wants it turned into a working frontend.
---

# Enterprise Wireframe Engineering

Turns a business requirement into a working, demo-ready enterprise frontend that reads as a real product, not a generic AI dashboard.

Philosophy: **minimal, clean, premium, consistent, functional, maintainable.** Every element earns its place. Every visible control does something.

## When this skill applies

- New wireframe / prototype / demo app from an SRS, BRD, RFP scope, module list or verbal brief.
- Extending or fixing an existing wireframe built with this skill.
- Reviewing a wireframe against these standards (run Phase 10–11 only).

Not for: production backend work, a single isolated component, or pure visual mockups with no interaction (use a design tool for those).

## Reference map — read before the matching phase

Read the file **before** starting the phase that needs it. Do not work from memory of these standards.

| Phase / task | Read first |
|---|---|
| 1–2 Discovery & analysis | [references/requirement-analysis.md](references/requirement-analysis.md) |
| 3 Architecture, stack, folders, config | [references/frontend-architecture.md](references/frontend-architecture.md) |
| 4 Tokens, themes, icons | [references/design-system.md](references/design-system.md) |
| 5 Landing page | [references/landing-page-design.md](references/landing-page-design.md) |
| 5 Workflow Guide, request lifecycle | [references/workflow-design.md](references/workflow-design.md) |
| 6 Shell, sidebar, dashboards, system pages, loading, motion | [references/enterprise-ui-ux.md](references/enterprise-ui-ux.md) |
| 6 Auth, OTP, roles, permission matrix | [references/role-permissions.md](references/role-permissions.md) |
| 7 Components, table, pagination, toast | [references/component-library.md](references/component-library.md) |
| 8 Seed data, storage, isolation, reset | [references/demo-data-architecture.md](references/demo-data-architecture.md) |
| 9 Alt + Z autofill | [references/alt-z-autofill-engine.md](references/alt-z-autofill-engine.md) |
| 9 Reports, exports, drill-down | [references/reporting-analytics.md](references/reporting-analytics.md) |
| 9 CMS, audit log | [references/cms-audit.md](references/cms-audit.md) |
| All UI work | [references/accessibility-responsive-design.md](references/accessibility-responsive-design.md) |
| 10–11 Testing & final review | [references/quality-assurance.md](references/quality-assurance.md) |

Templates (copy into the project's `docs/` folder and fill in):
[project-analysis](templates/project-analysis-template.md) ·
[role-matrix](templates/role-matrix-template.md) ·
[page-inventory](templates/page-inventory-template.md) ·
[workflow-inventory](templates/workflow-inventory-template.md) ·
[permission-matrix](templates/permission-matrix-template.md) ·
[final-qa-checklist](templates/final-qa-checklist.md)

## Companion skills — use when installed

Before the matching phase, check the available-skills list. If a companion is present, load it with the Skill tool and follow it **alongside** this skill. Where both speak, this skill's non-negotiable rules win on structure, data and function; the companion wins on its own craft. If absent, continue with this skill's references alone — never block on a missing companion.

| Phase | Companion skill (if listed) | Use it for |
|---|---|---|
| 4–5 Brand direction, landing page, Workflow Guide visuals | `frontend-design` (e.g. `anthropic-skills:frontend-design`) | design plan (palette, type, layout, principles), anti-template review before coding, self-critique pass |
| 6, 9 Dashboards, reports, any chart | `dataviz` | form choice, palette validation script, mark specs, hover/tooltip layer, anti-patterns |
| 7 Component inspiration / ready components | `21st-ui` (e.g. `21st:21st-ui`) | sourcing a component, then re-skinning it to tokens and the single shared API |
| 10–11 Visual check | `webapp-testing`, `built-in-browser` or `chrome-browser` | screenshots, console errors, click-through of role journeys |
| 2 Large SRS/RFP input | `pdf-reading`, `docx`, `file-reading`, `headroom` | reading requirement documents completely |
| 2 Requirement from a tender | `rfp-analyser` | extracting scope, roles and modules from an RFP before analysis |

Rules: a companion's output must still use this skill's tokens, Icon wrapper, shared Table/Toast/Modal and demo-data model. Record which companions were used in the final report.

## Execution workflow

Track these phases as a task list. Do not skip ahead to code.

### Phase 1 — Discovery
1. If a repository exists: read README/docs, `package.json`, router, existing components, styling system, state library, test setup. Record the stack. **Keep it** unless it is broken.
2. Read every requirement document supplied, completely.

### Phase 2 — Requirement analysis (no code yet)
1. Fill `templates/project-analysis-template.md`, `role-matrix-template.md`, `page-inventory-template.md`, `workflow-inventory-template.md`, `permission-matrix-template.md` into `docs/analysis/`.
2. Every role, page, field, status and transition must trace to the requirement (`Source:` column). Anything not traceable is either a standard enterprise capability listed in requirement-analysis.md §Standard capabilities, or it is a question.
3. Ask **one batch** of focused clarification questions only for gaps that block functionality (approval authority, status set, SLA, who can see whose records). Never re-ask what the documents already say. If the user is unavailable, choose the most conservative reading, record it under *Assumptions*, and continue.
4. Show the user a short summary: roles, modules, page count, workflows, open assumptions.

### Phase 3 — Architecture
Define folders, routes, state, data model, permission keys and config files per frontend-architecture.md. Route keys and permission page keys are the same identifiers.

### Phase 4 — Design system
Pick a brand direction from the domain (design-system.md §Brand direction). Create tokens → CSS variables → Tailwind mapping → light and dark themes → icon wrapper. No component gets written before tokens exist.

### Phase 5 — Public site
Landing page (domain-specific narrative, not a template) + dedicated Workflow Guide page with interactive flowcharts generated from the same workflow definitions the app uses.

### Phase 6 — Application shell
Auth flow (login, OTP with demo prefill, forgot/reset, profile, logout, session), full-width layout, collapsible sidebar with tooltips, header, role-based navigation, route guards, 401/403/404/500/502/503/maintenance/offline pages.

### Phase 7 — Modules
Build module by module, each **complete** (list → detail → add/edit → delete/confirm → workflow actions → toasts → permissions) before starting the next. No empty placeholder routes.

### Phase 8 — Demo data
Typed seed data for every entity, referential integrity, per-profile isolated overlay storage, reset to seed. Every chart and KPI is computed from these records.

### Phase 9 — Global features
Alt + Z engine, permission matrix UI, reports with Excel/PDF export, masters, CMS (if applicable), audit (fed by real simulated actions), theme toggle, loading skeletons.

### Phase 10 — Testing
Run type-check, lint, build, unit tests, and Playwright E2E per quality-assurance.md. Run `python scripts/validate-project.py <project-root>` and fix every error.

### Phase 11 — Final review and report
Walk every role through every page. Fix defects. Produce the final report (quality-assurance.md §Final report). Never report something as working that was not executed.

## Non-negotiable rules

1. No generic landing page (one hero + three cards + stats is a failure). No generic shared dashboard — one per role, built from that role's work.
2. No emoji or Unicode glyphs as icons. Lucide React through one `Icon` wrapper (or the icon set the repo already uses).
3. No raw hex/rgb/hsl colours in components. All visual values come from tokens.
4. One implementation each of: Table, Pagination, Toast, Modal, Confirm dialog, Form field, Shortcut manager, Permission check. Reuse, never re-implement.
5. No placeholder data (John Doe, Test User, Lorem Ipsum, ABC Company, Sample/Demo Record). Domain-real names, codes, amounts, dates.
6. One shared data model. Charts, KPIs, tables, reports, notifications and audit all derive from it. A record created on one page appears on every related page.
7. Seed data is immutable; user changes live in an isolated per-profile overlay; reset restores seed.
8. Every visible control works. If a real integration is impossible, simulate it and label it "Simulated" in the UI and the report.
9. Authenticated layout is 100% width; content starts immediately after the sidebar.
10. Demo OTP `123456` prefill only when `APP_MODE === 'demo'`, read from demo config — never in auth logic.
11. Do not invent business rules, roles or workflow steps. Trace or ask.
12. Do not change working existing code, APIs, contracts or data schemas without stating why.
13. State plainly: frontend permission checks are not security; localStorage does not sync across devices.
14. Do not claim a test passed unless it ran. Do not declare done with known critical defects.

## Scaling the output

A full build is large. When context or time is limited, deliver in this order and say where you stopped: analysis docs → tokens/theme → shell + auth + permissions → landing + workflow guide → modules in workflow order → reports/CMS/audit. A finished vertical slice beats many half-built pages.

## Maintaining this skill

After editing, run `python scripts/validate-skill.py` and re-run the analysis checkpoints in [evals/scenarios.md](evals/scenarios.md) (healthcare grievance, training management, capex approval); the three analyses must come out clearly different.

## Required tools

- Node 18.18+ (Node 20 LTS preferred) and the repo's package manager.
- Python 3.8+ for `scripts/` (standard library only; PyYAML used if present).
- Playwright for E2E (`npx playwright install chromium`) when tests are run.

Scripts — **run**, do not read:
- `python scripts/validate-project.py <project-root> [--json] [--strict]` — static checks for emoji icons, hard-coded colours, placeholder data, duplicate shortcut/toast/pagination implementations, OTP leaks, missing central config.
- `python scripts/validate-skill.py [skill-dir]` — validates this skill's own structure after edits.
