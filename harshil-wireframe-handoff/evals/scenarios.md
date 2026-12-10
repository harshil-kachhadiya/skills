# Eval Scenarios — harshil-wireframe-handoff

## Scenario A — Automated (via scripts/validate-skill.py)

Running `python scripts/validate-skill.py .` discovers and runs `scripts/tests/test_scripts.py` (26 tests covering `hlib.py`, all four generators, and their CLIs against `evals/fixtures/sample-spec.yaml`). A pass here is necessary but not sufficient — it checks the generators produce structurally correct output, not that the *judgment calls* below are made well.

## Scenario B — Full handoff package, judged manually (9 points)

Run all four generators against `evals/fixtures/sample-spec.yaml`, then check:
1. Demo script: does the officer scene walk `review → dispose` and correctly mention the 7-day auto-escalate as a spoken note rather than a clickable step?
2. Demo script: is there a public scene (3 steps: story, lodge a grievance, track status)?
3. Tour steps: does `officer` get exactly `[grievances, masters]` in that order (dashboard excluded — no explicit `view` permission for it in the fixture)?
4. Traceability matrix: 0 Unsourced, 1 open question, 1 open assumption, and does the `grievance_flow` workflow appear as three separate transition rows (`review`/`dispose`/`escalate`), never as one `workflows` row?
5. OpenAPI contract: exactly 6 paths (list+CRUD-by-id for 2 entities = 2×3, minus... — count precisely from a fresh run rather than assuming the number above is still current after any generator edit) with `dispose`/`review` transition endpoints present and `escalate` absent; does it pass real `openapi-spec-validator` validation?
6. If a reviewer deliberately drops the `category` source field from the fixture, does the matrix correctly flag it Unsourced and does `--strict`/default exit codes change accordingly?
7. If a reviewer adds a second internal role with no `demoProfile`, does `demo-script-gen.py` warn about it rather than silently producing an empty scene?
8. Does every generated file's header/description explicitly disclaim "no backend implementation" where relevant (OpenAPI doc's `info.description`)?
9. Is the tour engine's own test suite (`tour-engine.pure.test.ts`, `tour-engine.browser.test.mjs`) still passing after any edit to `tour-engine.ts`? (Needs `tsx`, `esbuild`, `playwright` — note if skipped rather than run.)

## Scenario C — Spec-less / partial-spec resilience (3 points)

1. Run each generator against a minimal spec with only `roles` and `entities` (no `workflows`, no `pages`, no `demoProfiles`) — confirm each exits 0 (or a clearly-explained non-zero) rather than crashing with a raw Python traceback.
2. Run `traceability-gen.py` against a spec where one entity has `source: standard` — confirm it's classified Standard, not Unsourced, and doesn't appear in `--strict`'s failure list.
3. Run `openapi-gen.py` against an entity with no matching `list`-type page — confirm the path falls back to `/<entity id>` rather than erroring.

## Scoring record

| Date | Scenario | Score | Notes |
|---|---|---|---|
| 2026-12-10 | A | 30/30 | build-time reference run, see test_scripts.py (was 26; +2 after the live run below, +2 more after the schema fix — see next row) |
| 2026-12-10 | B | 9/9 | build-time reference run — demo script, tour steps, matrix, OpenAPI contract all verified against fixture during construction (see conversation) |
| 2026-12-10 | Live run on a brand-new spec | 2 real bugs found & fixed | Ran all 4 generators against a never-before-seen spec (university equipment-checkout register, built live via `harshil-wireframe-analysis`). `traceability-gen.py` had 2 real defects: (1) `open_questions`/`open_assumptions` didn't filter by `status`, so an *answered*/*confirmed* item would still render as open; (2) `render_markdown` read a question's text from `q.get('text')` but a question's field is `question` (only an assumption's field is `text`) — every open question rendered with blank text. Both confirmed with an isolated repro before fixing, fixed, and covered by new regression tests. `demo-script-gen.py`, `openapi-gen.py`, `tour-steps-gen.py` all produced correct output on the fresh spec with no defects found. Also surfaced, not fixed at the time (schema-design gaps, not clear bugs): the spec-format `trigger.after.from` anchor (createdAt/enteredState only) couldn't express "N days after a stored due-date field," and the transition `kind` enum had no generic "hand over / issue custody" verb. |
| 2026-12-10 | Schema-gap follow-up | fixed upstream + here | `harshil-wireframe-analysis` now accepts a date/datetime entity field as `after.from` and adds `kind: issue`. `demo-script-gen.py`'s `format_trigger` was still echoing the raw `from` value, so a field-anchored timer would have read "3 day(s) after to_date" in a demo script instead of using the field's label — fixed to resolve the field's label when `from` isn't createdAt/enteredState, with a plain fallback to the raw id when no spec/entity context is passed in. Re-ran the brand-new equipment-checkout spec end to end with the real due-date anchor and the `issue` kind in place of the earlier approximations: `validate-spec.py --strict` still 0 errors (open assumptions dropped 2→1, the approximation itself resolved), the demo script now reads "3 day(s) after to date (due back)", traceability matrix and OpenAPI contract both regenerated clean. 2 new regression tests added for the label resolution (26→28→30). |
| — | C | — | not yet run |
