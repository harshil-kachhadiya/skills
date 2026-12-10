# Accessibility and Responsive Design

## Contents
1. Target standard
2. Breakpoints and layout per device
3. Responsive patterns per component
4. Keyboard and focus
5. Semantics and ARIA
6. Colour, contrast, motion
7. Forms
8. Charts and diagrams
9. Language and localisation
10. Checks

## 1. Target standard

WCAG 2.2 AA. Indian government projects: also GIGW 3.0 (which aligns to WCAG AA) — add skip link, accessibility statement page, text-resize control if required by the RFP, bilingual content where specified.

## 2. Breakpoints and layout per device

| Breakpoint | Width | Shell |
|---|---|---|
| base | < 640 | header + off-canvas drawer nav; single column; tables → cards |
| sm | ≥ 640 | as base, two-column forms where short fields |
| md | ≥ 768 | tablet: sidebar collapsed (icons) by default; tables scroll horizontally with sticky first column |
| lg | ≥ 1024 | sidebar expanded/collapsible per user preference |
| xl / 2xl | ≥ 1280 / 1536 | dashboards use 4–6 column grids; content still full-width |

Design each layout, don't just shrink: reorder dashboard so the work queue comes before charts on mobile; move secondary filters into a drawer; turn row actions into a "⋯" menu (icon from registry, not the glyph).

## 3. Responsive patterns per component

- Sidebar: drawer < lg with overlay, closes on route change and Escape, focus trapped while open.
- Header: search collapses to an icon that opens a full-width search sheet.
- Tables: card list < md (column `mobile` flag), horizontal scroll md–lg.
- Charts: `ResponsiveContainer`; fewer ticks on small widths; legends move below; donut → horizontal bar list if < 360px.
- Forms: one column < sm; sticky action bar at bottom on mobile.
- Modals: full-screen sheet < sm.
- Landing: hero stacks; role switcher becomes accordion; React Flow guide shows narrative list first with "Open diagram" (fit-view, TB layout).
- Touch targets ≥ 44×44 px on touch devices (`@media (pointer: coarse)`).

## 4. Keyboard and focus

- Skip link "Skip to main content" → `#main`.
- Logical tab order = visual order; no positive `tabindex`.
- Visible focus: `:focus-visible` ring with 3:1 contrast in both themes; never `outline: none` without replacement.
- Menus/listboxes/tabs follow WAI-ARIA APG keyboard patterns (arrows, Home/End, Escape). Prefer Radix/Headless UI primitives that already do.
- Modals trap focus and restore it.
- Route change: move focus to the page `<h1>` (tabIndex -1) and announce the title via a live region.
- All shortcuts documented in a dialog; none override browser/screen-reader defaults.

## 5. Semantics and ARIA

- Landmarks: `header`, `nav` (labelled), `main`, `aside`, `footer`. One `h1` per page, ordered headings.
- Buttons are `<button>`, links are `<a href>`. Clickable cards: a real link inside with the card made clickable via a pseudo-element, not `div onClick`.
- Icon-only buttons have `aria-label`; decorative icons `aria-hidden`.
- Status badges include text; tables use `<th scope>`, `aria-sort`; pagination `aria-current`.
- Live regions: toasts (`status`/`alert`), autofill announcements, table result count updates ("118 results").
- Use ARIA only where native semantics are insufficient.

## 6. Colour, contrast, motion

- Text ≥ 4.5:1, large text and UI components/focus ≥ 3:1 — verify both themes (design-system.md §3).
- Never colour alone: status = colour + icon + text; chart series = colour + legend/direct label; workflow edges = colour + line style.
- Respect `prefers-reduced-motion` globally; no auto-playing motion longer than 5 s without pause.
- Support `forced-colors: active` (Windows High Contrast): use `currentColor` for icons, borders not just backgrounds.

## 7. Forms

- Visible labels (placeholder is not a label); required marked with text "(required)" or asterisk explained once.
- Errors: inline, linked via `aria-describedby`, `aria-invalid`; on submit, focus the first invalid field and show an error summary at top for long forms.
- Correct `type`, `inputMode`, `autocomplete` tokens (also improves Alt+Z).
- Do not disable submit to signal invalidity; validate on submit and explain.
- Time limits (session timeout) warn and allow extension.

## 8. Charts and diagrams

- Every chart: title, short text summary of the takeaway, "View data" table toggle, keyboard-focusable marks when interactive.
- React Flow canvas: `aria-label`, keyboard zoom controls, and the narrative step list as the equivalent content.

## 9. Language and localisation

- `<html lang>` set; mixed-language fragments wrapped with `lang` attribute.
- If bilingual: all strings in `locales/<lang>.json`; language switch in header; fonts covering both scripts; numbers/dates with `Intl` for `en-IN`/`gu-IN`/`hi-IN`.
- Indian number format (`1,23,456`) and ₹ via `Intl.NumberFormat('en-IN')`.

## 10. Checks

- Automated: `@axe-core/playwright` on every route in both themes — zero serious/critical violations.
- Manual: keyboard-only walkthrough of login → main workflow → logout; screen reader smoke test (NVDA or VoiceOver) on one form and one table.
- Responsive: Playwright projects at 390×844, 820×1180, 1366×768, 1920×1080; screenshot each key page; assert no horizontal page scroll (`document.documentElement.scrollWidth <= innerWidth`).
