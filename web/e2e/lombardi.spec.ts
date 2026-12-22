import { expect, test } from "@playwright/test";
import { boot, lastError, nodePoint, run } from "./helpers";

// the arcs (k) of the edges at a node, as the display has them
const arcsAt = (page: import("@playwright/test").Page, name: string) => page.evaluate((name) => {
  const r = (window as any).__guess.renderer;
  const n = [...r.nodes.values()].find((m: any) => m.name === name);
  return [...r.edges.values()].filter((e: any) => e.s === n.i || e.t === n.i).map((e: any) => +(e.k ?? 0).toFixed(3)).sort();
}, name);

test("live Lombardi edges: dragging a node refits its arcs, kept by the move's cell and undone with it", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "makeSample('petersen'); lombardiEdges(live=true)");
  await expect(page.locator("#lombardi-live")).toHaveAttribute("aria-pressed", "true");
  const name = await page.evaluate(() => [...(window as any).__guess.renderer.nodes.values()][0].name as string);
  const before = await arcsAt(page, name);
  const [x, y] = await nodePoint(page, name);
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x + 120, y + 90, { steps: 30 });
  await page.mouse.up();
  // the drop's cell sets the arcs in Python, which sends them back: they stay refit
  await expect.poll(() => page.evaluate(() => (window as any).__guess.renderer.holding?.size ?? 0)).toBe(0);
  await page.waitForTimeout(500);
  const after = await arcsAt(page, name);
  expect(after).not.toEqual(before);
  expect(await lastError(page)).toBeNull();
  await run(page, "undo()");
  await expect.poll(() => arcsAt(page, name)).toEqual(before);
  await run(page, "lombardiEdges(live=false)");
  await expect(page.locator("#lombardi-live")).toHaveAttribute("aria-pressed", "false");
  expect(errors).toEqual([]);
});
