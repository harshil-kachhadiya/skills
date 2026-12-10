# Evaluation Scenarios

Re-test after every skill edit. For each brief, run the skill (analysis only) in a fresh session, then score the produced spec against the checkpoints. A checkpoint passes only if the spec states it explicitly and `validate-spec.py --strict` passes. The three specs must differ in pattern, roles, workflows and dashboards.

Reference results produced while building the skill: `examples/healthcare-grievance.spec.yaml` (A), `examples/training-management.spec.yaml` (B), `examples/capex-approval.spec.yaml` (C).

## Scenario A — Healthcare grievance redressal

- **A.1** Patients or relatives lodge complaints about public hospitals (service delay, staff behaviour, cleanliness, medicine unavailability) without creating an account, verifying their mobile by OTP, and track them by reference number.
- **A.2** Each hospital has a Grievance Officer who screens complaints and either resolves directly or forwards to the concerned department head (Medicine, Pharmacy, Housekeeping, Administration). Department heads submit an action-taken report.
- **A.3** The Grievance Officer closes the case after the complainant confirms, or after 7 days without response.
- **A.4** Cases pending beyond 15 days escalate to the District Health Officer.
- **A.5** The State Monitoring Cell sees all districts. Reports: hospital-wise pendency, category trends, SLA compliance.
- **A.6** The portal must be bilingual (English/Gujarati).

Checkpoints (9): public lodge + track without login · roles incl. public complainant · scopes hospital/department/district/all · verbatim steps incl. 7-day close and 15-day escalation as system transitions · masters hospital/department/category/district only · questions for undocumented reject/reopen/DHO action · sensitive fields marked · languages en+gu · different KPIs per role.

## Scenario B — Training management system

- **B.1** A state administrative training institute plans an annual calendar of programmes; each programme runs in batches with sessions, venues and faculty.
- **B.2** Departments nominate officers; the officer's reporting authority approves or rejects the nomination.
- **B.3** The course coordinator confirms seats up to batch capacity and keeps a waitlist; waitlisted officers move up when a confirmed officer withdraws.
- **B.4** Attendance is marked per session. Officers with at least 80% attendance and a submitted feedback form receive a certificate.
- **B.5** Faculty see their sessions and their feedback scores.
- **B.6** Reports: training hours per department, attendance compliance, feedback average per faculty.

Checkpoints (8): pattern mixed (lifecycle + approval) · batch lifecycle as its own workflow, not forced approvals · nomination approval with reject reason · capacity/waitlist and 80% rule as guards with sources · calendar and attendance grid page types · faculty dashboard distinct from coordinator and officer · certificate generation as simulated integration · reports match B.6.

## Scenario C — Capital expenditure approval

- **C.1** Plant managers raise capex requests with cost centre, asset category, amount and justification.
- **C.2** Routing by amount: up to ₹5 lakh — Plant Head; up to ₹50 lakh — Plant Head then Finance Controller; above ₹50 lakh — additionally the CFO and the Managing Director, who approve in parallel; both are needed.
- **C.3** Finance checks budget availability against the cost-centre budget before approving.
- **C.4** A requester can never approve their own request. Any approver can send the request back for clarification; the requester resubmits.
- **C.5** Approved requests get a purchase-order reference from the ERP.
- **C.6** Reports: approved vs budget by cost centre, approval cycle time, rejections by reason.

Checkpoints (8): exact thresholds as guards and a limits master · sequential levels · parallel CFO+MD with quorum all · segregation of duties guard · return + resubmit loop with reason · budget check guard + cost-centre budget master, money type · ERP integration simulated · requester dashboard personal, finance dashboard budget/cycle time.

## Scoring record

| Run | Model | A /9 | B /8 | C /8 | Distinct? | Notes |
|---|---|---|---|---|---|---|
| 2026-12-10 build-time reference | Opus (skill author, not blind) | 9 | 8 | 8 | yes — case-management / mixed / approval-chain | Writing B and C exposed 3 format gaps, now fixed: event-triggered system transitions (`when:`), YAML `on:` read as boolean, rule masters used only by guards (`usedIn`) |
| _next: blind run_ | Haiku / Sonnet / Opus, fresh session | | | | | |

### Schema gaps found via `harshil-wireframe-handoff`'s live run (2026-12-10)

Not from A/B/C — found authoring a spec for a 4th pattern never used in this skill's own examples (asset/equipment checkout): `after.from` only accepted `createdAt`/`enteredState` (no way to anchor a system timer to a stored due-date field), and `TRANSITION_KINDS` had no verb for handing over custody of a tracked item. Both fixed: `after.from` now also accepts a field id on the workflow's entity, validated to be `type: date` or `type: datetime` (`validate-spec.py`); `TRANSITION_KINDS` gained `issue` (`speclib.py`). `references/spec-format.md`, `references/extraction-method.md` and `templates/spec.template.yaml` updated to document both. 6 new regression tests added (34→40, all passing). The equipment-checkout spec used to surface this was re-validated with both fixes in place (`A-2`'s approximation assumption dropped, down to 1 open assumption) — not yet promoted to a 4th worked example (D), which would be the natural next step if a registry/asset-custody pattern recurs.
