import { expect, test, type Page } from "@playwright/test";
import { boot, lastError, run } from "./helpers";

const hlCount = (page: Page) => page.evaluate(() => (window as any).__guess.renderer.hl.nodes.size as number);

/** Drag down the plot area of a Vega-Lite view (its group's background), from fraction a to b of its height. */
async function drag(page: Page, group: string, a: number, b: number) {
  const box = (await page.locator(`.vega-body svg g.${group} path.background`).first().boundingBox())!;
  const x = box.x + Math.min(10, box.width / 2);
  await page.mouse.move(x, box.y + box.height * a);
  await page.mouse.down();
  await page.mouse.move(x, box.y + box.height * (a + b) / 2, { steps: 4 });
  await page.mouse.move(x, box.y + box.height * b, { steps: 4 });
  await page.mouse.up();
}

test("plotParallel draws a line per node and brushes on its axes select nodes, ANDed", async ({ page }) => {
  await boot(page);
  await run(page, "plotParallel(degree, pagerank, betweenness)");
  const rules = page.locator(".vega-body svg g.concat_0_layer_0_marks line");
  await expect(rules.first()).toBeVisible({ timeout: 60_000 });
  expect(await lastError(page)).toBeNull();
  // pointing at a line highlights its node
  await rules.nth(5).hover({ force: true });
  await expect.poll(() => hlCount(page)).toBe(1);
  // a brush on the first axis (its lower half: low degrees)
  await drag(page, "concat_0_group", 0.5, 0.98);
  await expect(page.locator("#status")).toContainText(/selected by the chart's selection: \(degree >= /);
  await run(page, "print(len(sel))");
  const one = Number(await page.locator(".stdout").last().innerText());
  expect(one).toBeGreaterThan(0);
  // a second brush on another axis narrows it
  await drag(page, "concat_1_group", 0.6, 0.98);
  await expect(page.locator("#status")).toContainText(/degree >= .* & \(pagerank >= /);
  await run(page, "print(len(sel))");
  const two = Number(await page.locator(".stdout").last().innerText());
  expect(two).toBeGreaterThan(0);
  expect(two).toBeLessThanOrEqual(one);
});

test("plotScatterMatrix draws every pair and a brush in a cell selects nodes", async ({ page }) => {
  await boot(page);
  await run(page, "plotScatterMatrix(degree, pagerank)");
  const dots = page.locator(".vega-body svg .mark-symbol path");
  await expect(dots.first()).toBeVisible({ timeout: 60_000 });
  expect(await lastError(page)).toBeNull();
  expect(await dots.count()).toBe(4 * 402);
  const cell = (await page.locator(".vega-body svg g.child__row_pagerankcolumn_degree_group path.background").first().boundingBox())!;
  await page.mouse.move(cell.x + 2, cell.y + cell.height * 0.3);
  await page.mouse.down();
  await page.mouse.move(cell.x + cell.width * 0.5, cell.y + cell.height * 0.7, { steps: 4 });
  await page.mouse.move(cell.x + cell.width - 2, cell.y + cell.height - 2, { steps: 4 });
  await page.mouse.up();
  await expect(page.locator("#status")).toContainText(/selected by the chart's selection: .*degree >= .* & .*pagerank >= /);
  await run(page, "print(len(sel))");
  expect(Number(await page.locator(".stdout").last().innerText())).toBeGreaterThan(0);
});
