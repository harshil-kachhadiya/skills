# Frontend Architecture

## Contents
1. Stack selection
2. Folder structure (Next.js App Router default)
3. Centralized configuration files
4. Route and permission keys
5. State management
6. Services layer (client-only — no backend)
7. Dependency budget
8. Adapting to other stacks

## 1. Stack selection

Existing repo → keep its stack. New project default:

| Concern | Default | Why |
|---|---|---|
| Framework | Next.js (App Router) + React + TypeScript `strict` | Routing, layouts, static export for demo hosting |
| Styling | Tailwind CSS mapped to CSS variables | Tokens stay central; utilities stay consistent |
| Icons | lucide-react | One stroke style, tree-shakable |
| Charts | Recharts | Composable, themable via CSS variables |
| Workflow diagrams | @xyflow/react (React Flow) | Interactive, zoom/pan, custom nodes |
| State | Zustand (+ `persist` middleware) | Small, supports per-profile storage keys |
| Forms | react-hook-form + zod | Schema drives validation **and** Alt+Z constraints |
| Dates | date-fns | Tree-shakable |
| Export | xlsx (SheetJS) for Excel, jsPDF + jspdf-autotable for PDF | Client-side, no backend |
| Tests | Vitest + Testing Library, Playwright | |

If the demo will be shared as static files, configure `output: 'export'` and avoid server-only features (route handlers, server actions). Use client-side guards.

## 2. Folder structure (Next.js App Router default)

```
src/
  app/
    (public)/            landing, workflow-guide, contact, faq
    (auth)/              login, verify-otp, forgot-password, reset-password
    (app)/               authenticated shell layout + modules
      dashboard/         role resolver → role dashboards
      <module>/          list, [id], new, [id]/edit
      masters/<master>/
      reports/
      cms/  audit/  settings/permissions/  profile/
    (system)/            401, 403, 500, 502, 503, maintenance, offline
    not-found.tsx  error.tsx  global-error.tsx  layout.tsx
  components/
    ui/                  primitives: Button, Input, Select, Modal, Tooltip, Badge...
    data/                DataTable, Pagination, FilterBar, ChartCard
    layout/              AppShell, Sidebar, Header, Breadcrumbs, PageHeader
    feedback/            Toast host, EmptyState, ErrorState, Skeletons
    landing/             section components used only by the public site
    workflow/            FlowCanvas, StatusTimeline, ActionPanel
  design-system/
    tokens/              colors.ts, typography.ts, spacing.ts, radius.ts, shadows.ts, motion.ts, z-index.ts
    themes/              light.css, dark.css (CSS variables)
    icons/               Icon.tsx, icon-registry.ts
  config/
    app.config.ts        name, APP_MODE, version, storage namespace
    routes.ts            route keys → paths, labels, icons, parent
    navigation.ts        sidebar tree built from routes + permissions
    roles.ts             role ids, labels, home dashboard
    permissions.ts       default matrix
    toast.config.ts      position, durations, max visible
    toast-messages.ts    message catalogue
    shortcuts.ts         shortcut registry (Alt+Z etc.)
    validation-messages.ts
    demo.config.ts       demo OTP, demo profiles, seed version
  data/
    seed/                one file per entity, typed, immutable
    generators/          deterministic generators (seeded PRNG)
  models/                TypeScript types per entity + enums for statuses
  services/              repository per entity (list/get/create/update/remove) over the store
  store/                 zustand stores: auth, ui (sidebar, theme), data overlay
  hooks/                 usePermission, useTable, useShortcut, useDebounce...
  permissions/           can(), <Can>, RouteGuard
  auth/                  session, otp, demo-auth adapter
  workflow/
    definitions/         one state machine per workflow (single source for app + guide)
    engine.ts            transition(), availableActions()
  reports/               report definitions + export helpers
  autofill/              Alt+Z engine (see alt-z-autofill-engine.md)
  lib/                   utils: format, date, cn(), prng
tests/
  unit/  e2e/
docs/analysis/
```

Rules:
- `components/ui` never imports from `services` or `store` — primitives stay pure.
- Pages compose; business logic lives in `services/` and `workflow/`.
- No file over ~300 lines; split by responsibility.

## 3. Centralized configuration files

One concern per file (listed above). Do not build a single `config.ts` holding unrelated settings. Each exports typed `as const` objects so keys autocomplete and typos fail type-check.

`app.config.ts`:
```ts
export const APP_CONFIG = {
  name: 'Grievance Redressal Portal',
  shortName: 'GRP',
  mode: (process.env.NEXT_PUBLIC_APP_MODE ?? 'demo') as 'demo' | 'production',
  storageNamespace: 'grp',
  seedVersion: 3, // bump when seed shape changes → old overlays are discarded safely
} as const;
export const isDemo = () => APP_CONFIG.mode === 'demo';
```

## 4. Route and permission keys

One identifier per page used everywhere: route config, permission matrix, nav, audit `pageKey`, Playwright tests.

```ts
export const ROUTES = {
  dashboard:       { path: '/dashboard', label: 'Dashboard', icon: 'layout-dashboard' },
  grievances:      { path: '/grievances', label: 'Grievances', icon: 'inbox' },
  grievanceDetail: { path: '/grievances/[id]', label: 'Grievance', parent: 'grievances', hidden: true },
  mastersDept:     { path: '/masters/departments', label: 'Departments', icon: 'building-2', group: 'masters' },
} as const;
export type PageKey = keyof typeof ROUTES;
```

Detail/edit pages inherit the parent's permission key (`grievanceDetail` → `grievances` View; edit → Edit).

## 5. State management

| Store | Persisted | Key |
|---|---|---|
| `useAuthStore` (session, current profile) | sessionStorage | `{ns}:session` |
| `useUiStore` (sidebar collapsed, theme) | localStorage | `{ns}:ui` |
| `useDataStore` (overlay per entity) | localStorage/IndexedDB | `{ns}:v{seed}:{profileId}:data` |

Components read through selectors/hooks, not whole-store subscriptions. Derived data (KPIs, chart series) is computed with memoised selectors from the merged dataset — never stored separately.

## 6. Services layer (client-only — no backend, ever)

This skill never ships a server, API project or database, in any language or framework — not .NET, not Node, not anything. That is not a current limitation to be fixed later; it is the point: the whole deliverable is a single static-exportable frontend that a client can run from a CDN or a laptop with no server to stand up. Each entity gets a repository with an async API shaped like what a real REST client would expose — purely so the calling code is boring and uniform, not because a real backend is coming:

```ts
export interface Repository<T extends { id: string }> {
  list(q?: ListQuery): Promise<Paged<T>>;
  get(id: string): Promise<T | undefined>;
  create(input: Omit<T, 'id'>): Promise<T>;
  update(id: string, patch: Partial<T>): Promise<T>;
  remove(id: string): Promise<void>;
}
```

The demo implementation adds a small artificial latency (`DEMO_LATENCY_MS = 250`, defined in `demo.config.ts`) so loading states are actually visible, writes to the overlay, appends an audit entry, and checks permission before mutating.

If someone later wants a real backend behind this interface, that is a separate, explicitly-scoped project outside this skill — never assume it, never scaffold it, and never pick .NET/ASP.NET for it unasked just because a general coding-standard preference mentions .NET 8 elsewhere; that preference governs backend code, and this skill produces none.

## 7. Dependency budget

Before adding a package: does the repo already have one for this? Is it < 50 kB gz or lazy-loaded? Export libraries (xlsx, jspdf) and React Flow must be dynamically imported (`next/dynamic` / `import()`) on the pages that use them.

## 8. Adapting to other stacks

| Stack | Equivalent |
|---|---|
| Vite + React Router | `src/routes/` with lazy routes; same folders otherwise |
| Angular | feature modules per business module; services as injectables; signals store; same config files as `*.config.ts` |
| Vue/Nuxt | Pinia stores; composables replace hooks |
| Existing MUI/Ant | keep it; map tokens into its theme object instead of Tailwind |

The rules (single sources of truth, tokens, one table, one toast, one shortcut manager, repositories) are stack-independent.
