import { test } from "@playwright/test";
import { boot, run, lastError } from "./helpers";
const OUT = "/private/tmp/claude-503/s/521932576949/scratchpad";
const SETUP = 'makeSample("lesmis")\nlouvainClusters();\ncolorize(louvain_class)';
const L: Record<string, string> = {
  pack: "circlePackLayout(louvain_class)", lombardi: "lombardiLayout()",
};
const SLIDES: Record<string, string> = {
  karate: 'makeSample("karate")\nlouvainClusters();\ncolorize(louvain_class)\ncurvedEdges()\nencircleBy(club, "hull");',
  lesmis: 'makeSample("lesmis")\nheatMap(g.nodes["Valjean"]);\ncurvedEdges()\nhighest(betweenness, 5).labelvisible = true',
};
async function prep(page) {
  await page.addInitScript(() => localStorage.setItem("guess.tips", JSON.stringify(["box", "ring", "scatter"])));
  await page.emulateMedia({ colorScheme: "dark" });
}
for (const [name, code] of Object.entries(L)) test(`layout ${name}`, async ({ page }) => {
  test.setTimeout(180_000);
  await prep(page); await page.setViewportSize({ width: 1200, height: 760 });
  await boot(page); await run(page, SETUP); await run(page, code); await page.waitForTimeout(4000);
  console.log(`=== ${name} ERR: ${await lastError(page)}`);
  await page.locator("#graph").screenshot({ path: `${OUT}/layouts/${name}.png` });
});
