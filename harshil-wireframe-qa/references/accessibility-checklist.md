# Accessibility Checklist

## Contents
1. What a11y-scan.py checks, and its limits
2. Manual checks the scanner cannot do
3. Keyboard-only pass
4. Screen reader spot check
5. Contrast
6. Motion and zoom
7. Severity guidance for a11y defects

## 1. What a11y-scan.py checks, and its limits

The script (`python scripts/a11y-scan.py <project-root> --json`) is a regex scan over `.tsx`/`.jsx`/`.html`/`.vue` source — it is not a browser, not an AST parser, and not axe-core. It catches:

| Rule | Catches | Misses |
|---|---|---|
| `img-missing-alt` | `<img>`/`<Image>` with no `alt=` at all | a present-but-useless `alt="image"` |
| `icon-button-no-label` | an icon-only `<button>` with no `aria-label`/`aria-labelledby` | an icon button wrapped in a custom component the regex doesn't recognize |
| `clickable-div` | `<div onClick>` missing `role`/`tabIndex` | the same problem on a custom non-`div` wrapper component |
| `missing-lang` | `<html>` with no `lang=` | a `lang` value that's simply wrong for the content |
| `input-missing-label` (WARN) | an `<input>`/`<Input>` with no `aria-label` and no matching `<label htmlFor>` in the same file | a label that exists in a different file/component than the input |
| `outline-none-no-replacement` (WARN) | `outline-none`/`outline: none` with no `focus-visible` anywhere in that file | a `focus-visible` style that exists but is visually too subtle to see |
| `heading-skip` (WARN) | an `app/**/page.tsx` file whose headings jump more than one level | the same problem inside a component file (out of scope by design, to avoid noise) |

Every row in the "Misses" column is a reason this script is a finding list, not ground truth (SKILL.md rule 5). Treat an ERROR as a strong candidate to confirm by eye; a WARN as weaker still.

## 2. Manual checks the scanner cannot do

Everything below needs a live page and a person (or an agent with a browser tool) actually doing it — there is no static substitute.

## 3. Keyboard-only pass

Unplug the mouse, mentally: using only Tab/Shift+Tab/Enter/Space/Arrow keys and Esc —
- Reach every interactive control in a sensible order (matches visual order, no trap).
- See a visible focus indicator at every stop (this is what `outline-none-no-replacement` is a proxy for — confirm it for real here).
- Operate the sidebar, open and close a modal, submit a form, dismiss a toast, and complete one full workflow action (e.g. approve a record) without touching the mouse once.
- Esc closes a modal/dropdown and returns focus to the control that opened it.

## 4. Screen reader spot check

A full screen-reader pass of every page is not expected per run; a spot check on the highest-traffic pages (dashboard, the main list/detail pair, one form) is:
- Page has one `<h1>`, landmarks (`nav`, `main`, etc.) are present and announced.
- A table's headers are announced with each cell (not just visually aligned).
- A status change (toast, workflow transition) is announced, not purely visual.
- A form error is associated with its field (announced when the field is focused), not just shown as nearby red text.

## 5. Contrast

If the `dataviz` companion skill is installed, run its palette validator against the design system's actual token hex values (not an estimate) — see that skill's `references/palette.md` and `scripts/validate_palette.js`. Without it, check at minimum: body text on its background, and any status badge/chip text on its fill, against WCAG AA (4.5:1 normal text, 3:1 large text/UI components) using the real token values from `design-system/tokens/colors.ts`, not a guess.

## 6. Motion and zoom

- `prefers-reduced-motion: reduce` turns off non-essential animation (page transitions, hover flourishes); essential state changes (a toast appearing) still happen, just without the decorative motion.
- The page is usable at 200% browser zoom without horizontal scroll on desktop widths.

## 7. Severity guidance for a11y defects

See severity-and-gating.md for the general rule; for accessibility specifically: a keyboard trap or a control with no accessible name at all that blocks task completion is Major or Critical depending on whether a workaround exists; a missing `alt` on a decorative image is Minor; a `heading-skip` with no practical screen-reader impact (e.g. a visually-styled subheading, not real structure) can be dismissed with a reason rather than logged as a defect — but say so in the report (rule 5), don't just drop it.
