// Figures for the manual (docs/manual/MANUAL.md). Each figure is taken in a
// fresh browser on the sample graph and saved as docs/manual/img/<name>.png.
// Re-run after UI changes:
//
//   cd web && npm run manual-shots            # all
//   npm run manual-shots -- interface hive    # just these
import { execFileSync, spawn } from "node:child_process";
import { mkdirSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "@playwright/test";

const here = dirname(fileURLToPath(import.meta.url));
const web = resolve(here, "..");
const outDir = resolve(web, "..", "docs", "manual", "img");
const tmp = join(here, "out", "manual-shots");
mkdirSync(outDir, { recursive: true });
mkdirSync(tmp, { recursive: true });
const PORT = 5323, W = 1280, H = 800;
const only = process.argv.slice(2);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

let page;

async function run(code, settle = 900) {
  const cells = page.locator(".cell");
  const n = await cells.count();
  await page.locator(".console-in .cm-content").click();
  await page.keyboard.press("ControlOrMeta+a");
  await page.locator(".console-in .cm-content").fill(code);
  await page.keyboard.press("Shift+Enter");
  await cells.nth(n).waitFor();
  await page.waitForFunction((n) => !document.querySelectorAll(".cell")[n]?.classList.contains("running"), n, { timeout: 120000 });
  await sleep(settle); // camera tweens, animations
}

function save(png, name, width) {
  execFileSync("ffmpeg", ["-v", "error", "-y", "-i", png, "-vf", `scale='min(${width},iw)':-1`, join(outDir, `${name}.png`)]);
  console.log(`  ${name}.png`);
}

/** The whole window. */
async function shotWindow(name) {
  const png = join(tmp, `${name}.png`);
  await page.screenshot({ path: png });
  save(png, name, 1600);
}

/** The graph area only. */
async function shotGraph(name) {
  const b = await page.locator("#graph").boundingBox();
  const png = join(tmp, `${name}.png`);
  await page.screenshot({ path: png, clip: b });
  save(png, name, 1200);
}

/** One element (with a little padding). */
async function shotEl(name, selector, pad = 6) {
  const b = await page.locator(selector).first().boundingBox();
  const png = join(tmp, `${name}.png`);
  await page.screenshot({ path: png, clip: { x: Math.max(0, b.x - pad), y: Math.max(0, b.y - pad), width: Math.min(W, b.width + 2 * pad), height: Math.min(H, b.height + 2 * pad) } });
  save(png, name, 1200);
}

/** The graph canvas cropped to what's drawn (plus a margin), as a PNG data URL. */
async function tight(pad = 40) {
  await page.mouse.move(5, 5);  // no hover highlight
  await sleep(300);
  // the console's collapse button sits over the canvas's right edge
  const png = (await page.locator("#graph canvas").first().screenshot({ style: "#console-collapse { visibility: hidden }" })).toString("base64");
  return page.evaluate(async ({ png, pad }) => {
    const img = new Image();
    img.src = "data:image/png;base64," + png;
    await img.decode();
    const c = document.createElement("canvas");
    c.width = img.width; c.height = img.height;
    const g = c.getContext("2d");
    g.drawImage(img, 0, 0);
    const d = g.getImageData(0, 0, c.width, c.height).data;
    const bg = [d[0], d[1], d[2]];
    let x0 = c.width, y0 = c.height, x1 = 0, y1 = 0;
    for (let y = 0; y < c.height; y++) for (let x = 0; x < c.width; x++) {
      const i = (y * c.width + x) * 4;
      if (Math.abs(d[i] - bg[0]) + Math.abs(d[i + 1] - bg[1]) + Math.abs(d[i + 2] - bg[2]) > 30) {
        if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
      }
    }
    x0 = Math.max(0, x0 - pad); y0 = Math.max(0, y0 - pad);
    x1 = Math.min(c.width, x1 + pad); y1 = Math.min(c.height, y1 + pad);
    const o = document.createElement("canvas");
    o.width = x1 - x0; o.height = y1 - y0;
    o.getContext("2d").drawImage(c, x0, y0, o.width, o.height, 0, 0, o.width, o.height);
    return o.toDataURL("image/png");
  }, { png, pad });
}

function saveData(dataUrl, name, width) {
  const png = join(tmp, `${name}.png`);
  writeFileSync(png, Buffer.from(dataUrl.split(",")[1], "base64"));
  save(png, name, width);
}

/** Several tight shots in a grid, each with a caption underneath. */
async function grid(parts, cols) {
  return page.evaluate(async ({ parts, cols }) => {
    const imgs = await Promise.all(parts.map(async ([, u]) => { const i = new Image(); i.src = u; await i.decode(); return i; }));
    const cap = 56, gap = 40;
    const cw = Math.max(...imgs.map((i) => i.width)), ch = Math.max(...imgs.map((i) => i.height)) + cap;
    const rows = Math.ceil(imgs.length / cols);
    const W = cols * cw + gap * (cols - 1), H = rows * ch + gap * (rows - 1);
    const c = document.createElement("canvas");
    c.width = W; c.height = H;
    const g = c.getContext("2d");
    const probe = document.createElement("canvas").getContext("2d");
    probe.drawImage(imgs[0], 0, 0);
    const p = probe.getImageData(1, 1, 1, 1).data;
    g.fillStyle = `rgb(${p[0]},${p[1]},${p[2]})`;
    g.fillRect(0, 0, W, H);
    g.font = "28px ui-monospace, Menlo, monospace";
    g.fillStyle = getComputedStyle(document.body).color;
    g.textAlign = "center";
    imgs.forEach((i, k) => {
      const x = (k % cols) * (cw + gap), y = Math.floor(k / cols) * (ch + gap);
      g.drawImage(i, x + (cw - i.width) / 2, y);
      g.fillText(parts[k][0], x + cw / 2, y + ch - 16);
    });
    return c.toDataURL("image/png");
  }, { parts, cols });
}

/** Zoom out a step, so labels past the outermost nodes stay on the canvas. */
async function zoomOut(dy = 40) {
  const b = await page.locator("#graph").boundingBox();
  await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2);
  await page.mouse.wheel(0, dy);
  await sleep(500);
}

const CLEAR = "remove(g.nodes)";
const GIANT = "gc = giantComponent()\nremove([n for n in g.nodes if n not in gc])";

/** Wait until the graph stops changing (layouts keep moving after their command returns). */
async function settle(maxMs = 60000) {
  const canvas = page.locator("#graph canvas").first();
  await sleep(1500);                     // animated layouts start a moment after their command
  let prev = await canvas.screenshot(), same = 0;
  const t0 = Date.now();
  while (Date.now() - t0 < maxMs && same < 2) {
    await sleep(700);
    const cur = await canvas.screenshot();
    same = Buffer.compare(prev, cur) === 0 ? same + 1 : 0;
    prev = cur;
  }
}


const click = (sel) => page.evaluate((sel) => document.querySelector(sel).click(), sel);

const SHOTS = {
  editmode: async () => {
    await run([
      "makeGeometricRandom(14, 0.45, seed=3)",
      "totaldegree >> color",
      "g.nodes.labelvisible = true",
      "springLayout(); center()",
    ].join("\n"), 1500);
    await page.locator("#edit-mode").click();
    await page.locator("#edit-props").click();
    await sleep(900);
    // two nodes made a cluster (Ctrl/Cmd+G), then one of them selected for Properties
    const ids = await page.evaluate(() => [...window.__guess.renderer.nodes.values()].filter((n) => ["nd0", "nd1", "nd3"].includes(n.name)).map((n) => n.i));
    await page.evaluate((ids) => { const r = window.__guess.renderer; r.setSelection(ids); r.events.selected(ids); }, ids);
    await sleep(500);
    await page.keyboard.press("ControlOrMeta+g");
    await sleep(900);
    await page.evaluate((ids) => { const r = window.__guess.renderer; r.setSelection([ids[0]]); r.events.selected([ids[0]]); }, ids);
    await sleep(900);
    await shotWindow("editmode");
  },
  toolbar: async () => {
    // the icons from the first tool group to Stop
    const r = await page.evaluate(() => {
      const a = document.querySelector("header .toolgroup").getBoundingClientRect(), b = document.querySelector("#stop").getBoundingClientRect();
      return { x: a.left - 6, y: Math.min(a.top, b.top) - 6, width: b.right - a.left + 12, height: Math.max(a.height, b.height) + 12 };
    });
    const png = join(tmp, "toolbar.png");
    await page.screenshot({ path: png, clip: r });
    save(png, "toolbar", 1200);
  },
  editbar: async () => {
    await page.locator("#edit-mode").click();
    await sleep(600);
    await shotEl("editbar", "#edit-tools", 8);
  },
  stamps: async () => {
    await page.evaluate(() => localStorage.setItem("guess.stamps", JSON.stringify([
      { kind: "n", look: { color: ["#e8384f", "VARCHAR"], style: [12, "INTEGER"], width: [20, "DOUBLE"], height: [20, "DOUBLE"], strokecolor: ["#5a1520", "VARCHAR"], strokewidth: [2, "DOUBLE"] } },
      { kind: "n", look: { color: ["#2c7fb8", "VARCHAR"], style: [2, "INTEGER"], width: [8, "DOUBLE"], height: [8, "DOUBLE"] } },
      { kind: "n", look: { color: ["#f5a623", "VARCHAR"], style: [3, "INTEGER"], width: [30, "DOUBLE"], height: [16, "DOUBLE"] } },
      { kind: "e", look: { color: ["#2c7fb8", "VARCHAR"], width: [4, "DOUBLE"], linestyle: ["solid", "VARCHAR"], arrowhead: ["none", "VARCHAR"] } },
      { kind: "e", look: { color: ["#e8384f", "VARCHAR"], width: [2, "DOUBLE"], linestyle: ["dashed", "VARCHAR"], arrowhead: ["triangle", "VARCHAR"] } },
    ])));
    await page.reload();
    await page.locator(".console-out").getByText(/loaded 402/).first().waitFor({ timeout: 120000 });
    await page.locator("#edit-mode").click();
    await page.locator("#edit-props").click();
    await sleep(900);
    const r = await page.evaluate(() => {
      const hs = [...document.querySelectorAll("#side-props .pp-group")].filter((h) => h.textContent.startsWith("Stamps"));
      const rows = [...document.querySelectorAll("#side-props .pp-stamps")];
      const a = hs[0].getBoundingClientRect(), b = rows[rows.length - 1].getBoundingClientRect(), side = document.querySelector("#side-props").getBoundingClientRect();
      return { x: side.left, y: a.top - 8, width: side.width, height: b.bottom - a.top + 16 };
    });
    const png = join(tmp, "stamps.png");
    await page.screenshot({ path: png, clip: r });
    save(png, "stamps", 600);
  },
  similar: async () => {
    await page.locator("#edit-mode").click();
    await sleep(600);
    await page.evaluate(() => { const r = window.__guess.renderer; const n = [...r.nodes.values()].find((m) => m.name === "v1"); r.setSelection([n.i]); r.events.selected([n.i]); });
    await page.mouse.move(700, 60);
    await page.keyboard.press("s");
    await page.locator(".similar-dialog").waitFor();
    await sleep(400);
    await shotEl("similar", ".similar-dialog", 4);
  },
  edgekinds: async () => {
    await page.locator("#edit-mode").click();
    await sleep(600);
    await page.locator('#edit-tools [data-tool="addedge"]').click({ button: "right" });
    await sleep(400);
    const r = await page.evaluate(() => {
      const a = document.querySelector('#edit-tools [data-tool="addedge"]').getBoundingClientRect(), f = document.querySelector("#edit-tools .tool-flyout").getBoundingClientRect();
      return { x: a.left - 8, y: Math.min(a.top, f.top) - 8, width: f.right - a.left + 16, height: Math.max(a.bottom, f.bottom) - Math.min(a.top, f.top) + 16 };
    });
    const png = join(tmp, "edgekinds.png");
    await page.screenshot({ path: png, clip: r });
    save(png, "edgekinds", 700);
  },
  reconnect: async () => {
    await run("remove(g.nodes); addNode('a', x=0, y=0); addNode('b', x=240, y=0); addNode('c', x=200, y=170)\naddEdge(a, b); g.nodes.labelvisible = true; g.nodes.width = 22; g.nodes.height = 22; center()", 1200);
    await page.locator("#edit-mode").click();
    await sleep(900);
    const pt = (name) => page.evaluate((name) => {
      const r = window.__guess.renderer, n = [...r.nodes.values()].find((m) => m.name === name), c = r.app.canvas.getBoundingClientRect(), v = r.getView();
      return [c.left + c.width / 2 + (n.x + n.w / 2 - v[0]) * v[2], c.top + c.height / 2 + (n.y + n.h / 2 - v[1]) * v[2]];
    }, name);
    const [ax, ay] = await pt("a"), [bx, by] = await pt("b"), [cx, cy] = await pt("c");
    await page.mouse.move(ax + (bx - ax) * 0.8, ay + (by - ay) * 0.8);
    await page.mouse.down();
    await page.mouse.move((bx + cx) / 2, (by + cy) / 2, { steps: 5 });
    await page.mouse.move(cx - 6, cy - 4, { steps: 5 });
    await sleep(300);
    const g = await page.locator("#graph").boundingBox();
    const png = join(tmp, "reconnect.png");
    const x0 = Math.min(ax, cx) - 80, y0 = Math.min(ay, cy) - 80;
    await page.screenshot({ path: png, clip: { x: Math.max(g.x, x0), y: Math.max(g.y, y0), width: Math.max(bx, cx) - x0 + 160, height: Math.max(ay, cy) - y0 + 120 } });
    await page.mouse.up();
    save(png, "reconnect", 800);
  },
  interface: async () => {
    await run("v1", 400);
    await shotWindow("interface");
  },
  "tutorial-depts": async () => {
    await run([
      "g.nodes.visible = 0",
      "dept4 = (dept == 'dept4')",
      "dept9 = (dept == 'dept9')",
      "(dept4, dept9).visible = 1",
      "(dept4 - dept9).color = red",
      "(dept9 - dept9).color = blue",
      "center()",
    ].join("\n"), 1200);
    await shotWindow("tutorial-depts");
  },
  "tutorial-legend": async () => {
    await run([
      "dept >> color",
      "deptg = groupBy(dept)",
      "xy = Legend()",
      "for d in deptg: xy.add(d[0], d[0].dept)",
    ].join("\n"), 1200);
    await shotWindow("tutorial-legend");
  },
  menus: async () => {
    await page.locator(".menu-title", { hasText: "Layout" }).click();
    await sleep(300);
    const b = await page.locator(".menu-root", { has: page.locator(".menu-title", { hasText: "Layout" }) }).locator(".menu-pop").boundingBox();
    const png = join(tmp, "menus.png");
    await page.screenshot({ path: png, clip: { x: 0, y: 0, width: Math.min(W, b.x + b.width + 40), height: Math.min(H, b.y + b.height + 12) } });
    save(png, "menus", 1000);
  },
  queries: async () => {
    await run("(freq > 100).color = red\n(freq > 100).width = 5\n(freq > 100).nodes.labelvisible = true\ncenter((freq > 100).nodes)", 1200);
    await shotGraph("queries");
  },
  table: async () => {
    await run("table(dept == 'dept3')", 800);
    await shotWindow("table");
  },
  fa2: async () => {
    await run("louvainClusters()\ncolorize(louvain_class)\nsizeBy(pagerank, 6, 40)\nforceAtlas2Layout(linLog=true, preventOverlap=true)\ncenter()", 1500);
    await shotGraph("fa2");
  },
  hive: async () => {
    await run("hiveLayout(dept, totaldegree)\ncolorize(dept)\ncenter()", 1500);
    await shotGraph("hive");
  },
  "color-by": async () => {
    await run("betweenness >> color(yellow, red)\nsizeBy(betweenness, 5, 40, 'log')\nGradientLegend(yellow, red, betweenness.min, betweenness.max)\ncenter()", 1200);
    await shotGraph("color-by");
  },
  hulls: async () => {
    await run([
      "dept >> color",
      "for d in ('dept4', 'dept6', 'dept9'):",
      "    grp = dept == d",
      "    encircle(grp, \"hull\", averageColor(grp[0].color, white))",
      "center()",
    ].join("\n"), 1200);
    await shotGraph("hulls");
  },
  chart: async () => {
    await run("dept >> color\nplotSizesPie(dept)", 1200);
    await shotWindow("chart");
  },
  parallel: async () => {
    await run("dept >> color\nplotParallel(degree, pagerank, betweenness)", 2500);
    // a box on the degree axis (its upper part): those lines keep their color and the nodes are selected
    const axis = (await page.locator(".vega-body").last().locator("svg g.concat_0_group path.background").first().boundingBox());
    const x = axis.x + axis.width / 2;
    await page.mouse.move(x, axis.y + axis.height * 0.05);
    await page.mouse.down();
    await page.mouse.move(x, axis.y + axis.height * 0.3, { steps: 5 });
    await page.mouse.move(x, axis.y + axis.height * 0.55, { steps: 5 });
    await page.mouse.up();
    await sleep(1500);
    await page.mouse.move(5, 5);
    await shotWindow("parallel");
  },
  upset: async () => {
    await run([
      "Node.fruit = []",
      "import random",
      "random.seed(3)",
      "for n in g.nodes:",
      "    n.fruit = [f for f, p in (('apple', 0.5), ('banana', 0.35), ('cherry', 0.25), ('plum', 0.15)) if random.random() < p]",
      "plotUpset(fruit, max=10)",
    ].join("\n"), 1500);
    // widen the dock by its edge, as you would for a wide chart
    const edge = await page.locator("#dock-right > .region-resize").boundingBox();
    await page.mouse.move(edge.x + 3, edge.y + 200);
    await page.mouse.down();
    await page.mouse.move(edge.x - 120, edge.y + 200, { steps: 5 });
    await page.mouse.move(edge.x - 200, edge.y + 200, { steps: 5 });
    await page.mouse.up();
    await sleep(1000);
    const panel = page.locator(".vega-body").last().locator("xpath=..");
    const b = await panel.boundingBox();
    const png = join(tmp, "upset.png");
    await page.screenshot({ path: png, clip: { x: b.x, y: b.y, width: b.width, height: b.height } });
    save(png, "upset", 900);
  },
  slider: async () => {
    await run([
      "lab = Label('')",
      "def hideshow(val):",
      "    g.edges.visible = true",
      "    (freq < val).visible = false",
      "    lab.text = '%d edges visible' % len(Edge.visible == true)",
      "s = Slider(freq.min, freq.max, value=100, label='Minimum frequency', onChange=hideshow)",
      "ui.dock(Panel('Threshold', s, lab))",
      "hideshow(100)",
    ].join("\n"), 1000);
    await shotWindow("slider");
  },
  help: async () => {
    await click("#btn-help");
    await sleep(500);
    await page.locator(".help-search").fill("color");
    await sleep(500);
    await shotWindow("help");
  },
  palette: async () => {
    await click("#search");
    await sleep(400);
    await page.keyboard.type("lay");
    await sleep(600);
    await shotWindow("palette");
  },
  style: async () => {
    await click("#btn-style");
    await sleep(700);
    await shotWindow("style");
  },
  filter: async () => {
    await click("#btn-filter");
    await sleep(700);
    await shotWindow("filter");
  },
  timeline: async () => {
    await run("addNodeField('year', INTEGER, 0)\nfor n in g.nodes: n.year = 1990 + int(n.name[1:]) % 20\nshowTime(1995, 'year', 5)", 1000);
    await shotWindow("timeline");
  },
  // option figures: every value of a field, side by side
  nodeshapes: async () => {
    await run([CLEAR,
      "items = [(1,'1 rectangle'),(2,'2 ellipse'),(3,'3 rounded rectangle'),(11,'11 triangle'),(12,'12 diamond'),",
      "         (13,'13 hexagon'),(14,'14 octagon'),(polygon(5),'polygon(5)'),(polygon(7),'polygon(7)'),(polygon(9),'polygon(9)')]",
      "for i, (st, txt) in enumerate(items):",
      "    n = addNode('s%d' % i, x=(i % 5) * 140, y=(i // 5) * 110, width=44, height=44, style=st)",
      "    n.label = txt; n.labelpos = 'below'; n.labelvisible = true",
      "for i, st in enumerate([4, 5, 6]):",
      "    n = addNode('in%d' % i, x=i * 210 + 70, y=240, width=150, height=46, style=st)",
      "    n.label = 'style %d: label inside' % st; n.labelvisible = true",
      "center()"].join("\n"), 1000);
    saveData(await tight(), "nodeshapes", 1400);
  },
  labelpos: async () => {
    await run([CLEAR,
      "for i, p in enumerate(['right', 'left', 'above', 'below', 'inside', 'outside']):",
      "    n = addNode('p' + p, x=(i % 3) * 200, y=(i // 3) * 120, width=22, height=22)",
      "    if p == 'inside': n.width = 80; n.height = 34",
      "    n.label = p; n.labelpos = p; n.labelvisible = true",
      "center()"].join("\n"), 1000);
    await zoomOut(150);
    saveData(await tight(), "labelpos", 900);
  },
  edgestyles: async () => {
    await run([CLEAR,
      "styles = ['solid','dashed','dotted','taper','wave','double','fuzzy','gradient','flow']",
      "heads = ['triangle','swept','open','diamond','circle','tee','none']",
      "for i, st in enumerate(styles):",
      "    a = addNode('L' + st, x=0, y=i * 40, color='green', label=st, labelpos='left', labelvisible=true)",
      "    b = addNode('R' + st, x=260, y=i * 40, color='orange')",
      "    e = addDirectedEdge(a, b, width=3, color='blue'); e.linestyle = st",
      "for i, h in enumerate(heads):",
      "    a = addNode('A' + h, x=420, y=i * 50)",
      "    b = addNode('B' + h, x=640, y=i * 50, label=h, labelvisible=true)",
      "    e = addDirectedEdge(a, b, width=2.5, color='gray'); e.arrowhead = h",
      "center()"].join("\n"), 1000);
    await zoomOut();
    saveData(await tight(), "edgestyles", 1400);
  },
  edgecolormodes: async () => {
    await run([CLEAR,
      "a = addNode('a', x=0, y=0, color='red', width=18, height=18)",
      "b = addNode('b', x=220, y=0, color='blue', width=18, height=18)",
      "c = addNode('c', x=110, y=90, color='green', width=18, height=18)",
      "for u, v in [(a, b), (b, c), (c, a)]:",
      "    addDirectedEdge(u, v, width=4, color='gray')",
      "center()"].join("\n"), 1000);
    const parts = [];
    for (const m of ["original", "source", "target", "mixed"]) {
      await run(`setEdgeColorMode('${m}')`, 600);
      parts.push([`setEdgeColorMode("${m}")`, await tight(30)]);
    }
    saveData(await grid(parts, 2), "edgecolormodes", 1200);
  },
  enclosures: async () => {
    await run([CLEAR,
      "import random",
      "random.seed(4)",
      "for k, kind in enumerate(['hull', 'box', 'ellipse']):",
      "    ns = [addNode('%s%d' % (kind, i), x=k * 260 + random.uniform(0, 140), y=random.uniform(0, 110), width=14, height=14) for i in range(6)]",
      "    encircle(ns, kind)",
      "    ns[0].label = 'shape=\"%s\"' % kind; ns[0].labelpos = 'outside'; ns[0].labelvisible = true",
      "center()"].join("\n"), 1000);
    await zoomOut(150);
    saveData(await tight(), "enclosures", 1200);
  },
  layouts: async () => {
    await run(`${GIANT}\ncolorize(dept)\ng.edges.width = 0.6\ng.nodes.width = 9\ng.nodes.height = 9`, 500);
    const parts = [];
    for (const cmd of ["forceAtlas2Layout()", "gemLayout()", "kkLayout()",
                       "mdsLayout()", "circleLayout(dept)", "radialLayout(v1)",
                       "concentricLayout(totaldegree)", "multipartiteLayout(dept)", "dualCircleLayout(20)"]) {
      await run(cmd, 500);
      await settle();
      await run("center()", 900);
      await settle();
      parts.push([cmd, await tight(20)]);
    }
    saveData(await grid(parts, 3), "layouts", 1400);
  },
  bundling: async () => {
    await run(`${GIANT}\ncolorize(dept)\nsetEdgeColorMode('source')\ng.edges.width = 0.8`, 500);
    await settle();
    await run("center()", 900);
    const parts = [["no bundling", await tight(20)]];
    for (const cmd of ["bundleEdges()", 'bundleEdges(method="fdeb")', "bundleEdges(dept)"]) {
      await run(`removeBundles()\n${cmd}`, 500);
      await settle();
      parts.push([cmd, await tight(20)]);
    }
    saveData(await grid(parts, 2), "bundling", 1200);
  },
  multiedges: async () => {
    // three pairs with 4, 3 and 2 edges (work red, home blue) and three self-loops
    await run([CLEAR, "Edge.kind = ''", "Edge.when = ''",
      "a = addNode('a', x=0, y=0, width=22, height=22)",
      "b = addNode('b', x=320, y=0, width=22, height=22)",
      "c = addNode('c', x=160, y=240, width=22, height=22)",
      "day = 1",
      "for s, t, ks in [(a, b, 'wwhh'), (a, c, 'whw'), (b, c, 'hw')]:",
      "    for k in ks:",
      "        addEdge(s, t, kind={'w': 'work', 'h': 'home'}[k], color={'w': red, 'h': blue}[k], width=3, when='2021-03-%02d' % day)",
      "        day += 1",
      "for i in range(3):",
      "    addEdge(c, c, color=gray, width=2)",
      "center()"].join("\n"), 1000);
    await zoomOut(150);
    const parts = [];
    for (const cmd of ["multiEdges()", 'multiEdges("lanes", order=kind)', 'multiEdges("merge")',
                       'multiEdges("stripes", order=kind)', 'multiEdges("badge")', 'multiEdges("ticks", at=when)']) {
      await run(cmd, 700);
      parts.push([cmd, await tight(30)]);
    }
    saveData(await grid(parts, 3), "multiedges", 1400);
  },
  colorscales: async () => {
    // nodes in a grid, ordered by pagerank: how much of the range each scale colors
    await run([GIANT, "g.edges.visible = false",
      "ns = sorted(g.nodes, key=lambda n: n.pagerank)",
      "for i, n in enumerate(ns):",
      "    n.x = (i % 23) * 20; n.y = (i // 23) * 20; n.width = 15; n.height = 15",
      "center()"].join("\n"), 1200);
    const parts = [];
    for (const sc of ["linear", "log", "sqrt", "rank"]) {
      const cmd = `colorBy(pagerank, yellow, red, '${sc}')`;
      await run(cmd, 800);
      parts.push([cmd, await tight(20)]);
    }
    saveData(await grid(parts, 2), "colorscales", 1200);
  },
  legends: async () => {
    await run([
      "Node.role = ''",
      "Node.tier = ''",
      "for n in g.nodes:",
      "    n.role = ['staff', 'engineer', 'manager'][int(n.name[1:]) % 3]",
      "    n.tier = 'tier%d' % (1 + min(9, n.totaldegree // 2))",
      "tier >> color(palette='Blues')",
      "totaldegree >> size(5, 40)",
      "role >> shape",
      "legendFor(tier)",
      "legendFor(totaldegree, encoding='size')",
      "legendFor(role, encoding='shape')",
      "center()",
    ].join("\n"), 1200);
    await shotGraph("legends");
  },
  livecell: async () => {
    await run("(freq > 100).color = red", 600);
    await page.locator(".cell.live .live-val", { hasText: "100" }).last().click();
    await sleep(500);
    const a = await page.locator(".cell.live").last().boundingBox();
    const b = await page.locator(".live-pop").boundingBox();
    const x0 = Math.min(a.x, b.x) - 8, y0 = Math.min(a.y, b.y) - 8;
    const x1 = Math.max(a.x + a.width, b.x + b.width) + 8, y1 = Math.max(a.y + a.height, b.y + b.height) + 8;
    const png = join(tmp, "livecell.png");
    await page.screenshot({ path: png, clip: { x: x0, y: y0, width: Math.min(W, x1) - x0, height: y1 - y0 } });
    save(png, "livecell", 1000);
  },
  nethops: async () => {
    await run([CLEAR, "makeSample('karate')", "import random", "random.seed(2)", "Edge.p = 0.0",
      "for e in g.edges: e.p = random.uniform(0.35, 0.95)",
      "h = netHOPs(p, samples=20, speed=1, hulls='hull')", "h.pause()"].join("\n"), 1500);
    const parts = [];
    for (const k of [0, 1, 2, 3]) {
      await run(`h.show(${k})\nclearDrawings()\ncenter()`, 1200);
      parts.push([`version ${k + 1}`, await tight(20)]);
    }
    saveData(await grid(parts, 4), "nethops", 1400);
  },
  structure: async () => {
    await run(`${GIANT}\ng.nodes.color = lightgray\nbridges().color = red\nbridges().width = 3\ncutNodes().size = 24\ncutNodes().color = red`, 500);
    await settle();
    await run("center()", 900);
    saveData(await tight(), "structure", 1000);
  },
  randomgraphs: async () => {
    const parts = [];
    for (const cmd of ["makeErdosRenyiRandom(100, 0.04)", "makeWattsStrogatz(100, 4, 0.05)",
                       "makeBarabasiAlbertRandom(5, 2, 100)", "makeBlockModel([30, 30, 30], 0.3, 0.01)"]) {
      await run(`${cmd}\n${GIANT}\ncolorize(${cmd.startsWith("makeBlock") ? "block" : "totaldegree"})\nforceAtlas2Layout()`, 500);
      await settle();
      await run("center()", 900);
      parts.push([cmd, await tight(20)]);
    }
    saveData(await grid(parts, 2), "randomgraphs", 1200);
  },
  nodetrix: async () => {
    await run([CLEAR, "makeSample('karate')", "forceAtlas2Layout(iterations=200)", "nodeTrix()", "center()"].join("\n"), 1200);
    await settle();
    saveData(await tight(), "nodetrix", 1200);
  },
  dark: async () => {
    await theme("dark");
    await run("dept >> color\nlabelBy(name)\nhideOverlappingLabels()", 1000);
    await shotWindow("dark");
  },
  settings: async () => {
    await click("#open-settings");
    await sleep(600);
    await shotEl("settings", ".settings-dialog", 0);
  },
  chord: async () => {
    await run("dept >> color\nchordLayout(dept)\nplotChord(dept)", 1500);
    await settle();
    await shotWindow("chord");
  },
  clusterview: async () => {
    await run("louvainClusters(seed=1)\ncolorize(louvain_class)\nclusterGallery(relayout=true)", 1500);
    await page.locator(".tile").nth(1).hover();
    await sleep(500);
    await shotWindow("clusterview");
  },
  communities: async () => {
    await run("louvainClusters(seed=1);\ninfomapClusters();\nfastGreedyClusters();\nclusterAgreement([louvain_class, infomap_class, fastgreedy_class])\ncolorBy(agreement, red, lightgray)\ncompareClusters([louvain_class, infomap_class, fastgreedy_class, dept], method='ami')\nplotFlow([louvain_class, infomap_class, fastgreedy_class, dept])\ncenter()", 3000);
    await settle();
    // point at a band: its nodes light up in the graph
    const band = page.locator(".chart.flow .flow-band").nth(3);
    const b = await band.boundingBox();
    await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2);
    await sleep(600);
    await shotWindow("communities");
  },
  filmstrip: async () => {
    await run("makeGrowingNetwork(150, m=2, seed=1)\nfor k in [25, 50, 75, 100, 125, 150]:\n    revealUpTo(k)\n    saveState(k)\nstateGallery()", 2500);
    await settle();
    // point at a node in the third frame: it lights up in every frame it is in, and in the graph
    const dot = page.locator("#dock-bottom .tile").nth(2).locator("circle").nth(3);
    const b = await dot.boundingBox();
    await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2);
    await sleep(600);
    await shotWindow("filmstrip");
  },
  dynamic: async () => {
    await run("addEdgeField('since', INTEGER, 0)\ng.edges.since = freq\nmakeSnapshots(since, step=40)\nlayoutStates(stability=0.6)\nstateGallery()\nclusterStates()\ntrackCommunities(leiden_class, show=false)\ncolorize(community_track)\nplotFlow(community_track)", 3000);
    await settle();
    // point at a band: its nodes light up in the graph and in every frame of the strip
    const band = page.locator(".chart.flow .flow-band").nth(12);
    const b = await band.boundingBox();
    await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2);
    await sleep(600);
    await shotWindow("dynamic");
  },
  sidebyside: async () => {
    await run("saveState('before')\nlouvainClusters(seed=1)\ncolorize(louvain_class)\nfrLayout()", 1500);
    await settle();
    await run("center()\nsideBySide('before')", 1500);
    // point at the busiest node: it and its edges light up on both sides
    await page.evaluate(() => {
      const r = window.__guess.renderer;
      const deg = new Map();
      for (const e of r.edges.values()) for (const n of [e.s, e.t]) deg.set(n, (deg.get(n) ?? 0) + 1);
      const hub = [...deg].sort((a, b) => b[1] - a[1])[0][0];
      r.events.hover({ kind: "n", id: hub }, 0, 0);
    });
    await sleep(700);
    await shotWindow("sidebyside");
  },
  hoverlines: async () => {
    await page.evaluate(() => localStorage.setItem("guess.tethers", "1"));
    await page.reload();
    await page.locator(".console-out").getByText(/loaded 402/).first().waitFor({ timeout: 120000 });
    await page.addStyleTag({ content: "#tip, #tipcard { display: none !important; }" });
    await run("sortBy(degree)[-8:]", 800);
    await page.locator(".result .grp").last().hover({ position: { x: 3, y: 5 } });
    await sleep(500);
    await shotWindow("hoverlines");
  },
  labelrotation: async () => {
    await page.addStyleTag({ content: "#tip, #tipcard { display: none !important; }" });
    await run("for n in list(degree < 6): g.removeNode(n)\nimport math\ncircleLayout()\ng.nodes.labelvisible = true\ncx = sum(n.x for n in g.nodes) / len(g.nodes)\ncy = sum(n.y for n in g.nodes) / len(g.nodes)\nfor n in g.nodes:\n    n.labelrotation = math.degrees(math.atan2(n.y - cy, n.x - cx))\ncenter()", 1500);
    await shotGraph("labelrotation");
  },
  overviewmap: async () => {
    await page.addStyleTag({ content: "#tip, #tipcard { display: none !important; }" });
    await run("dept >> color\ncenter(v19.neighbors() | {v19})", 1200);
    await run("overviewMap()", 1600);
    await shotWindow("overviewmap");
  },
  zoomgroups: async () => {
    await run([CLEAR, "makeBlockModel([40, 30, 30, 25, 20, 15], 0.3, 0.003, seed=2)", "frLayout()", "colorize(block)", "g.nodes.labelvisible = false"].join("\n") + "\nzoomGroups(block)\ncenter()", 1500);
    await zoomOut(120);
    const far = await tight(20);
    await openBiggestGroup();
    saveData(await grid([["zoomGroups(block)", far], ["zoomed in: one group open", await tight(0)]], 2), "zoomgroups", 1200);
  },
  zoomhulls: async () => {
    await run([CLEAR, "makeBlockModel([40, 30, 30, 25, 20, 15], 0.3, 0.003, seed=2)", "frLayout()", "colorize(block)", "g.nodes.labelvisible = false"].join("\n") + "\nzoomGroups(block, show='hull')\ncenter()", 1500);
    await zoomOut(120);
    const far = await tight(20);
    await run("zoomGroups(block, show='hull', shape='ellipse')", 1500);
    await zoomOut(120);
    const ell = await tight(20);
    await run("zoomGroups(block, show='hull')", 1200);
    await openBiggestGroup();
    saveData(await grid([["show='hull'", far], ["shape='ellipse'", ell], ["zoomed in: open, a faint hull", await tight(0)]], 3), "zoomhulls", 1400);
  },
  hullgroups: async () => {
    await run([CLEAR, "makeSample('karate')", "louvainClusters(seed=1)", "colorize(louvain_class)", "g.nodes.labelvisible = false"].join("\n"), 1200);
    const parts = [];
    for (const shape of ["hull", "roundbox", "ellipse", "blob"]) {
      await run(`expandAll()\nfor k in [0, 2]: collapse(louvain_class == k, show='hull', shape='${shape}')\ncenter()`, 1500);
      parts.push([`shape='${shape}'`, await tight(20)]);
    }
    saveData(await grid(parts, 2), "hullgroups", 1200);
  },
  edgemarks: async () => {
    const marks = ["dot", "circle", "square", "box", "diamond", "triangle", "tick", "ticks2", "ticks3", "slash", "slash2", "cross", "bar", "arrow", "chevron", "chevron2", "reverse", "none"];
    await run([CLEAR, "for i, m in enumerate(" + JSON.stringify(marks) + "):",
      "    a = addNode('a%d' % i); b = addNode('b%d' % i)",
      "    a.x = (i // 6) * 330; a.y = (i % 6) * 40; b.x = a.x + 170; b.y = a.y",
      "    for n in (a, b): n.width = n.height = 10; n.color = gray",
      "    e = addEdge(a, b); e.edgemark = m; e.marksize = 1.8; e.width = 2; e.color = '70,110,170'",
      "    a.label = m; a.labelvisible = true; a.labelpos = 'left'; b.labelvisible = false",
      "center()"].join("\n"), 1500);
    saveData(await tight(20), "edgemarks", 1200);
  },
  routing: async () => {
    await run([CLEAR, "makeSample('karate')", "frLayout()", "prismLayout()", "g.edges.color = '90,90,90'", "g.nodes.labelvisible = false", "center()"].join("\n"), 1500);
    const parts = [["straight", await tight(20)]];
    for (const [cap, cmd] of [["routeEdges()", "routeEdges()"], ["routeEdges('ortho')", "routeEdges('ortho')"]]) {
      await run(cmd, 2500);
      parts.push([cap, await tight(20)]);
    }
    saveData(await grid(parts, 3), "routing", 1400);
  },
  nodepictures: async () => {
    const person = '<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg"><path d="m50 48c11.5 0 20.844-9.3438 20.844-20.844s-9.3438-20.812-20.844-20.812-20.844 9.3438-20.844 20.812 9.3438 20.844 20.844 20.844z" fill="FILL"/><path d="m14.625 93.656h70.75c1.7188 0 3.125-1.4062 3.125-3.125v-9.6562c0-15.906-12.938-28.844-28.812-28.844h-19.375c-15.875 0-28.812 12.938-28.812 28.844v9.6562c0 1.7188 1.4062 3.125 3.125 3.125z" fill="FILL"/></svg>';
    await run([CLEAR, "makeSample('karate')", "frLayout()", "g.nodes.style = 'image'", "g.nodes.width = g.nodes.height = 26",
      `(club == 'Mr. Hi').image = '${person.replaceAll("FILL", "teal")}'`,
      `(club == 'Officer').image = '${person.replaceAll("FILL", "darkorange")}'`,
      "for n in highest(degree, 2):", "    n.image = '⭐' if n.club == 'Mr. Hi' else '👑'", "    n.width = n.height = 44", "noverlapLayout()",
      "g.edges.color = '150,150,150'", "g.nodes.labelvisible = false", "center()"].join("\n"), 2000);
    saveData(await tight(20), "nodepictures", 1000);
  },
};

/** Zoom in on the zoom group with the most members until it has just opened. */
async function openBiggestGroup() {
  await page.evaluate(() => {
    const r = window.__guess.renderer, groups = r.zgTree.zg.groups;
    const n = [...r.zn.values()].sort((a, b) => groups[-1 - b.i].n.length - groups[-1 - a.i].n.length)[0];
    r.setView([n.x + n.w / 2, n.y + n.h / 2, r.openScale(-1 - n.i) * 1.15], 0);
  });
  await sleep(1500);
}

/** Switch the theme through Edit → Settings (the script stores "auto" before every load). */
async function theme(t) {
  await click("#open-settings");
  const dlg = page.locator(".settings-dialog");
  await dlg.locator(".settings-row", { hasText: "Color theme" }).locator("select").selectOption(t);
  await dlg.getByRole("button", { name: "Save" }).click();
  await sleep(500);
}

async function startServer() {
  // own process group, so the whole server (npx and vite) goes when we exit, even on an error
  const proc = spawn("npx", ["vite", "--port", String(PORT), "--strictPort"], { cwd: web, stdio: "ignore", detached: true });
  const stop = () => { try { process.kill(-proc.pid); } catch { /* already gone */ } };
  process.on("exit", stop);
  for (const sig of ["SIGINT", "SIGTERM"]) process.on(sig, () => process.exit(130));
  for (let i = 0; i < 120; i++) {
    try {
      if ((await fetch(`http://localhost:${PORT}/`)).ok) return proc;
    } catch { /* starting */ }
    await sleep(500);
  }
  throw new Error("dev server did not start");
}

const server = await startServer();
const browser = await chromium.launch({ channel: process.env.CI ? undefined : "chrome" });
try {
  {
    // warm up (Vite may reload once after pre-bundling)
    const ctx = await browser.newContext();
    await ctx.addInitScript(() => { try { localStorage.setItem("guess.theme", "auto"); } catch {} });
    const p = await ctx.newPage();
    await p.goto(`http://localhost:${PORT}/app/`);
    await p.locator(".console-out").getByText(/loaded 402/).first().waitFor({ timeout: 120000 });
    await ctx.close();
  }
  for (const [name, fn] of Object.entries(SHOTS)) {
    if (only.length && !only.includes(name)) continue;
    const ctx = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: 2, colorScheme: "light" });
    await ctx.addInitScript(() => { try { localStorage.setItem("guess.theme", "auto"); } catch {} });
    page = await ctx.newPage();
    await page.goto(`http://localhost:${PORT}/app/`);
    await page.locator(".console-out").getByText(/loaded 402/).first().waitFor({ timeout: 120000 });
    await page.addStyleTag({ content: "#tip, #tipcard { display: none !important; }" });
    await sleep(500);
    try {
      await fn();
    } catch (e) {
      console.error(`  ${name} failed: ${String(e).split("\n")[0]}`);
    }
    await ctx.close();
  }
} finally {
  await browser.close();
  server.kill();
  rmSync(tmp, { recursive: true, force: true });
}
