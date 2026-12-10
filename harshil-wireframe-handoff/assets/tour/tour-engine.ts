/**
 * A dependency-free guided-tour engine: spotlight + tooltip sequencer driven by a steps array
 * (generated per-role by scripts/tour-steps-gen.py into config/tour-steps.ts). No external
 * package — this stays inside the frontend's own dependency budget.
 *
 * Usage in the app:
 *   import { startTour, hasSeenTour } from '@/tour/tour-engine';
 *   import { TOUR_STEPS } from '@/config/tour-steps';
 *   if (!hasSeenTour(`${APP_CONFIG.storageNamespace}:tour:${role}`)) {
 *     startTour(TOUR_STEPS[role], { storageKey: `${APP_CONFIG.storageNamespace}:tour:${role}` });
 *   }
 *
 * Mark the element each step points at with `data-tour="<step.id>"` in the page markup.
 */

export interface TourStep {
  /** Matches an element's data-tour="<id>" attribute. */
  id: string;
  title: string;
  body: string;
  placement?: "top" | "bottom" | "left" | "right";
}

export interface TourOptions {
  /** localStorage key used to remember this tour was finished or skipped. */
  storageKey: string;
  onFinish?: () => void;
  onSkip?: () => void;
}

export interface TourController {
  next(): void;
  back(): void;
  skip(): void;
  goTo(index: number): void;
  currentIndex(): number;
  destroy(): void;
}

interface Rect {
  top: number;
  left: number;
  width: number;
  height: number;
}

const GAP = 12; // px between the highlighted element and the tooltip

/** Pure positioning math — no DOM, so it is unit-testable in plain Node. */
export function computeTooltipPosition(
  target: Rect,
  tooltip: { width: number; height: number },
  placement: TourStep["placement"] = "bottom",
  viewport: { width: number; height: number }
): { top: number; left: number; placement: TourStep["placement"] } {
  const candidates: Record<string, { top: number; left: number }> = {
    bottom: { top: target.top + target.height + GAP, left: target.left + target.width / 2 - tooltip.width / 2 },
    top: { top: target.top - tooltip.height - GAP, left: target.left + target.width / 2 - tooltip.width / 2 },
    right: { top: target.top + target.height / 2 - tooltip.height / 2, left: target.left + target.width + GAP },
    left: { top: target.top + target.height / 2 - tooltip.height / 2, left: target.left - tooltip.width - GAP },
  };

  const fits = (p: { top: number; left: number }) =>
    p.top >= 0 && p.left >= 0 && p.top + tooltip.height <= viewport.height && p.left + tooltip.width <= viewport.width;

  let chosen = placement;
  let pos = candidates[placement];
  if (!fits(pos)) {
    const order: Array<TourStep["placement"]> = ["bottom", "top", "right", "left"];
    const fallback = order.find((p) => p !== placement && fits(candidates[p as string]));
    if (fallback) {
      chosen = fallback;
      pos = candidates[fallback as string];
    }
  }
  // Clamp fully off-screen results (very small viewports) rather than returning negative coords.
  pos = {
    top: Math.max(0, Math.min(pos.top, viewport.height - tooltip.height)),
    left: Math.max(0, Math.min(pos.left, viewport.width - tooltip.width)),
  };
  return { ...pos, placement: chosen };
}

function readStorage(key: string): string | null {
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null;
  }
}

function writeStorage(key: string, value: string): void {
  try {
    window.localStorage.setItem(key, value);
  } catch {
    /* private mode / quota — tour still works for this session, just won't be remembered */
  }
}

export function hasSeenTour(storageKey: string): boolean {
  return readStorage(storageKey) === "finished" || readStorage(storageKey) === "skipped";
}

export function startTour(steps: TourStep[], options: TourOptions): TourController {
  const usable = steps.filter((s) => !!document.querySelector(`[data-tour="${cssEscape(s.id)}"]`));
  for (const s of steps) {
    if (!usable.includes(s)) {
      // eslint-disable-next-line no-console
      console.warn(`tour-engine: no element with data-tour="${s.id}" — step skipped`);
    }
  }

  let index = 0;
  const overlay = document.createElement("div");
  overlay.className = "tour-overlay";
  Object.assign(overlay.style, {
    position: "fixed", inset: "0", background: "rgba(0,0,0,0.45)", zIndex: "1000",
  } as CSSStyleDeclaration);

  const tooltip = document.createElement("div");
  tooltip.className = "tour-tooltip";
  tooltip.setAttribute("role", "dialog");
  tooltip.setAttribute("aria-modal", "true");
  Object.assign(tooltip.style, {
    position: "fixed", zIndex: "1001", maxWidth: "320px", background: "var(--surface, #fff)",
    color: "var(--ink, #111)", borderRadius: "8px", padding: "16px", boxShadow: "0 8px 24px rgba(0,0,0,0.25)",
  } as CSSStyleDeclaration);

  document.body.appendChild(overlay);
  document.body.appendChild(tooltip);

  function render() {
    if (usable.length === 0) {
      destroy();
      return;
    }
    const step = usable[index];
    const el = document.querySelector(`[data-tour="${cssEscape(step.id)}"]`) as HTMLElement | null;
    if (!el) {
      next();
      return;
    }
    el.scrollIntoView({ block: "center", behavior: prefersReducedMotion() ? "auto" : "smooth" });
    const r = el.getBoundingClientRect();
    tooltip.innerHTML = "";
    const h = document.createElement("h3");
    h.textContent = step.title;
    const p = document.createElement("p");
    p.textContent = step.body;
    const controls = document.createElement("div");
    controls.className = "tour-controls";
    const backBtn = button("Back", back, index === 0);
    const skipBtn = button("Skip", skip, false);
    const nextBtn = button(index === usable.length - 1 ? "Done" : "Next", next, false);
    controls.append(backBtn, skipBtn, nextBtn);
    tooltip.append(h, p, controls);
    nextBtn.focus();

    // Position after content is in the DOM so tooltip.offsetWidth/Height are real.
    const pos = computeTooltipPosition(
      { top: r.top, left: r.left, width: r.width, height: r.height },
      { width: tooltip.offsetWidth || 320, height: tooltip.offsetHeight || 140 },
      step.placement,
      { width: window.innerWidth, height: window.innerHeight }
    );
    tooltip.style.top = `${pos.top}px`;
    tooltip.style.left = `${pos.left}px`;
  }

  function button(label: string, onClick: () => void, disabled: boolean): HTMLButtonElement {
    const b = document.createElement("button");
    b.textContent = label;
    b.disabled = disabled;
    b.addEventListener("click", onClick);
    return b;
  }

  function next() {
    if (index >= usable.length - 1) {
      writeStorage(options.storageKey, "finished");
      options.onFinish?.();
      destroy();
      return;
    }
    index += 1;
    render();
  }

  function back() {
    if (index > 0) {
      index -= 1;
      render();
    }
  }

  function skip() {
    writeStorage(options.storageKey, "skipped");
    options.onSkip?.();
    destroy();
  }

  function goTo(i: number) {
    if (i >= 0 && i < usable.length) {
      index = i;
      render();
    }
  }

  function onKeydown(e: KeyboardEvent) {
    if (e.key === "Escape") skip();
    else if (e.key === "ArrowRight" || e.key === "Enter") next();
    else if (e.key === "ArrowLeft") back();
  }
  document.addEventListener("keydown", onKeydown);

  function destroy() {
    document.removeEventListener("keydown", onKeydown);
    overlay.remove();
    tooltip.remove();
  }

  render();
  return { next, back, skip, goTo, currentIndex: () => index, destroy };
}

function prefersReducedMotion(): boolean {
  try {
    return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  } catch {
    return false;
  }
}

function cssEscape(s: string): string {
  return s.replace(/["\\]/g, "\\$&");
}
