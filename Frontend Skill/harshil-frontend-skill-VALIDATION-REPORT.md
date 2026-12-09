# harshil-frontend-skill — Validation & Test Report

Date: 2026-12-09

## 1. Name

Requested `Harshil-frontend-skill`. The Agent Skills spec only allows lowercase letters, digits and hyphens in `name`, so the skill is called **`harshil-frontend-skill`**. `validate-skill.py` rejects the capitalised form (verified, §3).

## 2. Contents (33 files)

| Folder | Files |
|---|---|
| `SKILL.md` | trigger description (869 chars), 11-phase workflow, reference map, companion skills, 14 non-negotiable rules (body 135 lines) |
| `references/` | 14 files: requirement-analysis, frontend-architecture, design-system, landing-page-design, workflow-design, enterprise-ui-ux, role-permissions, component-library, demo-data-architecture, alt-z-autofill-engine, reporting-analytics, cms-audit, accessibility-responsive-design, quality-assurance |
| `templates/` | project-analysis, role-matrix, page-inventory, workflow-inventory, permission-matrix, final-qa-checklist |
| `assets/autofill/` | working Alt+Z engine in strict TypeScript: shortcut manager, field classifier, generators, value setter, engine, index, plus tests |
| `assets/table/` | pagination model (`<< < 1 … 4 5 6 … 12 > >>` + Go To) plus tests |
| `scripts/` | `validate-skill.py`, `validate-project.py` (standard-library Python) |
| `evals/` | 3 domain scenarios with checkpoints for re-testing |

Changes from the requested structure: added `cms-audit.md`, because the spec has a separate CMS/Audit part. Added `assets/`, so the Alt+Z engine and the pagination are shipped as tested code that Claude copies, not rewritten for every project. Added `evals/`, because the official best practices recommend at least three evaluations.

## 3. Validation results (actually executed)

| Check | Command | Result |
|---|---|---|
| Skill structure | `python3 scripts/validate-skill.py` | 0 errors, 0 warnings |
| Validator catches defects | the same check on a broken copy (capitalised name, deleted reference, stub template) | 5 errors, exit code 1 |
| Alt+Z + pagination unit tests | `vitest run` (jsdom) | 23/23 passed |
| Type-check of the shipped assets | `tsc --strict` | no errors |
| Project validator, bad fixture | `validate-project.py fixtures/bad` | 8 errors in 5 rules, 13 warnings, exit code 1. It flagged the emoji icon, the hex/rgb colours, John Doe/Lorem ipsum, the scattered KeyZ listener, the OTP literal, the second toast library, the duplicate Pagination, `href="#"`, the empty onClick, `console.log` and the missing config files |
| Project validator, clean fixture | `validate-project.py fixtures/good --strict` | 0 findings, exit code 0 |
| Project validator, bad invocation | no argument or a missing path | exit code 2 |

Defects found and fixed while testing:
1. Alt+Z engine: when a form was complete and focus sat on the last field, it reported "already filled" instead of "complete". Fixed, and a test was added.
2. Field classifier: "Hospital Name" was classified as a person's name. Fixed by checking specific rules before the generic "name" rule; test added.
3. Pagination: the ellipsis rule was not well defined. It is now documented and tested: an ellipsis never hides a single page.
4. `templates/role-matrix-template.md` was too thin and the skill validator flagged it. Rewritten with worked rows.
5. Data isolation conflicted with workflow. If data were isolated per role, a citizen's submission would never reach the officer. Isolation is now per **demo workspace**: roles inside one workspace share data, and separate workspaces are isolated.

## 4. Scenario tests

Method: Claude (the same model that wrote the skill) applied the skill's Phase 1–2 instructions to each brief in `evals/scenarios.md` and scored the checkpoints. This was not an independent blind review; see the limitations.

| Scenario | Before fixes | Gaps found | After fixes |
|---|---|---|---|
| A. Healthcare grievance (public OTP lodge, escalation, bilingual) | 5/9 | guest submit/track not covered; scopes limited to fixed levels; no timed auto-close/escalation; no masking of sensitive identifiers | 9/9 |
| B. Training management (batch lifecycle, waitlist, attendance, certificates) | 6/7 | no calendar/schedule or attendance-grid page patterns | 7/7 |
| C. Capex approval (thresholds, parallel CFO+MD, no self-approval) | 5/8 | no parallel quorum, no segregation of duties, money stored as floats | 8/8 |

The three analyses diverge: A is centred on a public citizen journey with SLA escalation, B on a lifecycle and scheduling rather than approvals, and C on threshold routing with parallel approval. The skill does not force one template onto all three.

Edits made from these results: a §8 "Routing patterns" section in workflow-design (thresholds, sequential, parallel quorum, maker-checker, send-back, delegation, simulated timers); extra page patterns in enterprise-ui-ux (public submit/track, wizard, calendar, kanban, grid entry, document generation); guest pseudo-role and org-unit scopes in role-permissions; masking and money in minor units in demo-data; checklist additions in the templates.

## 5. Companion skills

SKILL.md tells Claude to load these when they are installed. If they are missing, it continues without them.
- `frontend-design`: design plan and anti-template review for the brand and landing page.
- `dataviz`: chart form, palette validator, mark specs.
- `21st-ui`: component sourcing, re-skinned to tokens.
- `webapp-testing` / browser skills: screenshots and click-through.
- `pdf-reading` / `docx` / `file-reading` / `headroom`: reading the requirement documents.
- `rfp-analyser`: tender-based requirements.

The landing and chart guidance was aligned with frontend-design and dataviz: one orchestrated motion moment instead of a fade-up on every section, no all-caps eyebrow labels on every heading, no dual-axis charts, and stable colours per entity.

## 6. Installation

- **Claude Code (personal):** unzip to `~/.claude/skills/harshil-frontend-skill/`.
- **Claude Code (one project, shared via git):** unzip to `<repo>/.claude/skills/harshil-frontend-skill/`.
- **Claude.ai:** upload the `.skill` or `.zip` file in the Skills section of the app's settings. Code execution must be enabled. Your organization's settings may restrict uploads.
- Check the install: `python3 ~/.claude/skills/harshil-frontend-skill/scripts/validate-skill.py`

## 7. Invocation

The skill triggers automatically on requests like: *"Build a wireframe for this SRS"*, *"Create a clickable prototype for the attached RFP scope"*, *"Make an admin portal demo for …"*. To be explicit, say *"Use harshil-frontend-skill"*, or in Claude Code type `/harshil-frontend-skill`. For a review-only pass: *"Review this wireframe against harshil-frontend-skill (QA phases only)"*.

## 8. Known limitations

- The scenario tests were self-evaluated by the authoring model. They were not run blind with Haiku, Sonnet and Opus as the official guidance suggests. Re-run `evals/scenarios.md` on each model for stronger evidence.
- No complete application was built with the skill, as the spec required. End-to-end Playwright and axe guidance is written but was not executed here.
- The Alt+Z engine was tested in jsdom, not in a real browser. Two behaviours depend on the browser: file-input filling (`DataTransfer`) and the visibility check. Custom third-party comboboxes and date pickers need an adapter (pattern documented).
- `validate-project.py` uses regex heuristics. It can produce false positives (for example a CSS id selector like `#abc`) and does not catch everything (for example an emoji built at runtime).
- A full build on every rule is very large. SKILL.md defines a delivery order for builds that run out of context or time.
- Frontend permissions are not security, and localStorage does not sync across devices. The skill makes Claude state both.
