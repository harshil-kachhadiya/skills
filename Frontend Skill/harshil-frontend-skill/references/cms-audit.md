# CMS and Audit Modules

## Contents
1. When to build CMS
2. CMS data model
3. CMS screens
4. Audit model
5. Writing audit entries
6. Audit screens
7. Tests

## 1. When to build CMS

Build CMS when the requirement mentions editable public content (notices, circulars, FAQs, banners, landing sections, downloads, tenders, news) or a content-editor/publisher role. Otherwise skip it and say so in the analysis. Audit is built for every project with authenticated users.

## 2. CMS data model

```ts
interface CmsPage { id: string; slug: string; title: string; status: 'DRAFT' | 'IN_REVIEW' | 'PUBLISHED' | 'ARCHIVED'; sections: CmsSection[];
  publishAt?: string; unpublishAt?: string; updatedBy: string; updatedAt: string; revisions: CmsRevision[]; }
interface CmsSection { id: string; type: 'richText' | 'faq' | 'notice' | 'gallery' | 'downloads' | 'hero'; order: number; data: unknown; visible: boolean; }
interface CmsRevision { version: number; at: string; by: string; note: string; snapshot: Omit<CmsPage, 'revisions'>; }
interface MediaAsset { id: string; name: string; type: string; sizeKb: number; alt: string; uploadedBy: string; uploadedAt: string; usedIn: string[]; }
```

Media binaries live in IndexedDB (demo) with references in the overlay.

The public site reads published CMS content for the sections it manages (FAQ, notices, downloads), so editing in CMS visibly changes the landing page — that is the demo.

## 3. CMS screens

- Pages list (DataTable): title, slug, status badge, updated by/at, actions.
- Editor: section list (reorder with keyboard-accessible up/down buttons and drag), per-section form, visibility toggle, live preview pane (desktop/mobile toggle), Save draft, Submit for review / Publish (by role), Schedule.
- Revision history: list with author/time/note; view diff (field-level); Restore creates a new revision.
- Media library: grid/list, upload (Alt+Z adapter attaches demo file), alt text required, usage list, delete blocked when in use.
- Publishing workflow uses the same workflow definition mechanism (workflow-design.md) if review is required.

## 4. Audit model

```ts
type AuditType = 'LOGIN' | 'LOGOUT' | 'LOGIN_FAILED' | 'CREATE' | 'UPDATE' | 'DELETE' | 'STATUS_CHANGE' | 'PERMISSION_CHANGE' | 'EXPORT' | 'PUBLISH' | 'SETTINGS_CHANGE' | 'DEMO_RESET';
interface AuditEntry { id: string; at: string; type: AuditType; actorId: string; actorRole: RoleId; pageKey: PageKey;
  entity?: string; entityId?: string; entityLabel?: string; changes?: Array<{ field: string; from: unknown; to: unknown }>;
  ip?: string /* simulated */; userAgent?: string; note?: string; }
```

Audit entries are append-only: no edit, no delete in UI or repository.

## 5. Writing audit entries

- Written centrally by the repository base class and auth service — never by pages. A mutation without an audit entry is a bug.
- `UPDATE` stores field-level diffs (skip unchanged fields, mask sensitive ones like passwords).
- Seed audit entries are derived from seed record histories and simulated logins (demo-data-architecture.md §5), so audit agrees with records.
- IP/user-agent in demo are simulated (label as such in a tooltip).

## 6. Audit screens

- Audit log (DataTable): timestamp, actor (name + role), action type badge, page, record link, summary. Filters: date range, actor, role, type, page/entity, free-text search on record reference.
- Detail drawer: full entry with change diff table (field / before / after).
- Login activity tab: successes, failures, logouts, per-user last login.
- Record-level "History" tab on detail pages reuses the audit query filtered by `entityId`.
- Export (Excel/PDF) via the reporting helpers, permission-gated.

## 7. Tests

- Every repository mutation produces exactly one audit entry of the right type (unit, parameterised over entities).
- Permission matrix save produces `PERMISSION_CHANGE` with before/after.
- Audit cannot be edited/deleted (no UI actions; repository throws).
- CMS publish updates the public FAQ section (E2E).
