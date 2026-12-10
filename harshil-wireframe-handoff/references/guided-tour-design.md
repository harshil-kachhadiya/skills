# Guided Tour Design

## Contents
1. What tour-engine.ts is and isn't
2. Wiring it into a project
3. What tour-steps-gen.py produces
4. Writing good step copy (when you edit the generated body text)
5. Accessibility, already built in
6. Testing it after a change

## 1. What tour-engine.ts is and isn't

It's a small, dependency-free spotlight-and-tooltip sequencer: given an ordered list of `{id, title, body}` steps, it finds `[data-tour="<id>"]` in the DOM, dims the page, draws a tooltip next to the target, and offers Next/Back/Skip. It is not a library pulled in from npm (keeping it inside the frontend skill's dependency budget), not a product-analytics tool, and not a replacement for the demo script — the tour is for a real user exploring the app themselves after a login, the demo script is for a presenter driving it live.

## 2. Wiring it into a project

1. Copy `assets/tour/tour-engine.ts` into the project (e.g. `src/tour/tour-engine.ts`).
2. Run `tour-steps-gen.py` to produce `config/tour-steps.ts`; fix its import path if the project's layout differs from the generated `../tour/tour-engine` default.
3. Add `data-tour="<pageKey>"` to the element each step should highlight — normally the sidebar nav link for that page. This is the one piece the generator cannot do for you: it only knows the page keys to target, not where in your markup the corresponding element lives.
4. Start it once per role per session, guarded by `hasSeenTour()`, e.g. in the authenticated layout:
   ```ts
   if (!hasSeenTour(`${APP_CONFIG.storageNamespace}:tour:${role}`)) {
     startTour(TOUR_STEPS[role] ?? [], { storageKey: `${APP_CONFIG.storageNamespace}:tour:${role}` });
   }
   ```
5. Give the user a manual "Replay tour" control somewhere (profile menu is the usual spot) that calls `startTour` directly, bypassing `hasSeenTour` — don't make the only way to see it again be clearing localStorage.

## 3. What tour-steps-gen.py produces

One step per page the role has `view` on, in the spec's own page order, home page first. Child/detail pages (`parent` set) and system pages are excluded — they're reached by clicking into a record, not from the nav, so a tour stop for them would have nothing to point at before the user has already navigated there. The generated `body` text is the page's `purpose` field verbatim, or a generic fallback if the spec didn't give one — treat the fallback text as a prompt to improve, not a thing to ship.

## 4. Writing good step copy (when you edit the generated body text)

Say what the user can *do* there, in their own words, not what the system calls it: "Track every grievance you own, oldest first" beats "Grievance list view." Keep each step to one sentence of body text — a tour step is a caption, not documentation. Match the voice guidance in `frontend-design`'s writing section if that skill is installed (active voice, no filler, user's-own-words naming).

## 5. Accessibility, already built in

The engine traps focus inside the tooltip while it's open, moves focus to the primary button on each step, closes on Escape, and respects `prefers-reduced-motion` for the scroll-into-view behavior. It does not need separate accessibility work the way hand-written UI does — but still include it in `harshil-wireframe-qa`'s keyboard-only pass (references/accessibility-checklist.md in that skill) once, after wiring it in, rather than assuming the engine's own tests cover the integrated result.

## 6. Testing it after a change

`tour-engine.ts`'s own tests are not part of this skill's Python suite (they need a JS runtime). After any edit to the engine:
```
npx tsx assets/tour/tour-engine.pure.test.ts
node assets/tour/tour-engine.browser.test.mjs
```
The first needs only `tsx`; the second needs `esbuild` and `playwright` and is the real, full-DOM check (tooltip rendering, missing-target graceful skip, Next/Back/Skip, Escape, localStorage persistence) — run it before shipping an engine change, not just the pure one.
