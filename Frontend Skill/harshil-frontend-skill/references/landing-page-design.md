# Public Landing Page

## Contents
1. Purpose and failure definition
2. Content model: the twelve questions
3. Section planning procedure
4. Section catalogue with layout options
5. Visual craft rules
6. Product previews and illustrations
7. Authenticated-state header
8. Copywriting rules
9. Acceptance checks

## 1. Purpose and failure definition

A first-time visitor must understand the whole system — why it exists, who uses it, what happens to a request end to end — without anyone explaining it.

**Failure:** hero + subtitle + two buttons + three feature cards + stat strip + footer. Also failure: every section using the same centred heading + card grid; stock copy that would fit any product ("Streamline your workflow"); invented statistics ("Trusted by 10,000+ users") for a system that has none.

## 2. Content model: the twelve questions

Answer each from the analysis documents before designing. The answers are the page.

1. What is this application? (one sentence, domain words)
2. Why does it exist — what was broken before?
3. What problems does it solve, concretely?
4. Who uses it? (every role from role-matrix)
5. What can each role do?
6. What happens after a request is submitted?
7. Which role receives it?
8. Who reviews it?
9. Who approves/rejects it, and on what basis?
10. Where does it go next? (forward/escalate/return)
11. How is it completed, and what does the requester receive?
12. What reports and information are available, and to whom?

If a question does not apply (e.g. no approvals in a scheduling system), replace it with the system's real core loop — do not fabricate.

## 3. Section planning procedure

1. List candidate sections (catalogue below) that answer the twelve questions.
2. Drop any without real content for this project.
3. Order as a story: *problem → product → people → process → proof (reports/security) → practicalities (FAQ, contact)*.
4. Assign each section a **different** layout type from §4. No two adjacent sections share a layout type.
5. Record the plan as a table in `docs/analysis/project-analysis.md` §Landing plan before building.

## 4. Section catalogue with layout options

| Section | Content source | Layout options (pick, vary) |
|---|---|---|
| Header | routes, auth state | sticky, translucent on scroll; anchors to sections; Workflow Guide link |
| Hero | Q1–Q3 | split text + live product preview; text over layered dashboard screenshots; hero with embedded mini-workflow animation |
| Problem → solution | Q2–Q3 | before/after two-column; numbered pain points each mapped to a module |
| Product overview | modules | annotated screenshot with callouts; bento grid of unequal tiles |
| Core modules | module inventory | tabbed explorer (tab = module, panel = preview + bullets); horizontal scroll rail |
| Roles | role-matrix | role switcher showing that role's dashboard preview + responsibilities; swimlane cards |
| Workflow summary | workflow-inventory | horizontal stepper with role avatars; compact React Flow preview linking to Workflow Guide |
| Request lifecycle | statuses | status timeline with colour-coded badges identical to the app |
| Collaboration | transitions | "who hands what to whom" diagram (actors as nodes, handoffs as labelled edges) |
| Reports & analytics | report inventory | real chart components with seed data in a framed panel |
| Notifications | notification inventory | stacked notification cards mock (in-app/email/SMS labelled Simulated where so) |
| Security & permissions | permission matrix | mini matrix preview + list: role-based access, audit trail, session control (no certification claims) |
| CMS | if applicable | editor preview with draft/published badges |
| FAQ | assumptions, workflow edges | accordion, grouped by role |
| Contact & support | requirement / client | two-column: support channels + office details; form with Alt+Z support |
| Footer | routes | multi-column sitemap, legal links, version, theme toggle |

## 5. Visual craft rules

- Width: landing content max-width 1200–1280px centred (the app shell is full-width; the marketing site is not).
- Vertical rhythm: sections 96–128px apart on desktop, 64px on mobile.
- Hierarchy: one display heading per section, supporting text max 65–75ch, sentence case. Add a label above a heading only when it carries information (e.g. the step number of a real sequence) — not as decoration on every section, and not tracked-out ALL CAPS.
- Numbered markers (01/02/03) only for genuine sequences (workflow steps, lifecycle). Feature lists are not sequences.
- Backgrounds alternate subtly (`bg` / `surface` / one textured treatment) — never more than 3 treatments total.
- Depth via layering screenshots, borders and hierarchy-appropriate radius; avoid identical rounded cards with the same shadow everywhere and decorative gradient washes.
- Motion: spend it in **one** orchestrated moment (e.g. the hero's request travelling through the workflow), not a fade-up on every section. User-triggered motion (tabs, role switcher, expanding steps) is welcome. Respect `prefers-reduced-motion`. No heavy animation library unless already present.
- Spend boldness in one place (the hero or the workflow story); keep the rest quiet. If the `frontend-design` skill is installed, produce its design plan and anti-template review before building the landing page.
- Both themes fully supported; screenshots/previews must be live components or have dark variants.

## 6. Product previews and illustrations

- Prefer **live components** rendered with seed data at reduced scale (`transform: scale(.8)` inside a framed "browser" shell, `inert` + `aria-hidden`). They stay consistent with the real UI automatically.
- Custom SVG illustrations built from tokens (`currentColor`, CSS variables). No stock illustrations of people at laptops, no AI-art.
- Diagrams use the same workflow definitions as the app (see workflow-design.md).

## 7. Authenticated-state header

```tsx
const session = useAuthStore(s => s.session);
return session ? (
  <div className="flex items-center gap-3">
    <Button asChild><Link href={roleHome(session.role)}>Dashboard</Link></Button>
    <UserMenu name={session.name} role={ROLES[session.role].label} avatar={session.avatarUrl}
      items={[{ label: 'Profile', href: '/profile' }, { label: 'Log out', onSelect: logout }]} />
  </div>
) : (
  <div className="flex items-center gap-2">
    <Button variant="ghost" asChild><Link href="/login">Log in</Link></Button>
    <Button asChild><Link href="/login?intent=start">Get started</Link></Button>
  </div>
);
```

Render nothing for the auth area until the session store has hydrated (avoid flashing "Log in" to a signed-in user). `roleHome()` comes from `config/roles.ts`.

## 8. Copywriting rules

- Use the client's vocabulary verbatim (e.g. "Nodal Officer", "Disposal", "Batch", "Cost Centre").
- Specific over generic: "District officers see every grievance from their district, ageing by days pending" beats "Powerful dashboards".
- No invented metrics, customer logos, testimonials or certifications. If social proof is needed, use stated objectives ("Target: disposal within 30 days").
- No lorem ipsum anywhere.

## 9. Acceptance checks

- A colleague unfamiliar with the project can answer all twelve questions after 3 minutes on the page.
- No two adjacent sections share a layout type; at least 5 distinct layout types used.
- Every CTA navigates somewhere real; anchors scroll with header offset.
- Logged-in state shows Dashboard + user menu, not Log in.
- Lighthouse accessibility ≥ 95 on the landing page; no layout shift from late-loading previews (reserve space).
