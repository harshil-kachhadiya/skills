# Severity and Gating

## Contents
1. Severity definitions
2. Worked examples
3. The gate
4. Dismissing a static finding without logging it as a defect
5. "Do not claim a test passed unless it ran" — applied here

## 1. Severity definitions

| Severity | Definition |
|---|---|
| Critical | Breaks the core promise of the app for at least one role: data loss, a permission wall bypassed, a workflow that cannot progress at all, a page that crashes. |
| Major | A documented feature doesn't work as specified, with no workaround, but the app is still usable around it. |
| Minor | Works, but not as specified, or inconsistent — a workaround exists and the impact is cosmetic-adjacent but still a functional gap. |
| Cosmetic | Visual-only: spacing, color, copy, a label that doesn't update until reload. No functional impact. |

Assign by the actual, observed impact of the defect — never by how embarrassing it would be to report, how small the triggering click was, or how close to done the build otherwise is (SKILL.md rule 3).

## 2. Worked examples

- Officer without `delete` permission can still delete a record via the row menu → **Critical** (permission wall bypassed), even though the click to trigger it was trivial.
- "Go to page 99" on a 6-page table renders an empty table with no message → **Major** (confusing, no data loss, workaround is "use the arrows instead").
- Theme toggle label doesn't update until reload → **Cosmetic**.
- Alt+Z fills a required field with a value that fails that field's own validation → **Major** (breaks the documented autofill promise, blocks form submission in practice).
- A missing `alt` on a purely decorative background image → **Minor**, often fine to dismiss (§4) rather than log, if it carries no information.

## 3. The gate

`report-compile.py` computes "Ready to demo" only if **all** of:
- Zero **open** Critical or Major defects (Minor/Cosmetic do not block).
- Every `coverage.yaml` entry has every check `true` — an incomplete walkthrough cannot certify a build as ready, no matter how clean the defect list looks, because an unwalked role/page is simply unknown, not proven fine.
- Every role named in `--expected-roles` has a coverage entry at all.
- If given, `--spec-trace` has zero ERROR-level findings (confirmed, not merely silenced — see §4).
- If given, `--a11y` has zero ERROR-level findings (same).

Otherwise: "Needs fixes", and the report lists exactly which of the above failed. Never override this by hand in what you tell the user — if the script says Needs fixes, say Needs fixes (SKILL.md rule 2).

## 4. Dismissing a static finding without logging it as a defect

A static-scan ERROR still blocks the gate (§3) until it is resolved one of two ways:
- **Confirmed**: it's real — fix it, or log it in `defects.yaml` at the right severity so it shows up as an open defect (which then blocks the gate on its own terms).
- **Dismissed**: you checked by hand and it isn't real for this build (e.g. `spec-trace.py`'s regex parser mis-read a `routes.ts` that uses an unusual shape, and the page genuinely exists). A dismissal still needs a one-line reason recorded in the report — don't just omit the finding and let the JSON go stale; re-run the scanner after a genuine fix so the gate reflects current reality, not a remembered exception.

There is deliberately no "suppress list" file for this — a dismissal is a sentence you write in the report each time, which keeps it visible rather than quietly permanent.

## 5. "Do not claim a test passed unless it ran" — applied here

This is the same rule the build skill states for itself, restated for QA:
- A `coverage.yaml` check is `true` only after you did it this session, with a tool, against the running project — not because the equivalent page looked fine last time, not because the code looks like it should work.
- A defect's `status: fixed` means you re-tested it and it no longer reproduces — not that someone said they fixed it.
- The final report's verdict is whatever `report-compile.py` printed, not a rounded-up version of it.
