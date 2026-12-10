# Domain Patterns and Routing

## Contents
1. Classify the system pattern
2. What each pattern implies
3. Routing patterns and their spec encoding
4. Indian government projects
5. Domain checklists (questions documents often leave out)
6. Domain-adaptation check

## 1. Classify the system pattern

| Pattern | Signals in the document | Core object |
|---|---|---|
| approval-chain | "approve", "sanction", "recommend", levels of authority, amount limits | request that moves up a chain |
| case-management | complaints, grievances, incidents, inspections; screening, assignment, action-taken reports, escalation | case owned by successive officers |
| lifecycle | programmes, batches, projects, assets, licences with stages over time | object progressing through phases |
| registry | registration, certificates, records kept up to date; few transitions | record and its validity |
| scheduling | calendars, sessions, slots, venues, capacity | time-bound event and its participants |
| mixed | several of the above (e.g. training: lifecycle + nomination approval) | name the main one first |

Write the chosen pattern into `project.pattern`. The validator and the build adjust to it.

## 2. What each pattern implies

| Pattern | Pages to expect | Dashboard emphasis | Workflow Guide emphasis |
|---|---|---|---|
| approval-chain | request form/wizard, my requests, approval queue, detail with approval history | pending with me, ageing, approval cycle time | levels, thresholds, rejection and return paths |
| case-management | intake (often public), case list, detail with timeline, escalations | new today, SLA breaches, pendency by unit | routing, action-taken loop, escalation |
| lifecycle | calendar or board, entity detail with phases, participant lists | upcoming, in progress, completion rates | phase transitions and entry criteria |
| registry | search, record detail, renewal/correction requests, certificate | expiring soon, pending verifications | verification and renewal |
| scheduling | calendar, slot/venue management, booking list, attendance grid | utilisation, capacity, no-shows | booking and confirmation rules |

## 3. Routing patterns and their spec encoding

| Pattern | Detect | Encode in spec |
|---|---|---|
| Amount / value thresholds | "up to ₹5 lakh", "above 50 lakh", delegation of financial powers | one transition per branch with mutually exclusive `guard` text quoting the limit; limit values become a master or config entity (`approval_limit`) with source |
| Sequential levels | "recommended by X then approved by Y" | one state per level (`PENDING_PLANT_HEAD`, `PENDING_FINANCE`) |
| Parallel approval | "jointly", "both", "concurrence of", "any one of" | state `kind: parallel` with `parallel: {approvers, quorum}`; transitions `approve` (on quorum) and `reject`/`return` |
| Segregation of duties | "maker-checker", "cannot approve own", "different officer" | `guard: "actor is not the requester"` on approve transitions |
| Send back for clarification | "return", "send back", "seek clarification", "query" | `return` to a `waiting` state owned by the requester (requires reason) + `resubmit` back |
| Delegation / acting charge | "in absence of", "delegate", "acting" | only if stated: delegation master + assumption on behaviour |
| Time-based | "within N days", "auto", "deemed approved", "escalate after" | `trigger: system`, `after: {days, from}`; SLA days on states |
| Event-based automation | "moves up when", "on completion of", "once X is submitted" | `trigger: system`, `when: "<workflow>.<transition>"` or event text |
| Reopen / appeal | "appeal", "reopen", "first appellate authority" | separate transitions or a separate workflow (appeal) owned by the appellate role |
| Payment step | fees, challan, gateway | `waiting` state + integration with simulation |

## 4. Indian government projects

Check and record (ask if absent):
- **GIGW 3.0** compliance (implies WCAG 2.x AA, accessibility statement, bilingual where mandated, sitemap, help, feedback).
- **Languages**: English + state language (Gujarati / Hindi). Field labels and SMS may need both.
- **Login**: mobile OTP for citizens; officers via user id + password + OTP; SSO (e.g. state portal SSO) as integration.
- **Identifiers**: Aadhaar (masked, never stored in full in demo), PAN, voter id — mark `sensitive`.
- **Hierarchy**: state → district → taluka/block → village/ward, or department → directorate → office.
- **Financial year** April–March for reports; INR with Indian digit grouping.
- **Integrations** commonly named: SMS gateway, email, payment gateway (SBI ePay, PayGov), DigiLocker, state SSO, CM dashboard feeds — all simulated.
- **RTI / record retention / audit trail** requirements.

## 5. Domain checklists (questions documents often leave out)

Use to find gaps, never to add features without a source.

| Domain | Typical gaps to ask about |
|---|---|
| Grievance / complaints | anonymous lodging? reopen/appeal? escalation levels and days? who can reject? complainant feedback? |
| Healthcare | patient data visibility per role, consent, department mapping per hospital, emergency handling outside system |
| Training / HR development | nomination eligibility, capacity and waitlist rules, attendance threshold, certificate rules, faculty payments |
| Finance / capex / procurement | thresholds and who sets them, budget check timing, parallel approvals, SoD, PO/ERP integration, revision of approved requests |
| Licences / permits / registrations | fees, inspections, validity and renewal, deemed approval timelines, certificate format |
| Inspections / audits | checklist templates, scoring, follow-up actions, closure verification |
| Schemes / beneficiary programmes | eligibility rules, document verification, DBT payment status, duplicate detection |
| Asset / inventory | lifecycle stages, transfers between units, disposal approval |

## 6. Domain-adaptation check

Answer in `project-analysis` notes (or as assumptions) before finishing:
1. What makes this system different from a generic request/approval app?
2. Top 3 numbers each role looks at first (KPIs).
3. The most important workflow (built first).
4. Which routing patterns from §3 apply, with sources.
5. Is any part public (no login)?
If two different projects would give the same answers, the analysis is too shallow.
