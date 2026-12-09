# Alt + Z Demo-Data Autofill Engine

## Contents
1. Behaviour contract
2. Shipped implementation (copy, do not rewrite)
3. Installation in the app
4. Field understanding
5. Progression order and dependencies
6. Supported controls and adapters
7. Constraints and validation
8. Domain pools
9. Feedback
10. Safety rules
11. Tests

## 1. Behaviour contract

| Situation | Alt + Z does |
|---|---|
| Empty, eligible field focused | fills it, moves focus to the next empty field |
| Filled field focused, other fields empty | does **not** touch anything; info "already has a value — Alt+Shift+Z to replace" |
| Filled field focused, form complete | info "All fields in this form are already filled" |
| Nothing focused | fills first empty field in scope (modal > form > `<main>`), focuses next |
| Read-only/disabled field focused | warning, nothing filled |
| Focus in rich-text/code editor | ignored entirely (editor keeps the keystroke) |
| Dependent select with no options yet | waits up to 1.5 s for options, else warning |
| Production mode | nothing (engine disabled) |
| Alt + Shift + Z | replaces the focused field's value |

Repeated Alt + Z completes any form. Macs: Option + Z works because matching uses `KeyboardEvent.code` (`KeyZ`), not `key` (which would be `Ω`).

## 2. Shipped implementation (copy, do not rewrite)

`assets/autofill/` in this skill — strict TypeScript, framework-agnostic DOM code, 15 passing tests:

| File | Responsibility |
|---|---|
| `shortcut-manager.ts` | single capture-phase `keydown` listener for the whole app; idempotent install; registry; editor exclusion |
| `field-classifier.ts` | `classify(el)` → control type, semantic kind, label, constraints, context |
| `generators.ts` | realistic values per kind; constraint fitting; `registerPools()` |
| `value-setter.ts` | framework-safe value writes (native setter + input/change events), select/radio/checkbox/file |
| `autofill-engine.ts` | scope resolution, eligibility, filled detection, progression, dependency wait, adapters |
| `index.ts` | `installAutofill()`; registers Alt+Z and Alt+Shift+Z |
| `autofill.test.ts` | Vitest + jsdom tests |

Copy the folder to `src/autofill/`, adjust imports, run the tests. Extend through pools, `data-autofill` hints and adapters — do not fork logic per page.

## 3. Installation in the app

```tsx
// app/providers.tsx ('use client')
useEffect(() => {
  if (!isDemo()) return;
  registerPools({ ...DOMAIN_POOLS, demoOtp: DEMO.otp }); // same pools as seed data
  return installAutofill({
    enabled: isDemo,
    notify: (level, message, el) => {
      if (level === 'success') { announce(message); el && flash(el); }   // live region + 600ms ring highlight
      else toast[level === 'warning' ? 'warning' : 'info'](message);
    },
  });
}, []);
```

Installed once in the root client provider; survives client navigation because the listener is on `window`. Never add `keydown` listeners for Alt+Z in pages — `validate-project.py` flags it. Register other shortcuts (Ctrl+K, Ctrl+B) through the same `registerShortcut` and list them in a "Keyboard shortcuts" help dialog (`listShortcuts()`).

## 4. Field understanding

Priority of signals:
1. `data-autofill="<kind>"` explicit hint (set by `FormField autofill` prop).
2. `autocomplete` token (`email`, `tel`, `postal-code`, `one-time-code`, ...).
3. Input `type` (email, tel, url, password, datetime-local, time, month).
4. Text rules over label (`<label for>`, wrapping label, `aria-label(ledby)`, fieldset legend), `name`, `id`, `placeholder` — ordered regex table; specific patterns before generic "name".
5. Fallback by control (textarea → description, number → number, date → date).

Context: nearest `[data-autofill-context]` (e.g. `grievance`, `claim`, `nomination`) selects domain text pools.

One generated person and place per form scope, so name, email, city, district, state and PIN agree.

## 5. Progression order and dependencies

1. Focused field.
2. Next empty eligible field in DOM order after it (wrapping).
3. Fields marked `data-autofill-depends="<parentName>"` are deferred until the parent is filled; selects with only a placeholder option are treated as not ready and awaited (MutationObserver, 1.5 s).
4. Remaining eligible fields.

Radio and checkbox groups are one step each. End dates are generated after the paired start date in the same scope.

## 6. Supported controls and adapters

Native: text, search, number, email, tel, url, password, textarea, select, multi-select, date, datetime-local, time, month, radio groups, checkbox (single = tick; group = 1–2 options), file (generated minimal PDF/PNG/CSV via `DataTransfer`; returns a warning where the browser forbids it).

Editable tables: cells rendered as inputs are normal fields; give the table body `data-autofill-scope` when rows should be filled row by row.

Custom controls (searchable select, custom date picker, dropzone, rich select chips) register an adapter **inside the shared component**, once:

```tsx
useEffect(() => ref.current && registerAutofillAdapter(ref.current, {
  label,
  isFilled: () => value != null && value !== '',
  fill: async () => { const opts = await loadOptions(''); const o = opts[Math.floor(Math.random() * opts.length)]; if (!o) return false; onChange(o.value); return o.label; },
}), [value, loadOptions]);
```

Because adapters live in the component library, every page using the component gets Alt+Z support automatically.

## 7. Constraints and validation

Respected from attributes: `required`, `minLength`, `maxLength`, `min`, `max`, `step`, `pattern`, `accept`, existing `<option>`s only. After writing, `checkValidity()` is checked; up to 3 regenerations, then the field is cleared and a warning shown. Keep HTML attributes in sync with zod (`zodToHtmlAttrs`) so the engine sees the real rules. Business rules that HTML cannot express (e.g. claim amount ≤ policy balance) → `data-autofill-max` style hints or an adapter.

## 8. Domain pools

Default pools target an Indian deployment (names, cities with matching district/state/PIN, `+91` mobiles, INR ranges). Per project create `src/data/generators/pools/` with the domain's subjects, descriptions, remarks, rejection reasons and amount ranges keyed by context, and pass them to both seed generation and `registerPools`. Never generic text — banned list in demo-data-architecture.md §8.

## 9. Feedback

- Success: polite live-region announcement + brief highlight ring on the field (no toast spam).
- Info/warning: central toast service (already filled, cannot fill, no options, file not settable).
- Help: shortcut listed in the keyboard-shortcut dialog and a small "Alt+Z autofill" hint in the demo-mode badge.

## 10. Safety rules

- Enabled only when `APP_MODE === 'demo'`.
- Demo OTP comes from `demo.config.ts` through `registerPools({ demoOtp })` — the engine has no hard-coded OTP.
- Never fills disabled, read-only, hidden, `aria-hidden`, `inert`, `type=hidden`, or `[data-autofill="off"]` fields; never fills password fields on production login (engine disabled).
- Never overwrites without Alt+Shift+Z.
- Ignores key repeat and IME composition.

## 11. Tests

Shipped tests cover: classification, focused-first, no overwrite, full-form completion with constraints and `form.checkValidity()`, consistent person, read-only warning, modal scope, dependent select wait, adapters, OTP isolation, disabled mode, single listener, editor exclusion. Add a Playwright test per major form: focus first field, press `Alt+Z` N times, submit, assert success toast and new record in list.
