# Handoff Checklist — {{project name}}

Date: {{date}} · Spec version: {{docs/analysis/spec.yaml, or docs/analysis/history/spec.vN.yaml if this is a later revision}}

## Gate (references/handoff-checklist.md §1)

- [ ] QA verdict: {{Ready to demo / Needs fixes — and if Needs fixes, the open defects travelling with this handoff}}
- [ ] Traceability matrix: 0 Unsourced rows (`python scripts/traceability-gen.py ...` exit code: {{0 or 1}})
- [ ] OpenAPI contract: validated clean (`python scripts/openapi-gen.py ...` exit code: {{0 or 1}})
- [ ] Every internal role has a demo scene, or a stated reason it doesn't: {{list any exceptions}}

## Artifacts generated this run

- [ ] `docs/handoff/demo-script.md`
- [ ] `config/tour-steps.ts` + `data-tour` attributes wired into: {{pages confirmed wired, or "not yet wired — flag to dev team"}}
- [ ] `docs/handoff/traceability-matrix.md` (+ `.csv`)
- [ ] `docs/handoff/openapi.yaml`

## Open questions / assumptions travelling with this handoff

{{copy from the traceability matrix's own "Open questions" / "Open assumptions" sections, or state "none"}}

## Recipients and what they get

| Recipient | Artifacts | Note |
|---|---|---|
| {{e.g. stakeholder / client}} | demo script, (live walkthrough) | — |
| {{e.g. backend team}} | OpenAPI contract, traceability matrix | "contract only — frontend permission checks are not security, your service must enforce authorization itself" |
| {{e.g. bid/compliance team}} | traceability matrix (csv) | feeds `rfp-proposal-prep` if used |
