import { expect, test, type Page } from "@playwright/test";
import { boot, lastError, run, ctxItem } from "./helpers";

const hlCount = (page: Page) => page.evaluate(() => (window as any).__guess.renderer.hl.nodes.size as number);

/** Drag down the plot area of a Vega-Lite view (its group's background), from fraction a to b of its height. */
async function drag(page: Page, group: string, a: number, b: number) {
  const box = (await page.locator(".vega-body").last().locator(`svg g.${group} path.background`).first().boundingBox())!;   // the newest chart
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
  const rules = page.locator(".vega-body svg g.concat_1_marks line");
  await expect(rules.first()).toBeVisible({ timeout: 60_000 });
  expect(await lastError(page)).toBeNull();
  // pointing at a line highlights its node
  await rules.nth(5).hover({ force: true });
  await expect.poll(() => hlCount(page)).toBe(1);
  // its tooltip shows, but not while a button is down (dragging a box across the lines)
  const tipShown = () => page.evaluate(() => !!document.querySelector("#vg-tooltip-element.visible"));
  await expect.poll(tipShown).toBe(true);
  const lb = (await rules.nth(5).boundingBox())!;
  await page.mouse.down();
  await page.mouse.move(lb.x + lb.width / 2 + 1, lb.y + lb.height / 2, { steps: 2 });
  await page.mouse.move(lb.x + lb.width / 2, lb.y + lb.height / 2, { steps: 2 });
  await expect.poll(tipShown).toBe(false);
  await page.mouse.up();
  // a brush on the first axis (its lower half: low degrees)
  await drag(page, "concat_0_group", 0.5, 0.98);
  await expect(page.locator("#status")).toContainText(/selected by the chart's selection: \(degree >= /);
  await run(page, "print(len(sel))");
  const one = Number(await page.locator(".stdout").last().innerText());
  expect(one).toBeGreaterThan(0);
  // lines outside the box are grayed
  const grey = () => page.evaluate(() => [...document.querySelectorAll(".vega-body svg g.concat_1_marks line")]
    .filter((l) => l.getAttribute("stroke") === "#bbb").length);
  await expect.poll(grey).toBeGreaterThan(0);
  // dragging the box moves it: a new range, a new selection
  const range = async () => (await page.locator("#status").innerText()).match(/degree >= [\d.e+-]+\) & \(degree <= [\d.e+-]+/)?.[0];
  const r0 = await range();
  await drag(page, "concat_0_group", 0.75, 0.55);
  await expect.poll(range).not.toBe(r0);
  const width = (r: string | undefined) => { const [a, b] = r!.match(/-?[\d.]+(e[+-]?\d+)?/g)!.map(Number); return b - a; };
  expect(width(await range())).toBeCloseTo(width(r0), 0);   // moved, not redrawn: same height of box
  await drag(page, "concat_0_group", 0.55, 0.75);   // and back
  // a second brush on another axis narrows it
  await drag(page, "concat_2_group", 0.6, 0.98);
  await expect(page.locator("#status")).toContainText(/degree >= .* & \(pagerank >= /);
  await run(page, "print(len(sel))");
  const two = Number(await page.locator(".stdout").last().innerText());
  expect(two).toBeGreaterThan(0);
  expect(two).toBeLessThanOrEqual(one);
  // right-clicking a box opens the selection menu for the brushed nodes: assign them to a variable
  const ax = (await page.locator(".vega-body").last().locator("svg g.concat_2_group path.background").first().boundingBox())!;
  await page.mouse.click(ax.x + ax.width / 2, ax.y + ax.height * 0.8, { button: "right" });
  await expect(page.locator("#menu .menu-head")).toContainText(`(${two} nodes)`);
  await ctxItem(page, "Assign to variable");
  await page.locator("dialog.ask-dialog input").fill("picked");
  await page.keyboard.press("Enter");
  await expect(page.locator(".cell").last()).toContainText("picked =");
  await run(page, "print(len(picked))");
  await expect(page.locator(".stdout").last()).toHaveText(String(two));
  // each box stays on its own axis strip, narrower than the lines between axes
  const w = async (g: string) => (await page.locator(`.vega-body svg g.${g} path.background`).first().boundingBox())!.width;
  expect(await w("concat_0_group")).toBeLessThan(await w("concat_1_group"));
  if (process.env.SHOT) await page.locator(".vega-body").first().screenshot({ path: process.env.SHOT });
  // a box dragged past an end of its axis keeps that end's nodes (bottom, then top), on a fresh chart
  const ends = async (a: number, b: number, which: string) => {
    await run(page, "plotParallel(degree, pagerank, betweenness)");
    await page.waitForTimeout(500);
    const before = await page.locator("#status").innerText();
    await drag(page, "concat_0_group", a, b);
    await expect.poll(() => page.locator("#status").innerText()).not.toBe(before);
    await expect(page.locator("#status")).toContainText("degree >=");
    await run(page, `print(all(n in sel for n in g.nodes if n.degree == ${which}(g.nodes.degree)))`);
    await expect(page.locator(".stdout").last()).toHaveText("True");
  };
  await ends(0.6, 1.1, "min");
  await ends(0.3, -0.1, "max");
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

test("plotUpset counts each combination of sets; its bars and dots link to the elements", async ({ page }) => {
  await boot(page);
  await run(page, "Node.fruit = []\nv1.fruit = ['plum', 'apple']\nv2.fruit = ['apple']\nv3.fruit = ['plum', 'kiwi']\n"
    + "v4.fruit = ['apple', 'plum']\nplotUpset(fruit)");
  const bars = page.locator(".vega-body").last().locator("svg .mark-rect path");
  await expect(bars.first()).toBeVisible({ timeout: 60_000 });
  expect(await lastError(page)).toBeNull();
  if (process.env.SHOT) await page.locator(".vega-body").last().screenshot({ path: process.env.SHOT });
  // the tallest bar (first): apple & plum, two nodes
  await bars.first().hover({ force: true });
  await expect.poll(() => hlCount(page)).toBe(2);
  await bars.first().click({ force: true });
  await run(page, "print(sorted(n.name for n in sel) == ['v1', 'v4'])");   // (a printed list of names shows as node links)
  await expect(page.locator(".stdout").last()).toHaveText("True");
  // right-click: the selection menu, for the combination's query
  await bars.first().click({ button: "right", force: true });
  await expect(page.locator("#menu .menu-head")).toContainText("apple & plum (2 nodes)");
});

test("the chart dock is as wide as you drag it, and stays so", async ({ page }) => {
  await boot(page);
  await run(page, "plotParallel(degree, pagerank, betweenness)");
  const dock = page.locator("#dock-right");
  await expect(dock).toBeVisible({ timeout: 60_000 });
  const w0 = (await dock.boundingBox())!.width;
  const edge = (await page.locator("#dock-right > .region-resize").boundingBox())!;
  await page.mouse.move(edge.x + 3, edge.y + 100);
  await page.mouse.down();
  await page.mouse.move(edge.x - 80, edge.y + 100, { steps: 4 });
  await page.mouse.move(edge.x - 150, edge.y + 100, { steps: 4 });
  await page.mouse.up();
  const w1 = (await dock.boundingBox())!.width;
  expect(w1).toBeGreaterThan(w0 + 100);
  await boot(page);                                                       // a fresh page in this browser
  await run(page, "plotParallel(degree, pagerank)");
  await expect(dock).toBeVisible({ timeout: 60_000 });
  expect(Math.abs((await dock.boundingBox())!.width - w1)).toBeLessThan(3);   // remembered
});

test("a chart panel's ⤓ saves the chart as SVG (styles inlined), PNG or PDF", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "plotHistogram(degree)");
  const panel = page.locator(".panel", { has: page.locator("svg.chart") }).last();
  const save = async (label: string) => {
    await panel.locator(".panel-export").click();
    const [dl] = await Promise.all([page.waitForEvent("download"), page.locator(".panel-export-menu button", { hasText: label }).click()]);
    return { name: dl.suggestedFilename(), body: await (await import("node:fs/promises")).readFile((await dl.path())!) };
  };
  const svg = await save("SVG");
  expect(svg.name).toMatch(/\.svg$/);
  const text = svg.body.toString();
  expect(text).toContain('xmlns="http://www.w3.org/2000/svg"');
  expect(text).toMatch(/style="fill:rgb/);                       // the page's CSS, written in
  const png = await save("PNG");
  expect(png.name).toMatch(/\.png$/);
  expect(png.body.subarray(1, 4).toString()).toBe("PNG");
  const pdf = await save("PDF");
  expect(pdf.body.subarray(0, 5).toString()).toBe("%PDF-");
  expect(pdf.body.toString("latin1")).not.toContain("/Subtype /Image");   // vector: shapes and text
  expect(pdf.body.toString("latin1")).toMatch(/\(179\) Tj/);              // the axis label as text
  // from code: chart.save / exportChart download the same way
  const [dl] = await Promise.all([page.waitForEvent("download"), run(page, 'plotHistogram(degree).save("deg.pdf")')]);
  expect(dl.suggestedFilename()).toBe("deg.pdf");
  expect(errors).toEqual([]);
});

const readDl = async (dl: import("@playwright/test").Download) => (await (await import("node:fs/promises")).readFile((await dl.path())!)).toString("latin1");

test("exportPDF without font access: Helvetica, and the status bar says why", async ({ page }) => {
  await boot(page);
  await run(page, 'labelFont("Georgia")\n(degree > 10).labelvisible = true');
  const [dl] = await Promise.all([page.waitForEvent("download"), run(page, 'exportPDF("g.pdf")')]);
  expect(await readDl(dl)).not.toContain("/FontFile");
  await expect(page.locator("#status")).toContainText('"Georgia" couldn\'t be read');
});

test("exportPDF with font access embeds the label font: the glyphs used, mapped back to the text", async ({ page, context }) => {
  await context.grantPermissions(["local-fonts"]);
  await boot(page);
  const family = await page.evaluate(async () => {
    const all: { family: string; style: string }[] = await (window as any).queryLocalFonts();
    const want = ["Georgia", "Arial", "DejaVu Sans", "Liberation Sans", "Verdana"];
    return want.find((w) => all.some((f) => f.family === w && /regular/i.test(f.style))) ?? null;
  });
  test.skip(!family, "no common font installed to embed");
  await run(page, `labelFont("${family}")\n(degree > 10).labelvisible = true`);
  const [dl] = await Promise.all([page.waitForEvent("download"), run(page, 'exportPDF("g.pdf")')]);
  const pdf = await readDl(dl);
  expect(pdf).toMatch(/\/FontFile[23] /);
  expect(pdf).toContain("/Identity-H");
  expect(pdf).toContain(`+${family!.replace(/ /g, "")}`);
  expect(pdf).toContain("/ToUnicode");
});

test("exportSVG/exportPDF frame everything drawn: hulls and labels past the outermost nodes", async ({ page }) => {
  await boot(page);
  await run(page, 'encircle(dept == "dept1", "hull")\nfor n in (degree >= 0):\n    n.label = "a rather long label " + n.name\n(degree >= 0).labelvisible = true');
  const [dl] = await Promise.all([page.waitForEvent("download"), run(page, 'exportSVG("g.svg")')]);
  const text = await readDl(dl);
  const fits = await page.evaluate((t) => {
    const d = document.createElement("div");
    d.innerHTML = t;
    document.body.append(d);
    const svg = d.querySelector("svg")!, vb = svg.viewBox.baseVal;
    svg.querySelector(":scope > rect")!.remove();
    const b = svg.getBBox();
    d.remove();
    return b.x >= vb.x && b.y >= vb.y && b.x + b.width <= vb.x + vb.width && b.y + b.height <= vb.y + vb.height;
  }, text);
  expect(fits).toBe(true);
});

test("charts save as Vega-Lite JSON that Vega-Lite compiles and draws, for every built-in kind", async ({ page }) => {
  test.setTimeout(120000);
  const errors = await boot(page);
  const vl = await import("vega-lite"), vega = await import("vega");
  const S = process.env.VL_SHOTS;                     // set to a folder to keep the drawn SVGs
  const cases: [string, string, RegExp][] = [
    ["plotHistogram(degree)", "hist", /<path|<rect/],
    ["plotSizesPie(dept)", "pie", /<path/],
    ["plotDistrib(degree)", "distrib", /<path|<rect/],
    ["plotScatter(degree, betweenness)", "scatter", /<path|<circle/],
    ["plotLine([[1, 2], [2, 4], [3, 3]], title='L')", "line", /<path/],
    ["colorize(dept)\nplotChord(dept)", "chord", /<path|<rect/],
    ["showMatrix(order=dept)", "matrix", /<path|<rect/],
    ["showDendrogram([[0, 1], [2, 3], [4, 5], [6, 7]], [v1, v2, v3, v4, v5])", "dendro", /<line|<path/],
  ];
  for (const [code, name, mark] of cases) {
    const [dl] = await Promise.all([page.waitForEvent("download"), run(page, `${code}\nexportChart(None, "${name}.json")`)]);
    expect(dl.suggestedFilename()).toBe(`${name}.json`);
    const spec = JSON.parse(await (await import("node:fs/promises")).readFile((await dl.path())!, "utf8"));
    expect(spec.$schema, name).toContain("vega-lite");
    const svg = await new vega.View(vega.parse(vl.compile(spec).spec), { renderer: "none" }).toSVG();
    expect(svg, name).toMatch(mark);
    if (S) await (await import("node:fs/promises")).writeFile(`${S}/vl-${name}.svg`, svg);
  }
  expect(errors).toEqual([]);
});

test("hover lines also join chart marks to the graph, both ways", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("guess.tethers", "1"));
  const errors = await boot(page);
  await run(page, 'colorize(dept)\nplotSizes(dept)');
  const S = process.env.VL_SHOTS;
  // hovering a bar: a line to each of its nodes
  const bar = page.locator(".panel svg.chart .mark").nth(3);
  await bar.hover();
  const size = await page.evaluate(() => document.querySelectorAll("svg.tethers path").length);
  expect(size).toBeGreaterThan(1);
  if (S) await page.screenshot({ path: `${S}/tether-bar.png` });
  await page.mouse.move(5, 500);
  await expect(page.locator("svg.tethers path")).toHaveCount(0);
  // pointing at a node: a line from the bar that holds it
  const id = await page.evaluate(() => [...(window as any).__guess.renderer.nodes.keys()][0]);
  await page.evaluate((id) => (window as any).__guess.renderer.events.hover({ kind: "n", id }, 0, 0), id);
  await expect(page.locator("svg.tethers path")).toHaveCount(1);
  if (S) await page.screenshot({ path: `${S}/tether-node.png` });
  expect(errors).toEqual([]);
});

test("exports take legends= : beside the graph, never over it, or inside its corner", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "colorize(dept)\nlegendFor(dept)\ncolorBy(degree, red, blue)\nlegendFor(degree)");
  const S = process.env.SHOT;                          // a folder: keep the exports to look at
  const save = async (dl: import("@playwright/test").Download, name: string) => { if (S) await dl.saveAs(`${S}/${name}`); };
  // SVG: the frame grows to the right; the legends' text is real SVG text, right of the graph
  const svgOf = async (code: string, name: string) => {
    const [dl] = await Promise.all([page.waitForEvent("download"), run(page, code)]);
    await save(dl, name);
    return readDl(dl);
  };
  const plain = await svgOf('exportSVG("g.svg")', "plain.svg");
  const right = await svgOf('exportSVG("g.svg", legends="right")', "right.svg");
  const geo = await page.evaluate(([a, b]) => {
    const vb = (t: string) => {
      const d = document.createElement("div");
      d.innerHTML = t;
      document.body.append(d);
      const svg = d.querySelector("svg")!;
      const g = svg.querySelector("g.legends") as SVGGElement | null;
      const r = { w: svg.viewBox.baseVal.width, h: svg.viewBox.baseVal.height, x: svg.viewBox.baseVal.x,
                  texts: [...svg.querySelectorAll("g.legends text")].map((t) => t.textContent),
                  legendX: g ? g.getBBox().x + (g.transform.baseVal.consolidate()?.matrix.e ?? 0) : null };
      d.remove();
      return r;
    };
    return [vb(a), vb(b)];
  }, [plain, right]);
  expect(geo[0].texts).toEqual([]);
  expect(geo[1].w).toBeGreaterThan(geo[0].w);
  expect(geo[1].texts).toContain("dept1");
  expect(geo[1].legendX!).toBeGreaterThanOrEqual(geo[0].x + geo[0].w);
  // PNG: a row of legends below makes the image taller than the view
  const [png] = await Promise.all([page.waitForEvent("download"), run(page, 'exportPNG("g.png", legends="bottom")')]);
  await save(png, "bottom.png");
  const size = await page.evaluate(async (b64) => {
    const img = new Image();
    img.src = `data:image/png;base64,${b64}`;
    await img.decode();
    const c = document.querySelector("#graph canvas") as HTMLCanvasElement;
    return { h: img.height, view: c.height };
  }, Buffer.from(await readDl(png), "latin1").toString("base64"));
  expect(size.h).toBeGreaterThan(size.view);
  // PDF and inside: no errors
  const [pdf] = await Promise.all([page.waitForEvent("download"), run(page, 'exportPDF("g.pdf", legends="left")')]);
  await save(pdf, "left.pdf");
  expect((await readDl(pdf)).startsWith("%PDF")).toBe(true);
  const [ins] = await Promise.all([page.waitForEvent("download"), run(page, 'exportPNG("g.png", legends="inside")')]);
  await save(ins, "inside.png");
  await run(page, 'exportPNG("g.png", legends="under")');
  expect(await lastError(page)).toContain('legends is "right", "left", "top", "bottom", "inside" or None');
  expect(errors).toEqual([]);
});

test("figure() sizes the whole graph for print; Print… and File → Export → Figure… use it", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "colorize(dept)\nlegendFor(dept)");
  const S = process.env.SHOT;
  const dlOf = async (code: string) => {
    const [dl] = await Promise.all([page.waitForEvent("download"), run(page, code)]);
    if (S) await dl.saveAs(`${S}/${dl.suggestedFilename()}`);
    return readDl(dl);
  };
  // SVG: 3 inches = 216 pt wide; the legends' text comes out at 8 pt
  const svg = await dlOf('figure("f.svg", width=3, legends="right")');
  const m = await page.evaluate((t) => {
    const d = document.createElement("div");
    d.innerHTML = t;
    const s = d.querySelector("svg")!;
    const scale = Number(s.querySelector("g.legends > g")!.getAttribute("transform")!.match(/scale\(([\d.e-]+)\)/)![1]);
    return { width: s.getAttribute("width"), vbw: Number(s.getAttribute("viewBox")!.split(" ")[2]), scale };
  }, svg);
  expect(m.width).toBe("216pt");
  expect(12 * m.scale * (216 / m.vbw)).toBeCloseTo(8, 0);
  // PDF: 8.5 cm wide page
  const pdf = await dlOf('figure("f.pdf", width=8.5, units="cm", legends="bottom")');
  const box = pdf.match(/\/MediaBox \[0 0 ([\d.]+) ([\d.]+)\]/)!;
  expect(Number(box[1])).toBeCloseTo((8.5 / 2.54) * 72, 0);
  // PNG: 2 inches at 100 dpi is 200 pixels; a transparent background stays transparent
  const png = await dlOf('figure("f.png", width=2, dpi=100, background="none")');
  const px = await page.evaluate(async (b64) => {
    const img = new Image();
    img.src = `data:image/png;base64,${b64}`;
    await img.decode();
    const c = document.createElement("canvas");
    c.width = img.width; c.height = img.height;
    const g = c.getContext("2d")!;
    g.drawImage(img, 0, 0);
    return { w: img.width, alpha: g.getImageData(0, 0, 1, 1).data[3] };
  }, Buffer.from(png, "latin1").toString("base64"));
  expect(px).toEqual({ w: 200, alpha: 0 });
  await run(page, 'figure("f.gif")');
  expect(await lastError(page)).toContain("ends in .pdf, .svg, .png or .jpg");
  // Print: ⌘P runs printFigure(), which prints the graph and its legends, not the page
  await page.locator("#graph canvas").click({ position: { x: 5, y: 5 } });
  await page.keyboard.press("ControlOrMeta+p");
  await expect(page.locator(".cell").last()).toContainText("printFigure()");
  await expect.poll(() => page.evaluate(() => (window as any).__guess.lastPrint() as string)).toContain("dept1");
  // the dialog writes the command and runs it
  await page.evaluate(() => (document.getElementById("export-figure") as HTMLButtonElement).click());
  const dlg = page.locator("dialog.figure-dialog");
  await dlg.locator("select[name=format]").selectOption("png");
  await dlg.locator("input[name=width]").fill("3");
  await dlg.locator("select[name=legends]").selectOption("bottom");
  await expect(dlg.locator(".figure-code")).toHaveText('figure("figure.png", width=3, legends="bottom")');
  await expect(dlg.locator("input[name=fontsize]")).toBeEnabled();
  const [dl] = await Promise.all([page.waitForEvent("download"), dlg.getByRole("button", { name: "Export" }).click()]);
  expect(dl.suggestedFilename()).toBe("figure.png");
  await expect(page.locator(".cell").last()).toContainText('figure("figure.png", width=3, legends="bottom")');
  expect(errors).toEqual([]);
});

test("a figure's labels take the ink for its background, and the display keeps its own", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "g.nodes.labelvisible = true\nsetDisplayBackground(white)");
  const fills = (bg?: number) => page.evaluate((bg) => {
    const svg = (window as any).__guess.renderer.exportSVG(bg) as string;
    return [...new Set([...svg.matchAll(/<text[^>]*fill="([^"]+)"/g)].map((m) => m[1]))];
  }, bg);
  const onWhite = await fills();
  const onBlack = await fills(0x000000);
  expect(onWhite).toContain("#222222");
  expect(onBlack).toContain("#e6e5e1");
  expect(onBlack).not.toContain("#222222");
  expect(await fills()).toEqual(onWhite);            // the display's own export is unchanged afterwards
  expect(errors).toEqual([]);
});

test("an image export named .zip downloads as a zip holding the image", async ({ page }) => {
  await boot(page);
  const { readFileSync } = await import("node:fs");
  const { inflateRawSync } = await import("node:zlib");
  // the first file in a zip: its name and its bytes (deflated or stored)
  const first = (buf: Buffer) => {
    expect(buf.readUInt32LE(0)).toBe(0x04034b50);
    const method = buf.readUInt16LE(8), size = buf.readUInt32LE(18), n = buf.readUInt16LE(26), extra = buf.readUInt16LE(28);
    const body = buf.subarray(30 + n + extra, 30 + n + extra + size);
    return { name: buf.toString("utf8", 30, 30 + n), data: method === 8 ? inflateRawSync(body) : body };
  };
  for (const [cmd, name, inner, head] of [
    ['exportSVG("g.zip")', "g.zip", "g.svg", "<"],
    ['exportPNG("p.png.zip")', "p.png.zip", "p.png", "\x89PNG"],
    ['figure("f.pdf.zip")', "f.pdf.zip", "f.pdf", "%PDF"],
    ['exportGEXF("x.zip")', "x.zip", "x.gexf", "<?xml"],
  ] as const) {
    const [dl] = await Promise.all([page.waitForEvent("download"), run(page, cmd)]);
    expect(dl.suggestedFilename()).toBe(name);
    const f = first(readFileSync(await dl.path()));
    expect(f.name).toBe(inner);
    expect(f.data.toString("latin1").startsWith(head)).toBe(true);
  }
});

test("plotSpells draws a bar per spell with no key; pointing at one highlights its edge", async ({ page }) => {
  await boot(page);
  await run(page, "e1 = g.edges[0]\naddRange(e1, (1, 3)); addRange(e1, (5, 8)); addRange(g.edges[1], (2, 6))\nplotSpells()");
  const panel = page.locator(".panel", { has: page.locator("header", { hasText: "Spell timeline" }) });
  const hits = panel.locator("polyline.line-hit");
  await expect(hits).toHaveCount(3);
  await expect(panel.locator("rect[width='8'][height='3']")).toHaveCount(0);     // no series key
  await hits.first().dispatchEvent("mouseenter");
  await expect.poll(() => page.evaluate(() => (window as any).__guess.renderer.hl.edges.size)).toBe(1);
  expect(await lastError(page)).toBeNull();
});
