# Demo Data Architecture and Isolation

## Contents
1. Principles
2. Data layers
3. Isolation unit: workspace vs profile
4. Seed data: typed, immutable, deterministic
5. Generating seed records that obey the workflow
6. Overlay store and merge
7. Storage keys, versioning, reset
8. Realism rules
9. Coverage checklist
10. Limits to state honestly
11. Tests

## 1. Principles

- One shared, relational dataset; every screen derives from it.
- Seed is immutable; user activity is an overlay; reset = drop overlay.
- Deterministic: the same seed version produces the same records on every machine (seeded PRNG), so screenshots, tests and demos are reproducible.

## 2. Data layers

| Layer | Where | Lifetime | Mutable |
|---|---|---|---|
| 1. Seed | `src/data/seed/*.ts` (bundled) | per seed version | No (deep-frozen) |
| 2. Created records | overlay `created[entity]` | until reset | Yes |
| 3. Modifications to seed records | overlay `patches[entity][id]` + `deleted[entity]` | until reset | Yes |
| 4. Temporary form state | component state / `drafts[formId]` per profile | until submit/cancel | Yes |

Seed records are never written to storage; only the overlay is.

## 3. Isolation unit: workspace vs profile

A workflow demo needs roles to see each other's actions, so business data cannot be isolated per role. Model:

- **Workspace** = one tester's sandbox (default workspace created on first visit; header menu allows "New workspace", "Switch", "Reset"). Business overlay keyed by workspace.
- **Profile** = a demo login (role user) inside a workspace. Personal state keyed by workspace + profile: drafts, sidebar/theme prefs, notification read flags.

Two testers on the same browser use different workspaces; two browsers/PCs are isolated automatically (and **not** synchronised — see §10).

## 4. Seed data: typed, immutable, deterministic

```ts
// models/grievance.ts
export const GRIEVANCE_STATUS = ['SUBMITTED','UNDER_REVIEW','FORWARDED','ACTION_TAKEN','DISPOSED','REJECTED','APPEALED'] as const;
export type GrievanceStatus = typeof GRIEVANCE_STATUS[number];
export interface Grievance { id: string; refNo: string; citizenId: string; departmentId: string; categoryId: string;
  subject: string; description: string; status: GrievanceStatus; assigneeId?: string; priority: 'Low'|'Medium'|'High';
  createdAt: string; updatedAt: string; history: HistoryEntry[]; attachments: AttachmentRef[]; }

// lib/prng.ts — mulberry32: tiny, fast, deterministic
export function prng(seed: number) { return () => { seed |= 0; seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

// lib/freeze.ts
export const deepFreeze = <T>(o: T): T => { Object.values(o as any).forEach(v => v && typeof v === 'object' && !Object.isFrozen(v) && deepFreeze(v)); return Object.freeze(o); };

// data/seed/index.ts
export const SEED = deepFreeze({ departments, users, citizens, categories, grievances, notifications, audit });
```

IDs: prefixed, stable, human-readable: `DEPT-004`, `USR-0012`, `GRV-2026-00143`. Reference numbers follow the domain's real format if the requirement gives one.

Volumes (enough to paginate and chart, small enough to load instantly): masters 6–25 rows each; main transactional entity 120–300 rows spread over the last 12–18 months; users 20–40 across all roles. Dates are relative to a fixed `SEED_ANCHOR_DATE` in demo config shifted to "today" at load (`shiftDays = today - anchor`), so dashboards always look current.

## 5. Generating seed records that obey the workflow

Generate transactional records by simulating the workflow definition, not by picking a random status:

```ts
function simulate(def, rand, startDate) {
  let state = def.initial; const history = []; let t = startDate;
  const targetSteps = Math.floor(rand() * 5);
  for (let i = 0; i < targetSteps; i++) {
    const options = def.transitions.filter(tr => [].concat(tr.from).includes(state));
    if (!options.length) break;
    const tr = options[Math.floor(rand() * options.length)];
    t = addHours(t, 6 + rand() * 120);
    history.push({ at: t, from: state, to: tr.to, action: tr.action, by: pickUserWithRole(tr.roles, rand) });
    state = tr.to;
  }
  return { status: state, history };
}
```

Result: realistic status distribution, legal histories, correct ageing, assignees who actually hold the required role. Audit seed entries are derived from these histories plus logins — never independently invented.

## 6. Overlay store and merge

```ts
interface Overlay { created: Record<string, any[]>; patches: Record<string, Record<string, any>>; deleted: Record<string, string[]>; }

export function mergeEntity<T extends { id: string }>(seed: readonly T[], ov: Overlay, entity: string): T[] {
  const del = new Set(ov.deleted[entity] ?? []);
  const p = ov.patches[entity] ?? {};
  return [...seed.filter(r => !del.has(r.id)).map(r => (p[r.id] ? { ...r, ...p[r.id] } : r)), ...(ov.created[entity] ?? [])];
}
```

- Repositories always return copies (`structuredClone`) so UI code cannot mutate shared objects.
- Updates to a seed record write a patch; updates to a created record replace it in `created`.
- Deletes of referenced records are blocked by the repository (referential integrity check), or become status `Inactive` for masters.
- New IDs: `${prefix}-${workspaceShort}-${counter}` so they never collide with seed IDs.
- Memoise merged arrays per entity; invalidate on overlay change.

## 7. Storage keys, versioning, reset

```
{ns}:workspaces                      → list + active workspace id
{ns}:v{seedVersion}:ws:{wsId}:data   → Overlay (business data)
{ns}:v{seedVersion}:ws:{wsId}:p:{profileId}:prefs / drafts / notif-read
```

- Use Zustand `persist` with `name` computed from the active workspace; on workspace switch call `persist.setOptions({ name })` then `persist.rehydrate()`.
- localStorage (~5 MB per origin) is fine for overlays; switch the storage adapter to IndexedDB (`idb-keyval`) when demo attachments (files) are stored. Store files as Blobs in IndexedDB, keep only references in the overlay.
- On load, if a stored key has an older `seedVersion`, do not merge it — show a one-time toast "Demo data updated; your previous demo changes were cleared" and remove old keys.
- Wrap storage access in try/catch (private mode, quota). On quota error: toast + keep working in memory.
- Reset: header menu → confirm dialog → remove workspace keys → reload stores → toast. Also "Reset everything" in settings.
- Never write on read paths; never re-seed silently on refresh.

## 8. Realism rules

- Banned: John Doe, Jane Doe, Test User, Sample Data, Demo Record, ABC Company, XYZ Ltd, Lorem ipsum, foo/bar, asdf, 1234567890, test@test.com.
- Names reflect the deployment region (for an Indian state project: e.g. Gujarati, Hindi and pan-Indian names; real-format mobile `+91 98xxx xxxxx`, PIN codes valid for the district, addresses with real locality/district/state names). Use real public institution *types* ("District Civil Hospital, Mehsana"); do not imply real private individuals.
- Emails `firstname.lastname@<project-domain>.gov.in` (or `.example` domain for private companies) — never real personal addresses.
- Amounts follow business ranges (claim amounts, budget heads) with realistic rounding and currency formatting (`Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' })`).
- Descriptions read like real submissions, varied in length and tone, domain-specific.
- Distribution is uneven like reality (some departments busier; month-end spikes).

- Sensitive identifiers are always fictional **and** shown masked the way production would mask them: Aadhaar `XXXX XXXX 1234`, patient IDs, bank accounts last-4 only, health details generic. Never seed data that looks like a real person's record.
- Money stored as integer minor units (paise) in models; formatted only in the UI and exports.

Keep realistic value pools in `data/generators/pools/*.ts`; the Alt+Z engine reuses them.

## 9. Coverage checklist

Dashboard KPIs and charts · every list · detail pages incl. history and documents · dropdowns (from masters) · search results · reports · notifications · activity feed · audit log · profile pages · masters · CMS pages · empty-state examples reachable via filters (and only there).

## 10. Limits to state honestly

- localStorage/IndexedDB are per browser profile per origin. They do **not** sync between PCs or browsers. Cross-device sync is out of scope by default — this skill never adds a backend to get it. If a project genuinely needs it, that is a separate, explicitly-requested piece of work (e.g. a small JSON API, Supabase, Firebase) behind the same repository interface, decided with the user — not something to assume or scaffold here, and not a reason to reach for .NET.
- Clearing browser data erases workspaces.

## 11. Tests

- Seed integrity: every foreign key resolves; every status valid; every history legal per definition.
- Isolation: create/update/delete in workspace A; switch to B → seed unchanged; switch back → changes present; reset A → equals seed.
- Immutability: attempt to mutate a seed object throws in strict mode.
- Version bump discards old overlays.
