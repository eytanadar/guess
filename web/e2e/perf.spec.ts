// Drawing benchmark (docs/archive/GPU_DRAWING_PLAN.md, step 0). Skipped unless PERF=1:
//   PERF=1 npx playwright test e2e/perf.spec.ts --workers=1
// PERF_SIZES=10000,50000 picks the node counts (edges are three times as many).
// For each style it prints the time of a full redraw (a scene change) and of a pan frame,
// each waited out on the GPU (a one-pixel readback), in milliseconds.
import { expect, test } from "@playwright/test";
import { boot, type } from "./helpers";

/** Run a cell and return how long it took to finish, page drawing included (seconds). */
async function run(page: import("@playwright/test").Page, code: string) {
  const cells = page.locator(".cell");
  const before = await cells.count();
  const t0 = Date.now();
  await type(page, code);
  await page.keyboard.press("Shift+Enter");
  await expect(cells).toHaveCount(before + 1);
  await expect(cells.last()).not.toHaveClass(/running/, { timeout: 300_000 });
  return (Date.now() - t0) / 1000;
}

const SIZES = (process.env.PERF_SIZES ?? "10000,50000").split(",").map(Number);
const STYLES: Record<string, string> = {
  plain: "",
  arrows: 'directedEdges("arrow")',
  fade: 'directedEdges("fade")',
  dashed: 'g.edges.linestyle = "dashed"',
  curves: "curvedEdges()",
  polygons: "g.nodes.style = 13",
  pies: 'addNodeField("p1", "DOUBLE", 1.0); addNodeField("p2", "DOUBLE", 2.0); pieChart([p1, p2])',
  labels: "g.nodes.labelvisible = true",
};

test.skip(!process.env.PERF, "drawing benchmark: set PERF=1");

for (const n of SIZES) for (const [style, code] of Object.entries(STYLES)) {
  test(`draw ${n} ${style}`, async ({ page }) => {
    test.setTimeout(600_000);
    await boot(page);
    await run(page, `makeRMat(${n}, ${3 * n}, seed=1, layout=False); randomLayout()`);
    const setup = code ? await run(page, code) : 0;
    await page.waitForTimeout(500);
    const ms = await page.evaluate(() => {
      const r = (window as any).__guess.renderer;
      const gl = r.app.renderer.gl as WebGL2RenderingContext;
      const px = new Uint8Array(4);
      const sync = () => gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
      const time = (k: number, step: (i: number) => void) => {
        const t: number[] = [];
        for (let i = 0; i < k; i++) {
          const t0 = performance.now();
          step(i);
          r.frame();
          sync();
          t.push(performance.now() - t0);
        }
        t.sort((x, y) => x - y);
        return t[k >> 1];                              // the median
      };
      const parts: Record<string, number> = {};
      for (const m of ["drawEdges", "drawNodes", "drawLabels", "cullLabels", "drawHulls", "drawOverlay", "refreshZoom", "updateFocus", "drawDrawings", "drawMessages", "drawGuides", "drawDensity", "drawMap"]) {
        const f = r[m].bind(r);
        r[m] = (...a: unknown[]) => { const t0 = performance.now(); const v = f(...a); parts[m] = (parts[m] ?? 0) + performance.now() - t0; return v; };
      }
      const render = r.app.render.bind(r.app);
      r.app.render = () => { const t0 = performance.now(); render(); sync(); parts.render = (parts.render ?? 0) + performance.now() - t0; };
      const redraw = time(5, () => { r.dirty = true; r.labelsDirty = true; });
      const x = r.world.x, y = r.world.y, s = r.world.scale.x;
      const top = Object.entries(parts).filter(([, v]) => v / 5 > 2).sort((a, b) => b[1] - a[1]).map(([k, v]) => `${k} ${(v / 5).toFixed(0)}`).join(", ");
      for (const k in parts) delete parts[k];
      const pan = time(30, (i) => r.setCamera([x + (i % 2 ? 5 : -5), y, s]));
      return { redraw, pan, top };
    });
    console.log(`PERF ${n} ${style.padEnd(8)} redraw ${ms.redraw.toFixed(1).padStart(7)} ms   pan ${ms.pan.toFixed(1).padStart(6)} ms   turn on ${setup.toFixed(1)} s   (${ms.top})`);
  });
}
