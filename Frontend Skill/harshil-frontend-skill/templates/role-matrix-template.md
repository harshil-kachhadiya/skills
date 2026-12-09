# Role Matrix — <Project name>

> How to fill: list every actor from the requirement verbatim. Merge two roles only if their responsibilities, data scope AND dashboards would be identical. Add a system-administration role only if the requirement implies one (record it as an assumption otherwise).

## Roles
| Role id | Label (client wording) | Who they are | Authenticated? | Data scope (own / assigned / department / district / all) | Home route | Source |
|---|---|---|---|---|---|---|
| citizen | Citizen | Member of public filing a grievance | Yes (mobile + OTP) | own | /dashboard | SRS §2.1 |
| nodal_officer | Nodal Officer | Department-level coordinator who screens and routes | Yes | department | /dashboard | SRS §2.2 |

## Responsibilities
| Role | Creates | Reviews / acts on | Approves / rejects | Monitors | Reports needed | Receives notifications for |
|---|---|---|---|---|---|---|
| citizen | Grievance, appeal | Returned grievances (add details) | — | Own grievance status | — | status changes, requests for info |
| nodal_officer | Forwarding notes | New grievances in department | Reject (with reason) | SLA ageing in department | Department pendency | new grievance, SLA breach |

## Dashboard design per role
| Role | KPI 1 | KPI 2 | KPI 3 | Work queue | Charts (question → type) | Activity feed |
|---|---|---|---|---|---|---|
| citizen | My open grievances | Awaiting my reply | Disposed this year | My grievances (latest 5) | — (personal dashboard, no org analytics) | My status updates |
| nodal_officer | New today | Pending > 15 days | Breaching SLA in 48h | Unassigned grievances | Monthly inflow vs disposal → line; Pending by category → bar | Department actions |

> Two roles with identical rows here means the analysis is too shallow, or the roles should be merged — ask.

## Demo profiles (one or more per role)
| Profile id | Name | Designation | Department / unit | Role | Notes |
|---|---|---|---|---|---|
| p-citizen-1 | Hetal Desai | — | Ward 7, Ahmedabad | citizen | has one returned grievance |
| p-nodal-1 | Rakesh Parmar | Nodal Officer | Revenue Department | nodal_officer | 14 items in queue |

> Give each demo profile a story (one returned item, one SLA breach) so every role has something to act on at first login.
