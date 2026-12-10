# Workflow Inventory — <Project name>

## Workflows
| Id | Workflow | Entity | Trigger | Roles involved | Final outcomes | Source |
|---|---|---|---|---|---|---|

## States (per workflow)
### <workflow id>
| State key | Label (client wording) | Kind (start / active / waiting / final-success / final-failure) | Owner role | SLA | Description | Source |
|---|---|---|---|---|---|---|

## Transitions (per workflow)
| Id | From | To | Action label | Kind (submit / forward / approve / reject / return / resubmit / escalate / complete / reopen / cancel / issue) | Roles | Requires (reason / assignee / attachment / remarks) | Guard / condition | Notify | Source |
|---|---|---|---|---|---|---|---|---|---|

## Routing patterns present (tick and encode per workflow-design.md §8)
- [ ] Amount/value thresholds (limits from master/config) · [ ] Sequential levels · [ ] Parallel approval (quorum: ___)
- [ ] Segregation of duties · [ ] Send back + resubmit · [ ] Delegation · [ ] Timed/system transitions (simulated timers)

## Checks before coding
- [ ] Every state reachable from the initial state.
- [ ] Every non-final state has at least one outgoing transition.
- [ ] Every reject/return transition requires a reason.
- [ ] Every transition has a Source or an assumption id.
- [ ] Escalation/SLA rules come from the requirement, not invented.
- [ ] Non-approval systems modelled as their real lifecycle.
