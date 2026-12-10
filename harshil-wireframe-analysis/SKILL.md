---
name: harshil-wireframe-analysis
description: Analyses business requirements (SRS, BRD, FRS, RFP/tender scope, minutes, emails or a verbal brief) for an enterprise or government web application and produces a validated, traceable spec.yaml plus rendered analysis documents - roles and data scopes, entities and fields, masters, workflows with states and transitions, page inventory, page-level permission matrix, role dashboards (KPIs), reports, notifications, integrations, landing-page story, demo profiles, clarification questions and assumptions. Use when the user asks to analyse requirements, study an SRS or RFP, prepare a page inventory, role matrix, workflow or permission matrix, estimate wireframe scope, or as the first step before building a wireframe with harshil-wireframe-skill; also for change requests to an existing spec. Produces analysis only, no application code.
---

# Wireframe Requirement Analysis

Turns requirement material into `docs/analysis/spec.yaml`: one machine-checked source of truth that the build (`harshil-wireframe-skill`), QA (`harshil-wireframe-qa`) and demo/hand-off (`harshil-wireframe-handoff`) skills read. Nothing is invented: every role, status, transition, page and report cites a document, an assumption, or a listed standard capability.

## Modes

| Mode | When | Go to |
|---|---|---|
| New analysis | new requirement documents or brief | Workflow below, all steps |
| Change request | spec exists and requirements changed | [references/questions-and-outputs.md](references/questions-and-outputs.md) §9 |
| Answers received | user replied to the question batch | questions-and-outputs.md §5, then steps 6–8 |
| Review a spec | user asks to check an existing spec | steps 6–8 only |

## Reference map — read before the step

| Step | Read |
|---|---|
| 1 Intake | [references/intake-and-discovery.md](references/intake-and-discovery.md) |
| 2–5 Extraction | [references/extraction-method.md](references/extraction-method.md), [references/spec-format.md](references/spec-format.md) |
| 3 Classify, routing patterns, government specifics | [references/domain-patterns.md](references/domain-patterns.md) |
| 6–9 Questions, outputs, hand-off, changes | [references/questions-and-outputs.md](references/questions-and-outputs.md) |

Starting point: [templates/spec.template.yaml](templates/spec.template.yaml). Complete, validating examples — open the one closest to the project's pattern:

| Example | Pattern | Shows |
|---|---|---|
| [examples/healthcare-grievance.spec.yaml](examples/healthcare-grievance.spec.yaml) | case-management | public lodge/track, SLA escalation and auto-close timers, org-unit scopes, bilingual |
| [examples/training-management.spec.yaml](examples/training-management.spec.yaml) | mixed (lifecycle + approval) | two linked workflows, event-triggered steps, capacity/waitlist guards, calendar and grid pages |
| [examples/capex-approval.spec.yaml](examples/capex-approval.spec.yaml) | approval-chain | amount thresholds, parallel CFO+MD quorum, maker-checker, send-back/resubmit, rule masters, ERP simulation |

## Workflow

Track as a task list.

1. **Intake.** Register every input in `sources` (documents, minutes, emails, `CHAT` for verbal input). Read each completely, annexures and sample forms included; look at scanned pages and tables as images. Keep notes with locations. If extending a repository, inspect it and fill `project.stack`.
2. **Classify.** Set `project.pattern` (approval-chain, case-management, lifecycle, registry, scheduling, mixed) and `project.tier` (pitch = tender demo; full = complete wireframe). Unclear tier → question.
3. **Extract** into `docs/analysis/spec.yaml` in this order: project → sources → orgUnits → roles → entities → workflows → pages → permissions → reports → notifications → integrations → dashboards (in roles) → story → demoProfiles. Status names, labels and role names in the client's own words.
4. **Validate early and often:** `python scripts/validate-spec.py docs/analysis/spec.yaml` after workflows, after permissions, and at the end. Fix every ERROR; fix or justify each WARN.
5. **Adapt check.** Answer the domain-adaptation questions (domain-patterns.md §6). If the answers would fit any project, go back to the documents.
6. **Questions.** Collect gaps that change roles, statuses, transitions, permissions, scope, thresholds or tier. Ask once, as one numbered batch, each with a proposed default. Never ask what the documents answer. If nobody can answer, apply defaults (`status: defaulted`) and record assumptions.
7. **Render:** `python scripts/render-docs.py docs/analysis/spec.yaml --out docs/analysis --summary` (refuses to render while errors remain).
8. **Report** in chat: system in one line, roles, counts and complexity points, main workflow, the question batch (or defaulted items), risks, recommended tier, next step. Deliver the `docs/analysis/` folder.
9. **Hand-off** when the validator shows 0 errors and questions are answered or defaulted: the build skill reads `docs/analysis/spec.yaml`.

## Rules

1. No application code, UI or styling. Visual direction is limited to recording `brandInputs`.
2. Never invent roles, statuses, approval levels, thresholds, SLA days, rejection or reopen paths, integrations, report formats or regulatory claims. `source: standard` is allowed only for standard page types (extraction-method.md §8).
3. Every role, entity, transition, page, report, notification and integration carries a `source`.
4. Each internal role gets its own dashboard design (KPIs with computable definitions) and at least one demo profile with a realistic regional name. No placeholder text anywhere.
5. Rejection, return and reopen transitions exist only when documented; when documented they require a reason.
6. Sensitive personal fields are marked `sensitive: true`.
7. Questions are batched once, carry defaults, and are not repeated.
8. The spec is the source of truth; rendered markdown is regenerated, never hand-edited.
9. Do not report the analysis as complete while the validator shows errors.

## Companion skills — use when installed

| Need | Skill |
|---|---|
| PDF requirement documents, scanned pages | `pdf-reading` |
| Word documents | `docx` (read only) |
| Excel field lists / masters | `xlsx` |
| Very large documents | `headroom` |
| Tender / RFP inputs | `rfp-analyser` (run first; then extract functional scope here) |
| Next step: build | `harshil-wireframe-skill` |

If a companion is missing, continue with direct reading.

## Scripts — run, do not read

Requires Python 3.8+ and PyYAML (`pip install pyyaml`; JSON specs need nothing extra).

| Command | Purpose |
|---|---|
| `python scripts/validate-spec.py SPEC [--json] [--strict]` | structure, references, traceability, workflow soundness, permissions, completeness, realism |
| `python scripts/render-docs.py SPEC [--out DIR] [--summary]` | 9 markdown documents with Mermaid state and ER diagrams |
| `python scripts/diff-spec.py OLD NEW [--json] [--out FILE]` | change report with build impact |
| `python scripts/validate-skill.py` | checks this skill's own files after edits |
| `python -m unittest discover -s scripts/tests` | script test suite |

## Maintaining this skill

After edits run `python scripts/validate-skill.py` and the tests, then re-run the scenarios in [evals/scenarios.md](evals/scenarios.md) and compare with the recorded results.
