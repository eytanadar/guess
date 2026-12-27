import { expect, test } from "@playwright/test";
import { boot, lastError, run } from "./helpers";

// Edge routing (docs/archive/EDGE_ROUTING_PLAN.md): Graphviz routes edges around nodes, the nodes stay put.

const ROW = "addNode('a'); addNode('b'); addNode('c'); addNode('d')\n"
  + "a.x = 0; a.y = 0; b.x = 100; b.y = 0; c.x = 200; c.y = 0; d.x = 100; d.y = 150\n"
  + "for n in g.nodes: n.width = n.height = 20\naddEdge(a, c); addEdge(b, d)\ncenter()";

test("routeEdges draws edges around a node in the way, and a drag routes them again", async ({ page }) => {
  const errors = await boot(page);
  await expect.poll(async () => {
    await run(page, "from guess import gv\nprint('graphviz', gv.runner() is not None)");
    return page.locator(".cell").last().innerText();
  }, { timeout: 60000, intervals: [1000] }).toContain("graphviz True");
  await run(page, "newGraph()\n" + ROW + "\nrouteEdges('ortho')");
  await expect(page.locator(".cell").last()).toContainText("routed 2 edges");
  // a to c goes over or under b, in right angles
  const bends = () => page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const e = [...r.edges.values()].find((e: any) => r.nodes.get(e.s).name === "a" && r.nodes.get(e.t).name === "c");
    return e.b as number[];
  });
  const b0 = await bends();
  expect(b0.length).toBeGreaterThanOrEqual(4);
  expect(b0.some((v, k) => k % 2 === 1 && Math.abs(v - 10) > 10)).toBe(true);
  // drag d up onto a to c's route: the cell that moves it routes again the routes it spoils
  const dAt = () => page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const d = [...r.nodes.values()].find((n: any) => n.name === "d");
    return JSON.stringify(r.toScreen(d.x, d.y));
  });
  let last = "";       // center() animates the view: wait for d to stop moving on screen
  await expect.poll(async () => { const now = await dAt(), same = now === last; last = now; return same; },
    { timeout: 10000, intervals: [200] }).toBe(true);
  const at = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const d = [...r.nodes.values()].find((n: any) => n.name === "d");
    const p = r.toScreen(d.x + d.w / 2, d.y + d.h / 2), q = r.toScreen(150, -15);
    const box = r.app.canvas.getBoundingClientRect();
    return [box.left + p.sx, box.top + p.sy, box.left + q.sx, box.top + q.sy];
  });
  await page.mouse.move(at[0], at[1]);
  await page.mouse.down();
  await page.mouse.move(at[2], at[3], { steps: 8 });
  await page.mouse.up();
  await expect.poll(async () => JSON.stringify(await bends()), { timeout: 15000 }).not.toBe(JSON.stringify(b0));
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});
