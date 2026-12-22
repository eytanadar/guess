// The GPU triangle and dash layers (fastdraw.ts Tris) draw what Pixi Graphics drew:
// the same scene is drawn both ways and compared pixel by pixel.
import { expect, test, type Page } from "@playwright/test";
import { boot, lastError, nodePoint, run } from "./helpers";

const SCENE = `
g.clear()
addNodeField("p1", "DOUBLE", 1.0); addNodeField("p2", "DOUBLE", 2.0)
styles = [1, 2, 11, 12, 13, 14, 105, 3, 1, 2, 1, 2]
ns = []
for i in range(12):
    n = addNode("n%d" % i); n.x = (i % 4) * 160; n.y = (i // 4) * 160; n.width = n.height = 34; n.style = styles[i]; ns.append(n)
looks = [("dashed", "triangle", 0), ("dotted", "triangle", 0), ("wave", "swept", 0), ("double", "open", 0), ("fuzzy", "diamond", 0),
         ("gradient", "circle", 0), ("solid", "tee", 30), ("taper", "triangle", -40), ("fade", "triangle", 0), ("solid", "triangle", 0)]
for k, (st, ah, bow) in enumerate(looks):
    e = addDirectedEdge(ns[k], ns[k + 1]); e.linestyle = st; e.arrowhead = ah; e.arc = bow; e.width = 2
back = addDirectedEdge(ns[2], ns[1])                      # a reciprocal pair: curved apart
loop = addUndirectedEdge(ns[11], ns[11])
mk = addUndirectedEdge(ns[0], ns[8]); mk.edgemark = "arrow"; mk.width = 3
nd = addUndirectedEdge(ns[3], ns[11]); nd.linestyle = "dashed"
`;

/** Draw the current scene with the GPU layers off, then on; compare the pixels. */
async function compare(page: Page, name: string) {
  const result = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    if (!r.fast) return null;
    const gl = r.app.renderer.gl as WebGL2RenderingContext;
    const W = gl.drawingBufferWidth, H = gl.drawingBufferHeight;
    const grab = (fast: boolean) => {
      r.fast = fast;
      r.dirty = true;
      r.frame();
      r.app.render();
      const px = new Uint8Array(W * H * 4);
      gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, px);
      return px;
    };
    const tris = () => r.edgeTris.layer.mesh.geometry.instanceCount + r.nodeTris.layer.mesh.geometry.instanceCount;
    const cpu = grab(false), cpuTris = tris();
    const gpu = grab(true), gpuTris = tris();
    let drawn = 0, off = 0;
    const far = (p: Uint8Array, k: number, q: Uint8Array, j: number) =>
      Math.max(Math.abs(p[k] - q[j]), Math.abs(p[k + 1] - q[j + 1]), Math.abs(p[k + 2] - q[j + 2]));
    for (let k = 0; k < cpu.length; k += 4) {
      if (far(cpu, k, cpu, 0) > 12 || far(gpu, k, cpu, 0) > 12) drawn++;     // not the background (a corner)
      if (far(cpu, k, gpu, k) > 60) off++;
    }
    const png = (px: Uint8Array) => {
      const c = document.createElement("canvas");
      c.width = W; c.height = H;
      const img = new ImageData(W, H);
      for (let y = 0; y < H; y++) img.data.set(px.subarray((H - 1 - y) * W * 4, (H - y) * W * 4), y * W * 4);
      c.getContext("2d")!.putImageData(img, 0, 0);
      return c.toDataURL("image/png");
    };
    (window as any).__gpudraw = [png(cpu), png(gpu)];
    return { cpuTris, gpuTris, drawn, off, total: W * H, dashes: r.edgeTris.dash.layer.mesh.geometry.instanceCount,
      curves: r.fastCurves.mesh.geometry.instanceCount, pies: r.fastPies.mesh.geometry.instanceCount };
  });
  if (process.env.GPUDRAW_PNG) {          // GPUDRAW_PNG=/some/prefix saves both pictures to look at
    const [a, b] = await page.evaluate(() => (window as any).__gpudraw as string[]);
    const fs = await import("node:fs");
    fs.writeFileSync(`${process.env.GPUDRAW_PNG}-${name}-cpu.png`, Buffer.from(a.split(",")[1], "base64"));
    fs.writeFileSync(`${process.env.GPUDRAW_PNG}-${name}-gpu.png`, Buffer.from(b.split(",")[1], "base64"));
  }
  return result;
}

test("the GPU draws styled edges, polygon nodes and pies as Graphics did", async ({ page }) => {
  await boot(page);
  await run(page, SCENE);
  expect(await lastError(page)).toBeNull();
  await run(page, "center()");
  await page.waitForTimeout(1200);
  const styles = await compare(page, "styles");
  test.skip(styles === null, "no WebGL here: the GPU path is off");
  await run(page, "pieChart([p1, p2])");
  await page.waitForTimeout(500);
  const pies = await compare(page, "pies");
  expect(pies!.pies).toBe(12);                             // every node is a two-slice pie, drawn by the pie shader
  await run(page, "curvedEdges(); directedEdges('fade')");
  await page.waitForTimeout(500);
  const curves = await compare(page, "curves");
  expect(curves!.curves).toBeGreaterThan(2);              // the plain curved edges went to the curve layer
  for (const result of [styles!, pies!, curves!]) {
    expect(result.cpuTris).toBe(0);                    // with fast off, nothing goes to the triangle layers
    expect(result.gpuTris).toBeGreaterThan(500);        // with it on, the styled things do
    expect(result.dashes).toBeGreaterThan(0);
    expect(result.drawn).toBeGreaterThan(5000);
    expect(result.drawn).toBeLessThan(result.total / 2);
    // antialiasing and dash ends differ a little; a shape drawn in the wrong place would differ a lot
    expect(result.off / result.drawn).toBeLessThan(0.03);
  }
});

test("labels switch to sharp (SDF) glyphs zoomed in, drawing only those on screen, and back", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "g.nodes.labelvisible = true\ncenter()");
  const state = () => page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const ts = [...r.labelPool.values()] as any[];
    return { sharp: r.sharp, sdf: ts.filter((t) => t.style.fontFamily.endsWith("-sdf")).length,
             drawn: ts.filter((t) => t.visible && t.renderable).length, all: ts.length };
  });
  let s = await state();
  expect(s.sharp).toBe(false);
  expect(s.sdf).toBe(0);
  const [x, y] = await nodePoint(page, "v100");
  for (let i = 0; i < 9; i++) { await page.mouse.move(x + 6, y); await page.mouse.wheel(0, -300); await page.waitForTimeout(60); }
  await expect.poll(async () => (await state()).sharp).toBe(true);
  s = await state();
  expect(s.sdf).toBe(s.all);
  expect(s.drawn).toBeGreaterThan(0);
  expect(s.drawn).toBeLessThan(s.all / 4);
  await run(page, "center()");
  await expect.poll(async () => (await state()).sharp).toBe(false);
  s = await state();
  expect(s.sdf).toBe(0);
  expect(errors).toEqual([]);
});
