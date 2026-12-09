# Quality Assurance and Acceptance

## Contents
1. Test layers and tooling
2. Commands to run (in order)
3. Required automated tests
4. Playwright role-journey template
5. Manual review walkthrough
6. Static validation script
7. Defect handling
8. Final report

## 1. Test layers and tooling

Use the repo's framework if present; defaults:

| Layer | Tool | Scope |
|---|---|---|
| Static | `tsc --noEmit`, ESLint (`next/core-web-vitals`, `jsx-a11y`), `scripts/validate-project.py` | types, lint, skill rules |
| Unit | Vitest | pure logic: can(), pagination, workflow engine, generators, KPI selectors, overlay merge |
| Component | Vitest + Testing Library (jsdom) | DataTable, Pagination, FormField, permission-gated buttons, Alt+Z engine |
| Integration | Vitest | repository + audit + notifications on a transition |
| E2E | Playwright (Chromium; add WebKit for Safari-sensitive work) | role journeys, permissions, Alt+Z, theme, responsive, exports |
| Accessibility | @axe-core/playwright | every route, both themes |

## 2. Commands to run (in order)

```bash
npx tsc --noEmit
npx eslint . --max-warnings=0
python <skill-dir>/scripts/validate-project.py . --strict
npx vitest run
npm run build
npx playwright test          # against `npm run start` or the static export served locally
```

Record each command, exit code and summary in the final report. A step not run is reported as "Not run" with the reason — never as passed.

## 3. Required automated tests

| Area | Test |
|---|---|
| Permissions | `createCan` truth table; per-role nav snapshot; direct URL to forbidden route → 403; Add/Edit/Delete visibility; service throws on forbidden mutation |
| Workflow | every seed history legal; each transition's role/guard; reject requires reason; guide edges == available actions per role |
| Data | seed referential integrity; overlay CRUD; workspace isolation; reset restores seed; seed version bump |
| Table | search/sort/filter/paginate pipeline; page reset on filter; Go To validation; clamping after delete |
| Alt+Z | shipped suite + one Playwright form completion per major form |
| Theme | toggle persists across reload; no flash (screenshot at first paint has correct background); charts recolour |
| Dashboards | each KPI equals selector over seed; KPI link lands on list with matching row count |
| Reports | totals equal dashboard totals; export file row count |
| Auth | login per demo profile → role home; OTP prefilled only in demo mode; logout returns to landing with logged-out header; session expiry → 401 |
| Responsive | no horizontal page scroll at 4 viewports; sidebar becomes drawer < lg |
| A11y | axe on all routes both themes; skip link; focus returns after modal |

## 4. Playwright role-journey template

```ts
for (const profile of DEMO_PROFILES) {
  test(`${profile.role}: core journey`, async ({ page }) => {
    await page.goto('/login');
    await page.getByRole('button', { name: new RegExp(profile.name) }).click();   // demo account card
    await page.getByRole('button', { name: 'Log in' }).click();
    if (OTP_ENABLED) { await expect(page.getByLabel(/OTP/i)).toHaveValue(DEMO.otp); await page.getByRole('button', { name: 'Verify' }).click(); }
    await expect(page).toHaveURL(roleHome(profile.role));
    const nav = await page.getByRole('navigation', { name: 'Main' }).getByRole('link').allTextContents();
    expect(nav).toEqual(EXPECTED_NAV[profile.role]);
    for (const forbidden of FORBIDDEN_ROUTES[profile.role]) { await page.goto(forbidden); await expect(page.getByRole('heading', { name: /permission/i })).toBeVisible(); }
    const errors: string[] = []; page.on('pageerror', e => errors.push(e.message)); page.on('console', m => m.type() === 'error' && errors.push(m.text()));
    // ...role-specific workflow step...
    expect(errors).toEqual([]);
  });
}

test('Alt+Z completes the new grievance form', async ({ page }) => {
  await loginAs(page, 'citizen'); await page.goto('/grievances/new');
  await page.getByLabel(/Full name/).focus();
  for (let i = 0; i < 15; i++) await page.keyboard.press('Alt+KeyZ');
  await page.getByRole('button', { name: 'Submit grievance' }).click();
  await expect(page.getByRole('status')).toContainText('submitted');
});
```

End-to-end workflow test: requester submits → reviewer sees it in queue (count +1 on dashboard) → forwards → approver approves → requester sees final status and notification; audit shows each step.

## 5. Manual review walkthrough

For every role: open every nav item; click every KPI and chart; open one record, run each available action; add/edit/delete in one master; switch theme on each page type; collapse sidebar and tab through tooltips; resize to mobile; press Alt+Z through one form; check console is clean. Also review the landing page against landing-page-design.md §9 and look at it, in a browser, in both themes (use the browser/webapp-testing companion skill if available for screenshots).

## 6. Static validation script

`python scripts/validate-project.py <root>` checks (errors fail the run):

| Rule | Level |
|---|---|
| Emoji / pictograph characters in UI source (.tsx/.jsx/.vue/.html) | error |
| Hard-coded hex/rgb/hsl colours outside design-system/theme/token folders | error |
| Tailwind raw palette classes (`bg-blue-600`) in components | warning |
| Placeholder data (John Doe, Lorem ipsum, Test User, ABC Company, Sample Data, Demo Record) | error |
| Alt+Z / `KeyZ` keydown handlers outside the shortcut manager | error |
| Demo OTP literal outside demo config | error |
| More than one toast library / custom toast host | warning |
| More than one Pagination component implementation | warning |
| Missing central config files (routes, permissions, toast, shortcuts, demo, tokens) | warning |
| `console.log` left in source | warning |
| Placeholder links `href="#"` and empty `onClick={() => {}}` handlers | warning |

`--strict` turns warnings into failures. `--json` for machine output.

## 7. Defect handling

Severity: **Critical** (crash, data corruption, permission bypass in UI, broken core workflow, build failure), **Major** (a module/control not working, wrong numbers, theme broken on a page), **Minor** (visual/spacing/copy). Fix all Critical and Major before reporting completion. List remaining Minor items honestly.

## 8. Final report

Write `docs/FINAL-REPORT.md` and summarise it in chat:

1. Scope delivered — modules/pages per role (from page inventory, with status Done / Partial / Simulated).
2. Commands executed with results (copy of §2 with exit codes and counts).
3. Test results — totals passed/failed/skipped per layer.
4. Simulated features (integrations, email/SMS, file storage).
5. Open assumptions (from assumptions log).
6. Known limitations — always include the security and localStorage statements.
7. Remaining issues by severity.
8. Companion skills used.
9. How to run: install, dev, build, test, reset demo data, demo accounts.
