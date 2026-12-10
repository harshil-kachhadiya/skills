# Spec Traceability

## Contents
1. What spec-trace.py does
2. How it finds the build's config
3. Its parsing limits — read before trusting a finding
4. Rules reference
5. No spec.yaml

## 1. What spec-trace.py does

Cross-checks `docs/analysis/spec.yaml` (produced by `harshil-wireframe-analysis`, specVersion 1 — see that skill's `references/spec-format.md` if installed) against the actual build: every spec page key should have a matching route, every spec internal role should exist in the build, and the permission matrix (role × page → actions) should match exactly.

```
python scripts/spec-trace.py docs/analysis/spec.yaml <project-root> --json
```

## 2. How it finds the build's config

It looks for the first file named `routes.ts`, `roles.ts`, `permissions.ts` anywhere under the project root (matching `harshil-wireframe-skill`'s `frontend-architecture.md` convention: one file per concern under `config/`). Within each it looks for `export const <NAME> = { ... } as const;` where `<NAME>` contains `ROUTES`, `ROLE`/`ROLE_IDS`, or `PERMISSION`, and parses the object literal's top-level keys with a depth-aware (not full-parser) splitter.

## 3. Its parsing limits — read before trusting a finding

This is a regex/bracket-depth heuristic, not a TypeScript compiler. Known limits:
- It expects the object-map shape (`{ officer: {...}, citizen: {...} }`). An array-of-role-objects shape (`[{id:'officer'},...]`) falls back to scanning the whole file for `id: '...'` fields, which is less precise and can pick up an unrelated `id:` field if one exists in the same file.
- It does not evaluate TypeScript — a route or permission built programmatically (spread from another file, computed at runtime) will not be seen; `config-file-not-found`/an empty result is your signal to go look at the file yourself.
- It does not resolve `parent`/inherited permissions for child pages the way the spec format does — a page the spec marks as inheriting its parent's permission may show as "missing" here. Check `spec-format.md §8` before logging that as a real defect.

Treat every `spec-trace.py` finding as a candidate (SKILL.md rule 5): open the actual file at the reported location before writing it into `defects.yaml`.

## 4. Rules reference

| Rule | Level | Meaning |
|---|---|---|
| `config-file-not-found` | WARN | `routes.ts`/`roles.ts`/`permissions.ts` not found anywhere under the project root — everything downstream of the missing file is skipped, not assumed clean |
| `spec-page-missing-in-build` | ERROR | spec has a page the build has no route for |
| `build-page-undocumented` | WARN | build has a route the spec never mentions (standard system pages like 404/500 are excluded automatically) |
| `spec-role-missing-in-build` | ERROR | spec has an internal role the build never declares |
| `build-role-undocumented` | WARN | build declares a role the spec never mentions |
| `missing-permission-entry` | ERROR | spec grants a role actions on a page the build doesn't declare at all |
| `permission-mismatch` | ERROR | the build's action set for a role × page differs from the spec's |
| `undocumented-permission-entry` | WARN | build declares a role × page permission the spec never mentions |

## 5. No spec.yaml

If `docs/analysis/spec.yaml` doesn't exist, don't run this script — there's nothing to diff against, and `config-file-not-found`/empty-everything output would just be noise. Instead build the qa-plan directly from the build's own `config/roles.ts`, `routes.ts`, `permissions.ts` (or equivalents) and review for *internal* consistency instead of spec-vs-build: is every route reachable from the nav for some role, does every visible permission-gated control match what `permissions.ts` actually declares. Say in the final report that this was a build-only review with no external spec — that's a real scope limitation worth stating, not a detail to leave out (qa-methodology.md §5).
