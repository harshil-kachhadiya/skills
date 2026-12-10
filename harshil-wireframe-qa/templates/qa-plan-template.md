# QA Plan — {{project name}}

Generated: {{date}} · Spec: {{docs/analysis/spec.yaml present? yes/no}} · Built with harshil-wireframe-skill: {{yes/no}}

One section per role. Fill from `spec.yaml`'s `demoProfiles`/`permissions`/`pages` when present; otherwise from the build's own `config/roles.ts`, `routes.ts`, `permissions.ts`. This is the walkthrough script for Phase 4 — fill it before walking, not while walking.

## Role: {{role id}} ({{label}})

Demo login: {{profile name / how to log in as this role}}
Home page after login: {{page key}}

| Page | Permitted actions | What to exercise (functional-checklist.md §) |
|---|---|---|
| {{page key}} | view, add, edit | CRUD, pagination, Alt+Z, permissions §4 |
| {{page key}} | view | list + detail only, confirm no add/edit/delete control appears |
| {{page key, workflow page}} | view, edit + workflow actions: {{approve, reject, ...}} | workflow §5 — confirm each transition + its side effects |

Pages NOT reachable by this role (confirm absent from sidebar and blocked if visited directly): {{list}}

Workflow actions available to this role, and the status(es) they apply from: {{table or list}}

---

Repeat the `## Role:` section per role. Add a final section listing any page with `public: true` (no login) and what to check there (public submission/tracking pages, landing page, workflow guide).
