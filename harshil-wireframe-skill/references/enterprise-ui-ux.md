# Enterprise UI/UX: Shell, Dashboards, System Pages, Loading, Motion

## Contents
1. Full-width authenticated layout
2. Sidebar
3. Header
4. Role dashboards
5. Interactive dashboard wiring
6. Page anatomy (list, detail, form)
7. System and error pages
8. Loading system
9. Animations and micro-interactions
10. Functional completeness rules

## 1. Full-width authenticated layout

```tsx
// components/layout/AppShell.tsx
<div className="flex h-dvh w-full overflow-hidden bg-bg">
  <Sidebar />                                   {/* width from --sidebar-width / --sidebar-width-collapsed */}
  <div className="flex min-w-0 flex-1 flex-col">{/* min-w-0 prevents table overflow pushing layout */}
    <Header />
    <main id="main" className="flex-1 overflow-y-auto px-4 py-4 lg:px-6">{children}</main>
  </div>
</div>
```

- No `max-w-*` / `container` / `mx-auto` on authenticated pages. Content spans the remaining width.
- No margin between sidebar and main; the only gutter is the main padding (16px mobile, 24px desktop).
- The sidebar is a flex child, not `position: fixed` with a compensating `margin-left` — that pattern causes the "gap" bug when widths drift. On mobile (< `lg`) it becomes an off-canvas drawer with overlay.
- `h-dvh` + inner scrolling keeps header and sidebar in place.

## 2. Sidebar

Tokens: `--sidebar-width: 264px; --sidebar-width-collapsed: 72px`.

Requirements and how:
- **Expanded/collapsed**: width transition `var(--motion-base)`; labels fade out (opacity) before width shrinks; `aria-expanded` on toggle button; shortcut `Ctrl+B` registered in shortcut manager (optional).
- **Persistence**: `useUiStore.sidebarCollapsed` persisted in localStorage.
- **Active highlighting**: match by route key, including child routes (detail/edit highlight their parent). Active item: primary-tinted background, primary text, 3px left indicator.
- **Nested groups**: disclosure buttons (`aria-expanded`, `aria-controls`). In collapsed mode a group opens a flyout menu to the right on hover/focus/click.
- **Role-based**: tree built by `buildNav(routes, can)`; groups with zero visible children are removed.
- **Icons**: `Icon size="md"` (18px) for all items, centred in a 40×40 hit area when collapsed.
- **Tooltips (collapsed only)**: shared `Tooltip` component, `side="right"`, offset 8px, 12px font, `surface-2`/inverted background, 120ms fade, delay 300ms on hover, **immediate on keyboard focus**, dismiss on Escape, `role="tooltip"` linked by `aria-describedby`. Use Radix Tooltip if available.
- Footer of sidebar: collapse toggle, app version, demo-mode badge.

## 3. Header

Left: mobile menu button, breadcrumbs (from route tree). Centre/right: global search (Ctrl+K opens command palette if built), notifications bell with unread count (opens panel; each item navigates to its record), theme toggle, demo reset (demo mode only, confirm dialog), user menu (name, role, switch demo profile, profile, logout).

## 4. Role dashboards

One dashboard component per role: `dashboard/roles/<RoleId>Dashboard.tsx`; `/dashboard` resolves the current role and renders it. Never one dashboard with sections hidden by role.

Design procedure per role:
1. From role-matrix: what does this role **act on**, **monitor**, and **report** on?
2. Row 1 — 3–5 KPI cards for action items (e.g. "Pending my review: 14", "SLA breaching in 48h: 3"). Each shows value, delta vs previous period, and a sparkline only if trend matters.
3. Row 2 — the role's primary work queue (top 5–8 rows of the real table, "View all" → filtered list).
4. Row 3 — 2–3 charts answering that role's questions. Choose chart by question:

| Question | Chart |
|---|---|
| How is volume changing over time? | line / area (monthly, last 12 months) |
| Which category/department contributes most? | horizontal bar, sorted |
| What share is in each status? | donut (≤ 6 slices; group rest as "Other") |
| Am I meeting SLA? | stacked bar on-time vs breached per month |
| Compare units/periods | grouped bar |
| Ageing of pending items | bar buckets 0–7, 8–15, 16–30, > 30 days |

Chart rules (all dashboards and reports): one y-axis per chart (never dual-axis — two measures → two charts); categorical colours assigned to entities in a fixed order and kept stable when filters change; status colours reserved for status; legend for ≥ 2 series plus direct labels where ≤ 4; hover tooltip on every chart; a "View data" table alternative. If the `dataviz` skill is installed, load it before writing chart code and run its palette validator on the chart palette in both themes.

5. Row 4 — recent activity (from audit/history), notifications, upcoming deadlines.

Requester-type roles (citizen, employee, applicant) get a personal dashboard: my requests by status, what needs my action (return for correction), recent updates, quick "New request" — not organisation-wide analytics.

Every number must be computable from seed data; write the selector next to the card: `pendingForMe = records.filter(r => r.assigneeId === me && OPEN.has(r.status)).length`.

## 5. Interactive dashboard wiring

Dashboards link into lists through URL search params — the list page reads its filter state from the URL, so links are shareable and Back works:

```ts
// KPI card
<KpiCard label="Pending my review" value={n} href={`/grievances?status=UNDER_REVIEW&assignee=me`} />
// Chart segment click (Recharts)
<Pie onClick={(d) => router.push(`/grievances?status=${d.payload.status}`)} />
// Bar click with date range
onClick={(d) => router.push(`/grievances?from=${d.payload.monthStart}&to=${d.payload.monthEnd}`)}
```

KPIs that summarise a report link to that report pre-filtered. Activity items link to the record. Charts set `cursor: pointer` on clickable marks and expose an accessible table alternative ("View data" toggle).

## 6. Page anatomy (list, detail, form)

- **List**: PageHeader (title, description, primary action gated by Add permission) → FilterBar (search + key filters, synced to URL) → DataTable → Pagination.
- **Detail**: header (ID, status badge, key facts) → tabs (Overview, Documents, History/Timeline, Related) → ActionPanel from workflow engine.
- **Form**: sections with headings, 2-column grid on desktop, 1 on mobile; zod schema; inline errors on blur and submit; sticky footer with Cancel/Save; unsaved-changes guard; success toast + redirect to detail.
- Breadcrumbs on every authenticated page.

Additional patterns — use only when the domain needs them:

| Pattern | Use when | Notes |
|---|---|---|
| Public submit + track | requesters act without an account (citizen complaint, application) | public routes outside `(app)`; OTP verification of mobile; track by reference no. + mobile; result page shows status timeline without internal remarks |
| Multi-step wizard | long forms with natural stages (> ~12 fields) | stepper with step validation, save draft per profile, review step before submit; Alt+Z works per step |
| Calendar / schedule | sessions, hearings, appointments, batches | month/week/agenda views; same records as the list; click → detail; filters shared with list |
| Board (kanban) | stage-based lifecycles where moving items is the job | columns = workflow states; drag only along legal transitions (engine-checked), keyboard alternative via action menu |
| Matrix / grid entry | attendance, marks, allocations | editable table with sticky headers, bulk "mark all present", row-level validation; `data-autofill-scope` per row |
| Document generation | certificates, letters, receipts | client-side PDF from a template with seed data; watermark "Demo" in demo mode |

## 7. System and error pages

Route group `(system)` with one shared `SystemPage` component (illustration slot, code, title, message, actions):

| Page | Message focus | Actions |
|---|---|---|
| 401 | Session missing/expired | Log in (returns to `?next=`) |
| 403 | Signed in but lacking permission for this page | Go to my dashboard, Contact administrator |
| 404 | Page/record not found | Dashboard or Home, Search |
| 500 | Unexpected error (from `error.tsx`, with "Try again" → `reset()`) | Try again, Dashboard |
| 502 | Upstream integration failure (simulated adapters can trigger) | Retry, Status details |
| 503 | Service unavailable | Retry with countdown |
| Maintenance | Planned window, expected return time from app settings | Status / contact |
| Offline | `navigator.onLine === false` banner + page | Retry when online (listens to `online` event) |

Redirects (301/302 behaviour) are handled by routing (`redirects()` in `next.config`, `router.replace`) — not shown as an error page. Unknown record IDs in detail routes render 404, not an empty detail.

## 8. Loading system

Match the loader to what is loading:

| Situation | Pattern |
|---|---|
| First app load / route group switch | full-page brand loader ≤ 600ms, then skeleton |
| Dashboard | `DashboardSkeleton` matching KPI + chart grid |
| Table fetch | `TableSkeleton` with same column widths, 10 rows; keep header visible |
| Button action | spinner inside the button, label kept, button disabled, `aria-busy` |
| Form submit | disable form fieldset, button loading, toast `loading` → success/error |
| Modal data | skeleton inside modal body, not a page spinner |
| Background refresh | thin top progress bar |

Skeletons use `surface-2` with a shimmer disabled under reduced motion. Use Next `loading.tsx` per route segment.

## 9. Animations and micro-interactions

| Interaction | Spec |
|---|---|
| Sidebar collapse | width 200ms, label opacity 120ms |
| Theme switch | colour transition 200ms on root |
| Button | background 120ms; active `scale(.98)` |
| Modal | overlay fade 150ms; panel fade + translateY(8px→0) 200ms |
| Dropdown/popover | fade + scale(.98→1) 120ms, origin from trigger |
| Tooltip | fade 120ms |
| Charts | Recharts `animationDuration={400}` on first render only |
| Page navigation | content fade 150ms (no sliding pages) |
| Toast | slide-in from edge 200ms |

Global rule: `@media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation-duration: .01ms !important; transition-duration: .01ms !important; } }` and charts `isAnimationActive={!reducedMotion}`. Animate only `transform` and `opacity` where possible.

## 10. Functional completeness rules

Every visible control has behaviour. Minimum behaviours:

- Add → form → saves to overlay → appears in list, detail, related pages, dashboard counts, audit.
- Edit → prefilled form → saves → audit diff.
- Delete → confirm dialog naming the record → removes (soft delete if referenced: block with explanation "Department has 12 active grievances").
- Search, sort, filter, paginate → change rows (and URL).
- Tabs, accordions, dropdowns → switch content.
- Workflow actions → status change + timeline + notification + audit + toast.
- Notification click → marks read + opens record.
- Theme toggle → whole app incl. charts, modals, toasts.
- Logout → clears session → landing with logged-out header.
- Export → downloads a real file.
- Integrations that cannot run (payment, SMS, DigiLocker) → simulated adapter with deterministic success/failure and a visible "Simulated" tag.

Disabled-by-permission buttons: hide when the user can never perform the action on this page; disable with tooltip reason when it depends on record state ("Only pending items can be forwarded").
