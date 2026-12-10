# Functional Checklist

## Contents
1. Per-role setup
2. Every list page
3. Every form (add/edit)
4. Permissions, concretely
5. Workflow actions
6. Alt+Z autofill
7. Reports and exports
8. Masters, CMS, audit
9. Cross-cutting

Walk this checklist for every role on the qa-plan, on every page it can reach. An item not applicable to a given page (e.g. no workflow on a master page) is skipped, not assumed passing.

## 1. Per-role setup

- Log in as the role's demo profile (not a shared "admin" login — the actual profile the role matrix names).
- Confirm the landing page after login matches the role's configured `home` page.
- Confirm the sidebar only lists pages this role has `view` on.

## 2. Every list page

- Table loads with real (non-placeholder) demo data, correct columns for this entity.
- Pagination: next/prev, direct page numbers, and **Go to page** — including an out-of-range number (should reject or clamp, never silently show nothing).
- Filters narrow the list; clearing filters restores it; an empty-state only appears via a filter that has no matches, never on first load.
- Sort (if present) actually reorders by the chosen column.
- Row actions present match the role's permissions exactly (no Edit icon if the role lacks `edit`, etc. — see §4).

## 3. Every form (add/edit)

- Required-field validation fires with a real message, not a browser default popup alone.
- Alt+Z fills every eligible field with realistic, domain-appropriate values (§6) and nothing breaks required-field validation afterward.
- Save succeeds, a toast confirms it, the new/changed record appears immediately in the list and anywhere else it should (dashboard counts, related entity's detail page, reports).
- Cancel / navigate-away discards the draft without saving.
- Edit of a seed record writes a patch (reset later restores the original — see §9); edit of a created-this-session record replaces it.

## 4. Permissions, concretely

For the role under test, for the page under test, per its row in the permission matrix:
- `view` only: no Add button, no Edit/Delete affordance anywhere, including inside the detail page and any bulk-action menu.
- `add` present: Add button visible and working; absent: not visible (not just disabled — check both, a "disabled but visible" button for a role with no add at all is still a defect worth noting, even if not a security issue).
- `edit`/`delete` similarly, row by row and on the detail page.
- Confirm by also testing a role **without** the permission actually attempting the underlying action is blocked if somehow reachable (e.g. via a stale link) — not just that the button is hidden.

## 5. Workflow actions

- Every transition the role can perform from the current status is offered; none the role cannot perform is offered.
- Taking an action updates: status, history (new entry with actor/time/action), any notification it should fire, and the audit log — in one place, not just the status badge.
- `reject`/`return` actions require a reason and refuse to submit without one.
- A system/automatic transition (time- or event-based) is not something to click — confirm instead that the seed data or a simulated clock advance produces the expected auto-transition, and that it's distinguishable in history from a human action.
- Send-back/resubmit loops: resubmitting returns the record to the correct state, not a dead end.

## 6. Alt+Z autofill

- Works from any focused field in a form, not only the first.
- Fills every eligible field without overwriting a field the user already typed into (unless the engine's documented "force refill" behavior is being tested specifically).
- Values are realistic for the field's type and the domain (no "Test User", no `1234567890` — see demo-data-architecture.md in the build skill if installed).
- On a fully complete form it reports "complete", not "already filled" (a known past bug in this family — check it specifically).

## 7. Reports and exports

- A report's numbers match what the underlying list/dashboard shows for the same filter — spot-check at least one total.
- Export (Excel/PDF) triggers a download (simulated or real) and is labeled "Simulated" in the UI if it does not produce a real file.
- Drill-down from a chart/KPI lands on the correctly filtered list.

## 8. Masters, CMS, audit

- A master record used elsewhere (e.g. a department) cannot be hard-deleted if referenced — either blocked or turned Inactive.
- CMS-edited content (if present) actually reflects on the public pages it controls.
- Audit log entries are derived from real actions taken during this walkthrough, not just present as seed data — perform at least one action per role and confirm it appears.

## 9. Cross-cutting

- Theme toggle persists across reload and across pages.
- Logout clears the session but not business data (log back in, data is still there).
- **Reset to seed** actually restores seed data and nothing else breaks afterward (re-check one list page post-reset).
- No dead control: every visible button/link does something (a disabled control is fine if it's meant to be disabled right now — a live one that does nothing is a defect).
