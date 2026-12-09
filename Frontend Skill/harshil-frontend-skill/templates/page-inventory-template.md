# Page Inventory — <Project name>

> One row per page. Page key = route key = permission key. Detail/edit pages inherit their parent's key.

| # | Page key | Page name | Route | Module | Purpose | Roles (view) | Add/Edit/Delete roles | Main functionality | Fields / form | Data dependencies | Actions | Related pages | Workflow link | Source | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | landing | Home | / | Public | Explain the system | public | — | product story | — | seed stats, workflow defs | Log in, Get started | workflowGuide | all | — | Planned |
| 2 | workflowGuide | Workflow Guide | /workflow-guide | Public | Explain every process | public | — | interactive flowcharts | — | workflow defs | role filter | landing | all | — | Planned |

## Standard pages checklist
- [ ] Landing · Workflow Guide · FAQ/Contact (if separate)
- [ ] Public transactions if any guest actions exist: submit (with OTP) · track by reference · acknowledgement
- [ ] Login · OTP (if applicable) · Forgot · Reset · Profile
- [ ] Role dashboards (one per role)
- [ ] Module list/detail/form pages
- [ ] Masters (only those referenced)
- [ ] Reports index + each report
- [ ] Notifications centre
- [ ] Users · Roles · Permission matrix
- [ ] CMS (if applicable) · Audit log
- [ ] 401 · 403 · 404 · 500 · 502 · 503 · Maintenance · Offline
