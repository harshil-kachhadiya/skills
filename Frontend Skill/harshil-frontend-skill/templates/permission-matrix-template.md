# Permission Matrix — <Project name>

> V = View, A = Add, E = Edit, D = Delete. Add/Edit/Delete imply View. Encode in `config/permissions.ts`.

| Module | Page key | Page | <role 1> | <role 2> | <role 3> | <admin> | Notes / source |
|---|---|---|---|---|---|---|---|
| Core | dashboard | Dashboard | V | V | V | V | |
| Grievances | grievances | Grievances | V A | V E | V E | V | E = workflow actions |
| Masters | mastersDept | Departments | — | — | — | V A E D | |
| Admin | permissions | Permission Matrix | — | — | — | V E | admin cannot remove own access |

## Data scope (row-level)
| Role | Scope | Rule |
|---|---|---|

## Enforcement checklist
- [ ] Nav hides pages without V
- [ ] Route guard → 401 / 403 incl. direct URL
- [ ] Buttons gated (`<Can>`), row actions gated
- [ ] Repository asserts permission on every mutation
- [ ] Workflow actions require role + E
- [ ] Exports require V on report
- [ ] Statement in README: frontend checks are not security
