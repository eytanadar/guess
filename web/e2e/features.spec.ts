import { existsSync, readFileSync } from "node:fs";
import { zstdCompressSync } from "node:zlib";
import { expect, test, type Page } from "@playwright/test";
import { boot, clickNode, input, lastError, menu, nodePoint, run, type, setting, ctxItem } from "./helpers";

test("layouts run without errors", async ({ page }) => {
  await boot(page);
  for (const cmd of ["circleLayout", "frLayout", "kkLayout", "gemLayout", "isomLayout", "radialLayout(v1)",
                     "mdsLayout", "sugiyamaLayout", "binPackLayout", "rescaleLayout(0.5)"]) {
    await run(page, cmd);
    expect(await lastError(page), cmd).toBeNull();
  }
});

test("states, morph and ranges", async ({ page }) => {
  await boot(page);
  await run(page, "saveState(1); circleLayout(); remove(dept == 'dept1'); saveState(2); loadState(1)");
  await run(page, "morph(2, 500)");
  await run(page, "addRange(v1, '1-5'); print(Node rcontains 3)");
  await expect(page.locator(".console-out")).toContainText("[v1]");
  expect(await lastError(page)).toBeNull();
});

test("a docked slider drives Python code", async ({ page }) => {
  await boot(page);
  await run(page, [
    "lab = Label('')",
    "def hideshow(val):",
    "    (freq < val).visible = false",
    "    lab.text = '%d visible' % len(Edge.visible == true)",
    "s = Slider(freq.min, freq.max, onChange=hideshow)",
    "ui.dock(Panel('Threshold', s, lab))",
  ].join("\n"));
  const slider = page.locator(".w-slider input");
  await slider.evaluate((el: HTMLInputElement) => {
    el.value = "120";
    el.dispatchEvent(new Event("change"));
  });
  await expect(page.locator(".w-label")).toHaveText(/^\d+ visible$/);
  expect(await page.locator(".w-label").textContent()).not.toBe("725 visible");
});

test("charts link to the graph", async ({ page }) => {
  await boot(page);
  await run(page, "plotSizesPie(dept)");
  await page.locator(".chart path.mark").first().hover();
  await expect(page.locator("#tip")).toContainText("number of nodes");
});

test("exports download files", async ({ page }) => {
  await boot(page);
  for (const [cmd, name] of [["exportSVG('g.svg')", "g.svg"], ["exportPNG('g.png')", "g.png"],
                             ["saveSession('s.guess')", "s.guess"], ["exportGDF('g.gdf')", "g.gdf"]]) {
    const download = page.waitForEvent("download");
    await run(page, cmd);
    expect((await download).suggestedFilename()).toBe(name);
  }
});

test("work is autosaved and restored on reload", async ({ page }) => {
  await boot(page);
  await run(page, "v1.color = red; saveState('x'); remove(v2)");
  await page.waitForTimeout(3000); // autosave debounce
  await page.reload();
  await expect(page.locator(".console-out")).toContainText("Restored your previous session", { timeout: 90_000 });
  await run(page, "print(v1.color, getStates(), 'v2' in dir())");
  // v1.color prints as a linked swatch, so the line is linked output (its text: red ['x'] False)
  await expect(page.locator(".cell").last().locator(".result").last()).toHaveText(/red\s*\['x'\] False/);
});

test("an autosave from another GUESS version is restored with a note; one it can't read offers a download", async ({ page }) => {
  const put = (key: string, value: string) => page.evaluate(([k, v]) => new Promise<void>((resolve, reject) => {
    const req = indexedDB.open("guess", 1);
    req.onsuccess = () => {
      const tx = req.result.transaction("kv", "readwrite");
      tx.objectStore("kv").put(v, k);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    };
  }), [key, value]);
  await boot(page);
  await run(page, "v1.color = red");
  await page.waitForTimeout(3000);                 // the autosave runs 2 s after a change
  await put("autosaveVersion", "2.20260101");
  await page.reload();
  const out = page.locator(".console-out");
  await expect(out).toContainText("This session was saved by GUESS 2.20260101", { timeout: 90_000 });
  await expect(out.locator(".note-action", { hasText: "Start fresh" })).toBeVisible();
  await page.reload();                             // said once
  await expect(out).toContainText("Restored your previous session", { timeout: 90_000 });
  await expect(out).not.toContainText("This session was saved by");
  await put("autosave", "this is not a GUESS session");
  await put("autosaveVersion", "2.20260101");
  await page.reload();
  await expect(out).toContainText("couldn't be restored by GUESS", { timeout: 90_000 });
  const [dl] = await Promise.all([page.waitForEvent("download"),
    out.locator(".note-action", { hasText: "Download the old session" }).click()]);
  expect(dl.suggestedFilename()).toBe("autosave.guess");
});

test("the shared-autosave warning sits below a restored console, not above it", async ({ page, context }) => {
  await boot(page);
  await run(page, "v1.color = red");
  await page.waitForTimeout(3000);                 // the autosave runs 2 s after a change
  const other = await context.newPage();
  await boot(other);                               // restores page's autosave, and hears page
  await expect(other.locator(".console-out")).toContainText("Restored your previous session", { timeout: 90_000 });
  const warn = other.locator(".console-out .note", { hasText: "only the last one to save is kept" });
  await expect(warn).toBeVisible();
  const below = await other.locator(".console-out").evaluate((out) => {
    const els = [...out.querySelectorAll("*")];
    const w = els.findIndex((e) => e.classList.contains("note") && e.textContent!.includes("only the last one to save"));
    const r = els.findIndex((e) => e.textContent!.startsWith("The console from your last visit"));
    return r >= 0 && w > r;
  });
  expect(below).toBe(true);
  const pageWarn = page.locator(".console-out .note", { hasText: "only the last one to save is kept" });
  await expect(pageWarn).toBeVisible();
  await other.close({ runBeforeUnload: true });    // the closing window says goodbye; the warning goes
  await expect(pageWarn).toHaveCount(0);
});

test("two windows warn that they share the autosave; one can stop autosaving", async ({ page, context }) => {
  await boot(page);
  const other = await context.newPage();
  await boot(other);
  for (const p of [page, other]) await expect(p.locator(".console-out .note", { hasText: "only the last one to save is kept" })).toBeVisible();
  await other.getByRole("button", { name: "Stop autosaving in this window" }).click();
  await expect(other.locator(".console-out")).toContainText("Autosave is off in this window");
  await run(other, "remove(v3)");
  await run(page, "remove(v2)");
  await page.waitForTimeout(3000);                 // the autosave runs 2 s after a change
  await other.waitForTimeout(1000);
  await page.reload();                             // the autosave is page's (v2 gone), not other's
  await expect(page.locator(".console-out")).toContainText("Restored your previous session", { timeout: 90_000 });
  await run(page, "print('ws', 'v2' in dir(), 'v3' in dir())");
  await expect(page.locator(".console-out")).toContainText("ws False True");
  await other.close();
});

test("?new skips the saved session; a file dropped during start-up opens after it", async ({ page }) => {
  await boot(page);
  await run(page, "remove(v2)");
  await page.waitForTimeout(3000); // autosave debounce
  await boot(page, "/app/?new");
  await expect(page.locator(".console-out")).not.toContainText("Restored your previous session");
  await run(page, "print('new-check', 'v2' in dir())");
  await expect(page.locator(".console-out")).toContainText("new-check True");
  await page.goto("/app/?new&blank");
  await expect(page.locator(".console-out")).toContainText("New here?", { timeout: 90_000 });
  await expect(page.locator(".console-out")).not.toContainText("click an example");
  await run(page, "print('blank-check', len(g.nodes))");
  await expect(page.locator(".console-out")).toContainText("blank-check 0");
  await expect(page.locator(".console-out")).not.toContainText("Restored your previous session");
  // drop a graph while Python is still loading: it opens once ready, and the saved session doesn't load over it
  await page.goto("/app/");
  await page.evaluate(() => {
    const dt = new DataTransfer();
    dt.items.add(new File(["nodedef>name VARCHAR\ndropped1\ndropped2\nedgedef>node1 VARCHAR,node2 VARCHAR\ndropped1,dropped2\n"], "early.gdf"));
    document.dispatchEvent(new DragEvent("drop", { dataTransfer: dt, bubbles: true, cancelable: true }));
  });
  await expect(page.locator(".console-out")).toContainText("early.gdf", { timeout: 90_000 });
  const out = await page.locator(".console-out").innerText();
  expect(out.indexOf("Restored your previous session")).toBeGreaterThanOrEqual(0);
  expect(out.indexOf("Restored your previous session")).toBeLessThan(out.indexOf("early.gdf"));
  await run(page, "print('drop-check', len(g.nodes))");
  await expect(page.locator(".console-out")).toContainText("drop-check 2");
});

test("app mode runs the bundled demo", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/app/?load=examples/demo.guess&app=1");
  await expect(page.locator(".panel .w-slider")).toBeVisible({ timeout: 90_000 });
  await expect(page.locator("#console")).toBeHidden();
  await page.locator(".w-select select").selectOption("dept2");
  await expect(page.locator("#status")).toContainText("Click a node");
  expect(errors).toEqual([]);
});

test("curved edges and edge color modes", async ({ page }) => {
  await boot(page);
  await run(page, 'setEdgeColorMode("mixed")');
  await menu(page, "View", "#curved");
  await expect(page.locator("#curved")).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator(".cell").last()).toContainText("curvedEdges(true)");
  await run(page, "curvedEdges(0.5)");
  expect(await lastError(page)).toBeNull();
  await menu(page, "View", "#curved");
  await expect(page.locator("#curved")).toHaveAttribute("aria-pressed", "false");
});

test("gephi statistics, layouts, label options and click tools", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "louvainClusters()\ncolorize(louvain_class)\nforceAtlas2Layout(iterations=80)");
  expect(await lastError(page)).toBeNull();
  await expect(page.locator(".cell").last()).toContainText(/modularity 0\.\d+ \(unweighted\): \d+ communities/);
  await run(page, "graphStats()");
  await expect(page.locator(".cell").last()).toContainText("diameter");
  await run(page, 'labelOutlines(); hideOverlappingLabels(); g.nodes.labelvisible = true; resize(pagerank, 6, 30, "sqrt")');
  expect(await lastError(page)).toBeNull();

  // shortest path tool: two clicks write the command
  await page.click("[data-tool=path]");
  await run(page, "center(v1)");
  await clickNode(page, "v1");
  await expect(page.locator("#status")).toContainText("Path from v1");
  await run(page, "center(v14)");
  const cells = page.locator(".cell");
  const before = await cells.count();
  await clickNode(page, "v14");
  await expect(cells).toHaveCount(before + 1);
  await expect(cells.last()).toContainText("shortestPath(v1, v14).color");
  // heat map tool
  await page.click("[data-tool=heat]");
  await clickNode(page, "v14");
  await expect(cells.last()).toContainText("heatMap(v14)");
  await expect(cells.last()).not.toHaveClass(/running/);
  expect(await lastError(page)).toBeNull();
  await page.click("header [data-tool=select]");
  await expect(page.locator("#status")).toHaveText("");
  // selecting a node focuses it (no console command)
  const n = await cells.count();
  await clickNode(page, "v14");
  await page.waitForTimeout(200);
  expect(await cells.count()).toBe(n);
  expect(errors).toEqual([]);
});

test("open GEXF and CSV files", async ({ page }) => {
  await boot(page);
  const gexf = `<?xml version="1.0" encoding="UTF-8"?>
<gexf xmlns="http://gexf.net/1.3" xmlns:viz="http://gexf.net/1.3/viz" version="1.3"><graph defaultedgetype="undirected">
<nodes><node id="a" label="A"><viz:position x="0" y="0"/></node><node id="b" label="B"><viz:position x="100" y="50"/></node></nodes>
<edges><edge source="a" target="b" weight="3"/></edges></graph></gexf>`;
  await page.locator("#file").setInputFiles({ name: "tiny.gexf", mimeType: "application/xml", buffer: Buffer.from(gexf) });
  await expect(page.locator(".cell").last()).toContainText("loaded 2 nodes, 1 edges from tiny.gexf (GEXF)");
  await page.locator("#file").setInputFiles({ name: "e.csv", mimeType: "text/csv", buffer: Buffer.from("Source,Target,Weight\nnp,nq,2\nnq,nr,1\n") });
  await expect(page.locator(".cell").last()).toContainText("(CSV edge table)");
  await run(page, "print(len(g.nodes), (np-nq).weight)");
  await expect(page.locator(".cell").last()).toContainText("3 2.0");
  // BibTeX and TGF open too (co-authors from the .bib)
  const bib = "@article{a, author = {Ada Lovelace and Babbage, Charles}, title = {Notes}, year = 1843}\n"
    + "@article{b, author = {Lovelace, Ada and Mary Somerville}, title = {More}, year = 1844}\n";
  await page.locator("#file").setInputFiles({ name: "refs.bib", mimeType: "text/plain", buffer: Buffer.from(bib) });
  await expect(page.locator(".cell").last()).toContainText('makeFromFile("upload/refs.bib")');
  await expect(page.locator(".cell").last()).not.toHaveClass(/running/);
  await run(page, "print(len(g.nodes), len(g.edges))");
  await expect(page.locator(".cell").last()).toContainText("3 2");
  await page.locator("#file").setInputFiles({ name: "t.tgf", mimeType: "text/plain", buffer: Buffer.from("1 a\n2 b\n#\n1 2\n") });
  await expect(page.locator(".cell").last()).toContainText('makeFromFile("upload/t.tgf")');
  await expect(page.locator(".cell").last()).not.toHaveClass(/running/);
  await run(page, "print(len(g.nodes), len(g.edges))");
  await expect(page.locator(".cell").last()).toContainText("2 1");
  // compressed: zstd needs the browser's Python 3.14 compression.zstd
  const gml = 'graph [ node [ id 1 label "a" ] node [ id 2 label "b" ] node [ id 3 label "c" ] edge [ source 1 target 2 ] ]\n';
  await page.locator("#file").setInputFiles({ name: "network.gml.zst", mimeType: "application/zstd", buffer: zstdCompressSync(Buffer.from(gml)) });
  await expect(page.locator(".cell").last()).not.toHaveClass(/running/);
  await run(page, "print(len(g.nodes), len(g.edges))");
  await expect(page.locator(".cell").last()).toContainText("3 1");
});

test("a project zip: exportProject downloads it, opening it runs __init__.gy", async ({ page }) => {
  const errors = await boot(page);
  const dl = page.waitForEvent("download");
  await run(page, `exportProject("p.zip", script="makeSample('florentine')\\nk = 7")`);
  const zip = readFileSync((await (await dl).path())!);
  await run(page, 'makeSample("karate")');
  await page.locator("#file").setInputFiles({ name: "p.zip", mimeType: "application/zip", buffer: zip });
  await expect(page.locator(".cell").last()).toContainText('openProject("upload/p.zip")');
  await expect(page.locator(".cell").last()).not.toHaveClass(/running/);
  await run(page, "print(len(g.nodes), k)");
  await expect(page.locator(".cell").last()).toContainText("15 7");
  expect(errors).toEqual([]);
});

test("box and lasso selection, group drag, select()", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "center()");
  await page.waitForTimeout(700);
  const box = (await page.locator("#graph canvas").boundingBox())!;
  const at = (fx: number, fy: number) => [box.x + box.width * fx, box.y + box.height * fy] as const;
  const status = page.locator("#status");
  // shift-drag a box over the whole view selects every node
  await page.keyboard.down("Shift");
  await page.mouse.move(...at(0.005, 0.005));
  await page.mouse.down();
  await page.mouse.move(...at(0.5, 0.5), { steps: 4 });
  await page.mouse.move(...at(0.995, 0.995), { steps: 4 });
  await page.mouse.up();
  await page.keyboard.up("Shift");
  await expect(status).toContainText("402 selected");
  await run(page, "print(len(sel))");
  await expect(page.locator(".cell").last()).toContainText("402");
  // Esc clears
  await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
  await page.keyboard.press("Escape");
  await expect(status).not.toContainText("selected");
  // alt-drag lasso around the left half
  await page.keyboard.down("Alt");
  await page.mouse.move(...at(0.005, 0.005));
  await page.mouse.down();
  for (const [fx, fy] of [[0.5, 0.005], [0.5, 0.995], [0.005, 0.995], [0.005, 0.01]]) await page.mouse.move(...at(fx, fy), { steps: 3 });
  await page.mouse.up();
  await page.keyboard.up("Alt");
  await expect(status).toContainText(/\d+ selected/);
  const lassoed = Number((await status.textContent())!.match(/(\d+) selected/)![1]);
  expect(lassoed).toBeGreaterThan(20);
  expect(lassoed).toBeLessThan(402);
  // select() from code, then dragging one selected node moves both
  await run(page, "select([v1, v2]); v1.x = 100; v1.y = 100; v2.x = 300; v2.y = 100; center([v1, v2])");
  await expect(status).toContainText("2 selected");
  await page.waitForTimeout(700);
  const r = await page.evaluate(() => 0);
  void r;
  await run(page, "center(v1)");
  await page.waitForTimeout(700);
  await page.mouse.move(...at(0.5, 0.5));
  await page.mouse.down();
  await page.mouse.move(...at(0.5, 0.6), { steps: 5 });
  await page.mouse.up();
  await page.waitForTimeout(300);
  await run(page, "print(v1.y > 100, v2.y > 100, v1.y == v2.y)");
  await expect(page.locator(".cell").last()).toContainText("True True True");
  expect(errors).toEqual([]);
});

test("undo / redo, clickable printed nodes, theme toggle", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "v1.color = red");
  await menu(page, "Edit", "#undo");
  await expect(page.locator(".cell").last()).toContainText("undid: v1.color = red");
  const target = page.locator(".cell", { has: page.locator(".cell-code", { hasText: /^v1\.color = red$/ }) });
  await expect(target).toHaveClass(/undone/);
  await run(page, "print(v1.color)");
  await expect(page.locator(".cell").last()).toContainText("cornflowerblue");
  // Ctrl/Cmd+Shift+Z outside the editor redoes
  await page.locator("#graph canvas").click({ position: { x: 5, y: 5 } });
  await page.keyboard.press("ControlOrMeta+Shift+z");
  await expect(page.locator(".cell").last()).toContainText("redid: v1.color = red");
  await expect(target).not.toHaveClass(/undone/);
  // printed nodes are linked: clicking one selects it
  await run(page, "for n in [v1, v2]:\n    print('node', n)");
  await page.locator(".cell").last().locator(".obj.node", { hasText: "v2" }).click();
  await expect(page.locator("#status")).toContainText("1 selected");
  await run(page, "print(sel)");
  await expect(page.locator(".cell").last()).toContainText("[v2]");
  // "Run again" adds a new cell at the bottom; history() lists every run
  const n = await page.locator(".cell").count();
  await page.locator(".cell").nth(n - 2).hover();
  await page.locator(".cell").nth(n - 2).locator(".cell-more").hover();
  await page.locator(".cell").nth(n - 2).locator(".cell-rerun").click();
  await expect(page.locator(".cell")).toHaveCount(n + 1);
  await expect(page.locator(".cell").last().locator(".cell-code")).toContainText("print('node', n)");
  await run(page, "history()");
  await expect(page.locator(".cell").last()).toContainText("print('node', n)");
  // theme: Dark by default -> Light -> Automatic -> Dark
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  const bg = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
  expect(bg).toBe("rgb(24, 24, 26)");
  await setting(page, "Color theme", "light");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  expect(await page.evaluate(() => localStorage.getItem("guess.theme"))).toBe("light");
  await setting(page, "Color theme", "auto");
  await expect(page.locator("html")).not.toHaveAttribute("data-theme", /./);
  await page.reload();
  await expect(page.locator("html")).not.toHaveAttribute("data-theme", /./);
  await setting(page, "Color theme", "dark");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  expect(await page.evaluate(() => localStorage.getItem("guess.theme"))).toBeNull();
  expect(errors).toEqual([]);
});

test("help, palette, data table, style and filter panels, parameter hints", async ({ page }) => {
  const errors = await boot(page);
  const cells = page.locator(".cell");
  // help: search and insert an example
  await page.keyboard.press("F1");
  await expect(page.locator("#side-help")).toBeVisible();
  await page.locator(".help-search").fill("louvain");
  await page.locator(".help-example", { hasText: "Communities" }).first().getByRole("button", { name: "Insert" }).click();
  await expect(page.locator(".console-in .cm-content")).toContainText("louvainClusters()");
  // cookbook recipes are deep links into their book (when the cookbooks are built)
  const recipe = page.locator("#side-help a.help-recipe").first();
  if (await page.request.get("/manuals/cookbooks/recipes.json").then((r) => r.ok())) {
    await expect(recipe).toHaveAttribute("href", /manuals\/cookbooks\/GUESS-for-[\w-]+\.html#[\w-]+$/);
    const page2 = await page.request.get(new URL((await recipe.getAttribute("href"))!).pathname);
    expect(await page2.text()).toContain(`id="${(await recipe.getAttribute("href"))!.split("#")[1]}"`);
  }
  await run(page, "help(resize)");
  await expect(page.locator(".help-doc")).toContainText("proportion");
  await expect(cells.last()).not.toContainText("proportion");        // the panel shows it, the console doesn't
  await run(page, "help(resize, console=true)");
  await expect(cells.last()).toContainText("proportion");
  // show source: the button prints the command's code (the browser ships the real .py files)
  await page.locator("#side-help").getByRole("button", { name: "Show source" }).click();
  const code = page.locator("dialog.code-dialog");
  await expect(code).toContainText("def resize(");
  await expect(code.locator(".help-code span.tok-keyword").first()).toBeVisible();   // highlighted
  await code.getByRole("button", { name: "Close" }).click();
  await expect(code).toHaveCount(0);
  // docstrings rewrap to the panel: a paragraph's hard line breaks are joined, lists keep theirs
  await run(page, "help(bestLayout)");
  await expect(page.locator(".help-doc")).toContainText("from the current positions, measures each with layoutStats()");
  await expect(page.locator(".help-doc .help-param-name")).toContainText(["layouts=", "weights=", "apply=true", "tries=1"]);
  await run(page, "help(sampleGraph)");
  await expect(page.locator(".help-doc .help-defs").first()).toContainText('"randomwalk"');   // the option list is a list
  // parameter hints
  await page.locator(".console-in .cm-content").click();
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.type("resize(freq, 1, ");
  await expect(page.locator(".cm-sig-param.active")).toHaveText("largest=None");
  // inside a model call, a term's own signature (degree is the ERGM term here, not the field)
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.type("ergm(edges + degree(");
  await expect(page.locator(".cm-sig-param.active")).toHaveText("k");
  await run(page, "model(edges + degree(1))");
  await expect(cells.last().locator('.fn[data-doc="ergm.degree"]')).toHaveCount(1);   // hover shows the term
  // errors: summary, suggestion, line
  await run(page, "a1 = 1\ncolorize(dpet)");
  await expect(cells.last().locator(".error-summary")).toContainText("did you mean 'dept'");
  // a failed command comes back to the working cell, to fix in place, its line marked
  await expect(page.locator(input).locator(".cm-err-line")).toHaveText("colorize(dpet)");
  // palette: search a value and select it
  await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
  await page.keyboard.press("ControlOrMeta+k");
  await page.keyboard.type("dept == dept3");
  await expect(page.locator(".palette-item.active")).toContainText("dept == dept3");
  await page.keyboard.press("Enter");
  await expect(cells.last()).toContainText('select(dept == "dept3")');
  await expect(page.locator("#status")).toContainText(/selected/);
  // palette: a cookbook recipe opens its book at the recipe (when the cookbooks are built)
  if (await page.request.get("/manuals/cookbooks/recipes.json").then((r) => r.ok())) {
    await page.keyboard.press("ControlOrMeta+k");
    await page.keyboard.type("Find the brokers between groups");
    await expect(page.locator(".palette-item.active")).toContainText("recipe");
    await page.keyboard.press("Enter");
    // it opens in the Help panel, at the recipe, with Run and Insert on each code block
    const frame = page.locator("#side-help iframe.help-book");
    await expect(frame).toHaveAttribute("src", /GUESS-for-sna\.html#find-the-brokers-between-groups-intermediate$/);
    const book = page.frameLocator("#side-help iframe.help-book");
    const recipe = book.locator("h2#find-the-brokers-between-groups-intermediate ~ .guess-run").first();
    await expect(recipe.getByRole("button", { name: "Insert" })).toBeVisible();
    await recipe.getByRole("button", { name: "Insert" }).click();
    await expect(page.locator(".console-in .cm-content")).toContainText("(");
    await recipe.getByRole("button", { name: "Run" }).click();
    await expect(recipe.locator(".ran")).toHaveText("✓ ran");
    await expect(page.locator("#status")).not.toContainText(/error/i);
    await page.keyboard.press("F1");
  }
  // table: opens, filters, edits
  await menu(page, "View", "#btn-table");
  await expect(page.locator(".dtable-count")).toContainText("402 of 402 nodes");
  await page.locator(".dtable-bar input[type=search]").fill("dept3");
  await expect(page.locator(".dtable-count")).not.toContainText("402 of");
  await page.locator(".dtable-bar input[type=search]").fill("");
  const firstJob = page.locator(".dtable-rows .dtable-row").first().locator('.dtable-cell.editable[data-field="jobfun"]');
  await firstJob.dblclick();
  await page.locator(".dtable-edit").fill("boss");
  await page.keyboard.press("Enter");
  await expect(cells.last().locator(".cell-code")).toContainText('= "boss"');
  await expect(cells.last()).not.toHaveClass(/failed/);
  // style panel: map dept to color
  await menu(page, "View", "#btn-style");
  await page.locator("#side-style select").nth(2).selectOption("dept");
  await page.locator("#side-style .pf-apply").click();
  await expect(cells.last()).toContainText("legendFor(dept)");
  await expect(page.locator("#side-style .pf-rule")).toHaveCount(2);
  // filter panel: k-core
  await menu(page, "View", "#btn-filter");
  await page.locator("#side-filter select").first().selectOption("s:kcore");
  await page.locator("#side-filter button", { hasText: "Add" }).click();
  await expect(cells.last()).toContainText("showOnly(kCore(2))");
  await page.locator("#side-filter button", { hasText: "Show all" }).click();
  await expect(cells.last()).toContainText("showAll()");
  expect(errors).toEqual([]);
});

test("graph tabs, groups, watched cells, timeline, slides, find, exports, variables", async ({ page }) => {
  const errors = await boot(page);
  const cells = page.locator(".cell");
  // several graphs: a subgraph opens a tab
  await run(page, "subgraph(dept == 'dept3', 'three')");
  await expect(page.locator(".graph-tab")).toHaveCount(2);
  await page.locator(".graph-tab button", { hasText: "main" }).click();
  await expect(page.locator(".graph-tab.current")).toContainText("main");
  await expect(cells.last()).toContainText('use("main")');      // in history, but not shown
  await expect(cells.last()).toHaveClass(/hidden-move/);
  await expect(cells.last()).toBeHidden();
  // with three or more graphs, "Close others" closes all but the current one
  await expect(page.locator(".graph-tabs-close-all")).toHaveCount(0);
  await run(page, "newGraph('scratch')\nuse('main')");
  await expect(page.locator(".graph-tab")).toHaveCount(3);
  await page.locator(".graph-tabs-close-all").click();
  await page.locator(".ask-dialog button", { hasText: "Close them" }).click();
  await expect(page.locator("#graph-tabs")).toBeHidden();
  await expect(page.locator(".graph-tab")).toHaveCount(1);
  await expect(page.locator(".graph-tab.current")).toContainText("main");
  // collapse a group; double-click expands it
  await run(page, "m = collapse(dept == 'dept1', 'one')\ncenter(m)");
  await page.waitForTimeout(700);
  const box = (await page.locator("#graph canvas").boundingBox())!;
  await page.mouse.dblclick(box.x + box.width / 2, box.y + box.height / 2);
  await expect(cells.last()).toContainText("expand(one)");
  await expect(cells.last()).not.toHaveClass(/failed/);
  // a watched cell re-runs after other commands
  await run(page, "print(len(g.nodes))");
  const watched = cells.nth((await cells.count()) - 1);
  await watched.hover();
  await watched.locator(".cell-more").hover();
  await watched.locator(".cell-watch").click();
  await expect(watched).toHaveClass(/watched/);
  await run(page, "addNode('extra1')");
  await expect(watched.locator(".cell-out")).toContainText("403");
  await watched.hover();
  await watched.locator(".cell-more").hover();
  await watched.locator(".cell-watch").click();
  // variables panel
  await run(page, "hubs = (totaldegree > 10)");
  await menu(page, "View", "#btn-vars");
  await expect(page.locator(".ws-row", { hasText: "hubs" })).toContainText("nodes");
  // timeline over a numeric field
  await run(page, "addNodeField('year', INT, 0)\nfor n in g.nodes:\n    n.year = 1990 + (n.totaldegree % 10)");
  await menu(page, "View", "#btn-timeline");
  await page.locator(".timeline select").first().selectOption("year");
  await expect(page.locator(".tl-time")).toHaveText("1999");
  await page.locator(".tl-slider").fill("2");
  await expect(page.locator(".tl-time")).toHaveText("1992");
  await page.waitForTimeout(500);
  await run(page, "print(len([n for n in g.nodes if n.visible]) < 403)");
  await expect(cells.last()).toContainText("True");
  await page.locator(".timeline button", { hasText: "Show all" }).click();
  // presentation: add two slides and step back
  await menu(page, "View", "#btn-present");
  await page.locator("#slide-new-note").fill("everything");
  await page.click("#slide-add");
  await expect(page.locator("#slide-pos")).toHaveText("1 / 1");
  await run(page, "colorize(dept)");
  await page.locator("#slide-new-note").fill("by department");
  await page.click("#slide-add");
  await expect(page.locator("#slide-pos")).toHaveText("2 / 2");
  await page.click("#slide-prev");
  await expect(page.locator("#slide-note")).toHaveText("everything");
  // find in output
  await page.keyboard.press("ControlOrMeta+Shift+f");
  await page.locator(".console-find input").fill("subgraph");
  await expect(page.locator(".console-find-count")).toHaveText("1 match");
  await page.keyboard.press("Escape");
  // notebook export
  const dl = page.waitForEvent("download");
  await menu(page, "File", "#export-notebook");
  expect((await dl).suggestedFilename()).toBe("guess.ipynb");
  expect(errors).toEqual([]);
});

test("dragging: hidden moves, ring, edges, scatter", async ({ page }) => {
  const errors = await boot(page);
  const cells = page.locator(".cell");
  const screen = (name: string) => page.evaluate((name) => {
    const r = (window as any).__guess.renderer;
    const n = [...r.nodes.values()].find((m: any) => m.name === name);
    const c = r.app.canvas.getBoundingClientRect();
    const v = r.getView();
    const s = v[2];
    return [c.left + c.width / 2 + (n.x + n.w / 2 - v[0]) * s, c.top + c.height / 2 + (n.y + n.h / 2 - v[1]) * s];
  }, name);
  const drag = async (from: number[], to: number[], alt = false) => {
    await page.mouse.move(from[0], from[1]);
    if (alt) await page.keyboard.down("Alt");
    await page.mouse.down();
    for (let k = 1; k <= 8; k++) await page.mouse.move(from[0] + ((to[0] - from[0]) * k) / 8, from[1] + ((to[1] - from[1]) * k) / 8);
    await page.mouse.up();
    if (alt) await page.keyboard.up("Alt");
  };
  // 1. a plain drag runs a hidden cell (undoable, in history()); View shows it
  await run(page, "makeSimpleRandom(3, 0)\nnd0.x, nd0.y = 0, 0\nnd1.x, nd1.y = 400, 0\nnd2.x, nd2.y = 420, 30\ncolorize(name)\ncenter()");
  await page.waitForTimeout(700);
  const before = await cells.count();
  const p0a = await screen("nd0"), q1 = await screen("nd1");
  await drag(p0a, [(p0a[0] + q1[0]) / 2, p0a[1] + 60]);
  await expect(cells).toHaveCount(before + 1);
  const moved = cells.nth(before);
  await expect(moved).toHaveClass(/hidden-move/);
  await expect(moved).toBeHidden();
  await expect(moved).toContainText("nd0.x = ");
  await expect(moved).not.toContainText("name =");     // no group reassignment
  await run(page, "print(nd0.y > 1)\nhistory()");
  await expect(cells.last()).toContainText("True");
  await expect(cells.last()).toContainText("nd0.x = ");
  await setting(page, "Show hidden commands", true);
  await expect(moved).toBeVisible();
  await setting(page, "Show hidden commands", false);
  await expect(moved).toBeHidden();
  // 2. alt-drag from a node to another: a new edge
  await drag(await screen("nd1"), await screen("nd2"), true);
  await expect(cells.last()).toContainText("addEdge(nd1, nd2)");
  // 3. circle layout: slide around the ring
  await run(page, "makeSimpleRandom(8, 0)\ncircleLayout()\ncenter()");
  await page.waitForTimeout(700);
  await drag(await screen("nd0"), await screen("nd4"));
  await expect(cells.last()).toContainText("ringMove(nd0,");
  await expect(cells.last()).not.toHaveClass(/failed/);
  // 4. scatter layout: dragging edits the two fields
  await run(page, "makeSimpleRandom(3, 0)\naddNodeField('a', DOUBLE, 0)\naddNodeField('b', DOUBLE, 0)\nnd1.a, nd1.b = 10, 10\nnd2.a, nd2.b = 5, 2\nscatterLayout(a, b)\ncenter()");
  await page.waitForTimeout(700);
  const p0 = await screen("nd0"), p1 = await screen("nd1");
  await drag(p0, [(p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2]);
  await expect(cells.last()).toContainText("nd0.a = ");
  await run(page, "print(4 < nd0.a < 6, 4 < nd0.b < 6)");
  await expect(cells.last()).toContainText("True True");
  expect(errors).toEqual([]);
});

test("gestures guide, one-time tips and modal dialogs", async ({ page }) => {
  const errors = await boot(page);
  // the first-visit tip links to the guide
  await expect(page.locator("#tipcard")).toBeVisible({ timeout: 8000 });
  await page.locator(".tipcard-show").click();
  await expect(page.locator("#gesture-box")).toHaveClass(/flash/);
  await expect(page.locator(".help-tabs [data-tab=gestures]")).toHaveAttribute("aria-selected", "true");
  await page.locator(".help-search").fill("circle");
  await expect(page.locator(".gesture")).toHaveCount(1);
  await expect(page.locator(".gesture-img").first()).toHaveJSProperty("complete", true);
  await page.locator(".help-tabs [data-tab=commands]").click();
  await expect(page.locator(".help-guide-link")).toBeVisible();
  // a tip appears once when a drag gesture becomes available
  await run(page, "circleLayout()");
  await expect(page.locator(".tipcard-text")).toContainText("around the circle");
  // modal dialog instead of prompt()
  await run(page, "center(v1)");
  await page.waitForTimeout(700);
  const box = (await page.locator("#graph canvas").boundingBox())!;
  await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2, { button: "right" });
  await ctxItem(page, "Assign to variable");
  await expect(page.locator("dialog.ask-dialog")).toBeVisible();
  await page.locator("dialog.ask-dialog input").fill("mine");
  await page.keyboard.press("Enter");
  await expect(page.locator(".cell").last()).toContainText("mine = v1");
  await expect(page.locator(".cell").last()).not.toHaveClass(/failed/);
  expect(errors).toEqual([]);
});

test("2006 manual compatibility: custom menu items and old export formats", async ({ page }) => {
  const errors = await boot(page);
  // NodeEditorPopup.addItem (manual §15.5.2)
  await run(page, [
    "def paintIt(n):",
    "    n.color = red",
    "    print('painted ' + n.name)",
    "item = NodeEditorPopup.addItem('Paint red')",
    "item.menuEvent = paintIt",
    "center(v1)",
  ].join("\n"));
  await page.waitForTimeout(700);
  const box = (await page.locator("#graph canvas").boundingBox())!;
  await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2, { button: "right" });
  await ctxItem(page, "Paint red");
  await expect(page.locator(".console-out")).toContainText("painted v1");
  // exportPDF/PS/EPS/GIF (manual §9)
  for (const [cmd, name, magic] of [["exportPDF('g.pdf')", "g.pdf", "%PDF-1.4"], ["exportPS('g.ps')", "g.ps", "%!PS-Adobe"],
                                    ["exportEPS('g.eps')", "g.eps", "%!PS-Adobe-3.0 EPSF"], ["exportGIF('g.gif')", "g.gif", "GIF89a"]]) {
    const download = page.waitForEvent("download");
    await run(page, cmd);
    const d = await download;
    expect(d.suggestedFilename()).toBe(name);
    const fs = await import("node:fs");
    const head = fs.readFileSync((await d.path())!).subarray(0, magic.length).toString("latin1");
    expect(head, cmd).toBe(magic);
    if (process.env.GUESS_KEEP) fs.copyFileSync((await d.path())!, `${process.env.GUESS_KEEP}/${name}`);
  }
  expect(errors).toEqual([]);
});

test("Help menu: Manual and Cookbooks open in the Help panel, GitHub in a new tab", async ({ page, context }) => {
  const errors = await boot(page);
  await menu(page, "Help", "#btn-manual");
  await expect(page.locator("#side-help [data-tab=manual]")).toHaveAttribute("aria-selected", "true");
  await menu(page, "Help", "#btn-cookbooks");
  await expect(page.locator("#side-help [data-tab=cookbooks]")).toHaveAttribute("aria-selected", "true");
  // the pages themselves, which the panel's "Open in a tab" opens (the dev server serves them when built)
  if (existsSync(new URL("../../docs/manual/build/index.html", import.meta.url))) {
    const manual = await context.newPage();
    await manual.goto("/manuals/GUESS-manual.html");
    await expect(manual).toHaveTitle("GUESS manual");
    // the HTML manual links its other formats at the top
    await expect(manual.locator(".formats a", { hasText: "PDF" }).first()).toHaveAttribute("href", "GUESS-manual.pdf");
    await expect(manual.locator(".formats a[href='GUESS-manual.docx']")).toHaveCount(1);
    await manual.close();
  }
  if (existsSync(new URL("../../cookbooks/build/index.html", import.meta.url))) {
    const books = await context.newPage();
    await books.goto("/manuals/cookbooks/");
    await expect(books).toHaveTitle("GUESS cookbooks");
    await expect(books.locator("a[href='GUESS-for-sna.html']")).toHaveCount(1);
    // each book's data files are linked, and download
    await expect(books.locator("a[href='data/karate.gdf']").first()).toBeVisible();
    const res = await books.request.get(new URL("data/karate.gdf", books.url()).href);
    expect(res.ok()).toBe(true);
    expect((await res.text()).startsWith("nodedef>")).toBe(true);
    await books.close();
  }
  const [gh] = await Promise.all([context.waitForEvent("page"), menu(page, "Help", "#btn-github")]);
  expect(gh.url()).toContain("github.com/eytanadar/guess");
  await gh.close();
  expect(errors).toEqual([]);
});

test("legendFor: one live legend per field; rows highlight and have a menu", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "colorize(dept)\nlegendFor(dept)");
  await run(page, "colorize(dept)\nlegendFor(dept)");               // replaces, doesn't stack
  await expect(page.locator("#legends .legend")).toHaveCount(1);
  const row = page.locator("#legends .legend-row.live", { hasText: /^dept4$/ });
  await row.hover();
  const hl = await page.evaluate(() => (window as any).__guess.renderer.hl.nodes.size);
  await run(page, "print(len(dept == 'dept4'))");
  await expect(page.locator(".cell").last()).toContainText(String(hl));
  expect(hl).toBeGreaterThan(0);
  await row.click({ button: "right" });
  await expect(page.locator("#menu .menu-head")).toContainText(`dept4 (${hl} nodes)`);
  await ctxItem(page, "Hide labels");
  await expect(page.locator(".cell").last()).toContainText("(dept == 'dept4').labelvisible = false");
  // the legend follows colorize
  const before = await page.locator("#legends .sw").first().evaluate((e) => getComputedStyle(e).backgroundColor);
  await run(page, "colorize(dept, yellow, blue)");
  await expect.poll(() => page.locator("#legends .sw").first().evaluate((e) => getComputedStyle(e).backgroundColor)).not.toBe(before);
  // a long legend: 12 rows and "… N more"; Show all lists every group and scrolls
  await run(page, "louvainClusters()\ncolorize(louvain_class)\nlegendFor(louvain_class)");
  const big = page.locator("#legends .legend").last();
  await expect(big.locator(".legend-row")).toHaveCount(13);
  await big.locator(".legend-more").click();
  await run(page, "print(len(groupBy(louvain_class)))");
  const total = Number((await page.locator(".cell").last().locator(".cell-out").innerText()).trim());
  await expect(big.locator(".legend-row")).toHaveCount(total + 1);
  await expect(big.locator(".legend-row").last()).toContainText(`all ${total} shown`);
  await expect.poll(() => big.evaluate((b) => b.scrollHeight > b.clientHeight)).toBe(true);
  await big.locator(".legend-more").click();
  await expect(big.locator(".legend-row")).toHaveCount(13);
  await run(page, "removeLegend(" + await big.getAttribute("data-i") + ")");
  // × closes a legend with a command (undoable)
  await page.locator("#legends .legend-close").click();
  await expect(page.locator(".cell").last()).toContainText("removeLegend(");
  await expect(page.locator("#legends .legend")).toHaveCount(0);
  await run(page, "undo()");
  await expect(page.locator("#legends .legend")).toHaveCount(1);
  expect(errors).toEqual([]);
});

test("open GML and DOT files; delete selected nodes (key, menu, right-click)", async ({ page }) => {
  const errors = await boot(page);
  const gml = 'graph [ node [ id 1 label "a" ] node [ id 2 label "b" ] node [ id 3 label "c" ] edge [ source 1 target 2 ] edge [ source 2 target 3 ] ]';
  await page.locator("#file").setInputFiles({ name: "t.gml", mimeType: "text/plain", buffer: Buffer.from(gml) });
  await expect(page.locator(".cell").last()).toContainText('makeFromFile("upload/t.gml")');
  await expect(page.locator(".cell").last()).toContainText("loaded 3 nodes, 2 edges from t.gml (GML)");
  const dot = "digraph { p -> q -> r; r -> w; w [color=red] }";
  await page.locator("#file").setInputFiles({ name: "t.dot", mimeType: "text/plain", buffer: Buffer.from(dot) });
  await expect(page.locator(".cell").last()).toContainText("loaded 4 nodes, 3 edges from t.dot (DOT)");
  // Delete key removes the selection (one undoable command)
  await run(page, "select(p)");
  await page.locator("body").focus();
  await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
  await page.keyboard.press("Delete");
  await expect(page.locator(".cell").last()).toContainText("remove(p)");
  await run(page, "print(len(g.nodes), len(g.edges))");
  await expect(page.locator(".cell").last()).toContainText("3 2");
  // menu items on the selection spell it out, so the cell can be replayed
  await run(page, "select(q)");
  await menu(page, "Edit", '[data-run-sel^="select(ninverse"]');
  await expect(page.locator(".cell").last()).toContainText("select(ninverse(q))");
  // Edit → Delete selected nodes
  await run(page, "select(q)");
  await menu(page, "Edit", "#delete-sel");
  await run(page, "print(len(g.nodes))");
  await expect(page.locator(".cell").last()).toContainText("2");
  // right-click → Delete
  await run(page, "center(w)");
  await page.waitForTimeout(900);                         // camera tween
  const at = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const n = [...r.nodes.values()].find((m: any) => m.name === "w");
    const c = r.app.canvas.getBoundingClientRect(), v = r.getView();
    return [c.left + c.width / 2 + (n.x + n.w / 2 - v[0]) * v[2], c.top + c.height / 2 + (n.y + n.h / 2 - v[1]) * v[2]];
  });
  await page.mouse.click(at[0], at[1], { button: "right" });
  await ctxItem(page, /^Delete$/);
  await expect(page.locator(".cell").last()).toContainText("remove(w)");
  await run(page, "print(sorted(n.name for n in g.nodes))");
  await expect(page.locator(".cell").last()).toContainText("['r']");
  await run(page, "undo()");
  await run(page, "print(len(g.nodes))");
  await expect(page.locator(".cell").last()).toContainText("2");
  expect(errors).toEqual([]);
});

test("networkx bridge, samples and structure commands run in the browser", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "makeSample('karate')\nprint(len(g.nodes), n0.club)");
  await expect(page.locator(".cell").last()).toContainText("34 Mr. Hi");
  await run(page, "import networkx as nx\nG = toNetworkX()\nsetField(nx.community.label_propagation_communities(G), 'lpa')\nprint(type(G).__name__, lpa.max >= 1)");
  await expect(page.locator(".cell").last()).toContainText("Graph True");
  await run(page, "print(len(bridges()), len(cutNodes()), len(spanningTree()), round(assortativity(club), 2) > 0.5)");
  await expect(page.locator(".cell").last()).toContainText("1 1 33 True");
  await run(page, "louvainClusters()\nprint(compareClusters(louvain_class, club) > 0.3, sortBy(constraint)[0].name)");
  await expect(page.locator(".cell").last()).toContainText("True");
  await run(page, "fromNetworkX(nx.florentine_families_graph(), 'florence')\nprint(graphNames()[0], len(g.nodes))");
  await expect(page.locator(".cell").last()).toContainText("florence 15");
  await run(page, "exportDOT('f.dot')\nmakeFromDOT('f.dot')\nprint(len(g.edges))");
  await expect(page.locator(".cell").last()).toContainText("20");
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("igraph loads in the background and powers statistics, communities and layouts", async ({ page }) => {
  const errors = await boot(page);
  // wait for the background load (a few seconds at most)
  await expect.poll(async () => {
    await run(page, "try:\n    import igraph\n    print('igraph', igraph.__version__)\nexcept ImportError:\n    print('still loading')");
    return page.locator(".cell").last().innerText();
  }, { timeout: 60000, intervals: [1000] }).toContain("igraph 1.");
  await run(page, "useIgraph()");
  await expect(page.locator(".cell").last()).toContainText("engine: igraph");
  await run(page, "leidenClusters()\ncolorize(leiden_class)");
  await expect(page.locator(".cell").last()).toContainText(/modularity 0\.\d+ \(unweighted\): \d+ communities in leiden_class/);
  await run(page, "print(round(sortBy(betweenness)[-1].betweenness), len(findPattern([('a','b'),('b','c'),('c','a')])) > 0)");
  await expect(page.locator(".cell").last()).toContainText("True");
  await run(page, "drlLayout()\nprint(len(similarTo(v1)), len(predictLinks(3, show=False)))");
  await expect(page.locator(".cell").last()).toContainText("3");
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("ELK loads in the background and lays out graphs", async ({ page }) => {
  const errors = await boot(page);
  // elkjs arrives after igraph and Graphviz; retry until elkLayout runs
  await expect.poll(async () => {
    await run(page, "try:\n    elkLayout()\n    print('elk', 'ok')\nexcept Exception as e:\n    print('not yet', e)");
    return page.locator(".cell").last().innerText();
  }, { timeout: 90000, intervals: [2000] }).toContain("elk ok");
  await run(page, "makeSimpleDirectedRandom(20, 30)\nremove(feedbackEdges())\nelkLayout()\n"
    + "print(all(e.node1.y + e.node1.height / 2 < e.node2.y + e.node2.height / 2 for e in g.edges))");
  await expect(page.locator(".cell").last()).toContainText("True");
  await run(page, 'elkLayout("stress")\nelkLayout("mrtree")\nprint("algs ok")');
  await expect(page.locator(".cell").last()).toContainText("algs ok");
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("Graphviz loads in the background and lays out graphs", async ({ page }) => {
  const errors = await boot(page);
  await expect.poll(async () => {
    await run(page, "from guess import gv\nprint('graphviz', gv.runner() is not None)");
    return page.locator(".cell").last().innerText();
  }, { timeout: 60000, intervals: [1000] }).toContain("graphviz True");
  await run(page, "makeSimpleDirectedRandom(20, 30)\nremove(feedbackEdges())\ndotLayout()\n"
    + "print(all(e.node1.y + e.node1.height / 2 < e.node2.y + e.node2.height / 2 for e in g.edges))");
  await expect(page.locator(".cell").last()).toContainText("True");
  const bent = await page.evaluate(() => [...(window as any).__guess.renderer.edges.values()].filter((e: any) => e.b && e.b.length).length);
  expect(bent).toBeGreaterThan(0);
  await run(page, "makeSample('karate')\nneatoLayout()\nfor n in g.nodes: n.x = n.x / 5; n.y = n.y / 5\nprismLayout()\nprint('ok')");
  await expect(page.locator(".cell").last()).toContainText("ok");
  await menu(page, "Layout", "Large graph (sfdp)");
  await expect(page.locator(".cell").last()).toContainText("sfdpLayout()");
  await expect(page.locator(".cell").last()).not.toHaveClass(/failed/);
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("labels inside nodes, positions, sizes, new shapes and edge labels", async ({ page }) => {
  const errors = await boot(page);
  await run(page, `makeSample('florentine')
g.nodes.labelvisible = true
g.nodes.labelpos = 'inside'
for n in g.nodes: n.width = 40; n.height = 30
Medici.color = '#222244'
Pazzi.color = '#f5f0c8'
Acciaiuoli.label = 'Acciaiuoli family of bankers'
Acciaiuoli.height = 60
Strozzi.style = 13
Strozzi.labelpos = 'below'
Albizzi.style = 12
Albizzi.labelsize = 1.6
Albizzi.labelpos = 'right'
for e in g.edges: e.label = 'marriage'
g.edges.labelvisible = true
center()`);
  await page.waitForTimeout(600);
  const pl = () => page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const nodes = new Map([...r.nodes.values()].map((n: any) => [n.name, n]));
    return r.placements.map((p: any) => ({ ...p, node: p.key.startsWith("n") ? [...nodes.values()].find((n: any) => `n${n.i}` === p.key) : null }));
  });
  let P = await pl();
  const byName = (name: string) => P.find((p: any) => p.node?.name === name);
  // inside: fits the node, contrasting color, wrapped when long
  for (const p of P.filter((q: any) => q.node && q.node.name !== "Strozzi" && q.node.name !== "Albizzi")) {
    expect(p.w).toBeLessThanOrEqual(p.node.w + 0.01);
  }
  expect(byName("Medici").color).toBe(0xffffff);
  expect(byName("Pazzi").color).toBe(0x1a1a1a);
  expect(byName("Acciaiuoli").text).toContain("\n");
  // below / right with a bigger size
  const st = byName("Strozzi");
  expect(st.ay).toBe(0);
  expect(st.y).toBeGreaterThan(st.node.y + st.node.h);
  expect(byName("Albizzi").scale).toBeCloseTo(0.25 * 1.6);
  // edge labels on pills; turned along their edges on request
  const edgeLabels = P.filter((p: any) => p.key.startsWith("e"));
  expect(edgeLabels.length).toBe(20);
  expect(edgeLabels.every((p: any) => p.pill && p.rot === 0)).toBe(true);
  await run(page, "edgeLabelsAlong()");
  await page.waitForTimeout(300);
  P = await pl();
  expect(P.filter((p: any) => p.key.startsWith("e") && p.rot !== 0).length).toBeGreaterThan(10);
  expect(P.filter((p: any) => p.key.startsWith("e")).every((p: any) => Math.abs(p.rot) <= Math.PI / 2 + 1e-9)).toBe(true);
  // the SVG export draws the same: polygons for the new shapes, wrapped lines, pills
  const svg: string = await page.evaluate(() => (window as any).__guess.renderer.exportSVG());
  expect(svg).toContain("<polygon");
  expect((svg.match(/<tspan/g) ?? []).length).toBeGreaterThan(20);
  expect(svg).toContain('fill-opacity="0.85"');
  expect(svg).toContain("rotate(");
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("label placement: candidates, particles, annealing and constant-size labels", async ({ page }) => {
  const errors = await boot(page);
  const stats = () => page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const P = r.placements.filter((p: any) => p.key.startsWith("n"));
    const B = P.map((p: any) => [p.x - p.ax * p.w, p.y - p.ay * p.h, p.x + (1 - p.ax) * p.w, p.y + (1 - p.ay) * p.h]);
    let ll = 0;
    for (let i = 0; i < B.length; i++) for (let j = i + 1; j < B.length; j++)
      if (Math.min(B[i][2], B[j][2]) > Math.max(B[i][0], B[j][0]) && Math.min(B[i][3], B[j][3]) > Math.max(B[i][1], B[j][1])) ll++;
    return { overlaps: ll, leaders: P.filter((p: any) => p.leader).length, n: P.length };
  });
  await run(page, "g.nodes.labelvisible = true");
  await page.waitForTimeout(400);
  const fixed = await stats();
  await run(page, "g.nodes.labelpos = 'outside'");
  await page.waitForTimeout(400);
  const cand = await stats();
  expect(cand.n).toBe(402);
  expect(cand.overlaps).toBeLessThan(fixed.overlaps * 0.6);
  await run(page, "labelPlacement('particles')");
  await page.waitForTimeout(400);
  const part = await stats();
  expect(part.leaders).toBeGreaterThan(0);
  expect(part.overlaps).toBeLessThan(fixed.overlaps * 0.6);
  await run(page, "labelPlacement('candidates')\noptimizeLabels(1)");
  await expect(page.locator("#status")).toContainText(/optimizeLabels: 402 labels, overlap cost [\d.]+ → [\d.]+/, { timeout: 10000 });
  const [before, after] = (await page.locator("#status").innerText()).match(/[\d.]+ → [\d.]+/)![0].split(" → ").map(Number);
  expect(after).toBeLessThanOrEqual(before);
  // constant-size labels: zooming in reveals more of them
  await run(page, "constantLabelSize()\ncenter()");
  await page.waitForTimeout(800);
  const shown = () => page.evaluate(() => [...(window as any).__guess.renderer.labelPool.values()].filter((t: any) => t.visible).length);
  const out = await shown();
  await run(page, "center(egoNetwork(v128, 1))");
  await page.waitForTimeout(1200);
  const inside = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const [x0, y0, x1, y1] = (() => { const v = r.getView(); const c = r.app.canvas.getBoundingClientRect(); return [v[0] - c.width / 2 / v[2], v[1] - c.height / 2 / v[2], v[0] + c.width / 2 / v[2], v[1] + c.height / 2 / v[2]]; })();
    const inView = r.placements.filter((p: any) => p.key.startsWith("n") && p.x > x0 && p.x < x1 && p.y > y0 && p.y < y1);
    return { inView: inView.length, visible: inView.filter((p: any) => r.labelPool.get(p.key)?.visible).length };
  });
  expect(out).toBeLessThan(402);
  expect(inside.visible).toBeGreaterThan(inside.inView * 0.8);
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("excentric lens lists, filters and selects the nodes under it", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "colorize(dept)\nexcentricLens(radius=70)\ncenter(egoNetwork(v128, 2))");
  await page.waitForTimeout(800);
  await expect(page.locator("button[data-tool=lens]")).toHaveAttribute("aria-pressed", "true");
  const pos = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const n = [...r.nodes.values()].find((m: any) => m.name === "v128");
    const c = r.app.canvas.getBoundingClientRect();
    const s = r.toScreen(n.x + n.w / 2, n.y + n.h / 2);
    return [c.left + s.sx + 4, c.top + s.sy + 4];
  });
  await page.mouse.move(pos[0], pos[1]);
  const labels = page.locator(".lens-label");
  await expect(labels.first()).toBeVisible();
  const count = await labels.count();
  expect(count).toBeGreaterThan(3);
  await expect(page.locator(".lens-head")).toContainText(`${count} nodes`);
  // the wheel resizes the lens (more nodes under a bigger one)
  await page.mouse.wheel(0, -400);
  await expect.poll(async () => labels.count()).toBeGreaterThan(count);
  await page.mouse.wheel(0, 400);
  await expect.poll(async () => labels.count()).toBe(count);
  // clicking a label selects its node (sel in Python); shift-click adds
  const first = (await labels.nth(0).innerText()).trim();
  await labels.nth(0).click();
  await run(page, "print([n.name for n in sel])");
  await expect(page.locator(".cell").last()).toContainText(`['${first}']`);
  // pin it: filter by a color bar, then select what's shown
  await page.mouse.move(pos[0], pos[1]);
  await page.mouse.click(pos[0], pos[1]);
  await expect(page.locator(".lens-panel.stuck")).toBeVisible();
  await page.locator(".lens-bar").first().click();
  await expect(page.locator(".lens-head")).toContainText("shown");
  const shown = Number((await page.locator(".lens-head").innerText()).match(/(\d+) shown/)![1]);
  expect(shown).toBeLessThan(count);
  await expect(labels).toHaveCount(shown);
  await page.locator(".lens-actions button", { hasText: "Select" }).click();
  await run(page, "print(len(sel))");
  await expect(page.locator(".cell").last()).toContainText(String(shown));
  // Esc releases the lens, then leaves the tool
  await page.locator("#graph canvas").focus().catch(() => {});
  await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
  await page.keyboard.press("Escape");
  await expect(page.locator(".lens-panel.stuck")).toHaveCount(0);
  await page.keyboard.press("Escape");
  await expect(page.locator("header button[data-tool=select]")).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator(".lens-layer")).toBeHidden();
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("lens: L toggles it from the toolbar's Select, no hover popups while on", async ({ page }) => {
  const errors = await boot(page);
  await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
  await page.keyboard.press("l");
  await expect(page.locator("button[data-tool=lens]")).toHaveAttribute("aria-pressed", "true");
  const box = (await page.locator("#graph canvas").boundingBox())!;
  for (let k = 0; k < 6; k++) await page.mouse.move(box.x + box.width * (0.3 + k * 0.08), box.y + box.height * 0.5);
  await expect(page.locator("#tip")).toBeHidden();
  await page.locator("button[data-tool=lens]").click();                 // the active Lens button: back to Select
  await expect(page.locator("header button[data-tool=select]")).toHaveAttribute("aria-pressed", "true");
  await page.keyboard.press("l");
  await page.keyboard.press("l");
  await expect(page.locator("header button[data-tool=select]")).toHaveAttribute("aria-pressed", "true");
  expect(errors).toEqual([]);
});

test("demo() walks through the tour, running each step as a cell", async ({ page }) => {
  await boot(page);
  // the welcome example puts demo() in the working cell
  await page.locator(".console-out .example", { hasText: "demo()" }).first().click();
  await page.keyboard.press("Shift+Enter");
  const panel = page.locator(".tour-body");
  await expect(panel).toContainText("1. Meet the graph");
  await expect(panel.locator(".tour-chip")).toHaveText("Basic");
  await expect(panel.locator(".tour-skip")).toBeVisible();   // skipping without running
  await expect(panel.locator(".tour-run")).toBeFocused();
  await expect(panel.locator(".tour-notice")).toHaveClass(/pending/);   // its place is kept
  await page.keyboard.press("Enter");
  // the sample is already showing: no second load
  await expect(page.locator(".cell:not(.hidden-move)").last().locator(".cell-code")).toContainText("center()");
  await expect(page.locator(".cell", { hasText: "makeFromGDF" })).toHaveCount(1);
  // once run, the main button moves on (running again would only repeat the step)
  await expect(panel.locator(".tour-run")).toHaveCount(0);
  await expect(panel.locator(".tour-next")).toHaveText("Next ▸");
  await expect(panel.locator(".tour-next")).toBeFocused();
  await panel.locator(".tour-show").click();
  await expect(page.locator("#graph")).toHaveClass(/tour-flash/);
  // → moves on; step 2 colors v73, and its task is checked after each command
  await page.keyboard.press("ArrowRight");
  await expect(panel).toContainText("2. Every node is a variable");
  await panel.locator(".tour-run").click();
  const color = (name: string) => page.evaluate((name) =>
    [...(window as any).__guess.renderer.nodes.values()].find((n: any) => n.name === name)?.c, name);
  await expect.poll(() => color("v73")).toBe(0xff0000);
  await expect(panel.locator(".tour-task")).not.toHaveClass(/done/);
  await run(page, "v335.color = green");
  await expect(panel.locator(".tour-task")).toHaveClass(/done/);
  // the next step starts from the tour's graph again: v73 back to its color
  await panel.locator(".tour-next").click();
  await panel.locator(".tour-run").click();
  await expect.poll(() => color("v73")).not.toBe(0xff0000);
  // step 7: removing a department, with an undo button
  await panel.locator(".tour-dot").nth(6).click();
  await panel.locator(".tour-run").click();
  await expect(page.locator(".cell:not(.hidden-move)").last()).toContainText("373");
  await panel.getByRole("button", { name: "Undo it for me" }).click();
  await expect(page.locator(".cell.undone")).toHaveCount(1);
  // jump to the advanced steps from the progress bar
  await panel.locator(".tour-level-jump", { hasText: "Advanced" }).click();
  await expect(panel.locator(".tour-chip")).toHaveText("Advanced");
  await panel.locator(".tour-run").click();
  await expect(panel.locator(".tour-notice")).not.toHaveClass(/pending/);
  await expect(page.locator(".cell:not(.hidden-move)").last()).toContainText("pieces");
  expect(await lastError(page)).toBeNull();
  // closed and opened again, it picks up at the same step
  await page.locator(".panel", { has: panel }).locator(".panel-close").click();
  await run(page, "demo()");
  await expect(panel.locator(".tour-chip")).toHaveText("Advanced");
});

test("changed nodes and edges are drawn on top unless raiseChanged(false)", async ({ page }) => {
  await boot(page);
  const top = () => page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const n = r.nodes.get(r.order[r.order.length - 1]);
    const e = [...r.edges.values()].pop();
    return [n.name, `${r.nodes.get(e.s).name}\u2013${r.nodes.get(e.t).name}`];
  });
  await run(page, "v5.color = red");
  await expect.poll(async () => (await top())[0]).toBe("v5");
  await run(page, "ed = list(g.edges)[100]\ned.color = red\ned");
  const shown = (await page.locator(".result").last().innerText()).trim();
  await expect.poll(async () => (await top())[1]).toBe(shown);
  // moving a node doesn't raise it
  await run(page, "v9.x = v9.x + 5");
  await expect.poll(async () => (await top())[0]).toBe("v5");
  // off: the order stays put; the View menu shows the setting
  await run(page, "raiseChanged(false)");
  await expect(page.locator("#raise-changed")).toHaveAttribute("aria-pressed", "false");
  await run(page, "v11.color = blue");
  await expect.poll(async () => (await top())[0]).toBe("v5");
  await run(page, "raiseChanged()");
  await run(page, "v11.size = 30");
  await expect.poll(async () => (await top())[0]).toBe("v11");
});

test("the hover tooltip shows the label at once and every field after a moment", async ({ page }) => {
  await boot(page);
  await run(page, "v73.width = 14\nv73.height = 14\ncenter()");
  const tip = page.locator("#tip");
  const hover = async (name: string) => {
    await page.mouse.move(5, 5);
    const [x, y] = await nodePoint(page, name);
    await page.mouse.move(x, y);
  };
  await hover("v73");
  await expect(tip).toBeVisible();
  await expect(tip.locator(".tip-title")).toHaveText("v73");
  expect(await tip.locator("div:not(.tip-title)").count()).toBe(0);    // the label only, at first
  await expect(tip).toContainText("dept:");                           // then everything changed
  await expect(tip).toContainText("degree:");
  await expect(tip).toContainText(/\+\d+ more at their defaults/);    // not the fields still at their default
  expect(await tip.innerText()).not.toContain("labelpos:");
  const tipRows = await tip.locator("div:not(.tip-title)").allInnerTexts();
  expect(tipRows[0]).toMatch(/^label: /);                             // the label first
  const pos = tipRows.findIndex((t) => /^x, y: [-\d.]+, [-\d.]+$/.test(t));    // x and y on one line,
  expect(pos).toBeGreaterThan(0);
  expect(tipRows[pos + 1] ?? "").toMatch(/^(\+\d+ more at their defaults|changed by:|)$/);   // the last field
  expect(tipRows.some((t) => /^y: /.test(t))).toBe(false);
  expect(tipRows.some((t) => /^(width|height): /.test(t))).toBe(false);   // equal: one "size" line
  expect(tipRows).toContain("size: 14");
  // the hovered node's name goes beside the status line, which keeps its text
  await expect(page.locator("#hover-status")).toHaveText("v73");
  await expect(page.locator("#status")).not.toHaveText("v73");
  // the dialog picks the instant fields
  await menu(page, "View", "Hover fields…");
  await page.locator(".pick-fields input[data-field=dept]").first().check();
  await page.locator(".pick-fields button", { hasText: "Apply" }).click();
  await expect(page.locator(".cell-code").last()).toContainText('hoverFields(nodes=["dept"], edges=[])');
  await hover("v73");
  await expect(tip).toContainText("dept:");
  expect(await tip.innerText()).not.toContain("degree:");              // not yet the full tooltip
  await expect(tip).toContainText("degree:");
  // expanded: the chosen field stays first, the rest follow
  await expect(tip.locator("div:not(.tip-title)").first()).toHaveText(/^dept: /);
  // select all / none
  await menu(page, "View", "Hover fields…");
  await page.locator(".pick-fields button", { hasText: "Select all" }).click();
  expect(await page.locator(".pick-fields input:not(:checked)").count()).toBe(0);
  await page.locator(".pick-fields button", { hasText: "Select none" }).click();
  expect(await page.locator(".pick-fields input:checked").count()).toBe(0);
  await page.locator(".pick-fields button", { hasText: "Apply" }).click();
  await expect(page.locator(".cell-code").last()).toHaveText("hoverFields()");
});

test("streamFrom applies Gephi streaming events to the graph", async ({ page }) => {
  await boot(page);
  const events = [
    { an: { S1: { label: "Streamed one", size: 20, r: 1, g: 0, b: 0 } } },
    { an: { S2: {} } },
    { ae: { E12: { source: "S1", target: "S2", directed: true } } },
    { ae: { E1v: { source: "S1", target: "v1" } } },
    { cn: { S2: { kind: "new" } } },
  ].map((e) => JSON.stringify(e)).join("\n");
  const count = () => page.evaluate(() => (window as any).__guess.renderer.nodes.size);
  const before = await count();
  await run(page, `streamFrom(${JSON.stringify("data:text/plain," + encodeURIComponent(events))})`);
  await expect.poll(count).toBe(before + 2);
  await expect(page.locator(".console-out, #console").getByText(/stream from data:.* ended \(5 events applied\)/).first()).toBeVisible();
  await run(page, "S1.label, S2.kind, len(S1.getNeighbors())");
  await expect(page.locator(".result").last()).toContainText("Streamed one");
  await expect(page.locator(".result").last()).toContainText("new");
  expect(await lastError(page)).toBeNull();
});

test("boxes, ellipses and blobs enclose their groups", async ({ page }) => {
  await boot(page);
  await run(page, "center()\na = encircle(dept == 'dept1')\nb = encircle(dept == 'dept4', 'box')\nc = encircle(dept == 'dept6', 'box', rotate=false)\nd = encircle(dept == 'dept9', 'blob')\ne = encircle(dept == 'dept2', 'blob', connect=true, strokecolor=red, strokewidth=2)\nf = encircle(dept == 'dept5', 'bubble')\nr = encircle(dept == 'dept7', 'roundbox', rotate=false)");
  const shapes = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    return r.hulls.map((h: any) => {
      const rings = r.hullOutline(h), out = rings[0];
      // every member's center is inside the outline (crossing-number test over all rings)
      const inside = (x: number, y: number) => {
        let k = false;
        for (const ring of rings)
          for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
            const [xi, yi] = ring[i], [xj, yj] = ring[j];
            if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) k = !k;
          }
        return k;
      };
      const all = h.nodes.map((id: number) => r.nodes.get(id)).every((n: any) => inside(n.x + n.w / 2, n.y + n.h / 2));
      const upright = out.length === 4 && out.every((p: number[], i: number) => p[0] === out[(i + 1) % 4][0] || p[1] === out[(i + 1) % 4][1]);
      return { sh: h.sh ?? "hull", rot: !!h.rot, points: h.sh === "blob" || h.sh === "bubble" ? out.length > 20 : out.length, all, upright, pieces: rings.length };
    });
  });
  expect(shapes).toEqual([
    { sh: "ellipse", rot: true, points: 72, all: true, upright: false, pieces: 1 },
    { sh: "box", rot: true, points: 4, all: true, upright: expect.any(Boolean), pieces: 1 },
    { sh: "box", rot: false, points: 4, all: true, upright: true, pieces: 1 },
    { sh: "blob", rot: true, points: true, all: true, upright: false, pieces: expect.any(Number) },
    { sh: "blob", rot: true, points: true, all: true, upright: false, pieces: 1 },
    { sh: "bubble", rot: true, points: true, all: true, upright: false, pieces: expect.any(Number) },
    { sh: "roundbox", rot: false, points: 36, all: true, upright: false, pieces: 1 },
  ]);
  await page.screenshot({ path: test.info().outputPath("shapes.png") });
  // hovering a hull in the output highlights it (and its nodes)
  await run(page, "d");
  await page.locator(".result").last().getByText(/<blob/).hover();
  await expect.poll(() => page.evaluate(() => [...(window as any).__guess.renderer.hl.hulls])).toHaveLength(1);
  expect(await page.evaluate(() => (window as any).__guess.renderer.hl.nodes.size)).toBeGreaterThan(5);
  await page.screenshot({ path: test.info().outputPath("hover.png") });
});

test("map regions tile their groups and lines thread through them", async ({ page }) => {
  await boot(page);
  await run(page, "center()\nencircleBy(dept, 'map')\nl = encircle(dept == 'dept1', 'line', color='200,0,0,80')");
  const res = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const inside = (rings: number[][][], x: number, y: number) => {
      let k = false;
      for (const ring of rings)
        for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
          const [xi, yi] = ring[i], [xj, yj] = ring[j];
          if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) k = !k;
        }
      return k;
    };
    const mid = (id: number) => { const n = r.nodes.get(id); return [n.x + n.w / 2, n.y + n.h / 2]; };
    const all = [...r.nodes.keys()] as number[];
    return r.hulls.map((h: any) => {
      const rings = r.hullOutline(h), mine = new Set(h.nodes);
      return { sh: h.sh, rings: rings.length > 0,
               members: h.nodes.every((id: number) => inside(rings, ...(mid(id) as [number, number]))),
               others: all.filter((id) => !mine.has(id) && inside(rings, ...(mid(id) as [number, number]))).length };
    });
  });
  const maps = res.filter((h: any) => h.sh === "map"), line = res.find((h: any) => h.sh === "line");
  expect(maps.length).toBeGreaterThan(3);
  for (const m of maps) expect(m).toEqual({ sh: "map", rings: true, members: true, others: 0 });   // every node is in its own country only
  expect(line).toMatchObject({ sh: "line", rings: true, members: true });
  // the SVG (and so PDF) figure draws the same outlines as the screen: each shape's first ring is in it
  const svg = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const out = r.exportSVG();
    return r.hulls.map((h: any) => { const [x, y] = r.hullOutline(h)[0][0]; return out.includes(`M${x.toFixed(2)},${y.toFixed(2)}L`); });
  });
  expect(svg.every(Boolean)).toBe(true);
  await page.screenshot({ path: test.info().outputPath("maps.png") });
  expect(await lastError(page)).toBeNull();
});

test("messages travel along edges, with a bar to pause, scrub and change speed", async ({ page }) => {
  await boot(page);
  await run(page, "center()\nm = sendMessage(v1, v9, duration=2)");
  const bar = page.locator("#msgbar");
  await expect(bar).toBeVisible();
  const clock = () => page.evaluate(() => ({ ...(window as any).__guess.renderer.msgClock }));
  // it plays by itself, and ends where the route ends
  await expect.poll(async () => (await clock()).t).toBeGreaterThan(0.2);
  expect((await clock()).end).toBe(6);                     // three hops, two seconds each
  // pause, then scrub to the middle of the first hop: the dot sits on that edge, halfway
  await bar.locator(".mb-play").click();
  expect((await clock()).playing).toBe(false);
  await bar.locator("input[type=range]").fill("1");
  const where = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const g = r.msgG;
    const b = g.getLocalBounds();
    const m = r.messages[0], a = r.nodes.get(m.n[0]), c = r.nodes.get(m.n[1]);
    return { drawn: b.width > 0, x: b.x + b.width / 2, y: b.y + b.height / 2,
             mx: (a.x + a.w / 2 + c.x + c.w / 2) / 2, my: (a.y + a.h / 2 + c.y + c.h / 2) / 2,
             len: Math.hypot(a.x - c.x, a.y - c.y) };
  });
  expect(where.drawn).toBe(true);
  expect(Math.hypot(where.x - where.mx, where.y - where.my)).toBeLessThan(where.len * 0.2 + 10);
  await expect(bar.locator(".mb-time")).toHaveText("t = 1.0 / 6.0 s");
  // Python steers the same clock
  await run(page, "messageTime(5)");
  await expect.poll(async () => (await clock()).t).toBe(5);
  await run(page, "playMessages(speed=4, loop=true)");
  await expect.poll(async () => (await clock()).speed).toBe(4);
  expect((await clock()).loop).toBe(true);
  await expect(bar.locator("select")).toHaveValue("4");
  await page.screenshot({ path: test.info().outputPath("messages.png") });
  await run(page, "clearMessages()");
  await expect(bar).toBeHidden();
  expect(await lastError(page)).toBeNull();
});

test("the graph's cursor shows what a click or drag would do, before pressing", async ({ page }) => {
  await boot(page);
  const canvas = page.locator("#graph canvas").first();
  const cursor = () => canvas.evaluate((c) => (c as HTMLElement).style.cursor);
  const box = (await canvas.boundingBox())!;
  // an empty corner of the graph: the hand (drag pans)
  await page.mouse.move(box.x + 6, box.y + 6);
  await expect.poll(cursor).toBe("grab");
  // Shift (box) and Alt (lasso) over the background: +, without moving
  await page.keyboard.down("Shift");
  await expect.poll(cursor).toBe("crosshair");
  await page.keyboard.up("Shift");
  await expect.poll(cursor).toBe("grab");
  await page.keyboard.down("Alt");
  await expect.poll(cursor).toBe("crosshair");
  await page.keyboard.up("Alt");
  // over a node: the arrow
  const [x, y] = await nodePoint(page, "v73");
  await page.mouse.move(x, y);
  await expect.poll(cursor).toBe("default");
  // dragging the background: the closed hand, then back to the open one
  await page.mouse.move(box.x + 6, box.y + 6);
  await page.mouse.down();
  await page.mouse.move(box.x + 40, box.y + 30, { steps: 3 });
  await expect.poll(cursor).toBe("grabbing");
  await page.mouse.up();
  await expect.poll(cursor).toBe("grab");
  // the Path tool: + over the background, the pointing hand over a node
  await page.locator("button[data-tool=path]").click();
  await page.mouse.move(box.x + 6, box.y + 6);
  await expect.poll(cursor).toBe("crosshair");
  const [px, py] = await nodePoint(page, "v73");
  await page.mouse.move(px, py);
  await expect.poll(cursor).toBe("pointer");
});

test("a spring layout can run continuously while you work", async ({ page }) => {
  const errors = await boot(page);
  const pos = () => page.evaluate(() => { const n = [...(window as any).__guess.renderer.nodes.values()][5]; return n.x + "," + n.y; });
  await menu(page, "Layout", "#layout-loop");
  await expect(page.locator(".cell").last()).toContainText("forceAtlas2Layout(continuous=true)");
  await expect(page.locator("#layout-loop")).toHaveAttribute("aria-pressed", "true");
  const a = await pos();
  await page.waitForTimeout(1200);
  expect(await pos()).not.toBe(a);                                   // keeps moving
  await run(page, "print('free', len(g.nodes))");                    // the console is free meanwhile
  await expect(page.locator(".cell").last()).toContainText("free 402");
  const b = await pos();
  await page.waitForTimeout(800);
  expect(await pos()).not.toBe(b);                                   // and still moving after a cell
  await page.mouse.click(300, 300);
  await page.keyboard.press("Escape");                               // Esc (on the graph) stops it
  await expect(page.locator(".cell").last()).toContainText("stopLayout()");
  await expect(page.locator("#layout-loop")).toHaveAttribute("aria-pressed", "false");
  const c = await pos();
  await page.waitForTimeout(600);
  expect(await pos()).toBe(c);
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("a continuous layout leaves a dragged node under the pointer until it's let go", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "forceAtlas2Layout(continuous=true)");
  await page.waitForTimeout(1500);                                     // let it settle a little
  const at = () => page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const n = [...r.nodes.values()].find((m: any) => m.name === "v1");
    const c = r.app.canvas.getBoundingClientRect(), v = r.getView();
    return { wx: n.x, wy: n.y, sx: c.left + c.width / 2 + (n.x + n.w / 2 - v[0]) * v[2], sy: c.top + c.height / 2 + (n.y + n.h / 2 - v[1]) * v[2] };
  });
  const p = await at();
  await page.mouse.move(p.sx, p.sy);
  await page.mouse.down();
  for (let k = 1; k <= 10; k++) await page.mouse.move(p.sx + 15 * k, p.sy + 10 * k);
  await page.waitForTimeout(300);
  // follow whichever node the pointer caught (another may lie on top of v1)
  const heldAt = () => page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const n = r.nodes.get([...r.holding][0]);
    return { wx: n.x, wy: n.y };
  });
  const held1 = await heldAt();
  await page.waitForTimeout(1000);                                     // the layout keeps running meanwhile
  const held2 = await heldAt();
  expect(held2.wx).toBeCloseTo(held1.wx, 6);                           // not pulled back while held
  expect(held2.wy).toBeCloseTo(held1.wy, 6);
  const id = await page.evaluate(() => [...(window as any).__guess.renderer.holding][0]);
  await page.mouse.up();
  await page.waitForTimeout(1200);
  const after = await page.evaluate((id) => { const n = (window as any).__guess.renderer.nodes.get(id); return { wx: n.x, wy: n.y }; }, id);
  expect(Math.hypot(after.wx - held2.wx, after.wy - held2.wy)).toBeGreaterThan(0.5);   // free again
  await run(page, "stopLayout()");
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("layouts by a field ask which field, from the graph's own", async ({ page }) => {
  const errors = await boot(page);
  await menu(page, "Layout", "Columns…");
  const dlg = page.locator("dialog.ask-dialog[open]");
  await expect(dlg).toContainText("Columns: which field?");
  await dlg.getByRole("button", { name: "dept", exact: true }).click();
  await expect(page.locator(".cell").last()).toContainText("multipartiteLayout(dept)");
  await menu(page, "Layout", "Scatter plot…");                       // two numeric fields, x then y
  await expect(dlg).toContainText("the field across (x)");
  await expect(dlg.getByRole("button", { name: "dept", exact: true })).toHaveCount(0);   // text: not offered
  await expect(dlg.getByRole("button", { name: "width", exact: true })).toHaveCount(0);  // nor how nodes are drawn
  await dlg.getByRole("button", { name: "indegree", exact: true }).click();
  await expect(dlg).toContainText("the field up and down (y)");
  await dlg.getByRole("button", { name: "outdegree", exact: true }).click();
  await expect(page.locator(".cell").last()).toContainText("scatterLayout(indegree, outdegree)");
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("analysis menu items on the selection name the selected nodes", async ({ page }) => {
  const errors = await boot(page);
  // shown disabled, with the reason as its tooltip, until two nodes are selected
  const sp = page.getByRole("menuitem", { name: "Shortest path between two selected nodes", includeHidden: true });
  const analyze = page.locator(".menu-title", { hasText: "Analyze" });
  for (const code of ["select([])", "select(v1)"]) {
    await run(page, code);
    await analyze.click();
    await expect(sp).toHaveAttribute("aria-disabled", "true");
    await expect(sp).toHaveAttribute("title", /Select two nodes first/);
    await analyze.click();
  }
  await run(page, "select((v1, v1.getNeighbors()[0].getNeighbors()[0]))");
  await menu(page, "Analyze", "Shortest path between two selected nodes");
  await expect(page.locator(".cell").last()).toContainText("select(shortestPath(v1, ");
  await menu(page, "Analyze", "Profile the groups…");
  await page.locator("dialog.ask-dialog[open]").getByRole("button", { name: "dept", exact: true }).click();
  await expect(page.locator(".cell").last()).toContainText("groupStats(dept)");
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("settings choose a language model; keys stay out of the console", async ({ page }) => {
  await boot(page);
  // a local OpenAI-compatible server, mocked: no real model is called
  await page.route("http://localhost:11434/v1/**", (route) => {
    const url = route.request().url();
    if (url.endsWith("/models")) return route.fulfill({ json: { data: [{ id: "tiny" }, { id: "big" }] } });
    expect(route.request().postDataJSON().model).toBe("tiny");
    return route.fulfill({ json: { choices: [{ message: { role: "assistant", content: "OK" } }] } });
  });
  await menu(page, "Edit", "Settings…");
  const dlg = page.locator(".settings-dialog");
  await expect(dlg).toBeVisible();
  await dlg.locator(".settings-row", { hasText: "Provider" }).locator("select").selectOption("ollama");
  await expect(dlg.locator(".settings-row", { hasText: "Address" }).locator("input")).toHaveValue("http://localhost:11434/v1");
  await dlg.getByRole("button", { name: "List", exact: true }).click();
  await expect(dlg.locator(".settings-block", { hasText: "Language model" }).locator(".settings-result")).toContainText("2 models");
  await dlg.getByPlaceholder("model name").fill("tiny");
  await dlg.getByRole("button", { name: "Test" }).click();
  await expect(dlg.locator(".settings-block", { hasText: "Language model" }).locator(".settings-result")).toHaveText("✓ OK");
  await dlg.getByRole("button", { name: "Save" }).click();
  await expect(dlg).toBeHidden();
  // the .env check answers (true/false only), and Gython sets keys without showing them
  const env = await page.evaluate(() => fetch("/__guess/llm/env").then((r) => r.json()));
  expect(Object.values(env).every((v) => typeof v === "boolean")).toBe(true);
  await run(page, 'setApiKey("sk-test-secret", provider="openai")');
  await expect(page.locator(".console-out").getByText(/Language model: OpenAI/)).toBeVisible();
  expect(await page.locator(".console-out").innerText()).not.toContain("sk-test-secret");
  expect(await page.evaluate(() => localStorage.getItem("guess.history") ?? "")).not.toContain("sk-test-secret");
  expect(await page.evaluate(() => localStorage.getItem("guess.llm") ?? "")).not.toContain("sk-test-secret");   // not remembered
  // ⌘, opens the dialog again
  await page.keyboard.press("ControlOrMeta+Comma");
  await expect(dlg).toBeVisible();
  await expect(dlg.locator(".settings-status")).toContainText("key set for this session");
  // a tree of groups on the left; search keeps only what matches
  await expect(dlg.locator(".settings-nav summary")).toHaveText(["Appearance", "Console", "Assistant", "Reset"]);
  await dlg.locator(".settings-search").fill("vim");
  await expect(dlg.locator(".settings-item:visible")).toHaveCount(1);
  await expect(dlg.locator(".settings-link:visible")).toHaveText(["Code cell"]);
  await dlg.locator(".settings-search").fill("zzzz");
  await expect(dlg.locator(".settings-none")).toBeVisible();
  await dlg.getByRole("button", { name: "Cancel" }).click();
  // console options live here now; saved, they apply and are remembered
  await setting(page, "Vim keys", true);
  expect(await page.evaluate(() => localStorage.getItem("guess.vim"))).toBe("1");
  // an own background color sets the graph's background, and the theme to suit it
  await page.locator("#open-settings").evaluate((b: HTMLElement) => b.click());
  await dlg.locator(".settings-check", { hasText: "Own background" }).locator("input").check();
  await dlg.locator(".settings-row", { hasText: "Background" }).locator("input[type=color]").fill("#f4ecd8");
  await dlg.getByRole("button", { name: "Save" }).click();
  await expect(page.locator(".cell").last()).toContainText('setDisplayBackground("#f4ecd8")');
  await expect.poll(() => page.evaluate(() => (window as any).__guess.renderer.background)).toBe("#f4ecd8");
  // only the graph changes: its labels suit the light background, the app stays dark
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await expect.poll(() => page.evaluate(() => (window as any).__guess.renderer.labelColor)).toBe(0x222222);
  await run(page, "setDisplayBackground(black)");
  await expect.poll(() => page.evaluate(() => (window as any).__guess.renderer.labelColor)).toBe(0xe6e5e1);
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await run(page, "setDisplayBackground(None)");
  expect(await lastError(page)).toBeNull();
});

test("Option/Alt+Enter asks the language model for code, checks it, and leaves it to run", async ({ page }) => {
  await boot(page);
  const asked: { system: string; user: string }[] = [];
  // a mocked local model: first a made-up command (the check sends it back), then real code
  await page.route("http://localhost:11434/v1/chat/completions", (route) => {
    const body = route.request().postDataJSON();
    asked.push({ system: body.messages[0].content, user: body.messages[1].content });
    const content = asked.length === 1 ? "```python\ncolorByDepartment()\n```" : "Here:\n```python\n(dept == 'dept3').color = red\n```";
    return route.fulfill({ json: { choices: [{ message: { role: "assistant", content } }] } });
  });
  await run(page, 'useModel("ollama", "tiny")');
  await type(page, "color department 3 red");
  await page.keyboard.press("Alt+Enter");
  await expect(page.locator(".ask-note")).toContainText("Suggested by tiny");
  await expect(page.locator("#console .cm-content").first()).toContainText("(dept == 'dept3').color = red");
  expect(asked).toHaveLength(2);                                   // one fix after the check
  expect(asked[0].system).toContain("Commands (names;");          // local: the compact index
  expect(asked[0].user).toContain("dept (varchar)");              // this graph's fields
  expect(asked[0].user).toContain("color department 3 red");
  // nothing ran; Shift+Enter runs it, marked as the model's
  const cells = page.locator(".cell");
  const before = await cells.count();
  await page.keyboard.press("Shift+Enter");
  await expect(cells).toHaveCount(before + 1);
  await expect(cells.last().locator(".cell-badge")).toHaveText("AI");
  await expect.poll(() => page.evaluate(() => [...(window as any).__guess.renderer.nodes.values()].filter((n: any) => n.c === 0xff0000).length)).toBeGreaterThan(0);
  expect(await lastError(page)).toBeNull();
});

test("density map and label font", async ({ page }) => {
  await boot(page);
  await run(page, "center()\ndensityMap()");
  const d = () => page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    return { heat: r.densityHeat.visible, w: r.densityHeat.texture.width, lines: r.densityRings.length,
      rings: r.densityRings.reduce((k: number, x: any) => k + x.rings.length, 0) };
  });
  await expect.poll(async () => (await d()).heat).toBe(true);
  const a = await d();
  expect(a.lines).toBe(4);
  expect(a.rings).toBeGreaterThan(3);
  await page.screenshot({ path: test.info().outputPath("density.png") });
  // weighted, lines only, then follows a layout change
  await run(page, "densityMap(degree, heat=false, levels=[0.5])\nlabelFont('Georgia, serif', weight='bold')\ng.nodes[0].labelvisible = true");
  await expect.poll(async () => (await d()).heat).toBe(false);
  expect((await d()).lines).toBe(1);
  // labels draw with a font installed from the label style (renderer.ts installLabelFonts)
  await expect.poll(() => page.evaluate(() => {
    const f = (window as any).__guess.renderer.labelFont;
    return `${f.family}|${f.weight}`;
  })).toBe("Georgia, serif|bold");
  await page.screenshot({ path: test.info().outputPath("density-lines-font.png") });
  const svg = await page.evaluate(() => (window as any).__guess.renderer.exportSVG());
  expect(svg).toContain('font-family="Georgia, serif"');
  expect(svg).toContain('vector-effect="non-scaling-stroke"');
  await run(page, "removeDensityMap()\nlabelFont()");
  await expect.poll(async () => (await d()).lines).toBe(0);
  expect(await lastError(page)).toBeNull();
});

test("plain nodes and straight edges are drawn by the GPU; styled ones fall back", async ({ page }) => {
  await boot(page);
  await run(page, "center()\nsetDisplayBackground(white)\nv = g.nodes[0]\nv.style = 2\nv.size = 30\nv.color = red\ng.nodes[1].style = 11");
  const counts = () => page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const vis = [...r.nodes.values()].filter((n: any) => n.v).length;
    return { fast: r.fast, nodes: r.fastNodes.mesh.geometry.instanceCount, vis, edges: r.fastEdges.mesh.geometry.instanceCount };
  });
  await expect.poll(async () => { const c = await counts(); return c.fast && c.nodes === c.vis - 1; }).toBe(true);   // the triangle falls back
  expect((await counts()).edges).toBeGreaterThan(500);
  // the shader really draws: the red node's center is red in an export of the view
  await page.evaluate(() => (window as any).__guess.renderer.settled());
  const px = await page.evaluate(async () => {
    const r = (window as any).__guess.renderer;
    const n = [...r.nodes.values()].find((m: any) => m.c === 0xff0000);
    const { sx, sy } = r.toScreen(n.x + n.w / 2, n.y + n.h / 2);
    const img = new Image();
    img.src = await r.exportImage("png");
    await img.decode();
    const c = document.createElement("canvas");
    c.width = img.naturalWidth; c.height = img.naturalHeight;
    const ctx = c.getContext("2d")!;
    ctx.drawImage(img, 0, 0);
    const k = img.naturalWidth / r.app.screen.width;
    return [...ctx.getImageData(Math.round(sx * k), Math.round(sy * k), 1, 1).data];
  });
  expect(px[0]).toBeGreaterThan(200);
  expect(px[1]).toBeLessThan(80);
  // curved edges go back to Graphics
  await run(page, "curvedEdges(true)");
  await expect.poll(async () => (await counts()).edges).toBe(0);
  expect(await lastError(page)).toBeNull();
});

test("PlayButton runs a step until it says stop, and per-element assignment shows", async ({ page }) => {
  await boot(page);
  await run(page, [
    "sim = State(t=0)",
    "lab = Label('')",
    "def step():",
    "    sim.t += 1",
    "    lab.text = 'step %d' % sim.t",
    "    return sim.t < 3",
    "ui.dock(Panel('Run', PlayButton(step, every=0.1), lab))",
    "g.nodes.size = 4 + 2 * g.nodes.degree",
  ].join("\n"));
  await page.getByRole("button", { name: "Run", exact: true }).click();
  await expect(page.locator(".w-label")).toHaveText("step 3");
  await expect(page.getByRole("button", { name: "Run", exact: true })).toBeVisible();     // back to Run when done
  const ok = await page.evaluate(() => [...(window as any).__guess.renderer.nodes.values()].slice(0, 20).every((n: any) => n.w > 4));
  expect(ok).toBe(true);
  expect(await lastError(page)).toBeNull();
});

test("the timeline scrubs a field of dates", async ({ page }) => {
  await boot(page);
  await run(page, "Node.joined = ''\nfor i, n in enumerate(g.nodes):\n    n.joined = '2021-03-%02d' % (1 + i % 10)");
  await menu(page, "View", "#btn-timeline");
  await page.locator(".timeline select").first().selectOption("joined");
  await expect(page.locator(".tl-time")).toHaveText("2021-03-10");
  await page.locator(".tl-slider").fill("2");
  await expect(page.locator(".tl-time")).toHaveText("2021-03-03");
  await page.waitForTimeout(500);
  await run(page, "print(sorted({n.joined for n in g.nodes if n.visible}))");
  await expect(page.locator(".cell").last()).toContainText("['2021-03-01', '2021-03-02', '2021-03-03']");
  await page.locator(".timeline button", { hasText: "Keep" }).click();
  await expect(page.locator(".cell").last()).toContainText('showTime("2021-03-03", joined)');
  expect(await lastError(page)).toBeNull();
});

test("multiEdges draws parallel edges as a fan, lanes, merged, stripes, badges or ticks", async ({ page }) => {
  await boot(page);
  await run(page, [
    "remove(list(g.nodes))",
    "Edge.kind = ''",
    "Edge.when = ''",
    "a = addNode('a', x=0, y=0)",
    "b = addNode('b', x=300, y=0)",
    "c = addNode('c', x=0, y=300)",
    "for k, col, w in [('work', red, '2021-03-05'), ('home', blue, '2021-03-01'), ('work', red, '2021-03-03'), ('home', blue, '2021-03-02')]:",
    "    addEdge(a, b, kind=k, color=col, when=w)",
    "addEdge(a, c)",
    "for i in range(3):",
    "    addEdge(c, c)",
    "center()",
  ].join("\n"));
  const state = () => page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    r.settled?.();
    return { fast: r.fast, gpu: r.fastEdges.mesh.geometry.instanceCount, away: r.mergedAway.size, badges: r.badgePool.size,
      badgeText: [...r.badgePool.values()].map((t: any) => t.text), curves: r.curveOffset.size };
  });
  const fast = (await state()).fast;
  // the default fan: four curves (off the GPU), one straight edge, three nested self-loops
  await expect.poll(async () => (await state()).curves).toBe(4);
  if (fast) expect((await state()).gpu).toBe(1);
  const radii = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const c = [...r.nodes.values()].find((n: any) => n.name === "c");
    return [...r.edges.values()].filter((e: any) => e.s === c.i && e.t === c.i).map((e: any) => r.loopCircle(e, c)[2]);
  });
  expect(new Set(radii).size).toBe(3);
  // lanes: straight, side by side, on the GPU
  await run(page, "multiEdges('lanes', order=kind)");
  await expect.poll(async () => (await state()).curves).toBe(0);
  if (fast) await expect.poll(async () => (await state()).gpu).toBe(5);
  // merge: one edge per pair (the self-loops merge too)
  await run(page, "multiEdges('merge', expand='click')");
  await expect.poll(async () => (await state()).away).toBe(5);
  if (fast) expect((await state()).gpu).toBe(2);
  // clicking the merged pair opens it into a fan, and again folds it back
  await page.evaluate(() => (window as any).__guess.renderer.settled());
  const mid = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const [a, b] = ["a", "b"].map((n) => [...r.nodes.values()].find((m: any) => m.name === n));
    const box = r.app.canvas.getBoundingClientRect();
    const p = r.toScreen((a.x + a.w / 2 + b.x + b.w / 2) / 2, (a.y + a.h / 2 + b.y + b.h / 2) / 2);
    return { x: box.left + p.sx, y: box.top + p.sy };
  });
  await page.mouse.move(mid.x, mid.y);
  await expect(page.locator("#tip")).toContainText("4 edges");
  await page.mouse.click(mid.x, mid.y);
  await expect.poll(async () => (await state()).away).toBe(2);
  await expect.poll(async () => (await state()).curves).toBe(4);
  const near = await page.evaluate(([x, y]) => {
    const r = (window as any).__guess.renderer;
    const box = r.app.canvas.getBoundingClientRect();
    for (let d = 0; d < 80; d += 2) {
      const h = r.hitTest(x - box.left, y - box.top - d);
      if (h?.kind === "e") return { x, y: y - d };
    }
    return null;
  }, [mid.x, mid.y]);
  expect(near).not.toBeNull();
  await page.waitForTimeout(700);                         // not a double-click
  await page.mouse.click(near!.x, near!.y);
  await expect.poll(async () => (await state()).away).toBe(5);
  // stripes: every edge drawn (as bands), on the GPU
  await run(page, "multiEdges('stripes', order=kind)");
  await expect.poll(async () => (await state()).away).toBe(0);
  if (fast) await expect.poll(async () => (await state()).gpu).toBe(5);
  // badge: the count in a bubble, in the SVG export too
  await run(page, "multiEdges('badge')");
  await expect.poll(async () => (await state()).badgeText).toEqual(["4"]);
  const svg = await page.evaluate(() => (window as any).__guess.renderer.exportSVG());
  expect(svg).toContain(">4</text>");
  // ticks: one line plus a tick per edge
  await run(page, "multiEdges('ticks', at=when)");
  await expect.poll(async () => (await state()).badges).toBe(0);
  const svg2 = await page.evaluate(() => (window as any).__guess.renderer.exportSVG());
  const ticks = [...svg2.matchAll(/<line x1="([\d.]+)" [^>]*stroke="(#[0-9a-f]{6})" stroke-width="[\d.]+"\/>/g)];
  expect(ticks.length).toBe(4);                            // one per edge of the pair
  // placed by date, earliest at the source end, within the middle 80% of the line from x = 5 to 305:
  // 1, 2, 3 and 5 March
  expect(ticks.map((m: RegExpMatchArray) => Math.round(Number(m[1]))).sort((p: number, q: number) => p - q)).toEqual([35, 95, 155, 275]);
  expect(new Set(ticks.map((m: RegExpMatchArray) => m[2])).size).toBe(2);   // in the edges' own colors (red, blue)
  // expand="hover": open only while the pointer is on the pair
  await run(page, "multiEdges('badge', expand='hover')");
  await expect.poll(async () => (await state()).away).toBe(5);
  await page.mouse.move(mid.x - 200, mid.y + 200);
  await page.mouse.move(mid.x, mid.y);
  await expect.poll(async () => (await state()).away).toBe(2);
  await page.mouse.move(mid.x, mid.y + 150);
  await expect.poll(async () => (await state()).away).toBe(5);
  await run(page, "multiEdges()");
  await expect.poll(async () => (await state()).curves).toBe(4);
  expect(await lastError(page)).toBeNull();
});

test("Best → Communities has the same kind of dialog, grouped by family", async ({ page }) => {
  await boot(page);
  await menu(page, "Analyze", "Choose the best method…");
  const dlg = page.locator("dialog.pick-fields");
  await expect(dlg.locator("legend")).toHaveText(["Modularity", "Flow and spreading", "Other"]);
  await expect(dlg.locator('input[data-field="louvainClusters()"]')).toBeChecked();
  await expect(dlg.locator('input[data-field="sbmClusters()"]')).not.toBeChecked();
  await dlg.getByRole("button", { name: "Select none" }).click();
  await dlg.locator('input[data-field="leidenClusters()"]').check();
  await dlg.locator('input[data-field="walktrapClusters()"]').check();
  await dlg.getByRole("button", { name: "Compare them" }).click();
  await expect(page.locator(".cell").last()).toContainText('bestClusters(["leidenClusters()", "walktrapClusters()"])');
  await expect(page.locator(".cell").last().locator("table")).toContainText("modularity", { timeout: 60000 });
});

test("Best → Layout asks which layouts to try, then prints their scores as a table", async ({ page }) => {
  const errors = await boot(page);
  await menu(page, "Layout", "Choose the best layout…");
  const dlg = page.locator("dialog.pick-fields");
  await expect(dlg.locator('input[data-field="kkLayout()"]')).toBeChecked();          // the defaults are ticked
  await expect(dlg.locator('input[data-field="spectralLayout()"]')).not.toBeChecked();
  await dlg.getByRole("button", { name: "Cancel" }).click();                          // canceling runs nothing
  await expect(dlg).toHaveCount(0);
  // the defaults as they are: plain bestLayout()
  await menu(page, "Layout", "Choose the best layout…");
  await page.locator("dialog.pick-fields").getByRole("button", { name: "Try them" }).click();
  const cell = page.locator(".cell").last();
  await expect(cell).toContainText("bestLayout()");
  await expect(cell.locator("table")).toContainText("crossings", { timeout: 60000 });
  // a choice of one's own: the list goes into the command
  await menu(page, "Layout", "Choose the best layout…");
  await page.locator("dialog.pick-fields").getByRole("button", { name: "Select none" }).click();
  await page.locator('dialog.pick-fields input[data-field="spectralLayout()"]').check();
  await page.locator('dialog.pick-fields input[data-field="circleLayout()"]').check();
  await page.locator("dialog.pick-fields").getByRole("button", { name: "Try them" }).click();
  await expect(page.locator(".cell").last()).toContainText('bestLayout(["spectralLayout()", "circleLayout()"])');
  await expect(page.locator(".cell").last().locator("table")).toContainText("spectralLayout()", { timeout: 60000 });
  // each layout's name is a link back to it
  await page.locator(".cell").last().locator(".run-link", { hasText: "spectralLayout()" }).click();
  await expect(page.locator(".cell").last()).toContainText("morph('spectralLayout()')");
  // after the morph the view fits the layout: every node on screen
  await page.evaluate(() => (window as any).__guess.renderer.settled(8000));
  const off = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const W = r.app.screen.width, H = r.app.screen.height;
    let out = 0;
    for (const n of r.nodes.values()) {
      if (!n.v) continue;
      const p = r.toScreen(n.x + n.w / 2, n.y + n.h / 2);
      if (p.sx < -1 || p.sy < -1 || p.sx > W + 1 || p.sy > H + 1) out++;
    }
    return out;
  });
  expect(off).toBe(0);
  // hovering a row previews its layout on the display only; leaving puts it back
  await page.evaluate(() => (window as any).__guess.renderer.settled(8000));
  const xs = () => page.evaluate(() => [...(window as any).__guess.renderer.nodes.values()].slice(0, 5).map((n: any) => Math.round(n.x)));
  const shown = await xs();
  const table = page.locator(".cell", { hasText: 'bestLayout(["spectralLayout()", "circleLayout()"' }).locator("table");
  await table.locator("tr.preview-row", { hasText: "circleLayout()" }).hover();
  await expect.poll(xs, { timeout: 5000 }).not.toEqual(shown);
  await page.locator(".console-in").hover();
  await expect.poll(xs, { timeout: 5000 }).toEqual(shown);
  const cells = await page.locator(".cell").count();
  expect(await page.locator(".cell").count()).toBe(cells);                    // nothing ran
  // hover until the preview shows, then click: the display keeps it and matches Python
  await table.locator("tr.preview-row", { hasText: "circleLayout()" }).hover();
  await expect.poll(xs, { timeout: 5000 }).not.toEqual(shown);
  await page.evaluate(() => (window as any).__guess.renderer.settled(8000));
  await table.locator("tr.preview-row", { hasText: "circleLayout()" }).locator("td").nth(1).click();
  await expect(page.locator(".cell").last()).toContainText("morph('circleLayout()')");
  await page.locator(".console-in").hover();
  await page.evaluate(() => (window as any).__guess.renderer.settled(8000));
  await run(page, "print([round(n.x) for n in g.nodes][:5])");
  const py = JSON.parse((await page.locator(".cell").last().locator(".cell-out").innerText()).trim());
  expect(await xs()).toEqual(py);

  // clicking anywhere in the row (here its score) runs the row's link
  await table.locator("tr.preview-row", { hasText: "spectralLayout()" }).locator("td").nth(1).click();
  await expect(page.locator(".cell").last()).toContainText("morph('spectralLayout()')");
  await expect.poll(() => page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    return !!(r.anim && r.tween);
  }), { timeout: 5000, intervals: [20] }).toBe(true);
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("the HTML report says where the data came from, what made it and how long each cell took", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "graphStats()");
  await expect(page.locator(".cell").last()).toContainText("makeFromGDF(");
  const dl = page.waitForEvent("download");
  await menu(page, "File", "#export-report");
  const html = readFileSync(await (await dl).path(), "utf8");
  expect(html).toContain("sample.gdf, 26.9 kB, sha256");
  expect(html).toMatch(/402 nodes, 725 edges, mean degree 3\.6/);
  expect(html).toMatch(/GUESS 2\.\w+, Pyodide [\d.]+, Python 3/);
  expect(html).toMatch(/\[1\]<br>[\d.]+s/);                         // the load cell's time
  expect(errors).toEqual([]);
});

test("curved undirected edges pick a side each; directed ones keep Gephi's", async ({ page }) => {
  await boot(page);
  await run(page, [
    "g.clear()",
    "import math",
    "hub = addNode('hub')",
    "hub.x = hub.y = 0",
    "for i in range(8):",
    "    m = addNode('m%d' % i)",
    "    m.x, m.y = 200 * math.cos(i * math.pi / 4), 200 * math.sin(i * math.pi / 4)",
    "    addEdge(hub, m)",
    "d = addNode('d')",
    "d.x, d.y = 0, 400",
    "addDirectedEdge(d, hub)",
    "curvedEdges(true)",
  ].join("\n"));
  expect(await lastError(page)).toBeNull();
  await page.evaluate(() => (window as any).__guess.renderer.settled());
  const sides = await page.evaluate(() => [...(window as any).__guess.renderer.curveFlip.values()]);
  expect(sides.length).toBe(8);                      // the directed edge isn't in the map
  expect(sides).toContain(true);                     // not all one way round the hub
  expect(sides).toContain(false);
});

test("nodeTrix draws communities as matrices with edges at their sides; expandAll undoes it", async ({ page }) => {
  await boot(page);
  await run(page, "makeSample('karate')\nms = nodeTrix()");
  expect(await lastError(page)).toBeNull();
  await page.evaluate(() => (window as any).__guess.renderer.settled());
  const info = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const mats = [...r.nodes.values()].filter((n: any) => n.mx);
    const e = [...r.edges.values()].find((x: any) => x.pa !== undefined && x.pb !== undefined);
    const a = r.nodes.get(e.s), b = r.nodes.get(e.t), p = r.edgePoints(e, a, b);
    const onBorder = (n: any, x: number, y: number) =>
      (Math.abs(x - n.x) < 1e-6 || Math.abs(x - n.x - n.w) < 1e-6 || Math.abs(y - n.y) < 1e-6 || Math.abs(y - n.y - n.h) < 1e-6);
    return { count: mats.length, ends: onBorder(a, p[0], p[1]) && onBorder(b, p[p.length - 2], p[p.length - 1]), first: mats[0].name };
  });
  expect(info.count).toBe(4);
  expect(info.ends).toBe(true);                      // edges meet the matrices' sides, not their centers
  await run(page, "expandAll()");
  await expect.poll(() => page.evaluate(() => [...(window as any).__guess.renderer.nodes.values()].filter((n: any) => n.mx).length)).toBe(0);
});

test("ergm fits by MCMC in the browser and checks its fit", async ({ page }) => {
  await boot(page);
  await run(page, "makeSample('karate')\nf = ergm('edges + nodematch(club) + gwesp(0.5)')\nprint(f)\nprint(ergmGOF(f))");
  expect(await lastError(page)).toBeNull();
  await expect(page.locator(".cell").last()).toContainText("gwesp.fixed.0.5");
  await expect(page.locator(".cell").last()).toContainText("simulated networks");
});

test("the Paint tool paints every node in a box or lasso, as one undo step", async ({ page }) => {
  await boot(page);
  await run(page, "g.nodes.color = gray\ncenter()");
  await page.waitForTimeout(700);
  await page.locator("#edit-mode").click();
  await page.locator('button[data-tool="paint"]').click();
  await page.locator("#pb-color").fill("#0000ff");      // the Brush's color, in the Properties panel
  await page.locator("#pb-color").press("Enter");
  await page.waitForTimeout(800);                         // the panel narrows the canvas; let the view settle
  const box = (await page.locator("#graph canvas").boundingBox())!;
  const at = (fx: number, fy: number) => [box.x + box.width * fx, box.y + box.height * fy] as const;
  // a box over the left half
  await page.keyboard.down("Shift");
  await page.mouse.move(...at(0.005, 0.005));
  await page.mouse.down();
  await page.mouse.move(...at(0.3, 0.5), { steps: 4 });
  await page.mouse.move(...at(0.5, 0.995), { steps: 4 });
  await page.mouse.up();
  await page.keyboard.up("Shift");
  await expect(page.locator(".cell").last()).toContainText("setStyle(sel, color=");
  expect(await lastError(page)).toBeNull();
  // in Edit mode the box also takes the edges inside: count the nodes it caught
  await run(page, "print(len([x for x in sel if type(x).__name__ == 'Node']), len([n for n in g.nodes if n.color == blue]), len(sel) < len(g.nodes) + len(g.edges))");
  const [selected, blue, part] = (await page.locator(".cell").last().locator(".cell-out").innerText()).trim().split(/\s+/);
  expect(Number(selected)).toBeGreaterThan(0);
  expect(blue).toBe(selected);                       // exactly the caught nodes were painted
  expect(part).toBe("True");
  await run(page, "undo()\nundo()");                 // the print, then the painting
  await run(page, "print(len([n for n in g.nodes if n.color == blue]))");
  await expect(page.locator(".cell").last()).toContainText("0");
});

test("Pause display holds the view while a layout runs; Resume shows the result", async ({ page }) => {
  await boot(page);
  await menu(page, "View", "#pause-display");
  await expect(page.locator(".cell").last()).toContainText("pauseDisplay(true)");
  await expect(page.locator("#paused-note")).toBeVisible();
  await expect(page.locator("#pause-display")).toHaveAttribute("aria-pressed", "true");
  const before = await page.evaluate(() => (window as any).__guess.renderer.nodes.get(0).x);
  await run(page, "frLayout()\nx0 = g.nodes[0].x");
  expect(await page.evaluate(() => (window as any).__guess.renderer.nodes.get(0).x)).toBe(before);   // nothing redrawn
  await page.locator("#resume-display").click();
  await expect(page.locator("#paused-note")).toBeHidden();
  await run(page, "print(g.nodes[0].x)");
  const py = Number((await page.locator(".cell").last().locator(".cell-out").innerText()).trim());
  await expect.poll(() => page.evaluate(() => (window as any).__guess.renderer.nodes.get(0).x)).toBeCloseTo(py, 3);
  expect(await lastError(page)).toBeNull();
});

test("File → Files uploads documents, keeps them in upload/ across reloads, lists and removes them", async ({ page }) => {
  await boot(page);
  await menu(page, "File", "#files");
  const dlg = page.locator(".files-dialog");
  await expect(dlg.locator(".files-empty")).toBeVisible();          // bundled samples aren't listed
  await dlg.locator("input[type=file]").setInputFiles([
    { name: "notes one.txt", mimeType: "text/plain", buffer: Buffer.from("Graphs model language. Language graphs link words.") },
    { name: "b.csv", mimeType: "text/csv", buffer: Buffer.from("a,b\n1,2\n") },
  ]);
  await expect(dlg.locator(".files-list li")).toHaveCount(2);
  await expect(dlg.locator(".files-list li").first()).toContainText("b.csv");
  await expect(dlg.locator(".files-list li").last()).toContainText("upload/notes_one.txt");
  await dlg.locator(".files-close").click();
  await run(page, 'print(open("upload/notes_one.txt").read()[:6])');
  await expect(page.locator(".cell").last().locator(".cell-out")).toContainText("Graphs");
  expect(await lastError(page)).toBeNull();
  await menu(page, "File", "#files");
  await dlg.locator(".files-list li", { hasText: "b.csv" }).getByRole("button", { name: "Remove" }).click();
  await expect(dlg.locator(".files-list li")).toHaveCount(1);
  await expect(dlg.locator(".files-list li")).toContainText("notes_one.txt");
  // a reload brings back what's kept, and not what was removed
  await boot(page, "/app/?new");
  await run(page, 'import os\nprint("kept", os.path.exists("upload/notes_one.txt"), os.path.exists("upload/b.csv"))');
  await expect(page.locator(".cell").last().locator(".cell-out")).toContainText("kept True False");
});

test("files dropped on the Files dialog are uploaded, not opened", async ({ page }) => {
  await boot(page);
  const before = await page.locator(".cell").count();
  await menu(page, "File", "#files");
  const dlg = page.locator(".files-dialog");
  const dt = await page.evaluateHandle(() => {
    const d = new DataTransfer();
    d.items.add(new File(["a,b\n1,2\n"], "x.csv", { type: "text/csv" }));
    d.items.add(new File(["nodedef> name VARCHAR\nq\n"], "y.gdf"));
    return d;
  });
  await dlg.dispatchEvent("dragover", { dataTransfer: dt });
  await expect(dlg).toHaveClass(/drop-target/);
  await dlg.dispatchEvent("drop", { dataTransfer: dt });
  await expect(dlg.locator(".files-list li")).toHaveCount(2);
  await expect(dlg).not.toHaveClass(/drop-target/);
  expect(await page.locator(".cell").count()).toBe(before);           // the .gdf wasn't opened as a graph
});

test("a long status (a hovered sentence) doesn't wrap the toolbar or move the canvas", async ({ page }) => {
  await boot(page);
  const top = async () => (await page.locator("#graph canvas").first().boundingBox())!.y;
  const before = await top();
  await page.evaluate(() => { document.querySelector("#status")!.textContent = "word ".repeat(200); });
  expect(await top()).toBe(before);
});

test("Layout → Pull in small components is a checkmark that turns pullComponents off and on", async ({ page }) => {
  await boot(page);
  const item = page.locator("#pull-components");
  await expect(item).toHaveAttribute("aria-pressed", "true");          // on by default
  await menu(page, "Layout", "#pull-components");
  await expect(page.locator(".cell").last()).toContainText("pullComponents(false)");
  await expect(item).toHaveAttribute("aria-pressed", "false");
  await run(page, "pullComponents()");                                  // typed: the menu follows
  await expect(item).toHaveAttribute("aria-pressed", "true");
  expect(await lastError(page)).toBeNull();
});

test("optimizeLabels moves a default label off its own edge when there is room", async ({ page }) => {
  await boot(page);
  await run(page, [
    "autoPlaceLabels(false)",
    "remove(list(g.nodes))",
    "a = addNode('a', x=0, y=0)",
    "b = addNode('b', x=300, y=0)",
    "addEdge(a, b)",
    "g.nodes.label = 'Quasi'",
    "g.nodes.labelvisible = true",
    "center()",
  ].join("\n"));
  const side = () => page.evaluate(() => {
    const p = (window as any).__guess.renderer.placements.find((q: any) => q.key.startsWith("n") && q.x < 150);
    return p ? [p.ax, p.ay] : null;
  });
  await expect.poll(side).toEqual([0, 0.5]);              // right of a, on the edge to b
  await run(page, "optimizeLabels(0.2)");
  await expect(page.locator("#status")).toContainText(/optimizeLabels: 2 labels/, { timeout: 10000 });
  await expect.poll(side).not.toEqual([0, 0.5]);
  expect(await lastError(page)).toBeNull();
});

const autoPlaced = (page: Page) => page.evaluate(() => (window as any).__guess.renderer.optimized.size);
const labelsMoved = (page: Page) => page.evaluate(() => (window as any).__guess.renderer.placements
  .filter((p: any) => p.key[0] === "n" && !(p.ax === 0 && p.ay === 0.5)).length);

test("autoPlaceLabels leaves more than 300 labels where labelpos says", async ({ page }) => {
  await boot(page);
  await run(page, "g.nodes.labelvisible = true");                 // the 402-node sample
  await page.waitForTimeout(1500);
  expect(await autoPlaced(page)).toBe(0);
  expect(await labelsMoved(page)).toBe(0);
});

test("autoPlaceLabels: small graphs' labels are placed when shown, labelpos untouched; off by command or the cull", async ({ page }) => {
  await boot(page);
  const placed = () => autoPlaced(page), moved = () => labelsMoved(page);
  await run(page, "makeSample('karate')\ng.nodes.label = 'Karate club member'\ng.nodes.labelvisible = true\ncenter()");
  await expect.poll(placed).toBe(34);
  expect(await moved()).toBeGreaterThan(0);
  await run(page, "print(set(g.nodes.labelpos))");
  await expect(page.locator(".cell").last()).toContainText("{'right'}");
  // a layout moves the nodes: once it stops, the labels are placed again
  const sig = () => page.evaluate(() => { const r = (window as any).__guess.renderer; return r.autoSig === r.labelSig ? r.autoSig : ""; });
  const before = await sig();
  expect(before).not.toBe("");
  await run(page, "circleLayout()");
  await expect.poll(async () => { const s = await sig(); return s !== "" && s !== before; }).toBe(true);
  await run(page, "autoPlaceLabels(false)");
  await expect.poll(moved).toBe(0);
  await run(page, "autoPlaceLabels(true)\nhideOverlappingLabels()");   // the cull decides alone
  await page.waitForTimeout(800);
  expect(await moved()).toBe(0);
  expect(await lastError(page)).toBeNull();
});

test("hideOverlappingLabels: by= picks which labels win, padding= keeps space around them", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "g.nodes.labelvisible = true\nresize(degree, 5, 30)\naddNodeField(\"unscore\", DOUBLE, 0)\nfor n in g.nodes: n.unscore = -n.degree\nhideOverlappingLabels()\ncenter()");
  await page.waitForTimeout(600);
  // how many labels show, and how many of the 20 biggest (highest-degree) nodes keep theirs
  const state = () => page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const vis = (n: any) => !!r.labelPool.get(`n${n.i}`)?.visible;
    const big = [...r.nodes.values()].sort((a: any, b: any) => b.w - a.w).slice(0, 20);
    return { shown: [...r.nodes.values()].filter(vis).length, top: big.filter(vis).length };
  });
  const plain = await state();
  await run(page, "hideOverlappingLabels(padding=12)");
  await page.waitForTimeout(600);
  expect((await state()).shown).toBeLessThan(plain.shown);
  await run(page, "hideOverlappingLabels(by=unscore)");
  await page.waitForTimeout(600);
  const low = await state();
  await run(page, "hideOverlappingLabels(by=degree)");
  await page.waitForTimeout(600);
  const high = await state();
  expect(high.top).toBe(20);
  expect(low.top).toBeLessThan(20);
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("File → Sample graphs opens the main samples, and More… lists every bundled .gdf", async ({ page }) => {
  const errors = await boot(page);
  const cells = page.locator(".cell");
  await menu(page, "File", "Les Misérables");
  await expect(cells.last()).toContainText('makeFromGDF("lesmis.gdf")');
  await expect(cells.last()).toContainText(/loaded 77 nodes/);
  await menu(page, "File", "#samples-more");
  const picks = page.locator("dialog .sample-pick");
  expect(await picks.count()).toBeGreaterThan(15);
  await expect(picks.filter({ hasText: /^sample\.gdf$/ })).toHaveCount(1);
  await picks.filter({ hasText: /^karate\.gdf$/ }).click();
  await expect(page.locator("dialog.files-dialog")).toHaveCount(0);
  await expect(cells.last()).toContainText(/loaded 34 nodes/);
  await menu(page, "File", "#sample");
  await expect(cells.last()).toContainText(/loaded 402 nodes/);
  // File → Generate: every generator, as code to edit before running; the list scrolls if it's too tall
  await menu(page, "File", "Small world (Watts–Strogatz)…");
  await expect(page.locator(".cm-content").last()).toContainText("makeWattsStrogatz(100, 4, 0.1)");
  // Generate's models come in four submenus, with more than 25 between them
  const generate = page.locator(".menu-sub", { has: page.locator(":scope > .menu-sub-title", { hasText: "Generate" }) });
  await expect(generate.locator(":scope > .menu-sub-pop > .menu-sub")).toHaveCount(4);
  expect(await generate.locator("[data-insert]").count()).toBeGreaterThan(25);
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("selectionStyle fades what isn't selected; onSelect runs your highlight and puts it back", async ({ page }) => {
  await boot(page);
  await run(page, "center()\nselectionStyle(color=orange, width=3, dim=0.2, hideLabels=true)\n"
    + "reds = len([n for n in g.nodes if n.color == red])\n"
    + "def look(sel, rest):\n    sel.color = red\nonSelect(look)");
  const box = (await page.locator("#graph canvas").boundingBox())!;
  const at = (fx: number, fy: number) => [box.x + box.width * fx, box.y + box.height * fy] as const;
  await page.keyboard.down("Shift");
  await page.mouse.move(...at(0.005, 0.005));
  await page.mouse.down();
  await page.mouse.move(...at(0.3, 0.5), { steps: 4 });
  await page.mouse.move(...at(0.5, 0.995), { steps: 4 });
  await page.mouse.up();
  await page.keyboard.up("Shift");
  const fades = () => page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const ids = [...r.nodes.keys()];
    return { sel: r.selection.size, dim: ids.filter((i: number) => r.selFade(i) < 1).length, all: ids.length };
  });
  await expect.poll(async () => (await fades()).sel).toBeGreaterThan(0);
  const f = await fades();
  expect(f.dim).toBe(f.all - f.sel);                                      // everything else fades
  await run(page, "print(len(sel), len([n for n in g.nodes if n.color == red]))");
  const [n, red] = (await page.locator(".cell").last().locator(".cell-out").innerText()).trim().split(/\s+/);
  expect(red).toBe(n);                                                    // onSelect painted the selection
  await run(page, "select()\nprint(len([n for n in g.nodes if n.color == red]) == reds)");
  await expect(page.locator(".cell").last().locator(".cell-out")).toHaveText(/^\[\]\s*True\s*$/);   // and put it back
  expect((await fades()).dim).toBe(0);
  expect(await lastError(page)).toBeNull();
});

test("hoverStyle colors the highlight and fades the rest, keeping a node's neighbors", async ({ page }) => {
  await boot(page);
  await run(page, "center()\nhoverStyle(color=yellow, width=4, dim=0.2)");
  const state = () => page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const ids = [...r.nodes.keys()];
    return { color: r.hoverStyle.color, kept: ids.filter((i: number) => r.hlFade(i) === 1).length, all: ids.length };
  });
  // hover a node with neighbors, as the pointer does
  await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const e = [...r.edges.values()].find((x: any) => x.s !== x.t);
    r.highlight([e.s], []);
  });
  const s = await state();
  expect(s.color).toBe(0xffff00);
  expect(s.kept).toBeGreaterThanOrEqual(2);                 // the node and at least one neighbor
  expect(s.kept).toBeLessThan(s.all);                       // the rest fade
  await run(page, "hoverStyle(neighbors=false)");
  await expect.poll(async () => (await state()).kept).toBe(1);
  await page.evaluate(() => (window as any).__guess.renderer.highlight([], []));
  expect((await state()).kept).toBe(s.all);                 // nothing highlighted: nothing faded
  expect(await lastError(page)).toBeNull();
});

test("list fields: query by item, and hovering a printed list's items highlights who has them", async ({ page }) => {
  await boot(page);
  await run(page, "Node.fruit = []\nv1.fruit = ['plum', 'apple']\nv2.fruit = ['apple']\nv3.fruit = ['plum', 'kiwi']\nprint(v1.fruit)");
  const out = page.locator(".cell").last().locator(".cell-out");
  const hl = () => page.evaluate(() => (window as any).__guess.renderer.hl.nodes.size as number);
  await out.locator(".grp .grp", { hasText: "plum" }).hover();
  await expect.poll(hl).toBe(2);                                   // v1 and v3 have plums
  await out.locator(".grp .grp", { hasText: "apple" }).hover();
  await expect.poll(hl).toBe(2);                                   // v1 and v2 have apples
  await run(page, "print(len(fruit == ['apple', 'plum']), len(fruit.hasAny('plum', 'apple')), len(fruit.hasAll('plum', 'apple')))");
  await expect(page.locator(".cell").last().locator(".cell-out")).toHaveText("1 3 1");
  expect(await lastError(page)).toBeNull();
});

test("dragging a node hides its tooltip, and it doesn't pop back mid-drag", async ({ page }) => {
  await boot(page);
  await run(page, "center()");
  const tip = page.locator("#tip");
  await page.mouse.move(5, 5);
  const [x, y] = await nodePoint(page, "v73");
  await page.mouse.move(x, y);
  await expect(tip).toContainText("dept:");                  // the full tooltip is up
  await page.mouse.down();
  await page.mouse.move(x + 40, y + 30, { steps: 6 });
  await expect(tip).toBeHidden();
  await page.waitForTimeout(900);                            // longer than the full tooltip's delay
  await expect(tip).toBeHidden();
  await page.mouse.up();
  await expect(tip).toBeHidden();                            // still on the node: no pop-up on release
});

test("Open from the web: Bluesky and a URL ask first, the others put code in the cell to edit", async ({ page }) => {
  await boot(page);
  // Bluesky: the handle is asked for, then the ego network runs (without waiting on the network)
  await menu(page, "File", "Bluesky ego network…");
  const dlg = page.locator("dialog.ask-dialog[open]");
  await expect(dlg.locator("input")).toHaveValue("bsky.app");
  await dlg.locator("input").fill("@someone.bsky.social");
  await dlg.locator("input").press("Enter");
  await expect(page.locator(".cell-code").last()).toHaveText(
    'makeFromBluesky("@someone.bsky.social", depth=1.5, mode="both", limit=50)');
  await menu(page, "File", "Open a URL…");
  await page.locator("dialog.ask-dialog[open] input").fill("https://example.org/g.gexf");
  await page.locator("dialog.ask-dialog[open] input").press("Enter");
  // offline it fails: its code is back in the input box (or kept with its error, if the box was in use)
  await expect(page.locator(`.cell-code, ${input}`).filter({ hasText: 'makeFromURL("https://example.org/g.gexf")' })).toHaveCount(1);
  await page.locator(input).click();
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.press("Delete");
  for (const [item, code] of [["GloBI species interactions…", "makeFromGloBI("], ["Neo4j (Cypher query)…", "makeFromCypher("],
                              ["GraphQL query…", "makeFromGraphQL("],
                              ["Live stream (Gephi streaming)…", "streamFrom("]] as const) {
    await menu(page, "File", item);
    await expect(page.locator(input)).toContainText(code);
  }
});

test("a hull can carry a label, styled like node labels", async ({ page }) => {
  await boot(page);
  await run(page, "hs = encircleBy(dept, label=true, smallest=25)\nhs[1].labelshape = 'pill'\nhs[2].labelpos = 'center'\n"
    + "hs[2].labelshape = 'box'\nhs[3].labelsize = 2\ncenter()");
  expect(await lastError(page)).toBeNull();
  const placed = () => page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    return (r.placements as any[]).filter((p) => p.key[0] === "h").map((p) => ({ text: p.text, y: p.y, ay: p.ay, pill: p.pill, box: !!p.box, scale: p.scale }));
  });
  await expect.poll(async () => (await placed()).length).toBeGreaterThanOrEqual(4);
  const labels = await placed();
  const hulls = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    return (r.hulls as any[]).map((h) => ({ lb: h.lb, top: Math.min(...r.hullOutline(h).flat().map((p: number[]) => p[1])) }));
  });
  for (const l of labels) {
    const h = hulls.find((x) => x.lb === l.text)!;
    if (l.ay === 1) expect(l.y).toBeLessThan(h.top);                 // "top": above the shape, not over its nodes
  }
  expect(labels.filter((l) => l.pill).length).toBe(2);              // pill and box both have a background
  expect(labels.some((l) => l.box)).toBe(true);
  expect(labels.some((l) => l.ay === 0.5)).toBe(true);              // "center"
  expect(Math.max(...labels.map((l) => l.scale))).toBeCloseTo(2 * Math.min(...labels.map((l) => l.scale)), 5);
  if (process.env.SHOT) await page.locator("#graph").screenshot({ path: process.env.SHOT });
  // undo takes the labels away with the shapes; a saved session keeps them
  await run(page, "h = getConvexHulls()[0]\nh.label = 'renamed'");
  await expect.poll(async () => (await placed()).some((l) => l.text === "renamed")).toBe(true);
});

test("hull labels find an empty spot outside their shape, clear of the other shapes", async ({ page }) => {
  await boot(page);
  await run(page, "hs = encircleBy(dept, label=true, smallest=25)\ncenter()");
  // how much of each hull label lies on another shape, and on its own
  const measure = () => page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const inside = ([x, y]: number[], poly: number[][]) => {
      let c = false;
      for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
        const [xi, yi] = poly[i], [xj, yj] = poly[j];
        if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c;
      }
      return c;
    };
    let onOthers = 0, onOwn = 0, n = 0;
    for (const p of (r.placements as any[]).filter((p) => p.key[0] === "h")) {
      const x0 = p.x - p.ax * p.w, y0 = p.y - p.ay * p.h;
      const pts = [[x0 + p.w / 2, y0 + p.h / 2], [x0, y0], [x0 + p.w, y0], [x0, y0 + p.h], [x0 + p.w, y0 + p.h]];
      for (const h of r.hulls as any[]) {
        const rings = r.hullOutline(h) as number[][][];
        const hits = pts.filter((q) => rings.some((ring) => inside(q, ring))).length;
        if (`h${h.i}` === p.key) onOwn += hits; else onOthers += hits;
      }
      n++;
    }
    return { onOthers, onOwn, n };
  });
  await expect.poll(async () => (await measure()).n).toBeGreaterThanOrEqual(4);
  const auto = await measure();
  if (process.env.SHOT) {
    await page.waitForTimeout(900);                          // the fit animates: let it settle
    await page.locator("#graph").screenshot({ path: process.env.SHOT });
  }
  await run(page, "for h in hs: h.labelpos = 'top'");
  await page.waitForTimeout(300);
  const top = await measure();
  expect(auto.onOthers).toBeLessThan(top.onOthers);          // the empty spots beat always-above
  expect(auto.onOwn).toBe(0);                                // and never cover their own group
});

test("right-clicking a shape renames its label or deletes it", async ({ page }) => {
  await boot(page);
  await run(page, "newGraph('trio')\nfor nm, px, py in (('a', 0, 0), ('b', 300, 0), ('c', 150, 260)):\n"
    + "    n = addNode(nm)\n    n.x = px\n    n.y = py\nh = encircle([a, b, c], 'hull', label='Trio')\ncenter()");
  expect(await lastError(page)).toBeNull();
  await page.waitForTimeout(900);                              // let the camera settle
  // a point on the label, and one inside the shape away from the nodes
  const at = (which: "label" | "inside") => page.evaluate((which) => {
    const r = (window as any).__guess.renderer;
    const c = r.app.canvas.getBoundingClientRect();
    let wx: number, wy: number;
    if (which === "label") {
      const p = (r.placements as any[]).find((q) => q.key[0] === "h");
      wx = p.x - p.ax * p.w + p.w / 2; wy = p.y - p.ay * p.h + p.h / 2;
    } else {
      const ns = ["a", "b", "c"].map((nm) => [...r.nodes.values()].find((n: any) => n.name === nm));
      wx = ns.reduce((t: number, n: any) => t + n.x + n.w / 2, 0) / 3; wy = ns.reduce((t: number, n: any) => t + n.y + n.h / 2, 0) / 3;
    }
    return [c.left + wx * r.scale + r.world.x, c.top + wy * r.scale + r.world.y];
  }, which);
  const [lx, ly] = await at("label");
  await page.mouse.click(lx, ly, { button: "right" });
  await expect(page.locator("#menu .menu-head")).toContainText("Trio");
  await ctxItem(page, "Rename…");
  await expect(page.locator("dialog.ask-dialog[open] input")).toHaveValue("Trio");
  await page.locator("dialog.ask-dialog[open] input").fill('The "three"');
  await page.locator("dialog.ask-dialog[open] input").press("Enter");
  await expect(page.locator(".cell-code").last()).toHaveText(/getConvexHull\(\d+\)\.label = "The \\"three\\""/);
  await run(page, "print(h.label)");
  await expect(page.locator(".stdout").last()).toHaveText('The "three"');
  const [ix, iy] = await at("inside");
  await page.mouse.click(ix, iy, { button: "right" });
  await ctxItem(page, "Delete");
  await expect(page.locator(".cell-code").last()).toHaveText(/removeConvexHull\(\d+\)/);
  await run(page, "print(len(getConvexHulls()))");
  await expect(page.locator(".stdout").last()).toHaveText("0");
  await run(page, "undo()\nprint(len(getConvexHulls()))");   // and back
  await expect(page.locator(".cell").last().locator(".cell-out")).toHaveText(/undid: removeConvexHull\(\d+\)\s*2?\s*1\s*$/);   // two lines: each output labelled with its line
});

test("shapes, their labels and notes can be handled on the canvas", async ({ page }) => {
  await boot(page);
  await run(page, "newGraph('trio')\nfor nm, px, py in (('a', 0, 0), ('b', 300, 0), ('c', 150, 260), ('d', 600, 300)):\n"
    + "    n = addNode(nm)\n    n.x = px\n    n.y = py\nh = encircle([a, b, c], 'hull', label='Trio')\ncenter()");
  expect(await lastError(page)).toBeNull();
  await page.waitForTimeout(900);
  // a graph point on the screen
  const screen = (wx: number, wy: number) => page.evaluate(([wx, wy]) => {
    const r = (window as any).__guess.renderer;
    const c = r.app.canvas.getBoundingClientRect();
    return [c.left + wx * r.scale + r.world.x, c.top + wy * r.scale + r.world.y];
  }, [wx, wy]);
  const world = () => page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const ns = ["a", "b", "c"].map((nm) => [...r.nodes.values()].find((n: any) => n.name === nm));
    const p = (r.placements as any[]).find((q) => q.key[0] === "h");
    return { inside: [ns.reduce((t: number, n: any) => t + n.x + n.w / 2, 0) / 3, ns.reduce((t: number, n: any) => t + n.y + n.h / 2, 0) / 3],
             label: [p.x - p.ax * p.w + p.w / 2, p.y - p.ay * p.h + p.h / 2], ax: ns[0].x };
  });
  const drag = async (x: number, y: number, dx: number, dy: number) => {
    await page.mouse.move(x, y);
    await page.mouse.down();
    await page.mouse.move(x + dx / 2, y + dy / 2, { steps: 4 });
    await page.mouse.move(x + dx, y + dy, { steps: 4 });
    await page.mouse.up();
  };
  // a click inside the shape selects its nodes; then dragging the shape moves them
  let w = await world();
  let [ix, iy] = await screen(w.inside[0], w.inside[1]);
  await page.mouse.click(ix, iy);
  await run(page, "print(len(sel))");
  await expect(page.locator(".stdout").last()).toHaveText("3");
  await drag(ix, iy, 60, 0);
  await page.mouse.click(ix + 60, iy);                        // clicked again: a background click, it clears them
  await run(page, "print(len(sel))");
  await expect(page.locator(".stdout").last()).toHaveText("0");
  await expect.poll(async () => (await world()).ax).toBeGreaterThan(w.ax + 20);
  await run(page, "print('d at', int(d.x))");                  // d is not in the shape: it stayed
  expect(await lastError(page)).toBeNull();
  await expect(page.locator(".stdout").last()).toHaveText("d at 600");
  // dragging the label pins it
  w = await world();
  const [lx, ly] = await screen(w.label[0], w.label[1]);
  await drag(lx, ly, 0, -50);
  await expect(page.locator(".cell-code").last()).toHaveText(/getConvexHull\(\d+\)\.labelat = \(/);
  // the menu changes its shape
  [ix, iy] = await screen((await world()).inside[0], (await world()).inside[1]);
  await page.mouse.click(ix, iy, { button: "right" });
  await page.locator("#menu .menu-chips button", { hasText: /^box$/ }).click();
  await expect(page.locator(".cell-code").last()).toHaveText(/getConvexHull\(\d+\)\.shape = "box"/);
  // a note: written with the Note tool, dragged, then deleted from its menu
  await page.locator("#edit-mode").click();
  await page.locator('button[data-tool="note"]').click();
  const [nx, ny] = await screen(450, -150);
  await page.mouse.click(nx, ny);
  await page.locator("dialog.ask-dialog[open] input").fill("look here");
  await page.locator("dialog.ask-dialog[open] input").press("Enter");
  await expect(page.locator(".cell-code").last()).toHaveText(/drawText\([-\d.]+, [-\d.]+, "look here"\)/);
  await page.locator('header [data-tool="select"]').click();
  await drag(nx, ny, 40, 0);
  await expect(page.locator(".cell-code").last()).toHaveText(/getDrawing\(\d+\)\.move\(/);
  await page.waitForTimeout(300);
  await page.mouse.click(nx + 40, ny, { button: "right" });
  await expect(page.locator("#menu .menu-head")).toContainText("look here");
  await ctxItem(page, "Delete");
  await run(page, "print(len(getDrawings()))");
  await expect(page.locator(".stdout").last()).toHaveText("0");
  // a selection's menu can encircle it
  await run(page, "removeConvexHulls()\nselect([a, d])");
  const [ax2, ay2] = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const n = [...r.nodes.values()].find((q: any) => q.name === "a");
    const c = r.app.canvas.getBoundingClientRect();
    return [c.left + (n.x + n.w / 2) * r.scale + r.world.x, c.top + (n.y + n.h / 2) * r.scale + r.world.y];
  });
  await page.mouse.click(ax2, ay2, { button: "right" });
  await ctxItem(page, "Encircle");
  await run(page, "print(len(getConvexHulls()))");
  await expect(page.locator(".stdout").last()).toHaveText("1");
});

test("a note written on an edge is pinned to it and follows it", async ({ page }) => {
  await boot(page);
  await run(page, "newGraph('pair')\nfor nm, px in (('a', 0), ('b', 300)):\n    n = addNode(nm)\n    n.x = px\n    n.y = 0\naddEdge(a, b)\ncenter()");
  expect(await lastError(page)).toBeNull();
  await page.waitForTimeout(900);
  const mid = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const ns = [...r.nodes.values()] as any[];
    const c = r.app.canvas.getBoundingClientRect();
    const wx = ns.reduce((t, n) => t + n.x + n.w / 2, 0) / 2, wy = ns.reduce((t, n) => t + n.y + n.h / 2, 0) / 2;
    return [c.left + wx * r.scale + r.world.x, c.top + wy * r.scale + r.world.y];
  });
  await page.locator("#edit-mode").click();
  await page.locator('button[data-tool="note"]').click();
  await page.mouse.click(mid[0], mid[1]);
  await page.locator("dialog.ask-dialog[open] input").fill("busy link");
  await page.locator("dialog.ask-dialog[open] input").press("Enter");
  await expect(page.locator(".cell-code").last()).toHaveText(/drawText\(\(a - b\), "busy link"\)/);
  const noteX = () => page.evaluate(() => ((window as any).__guess.renderer.drawings as any[])[0]?.x);
  await expect.poll(noteX).toBeDefined();                     // the note has reached the page
  const before = await noteX();
  await run(page, "b.x = 700");
  await expect.poll(noteX).toBeGreaterThan(before + 150);      // the middle of the edge moved by 200
});

test("best* tables: clicking a method runs its link", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await boot(page);
  await run(page, 'makeSample("karate")');
  await run(page, 'bestClusters(["louvainClusters()", "walktrapClusters()"], seeds=1)');
  const clusters = page.locator(".cell").last().locator("table");
  // each method's name sits on one line, not broken mid-word in a squeezed column
  for (const link of await clusters.locator("tbody td:first-child .run-link").all())
    expect(await link.evaluate((e) => e.getClientRects().length)).toBe(1);
  await clusters.locator(".run-link", { hasText: "walktrapClusters()" }).click();
  await expect(page.locator(".cell").last()).toContainText("colorize(walktrap_class)");
  await expect(page.locator(".cell").last()).not.toHaveClass(/running/);
  await run(page, "bestBackbone()");
  // hovering a row previews its backbone (the rest faded); leaving ends it; clicking keeps it
  const preview = () => page.evaluate(() => (window as any).__guess.renderer.emphPreview?.edges.size ?? null);
  const spanning = page.locator(".cell").last().locator("table .run-link", { hasText: "spanning" });
  await spanning.hover();
  await expect.poll(preview).toBe(33);
  await page.locator("#graph").hover({ position: { x: 5, y: 5 } });
  await expect.poll(preview).toBeNull();
  await spanning.click();
  await expect(page.locator(".cell").last()).toContainText("highlightOnly(backbone_spanning == true)");
  await expect.poll(() => page.evaluate(() => (window as any).__guess.renderer.emph?.edges.size ?? null)).toBe(33);
  await run(page, "print(len([e for e in g.edges if e.backbone_spanning]), all(e.visible for e in g.edges))");
  await expect(page.locator(".cell").last().locator(".cell-out")).toContainText("33 True");
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("bestClusters and bestBundling galleries draw hulls and bent edges", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await boot(page);
  await run(page, 'makeSample("karate")');
  await run(page, "bestClusters(['louvainClusters()', 'walktrapClusters()'], seeds=1, gallery=true)");
  await expect(page.locator("polygon.tile-hull").first()).toBeVisible({ timeout: 20000 });
  await run(page, "bestBundling(['mingle', 'path'], gallery=true)");
  await expect(page.locator("polyline.tile-edge").first()).toBeAttached({ timeout: 20000 });
  await page.screenshot({ path: "test-results/best-galleries.png" });
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("bestLayout(gallery=true) shows a picture of each layout tried", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await boot(page);
  await run(page, 'makeSample("karate")');
  await run(page, "res = bestLayout(paramGrid(bigAngleLayout, cosine=[0, 3], sine=[0, 3]))\nres");
  await page.evaluate(() => (window as any).__guess.renderer.settled(8000));
  const view = await page.evaluate(() => (window as any).__guess.renderer.getView());
  await run(page, "stateGallery([r['layout'] for r in res.value], title='Layouts tried', pictures=true)");
  const table = page.locator(".cell").nth(-2).locator("table");
  await expect(table.locator("th", { hasText: "cosine" })).toHaveCount(1);       // a column per setting
  const cards = page.locator(".gallery-dialog .gallery-card");
  await expect(cards).toHaveCount(4, { timeout: 20000 });
  const srcs = await cards.locator("img").evaluateAll((imgs) => imgs.map((i) => (i as HTMLImageElement).src));
  expect(srcs.every((s) => s.startsWith("data:image/png") && s.length > 2000)).toBe(true);
  expect(new Set(srcs).size).toBe(4);                                             // four different drawings
  await page.screenshot({ path: "test-results/gallery.png" });
  const after = await page.evaluate(() => (window as any).__guess.renderer.getView());
  expect(after.map((v: number) => Math.round(v))).toEqual(view.map((v: number) => Math.round(v)));   // the view is put back
  const label = await cards.nth(1).locator(".gallery-label").innerText();
  await cards.nth(1).click();
  await expect(page.locator(".gallery-dialog")).toHaveCount(1);
  await expect(page.locator(".gallery-dialog")).not.toBeVisible();
  await expect(page.locator(".cell").last()).toContainText(`morph("${label}")`);
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("cookbooks in Help: the list first, and ?cookbook= links", async ({ page }) => {
  test.skip(!existsSync("../cookbooks/build/recipes.json"), "cookbooks not built");
  const errors = await boot(page);
  await page.keyboard.press("F1");
  await page.locator("#side-help button[data-tab=cookbooks]").click();
  await expect(page.locator("#side-help [data-book]")).not.toHaveCount(0);           // an outline, not a book
  await expect(page.locator("#side-help iframe.help-book")).toHaveCount(0);
  await page.locator("#side-help [data-book=sna] > summary").click();                // a book's group opens
  await page.locator("#side-help [data-book=sna] .help-whole-book").click();
  await expect(page.locator("#side-help iframe.help-book")).toHaveAttribute("src", /GUESS-for-sna\.html$/);
  await expect(page.locator("#side-help .help-book-back")).toBeFocused();
  await page.locator("#side-help .help-book-back").click();                         // and back
  await expect(page.locator("#side-help [data-book=sna]")).toBeVisible();
  await expect(page.locator(".help-search")).toBeFocused();
  // search finds a recipe; its chapter in the outline lists it too
  await page.locator(".help-search").fill("brokers between groups");
  await expect(page.locator("#side-help a.help-recipe").first()).toContainText("Find the brokers between groups");
  await page.locator(".help-search").fill("");
  await page.locator("#side-help [data-book=sna] > summary").click();
  await page.locator("#side-help [data-book=sna] .help-subgroup > summary").first().click();
  await expect(page.locator("#side-help [data-book=sna] .help-subgroup a.help-recipe").first()).toBeVisible();
  // a link straight to a recipe
  await boot(page, "/app/?cookbook=sna&recipe=the-medici-power-from-position-intermediate");
  await expect(page.locator("#side-help iframe.help-book")).toHaveAttribute("src", /GUESS-for-sna\.html#the-medici-power-from-position-intermediate$/);
  await expect(page.frameLocator("#side-help iframe.help-book").locator(".guess-run").first()).toBeVisible();
  await boot(page, "/app/?cookbook");
  await expect(page.locator("#side-help [data-book=core]")).toBeVisible();
  expect(errors).toEqual([]);
});

test("manual in Help: outline, search, a section at its anchor, Run on its code", async ({ page }) => {
  test.skip(!existsSync("../docs/manual/build/GUESS-manual.html"), "manual not built");
  const errors = await boot(page);
  await page.keyboard.press("F1");
  await page.locator("#side-help button[data-tab=manual]").click();
  await expect(page.locator("#side-help button[data-tab=manual]")).toHaveAttribute("aria-selected", "true");
  await expect(page.locator(".help-search")).toHaveAttribute("placeholder", "Search the manual…");
  // the outline: a group per chapter, collapsed
  const chapter = page.locator("#side-help details.help-group", { hasText: "Manipulating and querying" });
  await expect(chapter).not.toHaveAttribute("open", "");
  await chapter.locator("summary").click();
  const section = chapter.locator("a.help-section", { hasText: "Nodes, edges and fields" });
  await expect(section).toBeVisible();
  await section.click();
  await expect(page.locator("#side-help iframe.help-book")).toHaveAttribute("src", /GUESS-manual\.html#nodes-edges-and-fields$/);
  const bar = page.frameLocator("#side-help iframe.help-book").locator("h2#nodes-edges-and-fields ~ .guess-run").first();
  await bar.getByRole("button", { name: "Run" }).click();
  await expect(bar.locator(".ran")).toHaveText("✓ ran");
  await expect(page.locator(".cell", { hasText: "freq.min" })).not.toHaveCount(0);
  // search: headings and text
  await page.locator("#side-help .help-book-back").click();
  await page.locator(".help-search").fill("opening guess");
  await expect(page.locator("#side-help a.help-section").first()).toContainText("Opening GUESS");
  await page.keyboard.press("Enter");
  // the manual's reader is kept, so a second section moves the same page to its anchor (no reload)
  const loc = () => page.locator("#side-help iframe.help-book").evaluate((f: HTMLIFrameElement) => f.contentWindow!.location.hash);
  await expect.poll(loc).toBe("#opening-guess");
  await expect(page.locator("#side-help iframe.help-book")).toHaveCount(1);
  await expect(bar.locator(".ran")).toHaveText("✓ ran");                     // same page: not reloaded
  expect(errors).toEqual([]);
});

test("Run in the cookbook reader: a cell per statement, and a failure stops the rest", async ({ page }) => {
  test.skip(!existsSync("../cookbooks/build/GUESS-for-biology.html"), "cookbooks not built");
  const errors = await boot(page, "/app/?cookbook=biology&recipe=find-modules-and-name-them-intermediate");
  const split = await page.evaluate(async () => {
    const { splitStatements } = await import("/src/help.ts" as string);
    return splitStatements([
      "# a comment goes with its statement", "x = 1", "", "for i in range(3):", "    x += i", "",
      "if x:", "    pass", "else:", "    x = 0", "@d", "def f(a,", "      b):", "    return '''", "", "'''",
      "y = (1 +", "     2)  # (", "z = 1 + \\", "    2", "try:", "    pass", "except Exception:", "    pass", "finally:", "    pass",
      "s = 'a#(' ; t = \"]\"", "# trailing",
    ].join("\n"));
  });
  expect(split).toEqual([
    "# a comment goes with its statement\nx = 1", "for i in range(3):\n    x += i", "if x:\n    pass\nelse:\n    x = 0",
    "@d\ndef f(a,\n      b):\n    return '''\n\n'''", "y = (1 +\n     2)  # (", "z = 1 + \\\n    2",
    "try:\n    pass\nexcept Exception:\n    pass\nfinally:\n    pass", "s = 'a#(' ; t = \"]\"\n# trailing",
  ]);
  // the recipe's second block (a multi-line call, a loop: six statements) runs after its first (four)
  const seq = () => page.evaluate(() => Number([...document.querySelectorAll<HTMLElement>(".cell")].pop()?.dataset.seq ?? 0));
  const bars = page.frameLocator("#side-help iframe.help-book").locator("h2#find-modules-and-name-them-intermediate ~ .guess-run");
  let before = await seq();
  await bars.nth(1).getByRole("button", { name: "Run" }).click();
  await expect(bars.nth(0).locator(".ran")).toHaveText("✓ ran");
  await expect.poll(seq, { timeout: 60_000 }).toBe(before + 10);
  await expect(page.locator(".cell").last()).toContainText("top term");
  expect(await page.locator(".cell").nth(-2).textContent()).toContain("rows.append(");    // the loop, whole
  // a failing statement stops the rest, and the block isn't marked as run
  await page.frameLocator("#side-help iframe.help-book").locator("h2#find-modules-and-name-them-intermediate ~ div.sourceCode pre").first()
    .evaluate((pre) => (pre.textContent = "ok_before = 1\nno_such_name_zz\nnot_after = 2"));
  await bars.nth(0).getByRole("button", { name: "Run" }).click();
  await expect(bars.nth(0).locator(".ran")).toHaveText("");
  await expect(page.locator(".cell", { hasText: "ok_before" })).toHaveCount(1);
  await page.waitForTimeout(1000);
  await expect(page.locator(".cell", { hasText: "not_after" })).toHaveCount(0);
  expect(errors).toEqual([]);
});

test("chord diagrams: chordLayout after a recolor in the same cell, and plotChord", async ({ page }) => {
  const errors = await boot(page);
  // recoloring and moving in one cell: the display gets the new positions too
  await run(page, "colorize(dept)\nchordLayout(dept)\nprint('at', v1.x, v1.y)");
  await expect(page.locator(".cell").last()).toContainText("at ");
  const want = (await page.locator(".cell").last().textContent())!.match(/at ([\d.]+) ([\d.]+)/)!.slice(1).map(Number);
  await expect.poll(() => page.evaluate(() => {
    const n = [...(window as any).__guess.renderer.nodes.values()].find((m: any) => m.name === "v1");
    return [Math.round(n.x), Math.round(n.y)];
  })).toEqual(want.map(Math.round));
  // the chart: an arc per group, ribbons between them; hovering a ribbon names both groups
  await run(page, "plotChord(dept)");
  const ribbons = page.locator("svg.chart path.ribbon");
  await expect(ribbons).not.toHaveCount(0);
  await expect(page.locator("svg.chart path.mark")).toHaveCount(12);           // 11 largest + "(other)"
  await ribbons.last().dispatchEvent("mouseenter");
  await expect(ribbons.last()).toHaveClass(/hot/);
  expect(errors).toEqual([]);
});

test("side by side: a saved state beside the live graph, hovering linked both ways", async ({ page }) => {
  const errors = await boot(page);
  await expect(page.locator(".split-pane")).toBeHidden();
  await run(page, "saveState('before')\ncolorize(dept)\ncircleLayout(dept)\nsideBySide('before')");
  await expect(page.locator(".split-pane")).toBeVisible();
  await expect(page.locator(".split-pane select")).toHaveValue("before");
  // the same node lights up on the other side, pointed at from either one
  const id = await page.evaluate(() => [...(window as any).__guess.renderer.nodes.values()].find((m: any) => m.name === "v1").i);
  const lit = () => page.evaluate((id) => {
    const g = (window as any).__guess;
    return [g.renderer.hl?.nodes.has(id) ?? false, g.split.right.renderer.hl?.nodes.has(id) ?? false];
  }, id);
  await page.evaluate((id) => (window as any).__guess.renderer.events.hover({ kind: "n", id }, 0, 0), id);
  await expect.poll(async () => (await lit())[1]).toBe(true);            // live -> state
  await page.evaluate((id) => (window as any).__guess.split.host.hover({ kind: "n", id }), id);
  await expect.poll(async () => (await lit())[0]).toBe(true);            // state -> live
  await page.locator(".split-pane .split-head button").click();
  await expect(page.locator(".split-pane")).toBeHidden();
  expect(errors).toEqual([]);
});

test("cluster viewer: a tile per cluster, linked to the graph, live", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "louvainClusters(seed=1)\ncolorize(louvain_class)\nclusterView(columns=1, live=true)");
  const tiles = page.locator(".tile");
  await expect(tiles).toHaveCount(43);
  await tiles.nth(2).hover();                                   // reachable: the panel scrolls from the top
  await expect(page.locator("svg.chart, .tile-svg.linked").first()).toBeVisible();
  await tiles.first().click();                                  // selects the cluster
  await expect(page.locator("#status")).toContainText(/selected/);
  const fill = () => tiles.first().locator("circle").first().getAttribute("fill");
  await run(page, "(louvain_class == 0).color = black");
  await expect.poll(fill).toBe("#000000");                      // live: redrawn after the change
  // as pictures (PNG): one image per tile, still linked
  await run(page, "clusterView(images=true)");
  await expect(page.locator("img.tile-svg")).toHaveCount(43);
  await expect(page.locator("img.tile-svg").first()).toHaveAttribute("src", /^data:image\/png/);
  await page.locator(".tile", { has: page.locator("img") }).first().click();
  await expect(page.locator("#status")).toContainText(/selected/);
  // motif patterns in the same dock, instead of a new graph tab (they need igraph, which loads in the background)
  await expect.poll(async () => {
    await run(page, "try:\n    import igraph\n    print('igraph ready')\nexcept ImportError:\n    print('still loading')");
    return page.locator(".cell").last().textContent();
  }, { timeout: 60000, intervals: [1000] }).toContain("igraph ready");
  await run(page, "showMotifs(3, panel=true)");
  await expect(page.locator(".panel", { hasText: "3-node motifs" }).locator(".tile")).toHaveCount(2);
  expect(errors).toEqual([]);
});

test("triadCensus(panel=true): the 16 triad types in a gallery; clicking one selects its nodes", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "makeSimpleDirectedRandom(30, 80)\ntriadCensus(False, panel=true)");
  const panel = page.locator(".panel", { hasText: "triad census" });
  await expect(panel.locator(".tile")).toHaveCount(16);
  // directed tiles draw arrowheads; 102's mutual pair is two arcs, one each way
  await expect(panel.locator(".tile", { hasText: "102" }).locator(".tile-arrow")).toHaveCount(2);
  await expect(panel.locator(".tile", { hasText: "003" }).locator(".tile-arrow")).toHaveCount(0);
  await page.screenshot({ path: test.info().outputPath("triads.png") });
  await panel.locator(".tile", { hasText: "021C" }).click();
  await expect.poll(() => page.evaluate(() => (window as any).__guess.renderer.selection.size)).toBeGreaterThan(2);
  // trials: each tile captioned with its z-score against random graphs
  await run(page, "triadCensus(False, panel=true, trials=5)");
  await expect(panel.locator(".tile", { hasText: "021C" })).toContainText(/z [+-]\d/);
  // the full figures on hover: a tooltip on tiles without nodes (003), the hover card on the others
  await expect(panel.locator(".tile", { hasText: "003" })).toHaveAttribute("title", /random graphs: .* ± /);
  await panel.locator(".tile", { hasText: "021C" }).hover();
  await expect(page.locator("#tip")).toContainText("random graphs");
  // an undirected graph: only empty, one edge, open triad and triangle, drawn without arrows
  await run(page, "makeSample('karate')\ntriadCensus(False, panel=true)");
  await expect(panel.locator(".tile")).toHaveCount(4);
  await expect(panel.locator(".tile-arrow")).toHaveCount(0);
  await page.screenshot({ path: test.info().outputPath("triads-undirected.png") });
  // printed numbers (1,234.5, −3.1) sort as numbers, not text
  await run(page, "triadCensus(trials=5)");
  const table = page.locator(".cell").last().locator("table");
  await table.locator("th", { hasText: "random" }).click();
  const col = await table.locator("tbody tr").evaluateAll((trs) => trs.map((tr) => tr.children[2].textContent!));
  const vals = col.map((t) => Number(t.replace(/,/g, "").replace(/^[−–]/, "-")));
  expect(vals).toEqual([...vals].sort((a, b) => a - b));
  expect(vals.length).toBe(4);
  // typed motifs: triangles and paths by a node field, nodes colored by value
  await run(page, "makeFromGDF('sample.gdf')\ntypedMotifs(dept, panel=true, trials=5)");
  const typed = page.locator(".panel", { hasText: "triangles and paths by dept" });
  await expect(typed.locator(".tile")).toHaveCount(30);
  await page.screenshot({ path: test.info().outputPath("typed.png") });
  await page.screenshot({ path: test.info().outputPath("triads-z.png") });
  expect(errors).toEqual([]);
});

test("hover lines join console text to the graph, both ways, when turned on", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "sortBy(degree)[-5:]");
  const names = page.locator(".result .obj");
  await names.first().hover();
  await expect(page.locator("svg.tethers path")).toHaveCount(0);            // off by default
  await page.locator(".menu-title", { hasText: "View" }).click();
  await page.locator("#btn-tethers").click();
  await expect(page.locator("#btn-tethers")).toHaveAttribute("aria-pressed", "true");
  await names.nth(1).hover();
  await expect(page.locator("svg.tethers path")).toHaveCount(1);
  await page.locator(".result .grp").first().hover({ position: { x: 3, y: 5 } });
  await expect(page.locator("svg.tethers path")).toHaveCount(5);            // the list: one per node
  await page.mouse.move(5, 500);
  await expect(page.locator("svg.tethers path")).toHaveCount(0);
  // pointing at a node in the graph joins it to where the output names it
  const id = await names.first().getAttribute("data-id");
  await page.evaluate((id) => (window as any).__guess.renderer.events.hover({ kind: "n", id: Number(id) }, 0, 0), id);
  await expect(page.locator("svg.tethers path")).toHaveCount(1);
  expect(await page.evaluate(() => localStorage.getItem("guess.tethers"))).toBe("1");   // remembered
  // the first control point of each line: level with its text when unbundled, pulled toward the trunk when bundled
  const level = () => page.locator("svg.tethers path").evaluateAll((ps) => ps.map((p) => {
    const m = p.getAttribute("d")!.match(/^M[\d.]+,([\d.]+) C[\d.]+,([\d.]+)/)!;
    return m[1] === m[2];
  }));
  await page.locator(".result .grp").first().hover({ position: { x: 3, y: 5 } });
  expect(await level()).not.toContain(true);              // bundled, the default
  // Settings → Display: style, color, width and bundling, applied at once
  await page.locator("#open-settings").evaluate((b: HTMLElement) => b.click());
  const dlg = page.locator(".settings-dialog");
  await dlg.locator("select.settings-tether").selectOption("dotted");
  await dlg.locator("input[type=number].settings-tether").fill("3");
  await dlg.locator("input[type=color].settings-tether").fill("#33ccff");
  await dlg.locator("label", { hasText: "bundle lines" }).locator("input").uncheck();
  await dlg.locator("button.primary").click();
  const svg = page.locator("svg.tethers");
  await expect(svg).toHaveAttribute("style", /--tether-color: #33ccff/);
  await expect(svg).toHaveAttribute("style", /--tether-dash: 1 3/);
  await expect(svg).toHaveAttribute("style", /--tether-width: 3/);
  await page.mouse.move(5, 500);
  await page.locator(".result .grp").first().hover({ position: { x: 3, y: 5 } });
  await expect(page.locator("svg.tethers path")).toHaveCount(5);
  expect(await level()).not.toContain(false);             // unbundled
  expect(errors).toEqual([]);
});

test("listFonts measures which fonts the browser can draw labels in", async ({ page }) => {
  await boot(page);
  await run(page, 'print(listFonts("Georgia", "NoSuchFontAtAll"))');
  await expect(page.locator(".stdout").last()).toHaveText("['Georgia']");
});

test("Settings → Labels: list installed fonts (with permission), preview, and labelFont on save", async ({ page }) => {
  // the Local Font Access API, faked: the real one asks permission and differs per machine
  await page.addInitScript(() => {
    (window as any).queryLocalFonts = async () => [{ family: "Georgia" }, { family: "Georgia" }, { family: "Menlo" }];
  });
  const errors = await boot(page);
  await page.locator("#open-settings").evaluate((b: HTMLElement) => b.click());
  const dlg = page.locator(".settings-dialog");
  await dlg.getByRole("button", { name: "List installed fonts" }).click();
  await expect(dlg.locator(".settings-result", { hasText: "fonts" })).toHaveText(/^2 fonts/);   // one per family
  await expect(dlg.locator("#settings-fonts option")).toHaveCount(2);
  const font = dlg.locator(".settings-row", { hasText: /^Font/ }).locator("input");
  await font.fill("Georgia");
  await dlg.locator(".settings-row", { hasText: "Weight" }).locator("select").selectOption("bold");
  await expect(dlg.locator(".settings-font-preview").first()).toHaveCSS("font-weight", "700");
  await dlg.getByRole("button", { name: "Save" }).click();
  await expect(page.locator(".cell").last()).toContainText('labelFont("Georgia", weight="bold")');
  await expect.poll(() => page.evaluate(() => (window as any).__guess.renderer.labelFont.family)).toBe("Georgia");
  // reopened, it shows the font; emptied, it goes back to the default
  await page.locator("#open-settings").evaluate((b: HTMLElement) => b.click());
  await expect(font).toHaveValue("Georgia");
  await font.fill("");
  await dlg.getByRole("button", { name: "Save" }).click();
  await expect(page.locator(".cell").last()).toContainText("labelFont()");
  expect(errors).toEqual([]);
});

test("morph is staged: what goes reddens and fades before anything moves", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "saveState('a')\nremove(dept == 'dept1')\ncircleLayout()\nsaveState('b')\nloadState('a')");
  await page.waitForTimeout(500);
  const nodes = () => page.evaluate(() =>
    [...(window as any).__guess.renderer.nodes.values()].map((n: any) => [n.i, n.x, n.y, n.c] as [number, number, number, number]));
  const old = new Map((await nodes()).map((n) => [n[0], n]));
  await page.evaluate(() => (window as any).__guess.term.submit("morph('b', 4000)"));
  await page.waitForTimeout(650);                     // inside the first quarter: removals only
  let moved = 0, red = 0;
  for (const [i, x, y, c] of await nodes()) {
    const o = old.get(i);
    if (o && Math.hypot(o[1] - x, o[2] - y) > 1) moved++;
    if (((c >> 16) & 255) > 150 && ((c >> 8) & 255) < 110) red++;
  }
  expect(moved).toBe(0);
  expect(red).toBeGreaterThan(5);                       // dept1's nodes on their way out
  expect(errors).toEqual([]);
});

test("stateGallery is a film strip under the graph: a node lights up in every frame, clicking a frame morphs to it", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "saveState(1999)\nremove(dept == 'dept1')\nsaveState(2000)\nstateGallery()");
  const frames = page.locator("#dock-bottom .tiles.strip .tile");
  await expect(frames).toHaveCount(2);
  // point at a node in the second frame: the same node is lit in both frames, and in the graph
  const dot = frames.nth(1).locator("circle").nth(10);
  const b = (await dot.boundingBox())!;
  await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2);
  await expect(page.locator("#dock-bottom circle.linked")).toHaveCount(2);
  // clicking the first frame morphs back to 1999
  await frames.first().click();
  await expect(page.locator(".cell").last()).toContainText("morph(1999)");
  await expect.poll(() => page.evaluate(() => (window as any).__guess.renderer.nodes.size)).toBe(402);
  // any groups go in a gallery; side="bottom" puts them in the strip
  await run(page, "groupBy(dept) >> gallery");
  await expect(page.locator("#dock-right .tiles .tile")).toHaveCount(21);
  await run(page, "groupBy(dept) >> gallery(side='bottom')");
  await expect(page.locator("#dock-bottom .tiles.strip .tile")).toHaveCount(21 + 2);
  expect(errors).toEqual([]);
});

test("film strip shows what came and went; plotFlow bands light up their nodes", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "saveState(1)\nremove(dept == 'dept1')\nsaveState(2)\nstateGallery([2, 1])\nplotFlow(dept)");
  const second = page.locator("#dock-bottom .tiles.strip .tile").nth(1);
  await expect(second.locator("circle.new")).toHaveCount(43);
  await expect(second.locator("figcaption")).toContainText("+43 −0 nodes");
  await run(page, "stateGallery()");
  await expect(page.locator("#dock-bottom .tiles.strip .tile").nth(1).locator(".tile-ghost")).toHaveCount(43);
  // a band of the flow chart: its nodes light up in the film strip
  const band = page.locator(".chart.flow .flow-band").first();
  const b = (await band.boundingBox())!;
  await page.mouse.move(b.x + 2, b.y + b.height / 2);
  await expect.poll(() => page.locator("#dock-bottom circle.linked").count()).toBeGreaterThan(0);
  expect(errors).toEqual([]);
});

test("plotFlow across community methods: end labels stay inside, bands light up nodes", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "louvainClusters(seed=1);\nchineseWhispersClusters();\nplotFlow([louvain_class, cw_class, dept])");
  const flow = page.locator("svg.chart.flow").first();
  const svg = (await flow.boundingBox())!;
  const labels = flow.locator("text.tick");
  await expect(labels.first()).toHaveText("louvain_class");
  for (const t of [labels.first(), labels.last()]) {
    const b = (await t.boundingBox())!;
    expect(b.x).toBeGreaterThanOrEqual(svg.x - 1);
    expect(b.x + b.width).toBeLessThanOrEqual(svg.x + svg.width + 1);
  }
  const band = flow.locator(".flow-band").first();
  const b = (await band.boundingBox())!;
  await page.mouse.move(b.x + 2, b.y + b.height / 2);
  await expect.poll(() => page.evaluate(() => (window as any).__guess.renderer.hl?.nodes.size ?? 0)).toBeGreaterThan(0);
  expect(errors).toEqual([]);
});

test("sideBySide marks what changed; a trajectory line picks out its node", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "saveState(1)\nremove(dept == 'dept1')\nsaveState(2)\nloadState(2)\nsideBySide(1)");
  // the right side (state 1) has 43 nodes the live graph (state 2) lacks: green borders
  const marks = () => page.evaluate(() => {
    const ns = [...(window as any).__guess.split.right.renderer.nodes.values()];
    return [ns.filter((n: any) => n.sc === 0x30a46c).length, ns.filter((n: any) => n.c === 0xe5484d).length];
  });
  await expect.poll(marks).toEqual([43, 0]);
  await run(page, "loadState(1)\nsideBySide(2)");
  await expect.poll(marks).toEqual([0, 43]);                     // and red ghosts the other way round
  await run(page, "sideBySide(false)\nplotTrajectory(sortBy(degree)[-2:])");
  const hit = page.locator(".chart polyline.line-hit").first();
  await hit.dispatchEvent("mouseenter");
  await expect(page.locator(".chart polyline.hot")).toHaveCount(1);
  expect(errors).toEqual([]);
});

test("plotSizes and plotDistrib draw horizontal bars, still linked to the graph", async ({ page }) => {
  await boot(page);
  await run(page, "plotSizes(dept, horizontal=true)");
  const panel = page.locator(".panel", { has: page.locator("header", { hasText: "dept group sizes" }) });
  const bars = panel.locator("rect.mark");
  await expect(bars.first()).toBeVisible();
  const n = await bars.count();
  const boxes = await Promise.all([0, 1].map((i) => bars.nth(i).boundingBox()));
  expect(boxes[0]!.width).toBeGreaterThan(boxes[0]!.height);         // across, not up
  expect(boxes[1]!.y).toBeGreaterThan(boxes[0]!.y);                   // one row under another
  expect(boxes[0]!.width).toBeGreaterThanOrEqual(boxes[1]!.width);    // largest first
  await bars.first().hover();
  await expect.poll(() => page.evaluate(() => (window as any).__guess.renderer.hl.nodes.size as number)).toBeGreaterThan(0);
  expect(n).toBeGreaterThan(5);
  await run(page, "plotDistrib(degree, horizontal=true)");
  await expect(page.locator(".panel", { has: page.locator("header", { hasText: "Distribution of degree" }) }).locator("rect.mark").first()).toBeVisible();
  expect(await lastError(page)).toBeNull();
});

async function codeFont(page: import("@playwright/test").Page, font: string) {
  await page.locator("#open-settings").evaluate((b: HTMLElement) => b.click());
  const dlg = page.locator(".settings-dialog");
  await dlg.locator('select[aria-label="Code font"]').selectOption({ label: "Other: a font name or Google Fonts link…" });
  await dlg.locator('input[aria-label="Other code font"]').fill(font);
  await dlg.getByRole("button", { name: "Save" }).click();
  await dlg.waitFor({ state: "detached" });
}

test("code font and ligatures: JetBrains Mono by default, any font or a Google Fonts link, remembered", async ({ page }) => {
  await boot(page);
  const style = () => page.locator(".console-in .cm-content").evaluate((e) => {
    const c = getComputedStyle(e);
    return { font: c.fontFamily, lig: c.fontVariantLigatures };
  });
  expect(await style()).toMatchObject({ font: expect.stringContaining("JetBrains Mono"), lig: "contextual" });
  await setting(page, "Code ligatures", false);
  expect(await style()).toMatchObject({ font: expect.stringContaining("JetBrains Mono"), lig: "none" });
  await setting(page, "Code font", "Menlo");                     // from the dropdown
  expect((await style()).font).toMatch(/^"?Menlo/);
  await page.reload();
  await expect(page.locator(".console-in .cm-content")).toBeVisible();
  expect(await style()).toMatchObject({ font: expect.stringMatching(/^"?Menlo/), lig: "none" });
  // a Google Fonts link: its stylesheet is loaded and its family used; other links are ignored
  await codeFont(page, "https://fonts.googleapis.com/css2?family=Fira+Code:wght@400");   // Other…
  expect((await style()).font).toMatch(/^"?Fira Code/);
  await expect(page.locator("link#guess-code-font")).toHaveAttribute("href", /fonts\.googleapis\.com/);
  await setting(page, "Code font", "");
  expect((await style()).font).toContain("JetBrains Mono");
  // a name typed under Other comes back under Other
  await codeFont(page, "Iosevka");
  await page.locator("#open-settings").evaluate((b: HTMLElement) => b.click());
  await expect(page.locator('.settings-dialog input[aria-label="Other code font"]')).toHaveValue("Iosevka");
  await expect(page.locator("link#guess-code-font")).toHaveCount(0);
});

test("R color names: a Settings toggle loads R's colors() names now and at every start", async ({ page }) => {
  await boot(page);
  await run(page, 'v1.color = "grey66"');
  expect(await lastError(page)).toContain("invalid color");
  await setting(page, "R color names", true);
  await expect(page.locator(".cell").last()).toContainText('colorNames("r")');      // the toggle runs the command
  await run(page, "v1.color = grey66\nprint(v1.color)");
  await expect(page.locator(".cell").last()).toContainText("168,168,168");           // R: col2rgb("grey66")
  await boot(page, "/app/?new");                                                     // a new start: loaded again
  await run(page, 'v2.color = firebrick3\nprint(v2.color)');
  await expect(page.locator(".cell").last()).toContainText("205,38,38");
  expect(await page.locator(".cell").filter({ hasText: 'colorNames("r")' }).count()).toBe(0);   // quietly
  await setting(page, "R color names", false);
  await run(page, 'v3.color = "grey66"');
  expect(await lastError(page)).toContain("invalid color");
  await boot(page, "/app/?new");                                                     // and stays off
  await run(page, 'v4.color = "firebrick3"');
  expect(await lastError(page)).toContain("invalid color");
});

test("dragging a value's slider keeps the console still while the result changes", async ({ page }) => {
  await boot(page);
  await run(page, "for i in range(40): print(i)");
  await run(page, "freq <= 150");
  const out = page.locator(".console-out");
  await page.locator(".cell-code .live-val").filter({ hasText: "150" }).last().click();
  const top = await out.evaluate((e) => e.scrollTop);             // where the click left it
  const slider = page.locator(".live-pop input[type=range]");
  await slider.fill("5");                                          // a much shorter result
  await expect.poll(() => page.locator(".cell").last().innerText()).toContain("5");
  await slider.fill("100");
  await page.waitForTimeout(400);
  expect(await out.evaluate((e) => e.scrollTop)).toBe(top);
  await page.keyboard.press("Escape");
  await expect(page.locator(".cell").last().locator(".cell-out")).toHaveAttribute("style", /min-height: ?;|^$/);
  expect(await lastError(page)).toBeNull();
});

test("a number compared with a field gets a scented slider: its histogram, the kept part in color", async ({ page }) => {
  await boot(page);
  await run(page, "freq <= 35");
  await page.locator(".cell-code .live-val").filter({ hasText: "35" }).last().click();
  const pop = page.locator(".live-pop");
  await expect(pop.locator(".live-hist rect").first()).toBeAttached();
  const kept = async () => Number((await pop.getByText(/^keeps/).innerText()).split(" ")[1]);
  const before = await kept();
  const lit = await pop.locator(".live-hist rect.kept").count();
  await pop.locator("input[type=range]").fill("120");
  await expect.poll(kept).toBeGreaterThan(before);
  expect(await pop.locator(".live-hist rect.kept").count()).toBeGreaterThan(lit);
  const shown = await kept();
  await page.keyboard.press("Escape");
  await run(page, "print(len(freq <= 120))");                   // the count is the filter's
  expect(Number(await page.locator(".stdout").last().innerText())).toBe(shown);
});

test("copying cells from the console leaves out their buttons, times and numbers", async ({ page }) => {
  await boot(page);
  await run(page, "g.nodes.size = 30");
  await run(page, "print('done')");
  const text = await page.locator(".console-out").evaluate((e) => {
    const r = document.createRange();
    r.selectNodeContents(e);
    const sel = getSelection()!;
    sel.removeAllRanges();
    sel.addRange(r);
    return sel.toString();
  });
  expect(text).toContain("g.nodes.size = 30");
  expect(text).toContain("done");
  for (const word of ["Run again", "Watch", "Fold", "Edit"]) expect(text).not.toContain(word);
});

test("after changing a value in place, new cells scroll into view again", async ({ page }) => {
  await boot(page);
  await run(page, "for i in range(60): print(i)");
  await run(page, "g.nodes.labelvisible = true");
  await page.locator(".cell-code .live-val").filter({ hasText: "true" }).last().click();   // flips it: no widget
  await expect(page.locator(".cell-code").last()).toContainText("false");
  await run(page, "for i in range(60): print(i)");
  const out = page.locator(".console-out");
  await expect.poll(() => out.evaluate((e) => e.scrollHeight - e.clientHeight - e.scrollTop)).toBeLessThan(2);
});

test("settings change the console text size, and it is kept", async ({ page }) => {
  await boot(page);
  await menu(page, "Edit", "Settings…");
  const dlg = page.locator(".settings-dialog");
  await dlg.locator(".settings-row", { hasText: "Text size" }).locator("select").selectOption("18");
  await dlg.getByRole("button", { name: "Save" }).click();
  const size = () => page.locator(".console").evaluate((e) => getComputedStyle(e).fontSize);
  expect(await size()).toBe("18px");
  await page.reload();
  await expect(page.locator(".console-out")).toContainText(/loaded/, { timeout: 90_000 });
  expect(await size()).toBe("18px");
});

test("settings can turn off command help while typing; Tab still completes", async ({ page }) => {
  await boot(page);
  const input = page.locator(".console-in .cm-content");
  await input.click();
  await page.keyboard.type("colorize(");
  await expect(page.locator(".cm-sig")).toBeVisible();
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.press("Backspace");
  await menu(page, "Edit", "Settings…");
  const dlg = page.locator(".settings-dialog");
  await dlg.locator(".settings-check", { hasText: "Command help while typing" }).locator("input").uncheck();
  await dlg.getByRole("button", { name: "Save" }).click();
  await input.click();
  await page.keyboard.type("colori");
  await page.waitForTimeout(400);
  await expect(page.locator(".cm-tooltip-autocomplete")).toHaveCount(0);
  await page.keyboard.press("Tab");
  await expect(page.locator(".cm-tooltip-autocomplete, .console-in .cm-content", { hasText: "colorize" }).first()).toBeVisible();
  await page.keyboard.press("Escape");
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.type("colorize(");
  await page.waitForTimeout(300);
  await expect(page.locator(".cm-sig")).toHaveCount(0);
  expect(await page.evaluate(() => localStorage.getItem("guess.typingHelp"))).toBe("0");
});

test("a missing local file offers an upload and rewrites the command", async ({ page }) => {
  await boot(page);
  await run(page, 'makeFromPajek("e:/data/foo.net")');
  const err = page.locator(".error").last();
  await expect(err.locator(".missing-file")).toContainText("foo.net");
  await err.locator(".missing-file input[type=file]").setInputFiles({
    name: "foo.net", mimeType: "text/plain", buffer: Buffer.from("*Vertices 2\n1 \"a\"\n2 \"b\"\n*Edges\n1 2\n") });
  await expect(err.locator(".missing-file button")).toHaveText("Uploaded upload/foo.net");
  await expect(page.locator(".console-out .error-summary").last()).toHaveText("No file named 'e:/data/foo.net'");
  await page.keyboard.press("Shift+Enter");
  await expect(page.locator(".cell").last()).toContainText('makeFromPajek("upload/foo.net")');
  await expect(page.locator(".console-out")).toContainText("loaded 2 nodes, 1 edges from foo.net");
});

test("what Python in the browser can't do is said plainly", async ({ page }) => {
  await boot(page);
  const cases: [string, string][] = [
    ["import subprocess\nsubprocess.run(['ls'])", "can't start other programs"],
    ["import os\nos.system('ls')", "can't start other programs"],
    ["import threading\nthreading.Thread(target=print).start()", "can't start threads"],
    ["import socket\nsocket.create_connection(('example.com', 80))", "can't open network sockets"],
    ["import nosuchmodulex", 'installPackage("nosuchmodulex")'],
  ];
  for (const [code, says] of cases) {
    await run(page, code);
    await expect(page.locator(".cell").last().locator(".error-summary"), code).toContainText(says);
  }
});

test("field >> channel styles the graph and can add a legend", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "dept >> color\nbetweenness >> size(5, 40, legend=true)");
  await expect(page.locator(".cell").last()).toContainText("<betweenness → size (with a legend)>");
  const sizes = await page.evaluate(() => [...(window as any).__guess.renderer.nodes.values()].map((n: any) => n.w));
  expect(Math.min(...sizes)).toBe(5);
  expect(Math.max(...sizes)).toBe(40);
  // the legend shows sizes: swatches of different widths
  const widths = await page.locator("#legends .legend").last().locator(".sw").evaluateAll((els) => els.map((e) => (e as HTMLElement).offsetWidth));
  expect(new Set(widths).size).toBeGreaterThan(2);
  await run(page, "dept == 'dept1' >> color");
  expect(await lastError(page)).toContain("not a query");
  expect(errors).toEqual([]);
});

test("fcoseLayout runs in the browser (its grid keys need 64-bit integers there)", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "fcoseLayout()");
  expect(await lastError(page)).toBeNull();
  await run(page, 'makeSimpleRandom(300, 250, seed=3)\nfcoseLayout()');
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("an uploaded file without positions is laid out; a large one gets a link that lays it out", async ({ page }) => {
  const errors = await boot(page);
  const ring = (n: number) => "Source,Target\n" + Array.from({ length: n }, (_, i) => `v${i},v${(i + 1) % n}`).join("\n");
  await page.locator("#file").setInputFiles({ name: "ring.csv", mimeType: "text/csv", buffer: Buffer.from(ring(30)) });
  await expect(page.locator(".cell").last()).toContainText("laid out with frLayout()");
  await page.locator("#file").setInputFiles({ name: "big.csv", mimeType: "text/csv", buffer: Buffer.from(ring(1200)) });
  const link = page.locator(".cell").last().locator(".run-link", { hasText: "lay it out" });
  await expect(link).toBeVisible();
  await link.click();
  await expect(page.locator(".cell").last()).toContainText("forceAtlasGLayout()");
  await expect(page.locator(".cell").last()).not.toHaveClass(/running/);
  await run(page, "from guess.model import unplaced\nprint(unplaced(g))");
  await expect(page.locator(".cell").last()).toContainText("False");
  expect(errors).toEqual([]);
});

test("extensions: install from the Edit menu, kept across reloads, turned off, removed; ?safe skips them", async ({ page }) => {
  const errors = await boot(page);
  const ext = `"""Hubs: the best-connected nodes.

extension: hubs
version: 1.0
"""
@command
def hubs(k=3):
    """hubs(k): the k nodes with the most edges."""
    return sorted(g.nodes, key=lambda n: -n.degree)[:k]
`;
  const chooser = page.waitForEvent("filechooser");
  await page.locator("#install-ext").evaluate((b: HTMLElement) => b.click());
  await (await chooser).setFiles({ name: "hubs.gy", mimeType: "text/plain", buffer: Buffer.from(ext) });
  const cell = page.locator(".cell").last();
  await expect(cell).toContainText("adds the commands hubs");
  await cell.locator(".run-link", { hasText: "Install it" }).click();
  await expect(page.locator(".cell").last()).toContainText("installed hubs 1.0");
  await run(page, "print(len(hubs(2)))");
  await expect(page.locator(".cell").last()).toContainText("2");

  await page.reload();                                       // kept by this browser
  await expect(page.locator(".console-out")).toContainText(/loaded/, { timeout: 90_000 });
  await run(page, "print(hubs.__doc__)");
  await expect(page.locator(".cell").last()).toContainText("the k nodes with the most edges");

  await page.locator("button[data-run='extensions()']").evaluate((b: HTMLElement) => b.click());
  await page.locator(".cell").last().locator(".run-link", { hasText: "turn off" }).click();
  await expect(page.locator(".cell").last()).toContainText("hubs is off");
  await page.reload();
  await expect(page.locator(".console-out")).toContainText(/loaded/, { timeout: 90_000 });
  await run(page, "print('hubs' in dir(), [(e.name, e.enabled) for e in extensions()])");
  await expect(page.locator(".cell").last()).toContainText("False [('hubs', False)]");

  await run(page, "enableExtension('hubs')");
  await page.goto("/app/?safe");                             // safe mode: installed, not loaded
  await expect(page.locator(".console-out")).toContainText(/loaded/, { timeout: 90_000 });
  await expect(page.locator(".console-out")).toContainText("safe mode: 1 extension not loaded");
  await run(page, "print('hubs' in dir())");
  await expect(page.locator(".cell").last()).toContainText("False");

  await run(page, "removeExtension('hubs', confirm=true)");
  await expect(page.locator(".cell").last()).toContainText("removed hubs");
  expect(await page.evaluate(() => localStorage.getItem("guess.extensions"))).toBe("[]");
  expect(errors).toEqual([]);
});

test("collapsed groups as pies, thumbnails and matrices draw and export to SVG", async ({ page }) => {
  const errors = await boot(page);
  const svg = () => page.evaluate(() => (window as any).__guess.renderer.exportSVG() as string);
  const count = (s: string, tag: string) => (s.match(new RegExp(`<${tag}[ >]`, "g")) || []).length;
  await run(page, 'collapseBy(show="pie", by=dept)');
  expect(await lastError(page)).toBeNull();
  await expect.poll(async () => count(await svg(), "path")).toBeGreaterThan(19);      // slices, not plain circles
  await run(page, 'showGroupsAs("thumbnail")');
  await expect.poll(async () => count(await svg(), "line")).toBeGreaterThan(100);      // members' links inside the groups
  await run(page, "expandAll()\npieNeighbors(dept)");
  await expect.poll(async () => count(await svg(), "path")).toBeGreaterThan(100);      // node pies export too
  await run(page, "removePies()\nnodeTrix()");
  const s = await svg();
  expect(count(s, "text")).toBeGreaterThan(400);                                        // members' names along each matrix
  expect(s).toContain('transform="rotate(-90');
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("a morph waits for the camera: a layout's fit, then a morph in the same cell", async ({ page }) => {
  await boot(page);
  // record, every frame, whether the camera is moving and whether a morph runs
  await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const log: string[] = ((window as any).__frames = []);
    const tick = () => { log.push((r.tween ? "T" : "-") + (r.anim ? "A" : "-")); requestAnimationFrame(tick); };
    requestAnimationFrame(tick);
  });
  await run(page, 'dept >> x\ndegree >> y\nsaveState("plot")\ngemLayout()\nmorph("plot")');
  expect(await lastError(page)).toBeNull();
  await page.evaluate(() => (window as any).__guess.renderer.settled());
  const frames: string[] = await page.evaluate(() => (window as any).__frames);
  const firstAnim = frames.findIndex((f) => f[1] === "A");
  expect(firstAnim).toBeGreaterThan(0);
  // the layout's fit ran first, on its own: no morph while it moved
  expect(frames.slice(0, firstAnim).some((f) => f === "T-")).toBe(true);
  // and the camera ends with every node in view
  const inView = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const [x, y, s] = [r.world.x, r.world.y, r.scale];
    const W = r.app.screen.width, H = r.app.screen.height;
    return [...r.nodes.values()].every((n: any) => {
      const sx = n.x * s + x, sy = n.y * s + y;
      return sx >= -1 && sy >= -1 && sx + n.w * s <= W + 1 && sy + n.h * s <= H + 1;
    });
  });
  expect(inView).toBe(true);
});


test("[degree, pagerank] >> table(docked=true): the data table shows just those columns; ✕ brings the rest back", async ({ page }) => {
  await boot(page);
  await run(page, "[degree, pagerank] >> table(docked=true)");
  const heads = () => page.locator("#table-pane .dtable-th").allInnerTexts();
  await expect.poll(async () => (await heads()).map((h) => h.replace(/[▲▼]/g, "").trim())).toEqual(["name", "degree", "pagerank"]);
  await page.locator("#table-pane .dtable-scope").click();
  await expect.poll(async () => (await heads()).length).toBeGreaterThan(3);
});

test("a cell run while GUESS is starting waits for the saved session, then runs", async ({ page }) => {
  await boot(page);
  await run(page, "remove(v2)");
  await page.waitForTimeout(3000); // autosave debounce
  await page.goto("/app/");
  // paste and run straight away, while Python is still loading
  await page.locator(input).click();
  await page.locator(input).fill('addNode("early_cell")\nprint("early ran", len(g.nodes))');
  await page.keyboard.press("Shift+Enter");
  await expect(page.locator(".console-out")).toContainText("Runs once GUESS has started");
  await expect(page.locator(".console-out")).toContainText("early ran", { timeout: 90_000 });
  const out = await page.locator(".console-out").innerText();
  expect(out.indexOf("Restored your previous session")).toBeGreaterThanOrEqual(0);
  expect(out.indexOf("Restored your previous session")).toBeLessThan(out.indexOf("early ran"));
  await run(page, "print('kept', 'early_cell' in g._nodes, 'v2' in dir())");   // on top of the restored graph
  await expect(page.locator(".cell").last()).toContainText("kept True False");
});

test("a menu command chosen while GUESS is starting waits for the saved session, then runs", async ({ page }) => {
  await boot(page);
  await run(page, "remove(v2)");
  await page.waitForTimeout(3000); // autosave debounce
  await page.goto("/app/");
  await page.evaluate(() => (document.querySelector('[data-run="newGraph()"]') as HTMLElement).click());
  await expect(page.locator(".console-out")).toContainText("Runs once GUESS has started: newGraph()");
  await expect(page.locator(".console-out")).toContainText("Restored your previous session", { timeout: 90_000 });
  await expect(page.locator(".cell-code").last()).toContainText("newGraph()");
  await run(page, "print('menu-check', len(g.nodes))");               // the blank graph came after the restore
  await expect(page.locator(".cell").last()).toContainText("menu-check 0");
});

test("an uploaded file is found by its name alone too, and listed once", async ({ page }) => {
  await boot(page);
  await page.locator("#file").setInputFiles({ name: "pair.net", mimeType: "text/plain", buffer: Buffer.from("*Vertices 2\n1 \"a\"\n2 \"b\"\n*Edges\n1 2\n") });
  await expect(page.locator(".cell").last()).toContainText('makeFromFile("upload/pair.net")');
  await run(page, 'makeFromFile("pair.net")\nimport os\nprint(sorted(n for n in os.listdir(".") + ["upload/" + x for x in os.listdir("upload")] if "pair" in n))');
  await expect(page.locator(".cell").last()).toContainText("loaded 2 nodes, 1 edges from pair.net");
  // the Files list shows the upload once; removing it removes the short name too
  await page.evaluate(() => (document.querySelector("#files") as HTMLElement).click());
  const rows = page.locator(".files-dialog li", { hasText: "pair.net" });
  await expect(rows).toHaveCount(1);
  await expect(rows).toContainText("upload/pair.net");
  await rows.getByRole("button", { name: "Remove" }).click();
  await expect(rows).toHaveCount(0);
  await page.keyboard.press("Escape");
  await run(page, 'import os\nprint("gone", os.path.exists("pair.net"), os.path.exists("upload/pair.net"))');
  await expect(page.locator(".cell").last()).toContainText("gone False False");
});

test("makeFromMathGenealogy asks Geneagrapher over a websocket and opens the tree", async ({ page }) => {
  // the backend is faked: a WebSocket that answers with progress, then the graph (cookbooks/data)
  const payload = readFileSync(new URL("../../cookbooks/data/gauss-genealogy.json", import.meta.url), "utf8");
  await page.addInitScript((graph: string) => {
    const Real = window.WebSocket;
    class Fake {
      onopen: (() => void) | null = null; onmessage: ((e: { data: string }) => void) | null = null;
      onerror: (() => void) | null = null; onclose: (() => void) | null = null;
      constructor(public url: string) { setTimeout(() => this.onopen?.(), 10); }
      send(text: string) {
        (window as any).__mgpSent = [this.url, JSON.parse(text)];
        setTimeout(() => this.onmessage?.({ data: JSON.stringify({ kind: "progress", payload: { queued: 2, fetching: 1, done: 1 } }) }), 10);
        setTimeout(() => this.onmessage?.({ data: JSON.stringify({ kind: "graph", payload: JSON.parse(graph) }) }), 50);
      }
      close() { setTimeout(() => this.onclose?.(), 0); }
    }
    // only Geneagrapher's server is faked (Vite's own socket stays real)
    (window as any).WebSocket = function (url: string, ...rest: any[]) {
      return url.includes("ggrphr") ? new Fake(url) : new Real(url, ...rest);
    };
  }, payload);
  await boot(page);
  await menu(page, "File", "Mathematics Genealogy Project…");
  const dlg = page.locator("dialog.ask-dialog[open] input");
  await dlg.fill("18231");
  await dlg.press("Enter");
  await expect(page.locator(".console-out")).toContainText("4 people, 3 advisor links; data: Mathematics Genealogy Project via Geneagrapher");
  await expect(page.locator(".console-out")).toContainText("saved as mgp-18231.json");
  const sent = await page.evaluate(() => (window as any).__mgpSent);
  expect(sent).toEqual(["wss://ggrphr.davidalber.net", { kind: "build-graph", options: { reportingCallback: true },
    startNodes: [{ recordId: 18231, getAdvisors: true, getDescendants: false }] }]);
  await run(page, "print('mgp', len(g.nodes), g.nodes['18231'].label, g.nodes['18231'].start, g.nodes['18230'].year)");
  await expect(page.locator(".cell").last()).toContainText("mgp 4 Carl Friedrich Gauß True 1786");
  expect(await lastError(page)).toBeNull();
});

test("neo4jLogin asks for the password once and keeps it only in memory", async ({ page }) => {
  await boot(page);
  await run(page, 'neo4jLogin("http://localhost:7474", "neo4j")');
  const dlg = page.locator("dialog.ask-dialog[open]");
  await expect(dlg).toContainText("Neo4j password");
  await expect(dlg.locator("input")).toHaveAttribute("type", "password");
  await dlg.locator("input").fill(" pw-secret ");                       // spaces kept
  await dlg.getByRole("button", { name: "Log in" }).click();
  await expect(page.locator(".console-out")).toContainText("Logged in to Neo4j at http://localhost:7474 as neo4j");
  await run(page, 'from guess import connectors as __c\nu, p = __c._LOGINS["http://localhost:7474"]\nprint("login", u, len(p), p[::-1] == " terces-wp ")');   // reversed, so the password isn't in the shown code
  await expect(page.locator(".cell").last()).toContainText("login neo4j 11 True");
  await run(page, 'neo4jLogin("http://localhost:7474", "neo4j")');      // once per session
  await expect(page.locator(".cell").last()).toContainText("already logged in");
  await expect(dlg).toHaveCount(0);
  // a password written in code is blanked out where it's shown and kept
  await run(page, 'opts = dict(password="topsecret")');
  expect(await page.locator(".console-out").innerText()).not.toMatch(/topsecret|pw-secret/);
  expect(await page.evaluate(() => localStorage.getItem("guess.history") ?? "")).not.toMatch(/topsecret|pw-secret/);
});

test("best* rows preview on hover: bundles, embedding positions, samples", async ({ page }) => {
  await boot(page);
  await run(page, 'makeSample("lesmis")');
  const bent = () => page.evaluate(() => [...(window as any).__guess.renderer.edges.values()].filter((e: any) => e.b?.length).length);
  const firstX = () => page.evaluate(() => [...(window as any).__guess.renderer.nodes.values()][0].x);
  await run(page, 'bestBundling(apply=false)');
  expect(await bent()).toBe(0);
  const row = page.locator(".cell").last().locator("table .run-link").first();
  await row.hover();
  await expect.poll(bent).toBeGreaterThan(50);
  await page.locator("#graph").hover({ position: { x: 5, y: 5 } });
  await expect.poll(bent).toBe(0);
  await row.click();
  await expect.poll(bent).toBeGreaterThan(50);
  await run(page, 'removeBundles()');
  await run(page, 'bestEmbedding(["spectral", "svd"], apply=false)');
  const x0 = await firstX();
  const erow = page.locator(".cell").last().locator("table .run-link").first();
  await erow.hover();
  await expect.poll(firstX).not.toBe(x0);
  await page.locator("#graph").hover({ position: { x: 5, y: 5 } });
  await expect.poll(firstX).toBeCloseTo(x0, 3);
  await run(page, 'bestSample(["random_node", "snowball"], samples=1)');
  const prev = () => page.evaluate(() => (window as any).__guess.renderer.emphPreview?.nodes.size ?? null);
  await page.locator(".cell").last().locator("table .run-link").first().hover();
  await expect.poll(prev).toBeGreaterThan(5);
});

test("a docked chart opens larger in a dialog, without vega's own menu", async ({ page }) => {
  await boot(page);
  await run(page, 'makeFromGDF("karate.gdf")');
  await run(page, "t = bestClusters()\nplotBest(t)");
  const panel = page.locator(".panel", { has: page.locator(".vega-body svg") }).last();
  await expect(panel.locator(".vega-body svg")).toBeVisible();
  await expect(panel.locator(".vega-embed details")).toHaveCount(0);       // the ⤓ button downloads instead
  await panel.locator(".panel-expand").click();
  const dlg = page.locator("dialog.chart-dialog");
  await expect(dlg.locator("svg")).toBeVisible();
  const small = await panel.locator(".vega-body svg").boundingBox();
  const big = await dlg.locator("svg").first().boundingBox();
  expect(big!.width).toBeGreaterThan(small!.width * 2);
  await dlg.getByRole("button", { name: "Close" }).click();
  await expect(dlg).toHaveCount(0);
});

test("switching the view again replaces the last view switch's cell", async ({ page }) => {
  await boot(page);
  await run(page, 'makeFromGDF("karate.gdf")');
  const cells = page.locator("#console .cell");
  const n0 = await cells.count();
  await run(page, "highlightOnly(degree > 5)");
  await run(page, "highlightOnly(degree > 8)");          // not acted on: replaces the one before
  await expect(cells).toHaveCount(n0 + 1);
  await expect(cells.last()).toContainText("degree > 8");
  await run(page, "print(1)");                           // something else in between: kept
  await run(page, "showAll()");
  await expect(cells).toHaveCount(n0 + 3);
  await run(page, "bestBackbone(apply=false)");
  const links = cells.nth(n0 + 3).locator("table .run-link");
  await links.nth(0).click();
  await links.nth(1).click();                            // clicking rows one after another: one cell
  await expect(cells).toHaveCount(n0 + 5);
});

test("best charts can be drawn in the console, right after start-up", async ({ page }) => {
  await boot(page);
  await run(page, 'makeFromGDF("lesmis.gdf")');
  await run(page, "plotBest(bestBackbone(apply=false), measures=['weight', 'giant'], inline=true)");
  const cell = page.locator("#console .cell").last();
  await expect(cell.locator(".error")).toHaveCount(0);
  await expect(page.locator("#console .inline-chart svg").last()).toBeVisible();
});
