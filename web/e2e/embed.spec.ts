import { test, expect, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";
import { boot, run } from "./helpers";

/** Run an export in the app and return the text of each file it downloads. */
async function exported(page: Page, code: string, count = 1): Promise<Record<string, string>> {
  const files: Record<string, string> = {};
  const got = new Promise<void>((done) => page.on("download", async (d) => {
    files[d.suggestedFilename()] = readFileSync((await d.path())!, "utf8");
    if (Object.keys(files).length === count) done();
  }));
  await run(page, code);
  await got;
  return files;
}

const nodes = (p: Page) => p.evaluate(() => (document.querySelector("guess-graph") as any).data.nodes);

test("exportHTML page: legend filter, slider, states", async ({ page, context }) => {
  await boot(page);
  const files = await exported(page,
    "saveState('a')\nv1.x = v1.x + 200\nv1.color = red\nsaveState('b')\nloadState('a')\n" +
    "lg = Legend()\nlg.add(v1, 'first')\nexportHTML('g.html', states=['a', 'b'], sliders=['degree'])");
  const p = await context.newPage();
  const errors: string[] = [];
  p.on("pageerror", (e) => errors.push(e.message));
  await p.setContent(files["g.html"]);
  await expect(p.locator("guess-graph .states span")).toHaveText("a");

  // a legend entry hides the nodes of its color, and shows them again
  const hiddenCount = async () => (await nodes(p)).filter((n: any) => n.ok === false).length;
  await p.locator("guess-graph .le").click();
  expect(await hiddenCount()).toBeGreaterThan(0);
  await p.locator("guess-graph .le").click();
  expect(await hiddenCount()).toBe(0);

  // the degree slider hides nodes below it
  await p.locator("guess-graph .sliders input").fill("3");
  const below = (await nodes(p)).filter((n: any) => n.f.degree < 3);
  expect(below.length).toBeGreaterThan(0);
  expect(below.every((n: any) => n.ok === false)).toBe(true);
  await p.locator("guess-graph .sliders input").fill("0");

  // the next state moves v1 and turns it red
  const x0 = (await nodes(p)).find((n: any) => n.name === "v1").x;
  await p.locator("guess-graph .next").click();
  await expect(p.locator("guess-graph .states span")).toHaveText("b");
  await expect.poll(async () => (await nodes(p)).find((n: any) => n.name === "v1").x, { timeout: 3000 }).toBeCloseTo(x0 + 200);
  expect((await nodes(p)).find((n: any) => n.name === "v1").c).toBe(0xff0000);
  expect(errors).toEqual([]);
});

test("exportEmbed: <guess-graph src> in another page", async ({ page, context }) => {
  await boot(page);
  const files = await exported(page, "exportEmbed('g.json', title='Embedded')", 2);
  const p = await context.newPage();
  const errors: string[] = [];
  p.on("pageerror", (e) => errors.push(e.message));
  await p.route("http://embed.test/**", (r) => {
    const name = new URL(r.request().url()).pathname.slice(1);
    if (name === "index.html") return r.fulfill({ contentType: "text/html",
      body: '<p>Text above</p><script src="guess-view.js"></script><guess-graph src="g.json" style="height:400px"></guess-graph>' });
    return r.fulfill({ contentType: name.endsWith(".js") ? "text/javascript" : "application/json", body: files[name] });
  });
  await p.goto("http://embed.test/index.html");
  await expect(p.locator("guess-graph h1")).toHaveText("Embedded");
  const picked = p.evaluate(() => new Promise((ok) =>
    document.querySelector("guess-graph")!.addEventListener("nodeselect", (e: any) => ok(e.detail.name), { once: true })));
  await p.evaluate(() => (document.querySelector("guess-graph") as any).select("v1"));
  await expect(p.locator("guess-graph .info")).toBeVisible();
  expect(await picked).toBe("v1");

  // the camera: zoomTo centers on a node, setCamera moves and zooms, 0 ms jumps
  const cam = () => p.evaluate(() => (document.querySelector("guess-graph") as any).camera);
  const v1 = await p.evaluate(() => (document.querySelector("guess-graph") as any).data.nodes.find((n: any) => n.name === "v1"));
  await p.evaluate(() => (document.querySelector("guess-graph") as any).zoomTo("v1", 0));
  let c = await cam();
  expect(c.x).toBeCloseTo(v1.x + v1.w / 2, 0);
  await p.evaluate(() => (document.querySelector("guess-graph") as any).setCamera({ x: 10, y: 20, zoom: 3 }, 0));
  c = await cam();
  expect([c.x, c.y, c.zoom].map((v) => Math.round(v))).toEqual([10, 20, 3]);
  await p.evaluate(() => (document.querySelector("guess-graph") as any).setCamera({ zoom: 6 }));
  await expect.poll(async () => (await cam()).zoom).toBeCloseTo(6);
  c = await cam();
  expect([Math.round(c.x), Math.round(c.y)]).toEqual([10, 20]);
  expect(errors).toEqual([]);
});

test("the manual's embedding example runs", async ({ page }) => {
  // docs/embed/make.py builds it into docs/manual/build/embed; the dev server serves it
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/manuals/embed/");
  await expect(page.locator("guess-graph h1")).toHaveText("Les Misérables");
  await page.locator(".who[data-node=Javert]").first().hover();
  await expect.poll(() => page.evaluate(() => (document.querySelector("guess-graph") as any).data.nodes.length)).toBe(77);
  await page.locator("#play").scrollIntoViewIfNeeded();
  const before = await page.evaluate(() => (document.querySelector("guess-graph") as any).camera.zoom);
  await page.locator("#in").click();
  await expect.poll(() => page.evaluate(() => (document.querySelector("guess-graph") as any).camera.zoom)).toBeGreaterThan(before * 1.5);
  expect(errors).toEqual([]);
});

test("exportHTML page draws group pies, thumbnails and matrices", async ({ page, context }) => {
  await boot(page);
  for (const [code, shot] of [['collapseBy(show="pie", by=dept)', "pie"], ['expandAll()\nnodeTrix()', "matrix"]] as const) {
    const files = await exported(page, code + "\nexportHTML('g.html')");
    const p = await context.newPage();
    const errors: string[] = [];
    p.on("pageerror", (e) => errors.push(e.message));
    await p.setContent(files["g.html"]);
    const kind = shot === "pie" ? "gl" : "mx";
    expect((await nodes(p)).filter((n: any) => n[kind]).length).toBeGreaterThan(3);
    await p.waitForTimeout(300);
    await p.screenshot({ path: "/private/tmp/claude-503/s/521932576949/scratchpad/html-" + shot + ".png" });
    expect(errors).toEqual([]);
    await p.close();
  }
});

test("exportHTML draws group shapes as the app does (map, line, blob ...)", async ({ page, context }) => {
  await boot(page);
  const files = await exported(page,
    "center()\nencircleBy(dept, 'map')\nencircle(dept == 'dept1', 'line')\nencircle(dept == 'dept2', 'blob', connect=true);\n" +
    "encircle(dept == 'dept3', 'ellipse');\nexportHTML('g.html')");
  const app = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    return r.hulls.map((h: any) => ({ sh: h.sh ?? "hull", rings: r.hullOutline(h) }));
  });
  const p = await context.newPage();
  const errors: string[] = [];
  p.on("pageerror", (e) => errors.push(e.message));
  await p.setContent(files["g.html"]);
  await p.waitForTimeout(300);
  const html = await p.evaluate(() => {
    const D = (document.querySelector("guess-graph") as any).data;
    const shown = D.nodes.filter((n: any) => n.v !== false);
    return D.hulls.map((h: any) => ({ sh: h.sh ?? "hull", rings: (window as any).eval("GuessOutlines").hullOutline(h, shown) }));
  });
  expect(errors).toEqual([]);
  expect(html.map((h: any) => h.sh).sort()).toEqual(app.map((h: any) => h.sh).sort());
  expect(new Set(html.map((h: any) => h.sh))).toEqual(new Set(["map", "line", "blob", "ellipse"]));
  const key = (h: any) => `${h.sh}:${JSON.stringify(h.rings.map((r: number[][]) => r.map(([x, y]) => [Math.round(x), Math.round(y)])))}`;
  expect(html.map(key).sort()).toEqual(app.map(key).sort());
  await p.screenshot({ path: test.info().outputPath("exported-shapes.png") });
});
