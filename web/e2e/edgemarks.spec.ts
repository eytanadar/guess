import { readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";
import { boot, lastError, run } from "./helpers";

// Edge marks (docs/archive/EDGE_MARKS_PLAN.md): a glyph on each edge saying what kind it is.

const SETUP = "addEdgeField('kind', 'STRING', 'bond')\nfor i, e in enumerate(g.edges): e.kind = ['bond', 'spring', 'rope'][i % 3]\n";

test("edge marks sit at markat along the drawn edge, turned with it, and go in the SVG", async ({ page }) => {
  await boot(page);
  await run(page, SETUP + "kind >> edgemark\ne = g.edges[0]\ne.edgemark = 'arrow'\ne.markat = 0.25\ncurvedEdges()");
  expect(await lastError(page)).toBeNull();
  const got = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const e = [...r.edges.values()][0], a = r.nodes.get(e.s), b = r.nodes.get(e.t);
    const prims = r.edgeMarkPrims(e, a, b, e.c, 1);
    const tip = prims[0].p;                               // the arrow's tip, then its back corners
    const p = r.edgePoints(e, a, b);                      // the drawn (curved) path
    let best = Infinity, at = 0, tot = 0, run = 0;
    for (let k = 0; k + 3 < p.length; k += 2) tot += Math.hypot(p[k + 2] - p[k], p[k + 3] - p[k + 1]);
    for (let k = 0; k + 3 < p.length; k += 2) {
      const d = Math.hypot(p[k] - tip[0], p[k + 1] - tip[1]);
      if (d < best) { best = d; at = run / tot; }
      run += Math.hypot(p[k + 2] - p[k], p[k + 3] - p[k + 1]);
    }
    // the tip points toward the target: further along the path than the back corners
    const along = (x: number, y: number) => (x - p[0]) * (p[p.length - 2] - p[0]) + (y - p[1]) * (p[p.length - 1] - p[1]);
    return { mk: e.mk, best, at, ahead: along(tip[0], tip[1]) > along(tip[2], tip[3]), svg: r.svgNow() as string };
  });
  expect(got.mk).toBe("arrow");
  expect(got.best).toBeLessThan(12);                    // on the curve ...
  expect(got.at).toBeGreaterThan(0.1);                  // ... about a quarter of the way along
  expect(got.at).toBeLessThan(0.45);
  expect(got.ahead).toBe(true);
  expect((got.svg.match(/<polygon/g) ?? []).length).toBeGreaterThan(10);
});

test("legend rows show the marks, and an exported page draws them", async ({ page, context }) => {
  await boot(page);
  await run(page, SETUP + "kind >> edgemark\nkind >> color\nlegendFor(kind)");
  expect(await lastError(page)).toBeNull();
  await expect(page.locator(".legend-row .sw-e svg")).toHaveCount(3);
  const got = new Promise<string>((done) => page.on("download", async (d) => done(readFileSync((await d.path())!, "utf8"))));
  await run(page, "exportHTML('m.html')");
  const html = await got;
  const p = await context.newPage();
  const errors: string[] = [];
  p.on("pageerror", (e) => errors.push(e.message));
  await p.setContent(html);
  const marks = await p.evaluate(() => (document.querySelector("guess-graph") as any).data.marks);
  expect(Object.keys(marks).sort()).toEqual(["diamond", "dot", "square"]);
  await p.waitForTimeout(300);
  expect(errors).toEqual([]);
});

test("a hovered edge keeps its mark, drawn over the highlight", async ({ page }) => {
  await boot(page);
  await run(page, "g.edges.edgemark = 'square'");
  const got = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const e = [...r.edges.values()][0];
    const seen: any[] = [];
    const real = r.drawPrims.bind(r);
    r.drawPrims = (g: any, prims: any[], ph?: number) => { if (g === r.overlay) seen.push(...prims); return real(g, prims, ph); };
    r.hl.edges.add(e.i);
    r.drawOverlay();
    return { n: seen.length, c: seen[0]?.c, hover: r.hoverStyle.color, mk: e.mk, shown: r.shownEdge(e, r.nodes.get(e.s), r.nodes.get(e.t)) };
  });
  expect([got.mk, got.shown]).toEqual(["square", true]);
  expect(got.n).toBeGreaterThan(0);
  expect(got.c).toBe(got.hover);
});
