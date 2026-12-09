# Reusable Component Library, Table System and Toasts

## Contents
1. Rules
2. Component inventory and APIs
3. Form field contract (works with Alt+Z)
4. DataTable architecture
5. Pagination
6. Toast service
7. Modal and confirmation dialog
8. Empty, error and loading states
9. Shipped assets

## 1. Rules

- One implementation per pattern, in `components/ui` / `components/data` / `components/feedback`. Search the repo before creating a component; extend with a prop or variant instead of copying.
- Primitives are presentational: no store, no services, no route knowledge.
- Variants via a typed map (`cva` or a plain object), colours only via tokens.
- Every interactive primitive: visible focus ring (`ring-2 ring-[rgb(var(--color-ring))] ring-offset-2`), disabled style, keyboard support, `forwardRef`.
- Avoid speculative abstraction: build a component when it is used twice or is a known shared pattern (table, modal, field).
- If an existing library (shadcn/Radix, MUI) is present, wrap it once and theme it with tokens; pages import the wrapper, never the library directly.

## 2. Component inventory and APIs

| Component | Key props |
|---|---|
| Button | `variant: primary/secondary/ghost/danger/link`, `size: sm/md/lg`, `loading`, `leftIcon/rightIcon: IconName`, `asChild` |
| IconButton | `icon`, `label` (required → aria-label + tooltip), `variant` |
| Input / Textarea | `label`, `hint`, `error`, `required`, `prefix/suffix`, native attrs pass through |
| Select | native for short lists; `options`, `placeholder`, `dependsOn` |
| Combobox (searchable) | `options \| loadOptions`, `multiple`, registers Alt+Z adapter |
| DatePicker / DateTimePicker | `min`, `max`, `value` ISO; registers adapter if not native |
| Checkbox / RadioGroup / Switch | group `legend`, `options` |
| FileUpload | `accept`, `maxSizeMb`, `multiple`, preview list, registers adapter |
| Modal / Drawer | `open`, `onOpenChange`, `title`, `description`, `size`, focus trap, `role="dialog" aria-modal` |
| ConfirmDialog | `title`, `message`, `confirmLabel`, `tone: danger/default`, `requireReason?` |
| Dropdown menu | items with icons, separators, disabled reasons |
| Tooltip | `content`, `side`, delay, focus-triggered |
| Toast | via `toast` service only (§6) |
| DataTable, Pagination, FilterBar | §4–5 |
| Card, KpiCard, ChartCard | `title`, `action`, `href` (whole card clickable), `loading` |
| Badge / StatusBadge | `tone`; StatusBadge takes `status` and reads label/colour/icon from config |
| Breadcrumbs, Tabs, Accordion | URL-synced tabs where content is shareable |
| Loader, Skeleton variants | `DashboardSkeleton`, `TableSkeleton`, `FormSkeleton`, `DetailSkeleton` |
| EmptyState / ErrorState | `icon`, `title`, `message`, `action` |
| FieldError | linked via `aria-describedby` |

## 3. Form field contract (works with Alt+Z)

`FormField` wraps label + control + hint + error so every form is identical and machine-readable:

```tsx
<FormField name="mobile" label="Mobile number" required hint="10-digit Indian mobile">
  {(p) => <Input {...p} inputMode="numeric" maxLength={10} pattern="[6-9][0-9]{9}" />}
</FormField>
```

- Renders `<label htmlFor>` and passes `id`, `name`, `aria-invalid`, `aria-describedby`, `required` to the control.
- Constraints from the zod schema are mirrored to HTML attributes (`minLength`, `maxLength`, `min`, `max`, `step`, `pattern`) by a helper `zodToHtmlAttrs(schema.shape.mobile)`. This gives native validation hints, mobile keyboards, **and** the Alt+Z engine the limits it must respect.
- Optional `autofill` prop → `data-autofill="<FieldKind>"` for fields whose label is ambiguous.
- Wrap each form in `<form data-autofill-context="<entity>">` so generated text matches the domain.

## 4. DataTable architecture

Use TanStack Table (headless) behind one `DataTable` component, or the existing table library if present.

```tsx
<DataTable<Grievance>
  id="grievances"                         // persists column visibility & page size per user
  columns={columns}                        // typed ColumnDef, sortable/filterable flags
  query={useListQuery(grievanceRepo)}      // reads/writes ?q=&sort=&page=&size=&status= in URL
  rowActions={(row) => [
    { label: 'View', icon: 'eye', href: `/grievances/${row.id}`, permission: ['grievances', 'view'] },
    { label: 'Edit', icon: 'pencil', onSelect: edit, permission: ['grievances', 'edit'], disabledReason: row.status === 'DISPOSED' ? 'Disposed grievances are locked' : undefined },
    { label: 'Delete', icon: 'trash-2', tone: 'danger', onSelect: confirmDelete, permission: ['grievances', 'delete'] },
  ]}
  selectable bulkActions={[...]}
  emptyState={{ title: 'No grievances match these filters', action: { label: 'Clear filters', onSelect: clear } }}
/>
```

Behaviour:
- Pipeline order: scope (role data scope) → search → column filters → sort → paginate. Totals and page count computed after filtering.
- Search debounced 250ms; matches configured searchable columns; highlights matches optional.
- Sort: click header toggles asc → desc → none; `aria-sort`; multi-sort with Shift optional.
- Column filters: by column type — select (status, dept), date range, number range, text.
- Any filter/search/size change resets page to 1; deletes that empty the last page clamp to the new last page (`clampPage`).
- States: loading → `TableSkeleton`; error → `ErrorState` with Retry; empty (no data at all) vs no-results (filters) are different messages.
- Responsive: horizontal scroll with sticky first column on tablet; below `md` switch to card list rendering the same columns marked `mobile: true`.
- Row click opens detail only if the user has view; actions column never triggers row click.
- Numeric columns right-aligned with tabular numbers; dates formatted once via `formatDate()`.

## 5. Pagination

Pattern: `<< < 1 … 4 5 6 … 12 > >>  Go to [5] Go` plus "Rows per page [10 ▾]" and "Showing 41–50 of 118".

- Page model: `assets/table/pagination.ts` → `getPageItems(current, total, siblings=1)`; ellipsis never hides a single page.
- First/Prev/Next/Last are `IconButton`s with labels "First page", etc.; disabled at bounds.
- Current page `aria-current="page"`; wrapper `<nav aria-label="Pagination">`.
- Go to: numeric input (`inputMode="numeric"`, width 4ch) + Go button; Enter submits; invalid → inline error "Enter 1–12", page unchanged (`parseGoToPage`).
- Page sizes from config: `[10, 25, 50, 100]`.
- On mobile: `< 5 / 12 >` compact form plus Go to.
- Page state lives in the URL, so dashboard links and Back work.

## 6. Toast service

One host (`<Toaster />` in root layout), one API:

```ts
// config/toast.config.ts
export const TOAST_CONFIG = { position: 'top-right', maxVisible: 4, duration: { success: 3500, info: 4000, warning: 6000, error: 8000, loading: Infinity } } as const;
// config/toast-messages.ts
export const MSG = {
  saved: (entity: string) => `${entity} saved`,
  deleted: (entity: string) => `${entity} deleted`,
  transition: (action: string, ref: string) => `${ref}: ${action} completed`,
  forbidden: 'You do not have permission to do this.',
  network: 'Could not reach the server. Check your connection and try again.',
} as const;
// services/toast.ts
export const toast = { success, error, warning, info, loading, promise, dismiss };
```

- Use an existing library (sonner, react-hot-toast) if installed, behind this facade; else a small custom host. Pages import only `@/services/toast`.
- Icons per type from the Icon registry; theme tokens; `role="status"` (polite) for success/info, `role="alert"` for error.
- `toast.promise(p, { loading, success, error })` for submissions.
- Errors stay until dismissed or 8s; hover pauses timers; Escape dismisses focused toast; max 4 visible, older collapse.
- Wording: action names match the button ("Forward" → "Forwarded to Revenue Department").

## 7. Modal and confirmation dialog

- Focus trapped, initial focus on first field (or Cancel for destructive confirms), Escape closes unless dirty (then confirm discard), focus returns to trigger.
- Confirm for destructive actions names the object: "Delete department 'Urban Development'? 12 users are linked; they will be unassigned." Danger button label repeats the verb ("Delete department").
- `requireReason` variant renders a textarea (min 10 chars) — used for reject/return transitions.
- Stacked modals avoided; if unavoidable, only the top modal is the Alt+Z scope.

## 8. Empty, error and loading states

Every list, chart and panel defines all three. Empty states guide action ("No nominations yet — open nominations for this batch"); error states say what failed and offer Retry; loading uses the matching skeleton (enterprise-ui-ux.md §8).

## 9. Shipped assets

Copy these into the project (paths are suggestions) — tested, strict TypeScript:

| Asset | Copy to | Notes |
|---|---|---|
| `assets/table/pagination.ts` (+ test) | `src/components/data/pagination.ts` | page model, go-to parsing, clamping |
| `assets/autofill/*` (+ test) | `src/autofill/` | see alt-z-autofill-engine.md |

Run their tests in the project (`vitest`) after copying.
