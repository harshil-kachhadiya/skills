/**
 * Full DOM/interaction test for tour-engine.ts in a real headless browser. Needs `esbuild`
 * and `playwright` (with its chromium browser installed) — optional, heavier check beyond
 * tour-engine.pure.test.ts. Run from the skill's root:
 *   node assets/tour/tour-engine.browser.test.mjs
 *
 * It bundles tour-engine.ts to a throwaway IIFE, serves it to a generated throwaway HTML
 * fixture over a file:// URL, and drives the actual tour through Playwright — nothing here
 * is asserted by reading the source, only by observing real DOM state and real clicks.
 */
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const workdir = mkdtempSync(path.join(tmpdir(), "tour-engine-test-"));
const bundlePath = path.join(workdir, "tour-engine.bundle.js");
const htmlPath = path.join(workdir, "tour-test.html");

let esbuild, chromium;
try {
  ({ default: esbuild } = await import("esbuild"));
} catch {
  console.error("SKIPPED: esbuild is not installed — this optional browser test needs it (npm i -D esbuild).");
  process.exit(0);
}
try {
  ({ chromium } = await import("playwright"));
} catch {
  console.error("SKIPPED: playwright is not installed — this optional browser test needs it (npm i -D playwright).");
  process.exit(0);
}

esbuild.buildSync({
  entryPoints: [path.join(here, "tour-engine.ts")],
  bundle: true,
  format: "iife",
  globalName: "TourEngine",
  outfile: bundlePath,
  target: "es2019",
});

writeFileSync(
  htmlPath,
  `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>tour test</title></head><body>
  <nav><button data-tour="dashboard">Dashboard</button></nav>
  <section><button data-tour="grievances">Grievances</button></section>
  <!-- deliberately no element for data-tour="masters", to test graceful skip -->
  <script src="${bundlePath}"></script>
  </body></html>`
);

let failures = 0;
function check(cond, msg) {
  if (!cond) { console.error("FAIL:", msg); failures++; }
  else console.log("ok", msg);
}

const steps = [
  { id: "dashboard", title: "Dashboard", body: "Your landing page." },
  { id: "masters", title: "Masters", body: "Reference data (missing target on purpose)." },
  { id: "grievances", title: "Grievances", body: "Your work queue." },
];

const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(`file://${htmlPath}`);

const warnings = [];
page.on("console", (msg) => { if (msg.type() === "warning") warnings.push(msg.text()); });

const result = await page.evaluate((steps) => {
  window.TourEngine.startTour(steps, { storageKey: "test:tour:officer" });
  return {
    tooltipExists: !!document.querySelector(".tour-tooltip"),
    overlayExists: !!document.querySelector(".tour-overlay"),
    firstTitle: document.querySelector(".tour-tooltip h3")?.textContent,
  };
}, steps);
check(result.tooltipExists, "tooltip rendered");
check(result.overlayExists, "overlay rendered");
check(result.firstTitle === "Dashboard", `first step is Dashboard (got ${result.firstTitle})`);

await page.waitForTimeout(50);
check(warnings.some((w) => w.includes("masters")), 'console warning for missing data-tour="masters" target');

await page.locator(".tour-tooltip").getByRole("button", { name: "Next" }).click();
const afterNextTitle = await page.evaluate(() => document.querySelector(".tour-tooltip h3")?.textContent);
check(afterNextTitle === "Grievances", `next() skips the missing-target step, lands on Grievances (got ${afterNextTitle})`);

const doneLabel = await page.locator(".tour-tooltip button").nth(2).textContent();
check(doneLabel === "Done", `last step's primary button reads Done (got ${doneLabel})`);

await page.locator(".tour-tooltip").getByRole("button", { name: "Back" }).click();
const afterBackTitle = await page.evaluate(() => document.querySelector(".tour-tooltip h3")?.textContent);
check(afterBackTitle === "Dashboard", `back() returns to Dashboard (got ${afterBackTitle})`);

const backDisabled = await page.locator(".tour-tooltip").getByRole("button", { name: "Back" }).isDisabled();
check(backDisabled, "Back is disabled on the first step");

await page.keyboard.press("Escape");
const afterEscape = await page.evaluate(() => ({
  tooltipGone: !document.querySelector(".tour-tooltip"),
  overlayGone: !document.querySelector(".tour-overlay"),
  stored: window.localStorage.getItem("test:tour:officer"),
}));
check(afterEscape.tooltipGone, "Escape removes the tooltip");
check(afterEscape.overlayGone, "Escape removes the overlay");
check(afterEscape.stored === "skipped", `Escape records "skipped" in localStorage (got ${afterEscape.stored})`);

const seen = await page.evaluate(() => window.TourEngine.hasSeenTour("test:tour:officer"));
check(seen === true, "hasSeenTour() is true after skip");

await page.evaluate((steps) => {
  window.TourEngine.startTour(steps, { storageKey: "test:tour:officer2" });
}, steps);
await page.locator(".tour-tooltip").getByRole("button", { name: "Next" }).click();
await page.locator(".tour-tooltip").getByRole("button", { name: "Done" }).click();
const finished = await page.evaluate(() => window.localStorage.getItem("test:tour:officer2"));
check(finished === "finished", `clicking through to the end records "finished" (got ${finished})`);

await browser.close();

if (failures > 0) {
  console.error(`\n${failures} FAILURE(S)`);
  process.exit(1);
}
console.log("\nAll tour-engine browser checks passed");
