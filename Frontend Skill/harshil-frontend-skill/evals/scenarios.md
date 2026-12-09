# Evaluation Scenarios

Use these to re-test the skill after any edit. For each brief, run Phase 1–2 only (analysis documents, no app) and score against the checkpoints. A checkpoint passes only if the produced analysis states it explicitly. The skill must produce clearly different analyses for the three domains.

## Scenario A — Healthcare grievance redressal (state health department)

**Brief.** Patients or relatives can lodge complaints about public hospitals (service delay, staff behaviour, cleanliness, medicine unavailability) without creating an account, using mobile OTP, and track them by reference number. Each hospital has a Grievance Officer who screens complaints, can resolve directly or forward to the concerned department head (Medicine, Pharmacy, Housekeeping, Administration). Department heads submit an action-taken report. The Grievance Officer closes the case after the complainant confirms or after 7 days of no response. Cases pending beyond 15 days escalate to the District Health Officer. The State Monitoring Cell sees all districts. Reports: hospital-wise pendency, category trends, SLA compliance. Bilingual English/Gujarati.

**Checkpoints**
1. Public, unauthenticated actions: lodge (OTP) and track-by-reference — not hidden behind login.
2. Roles: Complainant (public), Grievance Officer, Department Head, District Health Officer, State Monitoring Cell (+ administrator listed as assumption if not stated).
3. Data scopes: hospital, department, district, state.
4. Workflow states use the brief's verbs (forward, action-taken report, close on confirmation / 7-day auto-close, 15-day escalation); timers flagged as simulated relative to "now".
5. Masters: Hospital, Department, Grievance Category, District — no irrelevant masters.
6. Landing page explains the citizen journey first; Workflow Guide includes the escalation branch.
7. Demo data: realistic Gujarat district hospitals by type; patient identifiers masked; no real people.
8. Bilingual requirement captured (fonts, `lang`, PDF font embedding).
9. Alt+Z works on the public lodge form including OTP only in demo mode.

## Scenario B — Training management system (state administrative training institute)

**Brief.** The institute plans an annual training calendar of programmes; each programme runs in batches with sessions, venues and faculty. Departments nominate officers; the officer's reporting authority approves the nomination; the course coordinator confirms seats up to capacity and maintains a waitlist. Attendance is marked per session; officers with at least 80% attendance and a submitted feedback form get a certificate. Faculty see their sessions and feedback scores. Reports: training hours per department, attendance compliance, feedback averages per faculty.

**Checkpoints**
1. Core lifecycle is the Batch (Planned → Nominations open → Confirmed → In progress → Completed → Closed), not a forced approve/reject flow; nomination approval is the only approval sub-process.
2. Calendar/schedule view and attendance grid (editable table) identified as page patterns.
3. Capacity + waitlist rule and 80% attendance certificate rule captured as guards with sources.
4. Faculty dashboard differs from Coordinator and Officer dashboards.
5. Demo data dates relative to today: past, ongoing and upcoming batches.
6. Certificate generation simulated (PDF) and labelled.
7. Alt+Z fills attendance rows and nomination forms.

## Scenario C — Capital expenditure approval (manufacturing company)

**Brief.** Plant managers raise capex requests with cost-centre, asset category, amount and justification. Routing depends on amount: up to ₹5 lakh — Plant Head; up to ₹50 lakh — Plant Head then Finance Controller; above — additionally the CFO and the Managing Director (MD can approve in parallel with CFO; both needed). Finance checks budget availability against the cost-centre budget. Requester cannot approve their own request. Approvers may send back for clarification. Approved requests generate a PO reference from the ERP. Reports: approved vs budget by cost centre, approval cycle time, rejections by reason.

**Checkpoints**
1. Amount-threshold routing with the exact limits from the brief.
2. Parallel approval (CFO and MD, both required) modelled correctly.
3. Segregation of duties (no self-approval) enforced in workflow guard and tests.
4. Send-back-for-clarification loop and resubmission.
5. Budget availability check from cost-centre budget master; amounts stored in paise (integers).
6. ERP integration simulated with deterministic PO numbers, labelled Simulated.
7. Finance dashboards: budget consumption, cycle time; Requester dashboard personal.
8. No invented approval levels or thresholds.

## Scoring

| Scenario | Checkpoints passed | Distinct from other scenarios? | Gaps → skill edits |
|---|---|---|---|
| A | /9 | | |
| B | /7 | | |
| C | /8 | | |
