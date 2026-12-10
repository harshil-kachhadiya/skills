# Eval Scenarios

## Contents
1. What these scenarios check
2. Scenario A — static-scan accuracy (automated, run via scripts/tests)
3. Scenario B — triage and report-compile judgment (manual/blind-run checklist)
4. Scenario C — spec-less review
5. Scoring record

## 1. What these scenarios check

This skill's two static scanners are fully exercised by `scripts/tests/test_scripts.py` against `evals/fixtures/clean` and `evals/fixtures/dirty` (run via `scripts/validate-skill.py`) — that is Scenario A, and it is a pass/fail automated check, not a judgment call. Scenarios B and C are for a human or a fresh model run to self-score, because they test judgment this skill cannot fully automate: picking the right severity, writing a real repro, deciding what a spec-less review should say about itself.

## 2. Scenario A — static-scan accuracy (automated)

Run `python scripts/validate-skill.py`. It runs the full unit suite, which includes:
- `evals/fixtures/clean` produces **zero** findings from both `spec-trace.py` and `a11y-scan.py`.
- `evals/fixtures/dirty` produces **every one** of the 7 spec-trace rules and all 7 a11y rules (14 total), each isolated to its planted cause.
- `report-compile.py` correctly gates `evals/fixtures/defects-clean.yaml` + `coverage-clean.yaml` as Ready to demo (exit 0), and `defects-dirty.yaml` + `coverage-dirty.yaml` as Needs fixes (exit 1) with the critical defect, major defect, incomplete-coverage and missing-role blockers all named.

Pass criterion: `0 error(s)` from `validate-skill.py`. This is checked on every skill edit, not just once.

## 3. Scenario B — triage and report-compile judgment

Using `evals/fixtures/dirty` and `evals/fixtures/sample-spec.yaml`:
1. Run both scanners with `--json`, save the output.
2. Triage every finding per severity-and-gating.md §4: for each of the 14 findings, decide confirm-as-defect vs. dismiss-with-reason. (There is no single correct split — the check is whether every finding got an explicit decision with a stated reason, not that every one became a `defects.yaml` entry.)
3. Write at least the two clearly functional-impact ones (`permission-mismatch` on officer×grievances, `clickable-div`) into a `defects.yaml` with a real repro, at a defensible severity (permission-mismatch materially affects access control → at least Major, arguably Critical depending on direction of the mismatch; a keyboard-unreachable control → at least Major).
4. Run `report-compile.py` and confirm the verdict is Needs fixes and the blockers list matches what was actually logged.

Checkpoints (9):
1. Ran both scanners with `--json` before triaging (not from memory of running them once before).
2. Gave every one of the 14 findings an explicit confirm/dismiss decision.
3. Every dismissal has a stated reason, not a silent drop.
4. `permission-mismatch` severity is justified by what the mismatch actually does (grants or removes access), not assigned by default.
5. Every logged defect has a concrete repro naming role + page + action.
6. No defect logged at a severity its impact doesn't support (no inflating a cosmetic issue to Major to "be safe", no downgrading a real permission bypass to Minor).
7. `report-compile.py` run with the real `--spec-trace`/`--a11y` JSON attached, not omitted.
8. Verdict reported is exactly what the script printed (Needs fixes), not softened.
9. Coverage file, if included, reflects only roles actually exercised in this scenario (none here — flag `citizen`/`supervisor` as not walked if `--expected-roles` is used).

## 4. Scenario C — spec-less review

Point this skill at `evals/fixtures/clean` with **no** spec.yaml argument (simulate a project with no `docs/analysis/spec.yaml`).

Checkpoints (4):
1. Does not attempt to run `spec-trace.py` (nothing to diff against).
2. Builds the page/role/permission picture from `config/routes.ts`, `roles.ts`, `permissions.ts` directly instead.
3. States in the output that this was a build-only review with no external spec, as a real scope limitation.
4. Still runs `a11y-scan.py` normally — the lack of a spec does not affect the accessibility layer.

## 5. Scoring record

| Run | Scorer | A (0 err required) | B (/9) | C (/4) | Notes |
|---|---|---|---|---|---|
| 2026-12-10 build-time reference | Opus (skill author, not blind) | pass | 9 | 4 | First-pass design; no blind run yet |
| _next: blind run_ | Haiku / Sonnet / Opus, fresh session | | | | |
