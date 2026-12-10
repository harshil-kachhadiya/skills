/**
 * Pure-logic tests for computeTooltipPosition — no DOM, no browser. Run with:
 *   npx tsx assets/tour/tour-engine.pure.test.ts
 * (needs only `tsx`; see assets/tour/tour-engine.browser.test.mjs for the full DOM/interaction
 * test, which needs esbuild + Playwright and is the heavier, optional check.)
 */
import { computeTooltipPosition } from "./tour-engine";

let failures = 0;
function assertEq(actual: unknown, expected: unknown, msg: string) {
  const a = JSON.stringify(actual);
  const e = JSON.stringify(expected);
  if (a !== e) {
    console.error(`FAIL ${msg}: got ${a}, want ${e}`);
    failures++;
  } else {
    console.log(`ok ${msg}`);
  }
}

const viewport = { width: 1000, height: 800 };

assertEq(
  computeTooltipPosition({ top: 100, left: 100, width: 50, height: 20 }, { width: 200, height: 100 }, "bottom", viewport),
  { top: 132, left: 25, placement: "bottom" },
  "places below the target, centered, when it fits"
);

const nearTop = computeTooltipPosition({ top: 5, left: 100, width: 50, height: 20 }, { width: 200, height: 100 }, "top", viewport);
if (nearTop.placement === "top") {
  console.error("FAIL: requested 'top' near the viewport edge should fall back to a placement that fits");
  failures++;
} else {
  console.log(`ok falls back away from an off-screen 'top' placement (chose ${nearTop.placement})`);
}

const tiny = computeTooltipPosition({ top: 0, left: 0, width: 10, height: 10 }, { width: 400, height: 300 }, "bottom", { width: 320, height: 200 });
if (tiny.top < 0 || tiny.left < 0) {
  console.error(`FAIL: negative coordinates on a tiny viewport: ${JSON.stringify(tiny)}`);
  failures++;
} else {
  console.log("ok clamps to non-negative coordinates on a viewport smaller than the tooltip");
}

if (failures > 0) {
  console.error(`\n${failures} failure(s)`);
  process.exit(1);
}
console.log("\nAll tour-engine pure-logic checks passed");
