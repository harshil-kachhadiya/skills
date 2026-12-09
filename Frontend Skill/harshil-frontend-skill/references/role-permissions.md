# Authentication, Roles and Page-Level Permissions

## Contents
1. Authentication flow
2. Demo OTP (isolated)
3. Demo profiles and session
4. Permission model
5. Enforcement points
6. Permission matrix UI
7. Data-scope rules (row-level visibility)
8. Security honesty statement
9. Tests

## 1. Authentication flow

Pages: `/login`, `/verify-otp` (if OTP applies), `/forgot-password`, `/reset-password?token=`, `/profile`, logout action.

- Login: username/email/mobile per requirement + password; show/hide password; Caps Lock hint; generic error ("Invalid credentials") — never reveal which field was wrong.
- OTP: 6 single-digit inputs (or one `autocomplete="one-time-code"` input), paste support, resend with 30s countdown, max attempts from config.
- Forgot password: identifier → simulated email/SMS → reset page with policy (min length, complexity) shown live.
- Session: stored in sessionStorage by default (closes with tab); idle timeout warning modal at `SESSION_IDLE_MIN - 2` minutes with "Stay signed in"; on expiry → `/401?next=<path>`.
- After login → `roleHome(role)` or `next` param if the user may view it.
- Profile: view/edit own details, change password, preferred theme.

All auth calls go through `auth/auth-service.ts`, which delegates to an adapter: `demoAuthAdapter` now, `apiAuthAdapter` later.

## 2. Demo OTP (isolated)

```ts
// config/demo.config.ts
export const DEMO = { otp: '123456', latencyMs: 250 } as const;

// app/(auth)/verify-otp/page.tsx
const [otp, setOtp] = useState(isDemo() ? DEMO.otp : '');
...
{isDemo() && <Badge tone="info">Demo mode: OTP prefilled</Badge>}

// auth/demo-auth-adapter.ts
verifyOtp: async (_id, code) => code === DEMO.otp,
// auth/api-auth-adapter.ts
verifyOtp: (id, code) => http.post('/auth/otp/verify', { id, code }),

// auth/auth-service.ts
export const authAdapter = isDemo() ? demoAuthAdapter : apiAuthAdapter;
```

The literal `123456` appears **only** in `demo.config.ts`. `validate-project.py` flags it anywhere else. Production builds set `NEXT_PUBLIC_APP_MODE=production`.

## 3. Demo profiles and session

Login page in demo mode shows a "Demo accounts" panel: one card per role with realistic name, designation, department; click fills credentials (password from demo config). Data isolation unit is the **demo workspace**, not the individual role profile (see demo-data-architecture.md §3): all role profiles inside one workspace share business records, so a request submitted as Citizen reaches the Nodal Officer. Separate workspaces (different testers, different scenarios) are fully isolated from each other and from seed. Personal state (drafts, UI prefs, read-notification flags) is per profile.

## 4. Permission model

```ts
export type Action = 'view' | 'add' | 'edit' | 'delete';
export type PermissionMatrix = Record<RoleId, Partial<Record<PageKey, Action[]>>>;

// config/permissions.ts — defaults derived from role-matrix.md
export const DEFAULT_PERMISSIONS: PermissionMatrix = {
  nodal_officer: { dashboard: ['view'], grievances: ['view', 'edit'], reports: ['view'] },
  admin:         { dashboard: ['view'], mastersDept: ['view', 'add', 'edit', 'delete'], permissions: ['view', 'edit'] },
  // ...
};

// permissions/can.ts
export function createCan(matrix: PermissionMatrix, role: RoleId) {
  return (page: PageKey, action: Action = 'view') => {
    const actions = matrix[role]?.[page] ?? [];
    if (action !== 'view' && !actions.includes('view')) return false; // add/edit/delete imply view required
    return actions.includes(action);
  };
}
export const usePermission = () => { const role = useAuthStore(s => s.session?.role); const m = usePermissionStore(s => s.matrix); return useMemo(() => createCan(m, role!), [m, role]); };
export function Can({ page, action, children, fallback = null }) { return usePermission()(page, action) ? children : fallback; }
```

The effective matrix = defaults overlaid with edits saved from the Permission Matrix UI (persisted per demo workspace).

### Public (guest) actions

When the requirement lets unauthenticated people act (lodge a complaint, apply, track status), model a `public` pseudo-role in the matrix with only those page keys. Guest submissions verify mobile/email by OTP (demo prefill rules apply), return a reference number, and allow tracking with reference + mobile. Never expose internal remarks or officer identities on public tracking pages unless the requirement says so.

## 5. Enforcement points

| Layer | Implementation |
|---|---|
| Navigation | `buildNav()` drops items without `view` |
| Route access | `RouteGuard` in `(app)/layout.tsx`: no session → `/401?next=`; no view → `/403` (direct URL typing included) |
| Page actions | `<Can page="x" action="add">` around Add buttons |
| Row actions | table `rowActions` filtered by `can()` and record state |
| Service layer | every repository mutation calls `assertCan(page, action)` and throws `ForbiddenError` → error toast |
| Workflow | `availableActions` checks role + `edit` |
| Exports | Export buttons require `view` on the report |

Never rely on hiding alone; the service check is what tests target.

## 6. Permission matrix UI

Route `/settings/permissions` (key `permissions`).

- Left: role list (with user count). Right: table of pages grouped by module; columns View / Add / Edit / Delete as checkboxes; row "select all" and column "select all" checkboxes (tri-state).
- Rules enforced in UI: unchecking View clears Add/Edit/Delete for that row; checking Add/Edit/Delete auto-checks View.
- Toolbar: Select all, Clear all, Reset to default, Save (disabled until dirty), unsaved-changes guard.
- Summary chips per role: "18 pages · 12 editable · 4 deletable".
- Save → confirm dialog listing changed cells → persist → audit `PERMISSION_CHANGE` with before/after → toast.
- The admin cannot remove their own access to `permissions` (prevents lock-out); show inline warning.
- Changes apply immediately to the current session (nav re-renders).

## 7. Data-scope rules (row-level visibility)

Page permissions do not answer "which records". Capture scope per role in role-matrix and apply in the repository `list()`. Scopes follow the client's own organisation hierarchy (e.g. hospital → district → state; plant → region → company); model it as an `orgUnit` tree master and scope by `orgUnitId` + descendants. The common cases:

```ts
const scopeFilter: Record<Scope, (r: Grievance, u: User) => boolean> = {
  own: (r, u) => r.createdBy === u.id,
  assigned: (r, u) => r.assigneeId === u.id,
  department: (r, u) => r.departmentId === u.departmentId,
  all: () => true,
};
```

Dashboards, reports and search use the same scoped list, so a department officer's charts only count their department.

## 8. Security honesty statement

Include in the final report and in `README`:
> Permission checks in this wireframe run in the browser and can be bypassed by anyone with developer tools. They demonstrate intended behaviour. A production system must enforce the same matrix and data scopes on the server/API for every request.

## 9. Tests

- Unit: `createCan` truth table; View-implied rule; matrix UI dependency rules.
- E2E per role: visible nav items equal expected list; direct URL to forbidden page → 403; Add button absent where not permitted; mutation attempt via service throws.
- E2E: change a permission as admin → log in as that role → effect visible.
