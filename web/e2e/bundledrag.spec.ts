import { expect, test } from "@playwright/test";
import { boot, lastError, nodePoint, run } from "./helpers";

type Page = import("@playwright/test").Page;

// the node's center, and for each bent edge at it the bend next to that node
const atNode = (page: Page, name: string) => page.evaluate((name) => {
  const r = (window as any).__guess.renderer;
  const n = [...r.nodes.values()].find((m: any) => m.name === name);
  const near = [...r.edges.values()].filter((e: any) => (e.s === n.i || e.t === n.i) && e.b?.length)
    .map((e: any) => (e.s === n.i ? [e.b[0], e.b[1]] : [e.b[e.b.length - 2], e.b[e.b.length - 1]]));
  return { c: [n.x + n.w / 2, n.y + n.h / 2], near };
}, name);

const closer = (p: number[], to: number[], than: number[]) => Math.hypot(p[0] - to[0], p[1] - to[1]) < Math.hypot(p[0] - than[0], p[1] - than[1]);

test("bundled edges follow a dragged node, bundle again after the drop, and undo with it", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "makeSample('petersen'); randomLayout(); bundleEdges()");
  const name = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const e = [...r.edges.values()].find((e: any) => e.b?.length);
    return r.nodes.get(e.s).name as string;
  });
  const before = await atNode(page, name);
  expect(before.near.length).toBeGreaterThan(0);
  const [x, y] = await nodePoint(page, name);
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x + 160, y + 120, { steps: 20 });
  // during the drag: the bends next to the node went with it, not left where it was
  const mid = await atNode(page, name);
  for (const p of mid.near) expect(closer(p, mid.c, before.c)).toBe(true);
  await page.mouse.up();
  await expect.poll(() => page.evaluate(() => (window as any).__guess.renderer.holding?.size ?? 0)).toBe(0);
  await page.waitForTimeout(500);
  // after the drop Python bundles again from the new positions; still nothing points back to the old spot
  const after = await atNode(page, name);
  expect(after.near.length).toBeGreaterThan(0);
  for (const p of after.near) expect(closer(p, after.c, before.c)).toBe(true);
  expect(await lastError(page)).toBeNull();
  await run(page, "undo()");
  await expect.poll(() => atNode(page, name)).toEqual(before);
  expect(errors).toEqual([]);
});
