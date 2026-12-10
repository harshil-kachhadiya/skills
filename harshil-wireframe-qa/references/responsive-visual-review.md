# Responsive & Visual Review

## Contents
1. Breakpoints
2. What to screenshot
3. What counts as a defect
4. Dark mode
5. Using a browser tool for this

## 1. Breakpoints

Test at minimum: 360px (small phone), 768px (tablet portrait), 1024px (tablet landscape / small laptop), 1440px (desktop). If the build has a documented breakpoint set that differs, use that instead and say so.

## 2. What to screenshot

For each role, at each breakpoint: the dashboard, one list page, one detail page, one form (mid-fill, to catch field-wrapping issues), and the sidebar/nav in both expanded and collapsed state. Name screenshots so they sort predictably, e.g. `<role>-<page>-<breakpoint>-<theme>.png`.

## 3. What counts as a defect

- Overlapping text or controls at any tested breakpoint.
- Text clipped or truncated where the content is meant to be readable (a deliberately truncated table cell with a tooltip is fine; a button label cut off mid-word is not).
- Horizontal scroll on the page body at 360px (a horizontally-scrolling table *inside* a card is acceptable if labeled; the whole page scrolling sideways is not).
- A broken/missing image (icon, avatar, chart) at any breakpoint.
- Layout that visibly shifts after load (content jumping once data arrives) beyond a brief, intentional skeleton-to-content transition.
- A control whose tap target is clearly too small to hit reliably on a touch-sized viewport.

## 4. Dark mode

Repeat the dashboard/list/detail/form screenshot set in dark theme at one representative breakpoint (1024 or 1440 is usually enough unless a defect is breakpoint-specific). Check specifically: body text and status-badge text still meet contrast in dark mode (tokens are often re-picked per theme, not just inverted), and no light-mode-only hard-coded color leaks through (a raw white card on a dark background, say).

## 5. Using a browser tool for this

Use whichever browser tool is available (`built-in-browser`, `chrome-browser`, or a `webapp-testing`-style companion) to resize/navigate and capture screenshots; read its own skill for exact tool calls (resizing, screenshotting, console/network reading) rather than assuming a specific API here, since that varies by session. Log any defect found here into `docs/qa/defects.yaml` exactly like a functional defect (role, page, repro — "repro" here is "open page X as role Y at breakpoint Z in theme W").
