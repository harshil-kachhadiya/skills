# OpenAPI Contract

## Contents
1. Contract, not implementation
2. Field type mapping
3. Paths generated per entity
4. Workflow transitions as endpoints
5. What's deliberately absent
6. Validation

## 1. Contract, not implementation

This generator produces one YAML file: an OpenAPI 3.0 document describing request/response shapes. It is the single exception to this skill family's blanket "no backend" rule being about *code* — a specification is not server code, the same way an SRS is not an application. Nothing here writes a server, a database migration, or any language-specific project file. Say this plainly whenever the contract is handed over (SKILL.md rule 1): it tells a backend team *what* to build, never *how*, and never commits them to any particular stack, including .NET, even where a general coding-standard preference elsewhere would apply to that team's own implementation work.

## 2. Field type mapping

| Spec field type | OpenAPI schema |
|---|---|
| text, textarea, richtext, tel | `string` |
| email | `string`, format `email` |
| number | `number` |
| money | `integer` (minor units — paise/cents — matching demo-data-architecture.md's storage convention) |
| date / datetime / time | `string`, format `date` / `date-time` / `time` |
| boolean, checkbox | `boolean` |
| file | `string`, format `binary` |
| select, radio (with `options`) | `string` with `enum` of the options |
| multiselect (with `options`) | `array` of `string` with `enum` of the options |
| reference / `ref` set | `string`, described as "id of a `<ref>` record" — not a `$ref` schema link, since the API exchanges ids, not embedded objects |

Every entity also gets `id` (string, read-only) and, for transactional entities, `createdAt`/`updatedAt` (date-time, read-only) and a `status` enum built from its workflow's state keys, if it has a workflow.

## 3. Paths generated per entity

Standard CRUD, five operations, at a path taken from the entity's own `list`-type page route when one exists (so the contract's path matches what the frontend already calls it, not an invented pluralization), falling back to `/<entity id>` if no such page is in the spec:
- `GET <collection>` — paged list (`items`, `total`, `page`, `pageSize`)
- `POST <collection>` — create
- `GET <collection>/{id}` — fetch one
- `PUT <collection>/{id}` — update
- `DELETE <collection>/{id}` — remove

## 4. Workflow transitions as endpoints

Each **human** transition (`roles` set, not `trigger: system`) becomes `POST <collection>/{id}/transitions/<transitionId>`, with a request body built from that transition's `requires` list (`reason`→`reason: string`, `assignee`→`assigneeId: string`, `attachment`→`attachmentRef: string`, `remarks`→`remarks: string`) and a response that's the updated entity. A `trigger: system` transition (time- or event-based) gets **no** endpoint at all — nothing calls it from outside; the backend's own scheduler or event handler is what fires it, which is exactly why the contract has nothing to say about it.

## 5. What's deliberately absent

No auth endpoints (login/OTP/session) — those are a standard capability every real backend needs its own opinion on, not something a spec-derived contract should prescribe. No pagination/filter query-parameter detail beyond the response shape — add those once the real backend team picks its own conventions. No error-response schema beyond a bare `404`/`204` — a generated placeholder there would look more authoritative than it is. If any of these are wanted, that's a deliberate addition to make by hand on the generated file, documented as such, not something to ask the generator to guess.

## 6. Validation

If `openapi-spec-validator` is installed, `openapi-gen.py` validates the document for real against the OpenAPI 3.0 schema and fails (exit 1) if it doesn't pass — this has caught real generator bugs during this skill's own build (a workflow's missing top-level `source` field, before traceability-gen.py's fix, was a different bug in a different script, but the lesson generalizes: trust the real validator over eyeballing generated YAML). Without the package, the script says so on stderr; install it rather than treating an unvalidated "it printed something" as proof the contract is well-formed.
