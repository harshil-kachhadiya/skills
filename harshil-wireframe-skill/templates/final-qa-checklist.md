# Final QA Checklist — <Project name>

Mark each item ✔ (verified, with how), ✘ (failed → defect id) or N/A (reason). Unverified items are not ✔.

## Commands
| Command | Exit code | Result summary |
|---|---|---|
| npx tsc --noEmit | | |
| npx eslint . --max-warnings=0 | | |
| python <skill>/scripts/validate-project.py . --strict | | |
| npx vitest run | | |
| npm run build | | |
| npx playwright test | | |

## Design
- [ ] Landing page is domain-specific; ≥ 5 layout types; no adjacent repeats; answers the 12 questions
- [ ] Workflow Guide covers every workflow; legend; role filter; narrative equivalent
- [ ] Full-width authenticated layout; no sidebar gap at any breakpoint
- [ ] No emoji icons; single icon set via Icon wrapper
- [ ] All colours from tokens; primary changeable in one place (tested by changing it)
- [ ] Light and dark complete incl. charts, modals, toasts, tooltips, React Flow
- [ ] Responsive at 390 / 820 / 1366 / 1920 widths

## Functionality
- [ ] Every button/link does something (walkthrough done per role)
- [ ] Forms validate and save; records appear on related pages and dashboards
- [ ] Tables: search, sort, filters, pagination, page size, Go To
- [ ] Alt+Z completes each major form; respects constraints; no overwrite; editors ignored
- [ ] Sidebar collapse/expand persists; tooltips on hover and keyboard focus
- [ ] Theme persists; no flash on reload
- [ ] Role dashboards differ meaningfully; every KPI/chart click navigates correctly
- [ ] Permissions: nav, routes (direct URL), buttons, row actions, service checks
- [ ] Workflow actions change status, timeline, notifications, audit
- [ ] Login/OTP (demo prefill)/forgot/reset/profile/logout; landing header reflects auth state
- [ ] Reports filter, drill down, export Excel and PDF
- [ ] CMS edits reflect on public site (if applicable); audit records every mutation
- [ ] System pages 401/403/404/500/502/503/maintenance/offline reachable and styled

## Data
- [ ] No placeholder names/text; domain-real values
- [ ] Seed integrity tests pass; all statuses/histories legal
- [ ] Charts/KPIs computed from records; report totals = dashboard totals
- [ ] Workspace isolation and reset verified
- [ ] Seed version bump handled

## Engineering
- [ ] No duplicate Table/Pagination/Toast/Modal/Shortcut implementations
- [ ] No console errors during role journeys
- [ ] axe: zero serious/critical violations
- [ ] No unused dependencies; heavy libs lazy-loaded

## Report
- [ ] docs/FINAL-REPORT.md written: delivered scope, commands + results, simulated features, open assumptions, limitations (security + localStorage statements), remaining issues, companion skills used
