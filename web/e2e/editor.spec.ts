import { expect, test, type Page } from "@playwright/test";
import { boot, clickNode, lastError, menu, nodePoint, run } from "./helpers";

const counts = (page: Page) => page.evaluate(() => {
  const r = (window as any).__guess.renderer;
  return [r.nodes.size, r.edges.size];
});
const blur = (page: Page) => page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());

test("the Edit tools add, connect and delete, each one undo step", async ({ page }) => {
  await boot(page);
  await run(page, "remove(g.nodes)");
  await expect(page.locator("#edit-tools")).toBeHidden();
  await page.locator("#edit-mode").click();
  await expect(page.locator("#edit-tools")).toBeVisible();

  // + Node: three clicks on empty canvas, three nodes where they were clicked
  await page.locator('button[data-tool="addnode"]').click();
  const box = (await page.locator("#graph").boundingBox())!;
  const cx = box.x + box.width / 2, cy = box.y + box.height / 2;
  for (const [dx, dy] of [[-150, 0], [150, 0], [0, 120]]) await page.mouse.click(cx + dx, cy + dy);
  await expect.poll(() => counts(page)).toEqual([3, 0]);
  const [x0] = await nodePoint(page, "n0");
  expect(Math.abs(x0 - (cx - 150))).toBeLessThan(15);

  // + Edge: click, click, click chains n0–n1–n2; a drag adds n0–n2
  await page.locator('button[data-tool="addedge"]').click();
  for (const n of ["n0", "n1", "n2"]) await clickNode(page, n);
  await expect.poll(() => counts(page)).toEqual([3, 2]);
  await blur(page);
  await page.keyboard.press("Escape");                  // drops the pending start, stays in the tool
  await expect(page.locator('button[data-tool="addedge"]')).toHaveAttribute("aria-pressed", "true");
  const [ax, ay] = await nodePoint(page, "n0"), [bx, by] = await nodePoint(page, "n2");
  await page.mouse.move(ax, ay);
  await page.mouse.down();
  await page.mouse.move((ax + bx) / 2, (ay + by) / 2, { steps: 5 });
  await page.mouse.move(bx, by, { steps: 5 });
  await page.mouse.up();
  await expect.poll(() => counts(page)).toEqual([3, 3]);
  await menu(page, "Edit", "Undo");
  await expect.poll(() => counts(page)).toEqual([3, 2]);

  // the flyout (right-click Add edge): Add directed edge, then a drag from n1 to n0 runs n1 → n0
  const edgeBtn = page.locator('#edit-tools button[data-tool="addedge"]');
  await edgeBtn.click({ button: "right" });
  const fly = page.locator("#edit-tools .tool-flyout");
  await expect(fly).toBeVisible();
  await fly.getByRole("menuitemradio", { name: /Add directed edge/ }).click();
  await expect(fly).toBeHidden();
  await expect(edgeBtn).toHaveAttribute("aria-label", "Add directed edge");
  const directed = () => page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const name = (i: number) => r.nodes.get(i)?.name;
    return [...r.edges.values()].filter((e: any) => e.d).map((e: any) => `${name(e.s)}>${name(e.t)}`).sort();
  });
  const [px, py] = await nodePoint(page, "n1"), [qx, qy] = await nodePoint(page, "n0");
  await page.mouse.move(px, py);
  await page.mouse.down();
  await page.mouse.move((px + qx) / 2, (py + qy) / 2, { steps: 5 });
  await page.mouse.move(qx, qy, { steps: 5 });
  await page.mouse.up();
  await expect.poll(directed).toEqual(["n1>n0"]);
  await menu(page, "Edit", "Undo");
  await expect.poll(() => counts(page)).toEqual([3, 2]);

  // Shift+E: the next kind, bidirected; n0 then n2 makes both n0 → n2 and n2 → n0, one undo step
  await blur(page);
  await page.keyboard.press("Shift+E");
  await expect(edgeBtn).toHaveAttribute("aria-label", "Add bidirected edge");
  await clickNode(page, "n0");
  await clickNode(page, "n2");
  await expect.poll(directed).toEqual(["n0>n2", "n2>n0"]);
  await menu(page, "Edit", "Undo");
  await expect.poll(() => counts(page)).toEqual([3, 2]);
  await blur(page);
  await page.keyboard.press("Escape");
  await page.keyboard.press("Shift+E");                  // back round to undirected
  await expect(edgeBtn).toHaveAttribute("aria-label", "Add edge");

  // Delete: clicking n2 removes it and its edge
  await page.locator('button[data-tool="erase"]').click();
  await clickNode(page, "n2");
  await expect.poll(() => counts(page)).toEqual([2, 1]);

  // keys: V for Select, then Delete removes the selection
  await blur(page);
  await page.keyboard.press("v");
  await expect(page.locator('#edit-tools button[data-tool="select"]')).toHaveAttribute("aria-pressed", "true");
  await clickNode(page, "n0");
  await page.keyboard.press("Shift+a");                 // not a tool key: nothing happens
  await run(page, "select(n0)");
  await blur(page);
  await page.keyboard.press("Delete");
  await expect.poll(() => counts(page)).toEqual([1, 0]);
  expect(await lastError(page)).toBeNull();

  // Edit off: the tools hide and Select is back
  await page.locator('button[data-tool="addnode"]').click();
  await page.locator("#edit-mode").click();
  await expect(page.locator("#edit-tools")).toBeHidden();
  await expect(page.locator('#edit-tools button[data-tool="select"]')).toHaveAttribute("aria-pressed", "true");
});

test("apps have no Edit button", async ({ page }) => {
  await page.goto("/app/?app=explainers/networks/ch06-walks-paths/manifest.json");
  await page.waitForFunction(() => (window as any).__guess?.renderer?.nodes?.size > 0, null, { timeout: 90_000 });
  await expect(page.locator("#edit-mode")).toBeHidden();
});

test("File → New blank graph starts empty and keeps the old graph", async ({ page }) => {
  await boot(page);
  const before = await counts(page);
  await menu(page, "File", "New blank graph");
  await expect.poll(() => counts(page)).toEqual([0, 0]);
  await run(page, "use(graphNames()[1])");
  await expect.poll(() => counts(page)).toEqual(before);
  expect(await lastError(page)).toBeNull();
});

test("in Edit mode edges can be selected, by click, Shift-click and box, and deleted", async ({ page }) => {
  await boot(page);
  await run(page, "remove(g.nodes); addNode('a', x=0, y=0); addNode('b', x=300, y=0); addNode('c', x=300, y=220)\naddEdge(a, b); addEdge(b, c); center()");
  await page.waitForTimeout(800);
  const sel = () => page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    return [r.selection.size, r.edgeSelection.size];
  });
  const mid = async (p: string, q: string) => {
    const [x1, y1] = await nodePoint(page, p), [x2, y2] = await nodePoint(page, q);
    return [(x1 + x2) / 2, (y1 + y2) / 2];
  };
  // outside Edit mode an edge click doesn't select it
  const [abx, aby] = await mid("a", "b");
  await page.mouse.click(abx, aby);
  expect(await sel()).toEqual([0, 0]);

  await page.locator("#edit-mode").click();
  await page.mouse.click(abx, aby);
  await expect.poll(sel).toEqual([0, 1]);
  // a drag from an edge neither moves it nor pans the view
  const view = () => page.evaluate(() => { const w = (window as any).__guess.renderer.world; return [w.x, w.y]; });
  const before = await view();
  await page.mouse.move(abx, aby);
  await page.mouse.down();
  await page.mouse.move(abx + 80, aby + 60, { steps: 5 });
  await page.mouse.up();
  expect(await view()).toEqual(before);
  await expect.poll(sel).toEqual([0, 1]);
  const [bcx, bcy] = await mid("b", "c");
  await page.keyboard.down("Shift");
  await page.mouse.click(bcx, bcy);
  await page.keyboard.up("Shift");
  await expect.poll(sel).toEqual([0, 2]);
  await run(page, "print(len(sel), sorted(type(x).__name__ for x in sel))");
  await expect(page.locator(".stdout").last()).toHaveText("2 ['Edge', 'Edge']");

  // Delete removes the selected edges, not their nodes; one undo puts them back
  await blur(page);
  await page.keyboard.press("Delete");
  await expect.poll(() => counts(page)).toEqual([3, 0]);
  await page.locator("#tb-undo").click();             // the toolbar's undo
  await expect.poll(() => counts(page)).toEqual([3, 2]);
  await page.locator("#tb-redo").click();
  await expect.poll(() => counts(page)).toEqual([3, 0]);
  await page.locator("#tb-undo").click();
  await expect.poll(() => counts(page)).toEqual([3, 2]);

  // a box round a and b takes them and the edge between them
  const [ax, ay] = await nodePoint(page, "a"), [bx, by] = await nodePoint(page, "b");
  await page.keyboard.down("Shift");
  await page.mouse.move(ax - 30, ay - 30);
  await page.mouse.down();
  await page.mouse.move(bx + 30, by + 30, { steps: 6 });
  await page.mouse.up();
  await page.keyboard.up("Shift");
  await expect.poll(sel).toEqual([2, 1]);

  // turning Edit off drops the edges from the selection, keeps the nodes
  await page.locator("#edit-mode").click();
  await expect.poll(sel).toEqual([2, 0]);
  expect(await lastError(page)).toBeNull();
});

test("the Properties panel shows the selection's fields, mixed ones, and sets one on all", async ({ page }) => {
  await page.setViewportSize({ width: 1600, height: 900 });   // room for the panel and the nodes
  await boot(page);
  await run(page, "remove(g.nodes); addNode('a', x=0, y=0, color=red); addNode('b', x=300, y=0, color=blue); addNode('c', x=300, y=220, color=blue)\naddEdge(a, b); addEdge(b, c); center()");
  await page.waitForTimeout(800);
  await page.locator("#edit-mode").click();
  await blur(page);
  await page.keyboard.press("p");
  const panel = page.locator("#side-props");
  await expect(panel).toBeVisible();
  await expect(panel.locator(".pp-empty")).toBeVisible();
  await page.waitForTimeout(800);   // the canvas narrows for the panel and the view settles
  await expect(page.locator("#edit-props")).toHaveAttribute("aria-pressed", "true");

  // one node: its values; degree is read-only
  await clickNode(page, "b");
  await expect(panel.locator("h3").first()).toHaveText("Properties · 1 node");
  await expect(panel.locator("#pp-color")).toHaveValue("blue");
  await expect(panel.locator("#pp-color + .pp-pick")).toHaveValue("#0000ff");
  await expect(panel.locator("#pp-degree")).toBeDisabled();

  // two nodes with different colours: mixed; a value set on both, as one hidden command
  const shown = page.locator(".cell:not(.hidden-move)"), hidden = page.locator(".cell.hidden-move");
  const cells = await shown.count(), edits = await hidden.count();
  await page.keyboard.down("Shift");
  await clickNode(page, "a");
  await page.keyboard.up("Shift");
  await expect(panel.locator("h3").first()).toHaveText("Properties · 2 nodes");
  await expect(panel.locator("#pp-color")).toHaveValue("");
  await expect(panel.locator("#pp-color")).toHaveAttribute("placeholder", "mixed");
  // width and height are locked together to start with
  await expect(panel.locator(".pp-lock").first()).toHaveAttribute("aria-pressed", "true");
  await panel.locator("#pp-width").fill("40");
  await panel.locator("#pp-width").press("Enter");
  await expect(hidden).toHaveCount(edits + 1);
  await run(page, "print(a.width, b.width, c.width, a.height)");
  await expect(page.locator(".cell").last().locator(".cell-out")).toHaveText("40.0 40.0 10.0 40.0");
  await panel.locator("#pp-style").selectOption("diamond");
  await expect(hidden).toHaveCount(edits + 2);
  await run(page, "print(a.style, b.style)");
  await expect(page.locator(".cell").last().locator(".cell-out")).toHaveText("diamond diamond");
  expect(await shown.count()).toBe(cells + 2);   // only the two prints show
  // unlocked, the height alone
  await panel.locator(".pp-lock").first().click();
  await panel.locator("#pp-height").fill("15");
  await panel.locator("#pp-height").press("Enter");
  await expect(hidden).toHaveCount(edits + 3);
  await run(page, "print(a.width, a.height)");
  await expect(page.locator(".cell").last().locator(".cell-out")).toHaveText("40.0 15.0");
  // the colour picker previews on the display as it moves, and sets the colour when it settles
  const pick = panel.locator("#pp-color + .pp-pick");
  await pick.evaluate((p: HTMLInputElement) => { p.value = "#00ff00"; p.dispatchEvent(new Event("input", { bubbles: true })); });
  const previewOf = (name: string) => page.evaluate((name) => {
    const r = (window as any).__guess.renderer;
    const n = [...r.nodes.values()].find((m: any) => m.name === name);
    return r.preview?.n.get(n.i) ?? null;
  }, name);
  expect(await previewOf("a")).toBe(0x00ff00);
  expect(await previewOf("c")).toBeNull();
  await pick.evaluate((p: HTMLInputElement) => p.dispatchEvent(new Event("change", { bubbles: true })));
  await expect(hidden).toHaveCount(edits + 4);
  await expect.poll(() => page.evaluate(() => (window as any).__guess.renderer.preview)).toBeNull();
  await run(page, "print(a.color, b.color); center()");
  await page.waitForTimeout(800);
  await expect(page.locator(".cell").last().locator(".cell-out")).toHaveText("green green");
  // an inside label with no labelcolor contrasts with the previewed fill; the label colour previews too
  await run(page, "a.labelpos = 'inside'; a.labelvisible = true; a.width = 40; a.height = 40; a.color = yellow");
  const labelOf = () => page.evaluate(() => (window as any).__guess.renderer.placements.find((p: any) => p.text === "a")?.color ?? null);
  await expect.poll(labelOf).toBe(0x1a1a1a);                // dark text on yellow
  await pick.evaluate((p: HTMLInputElement) => { p.value = "#000080"; p.dispatchEvent(new Event("input", { bubbles: true })); });
  await expect.poll(labelOf).toBe(0xffffff);                // white on the previewed navy
  await page.evaluate(() => (window as any).__guess.renderer.setPreviewColors(null));
  await expect.poll(labelOf).toBe(0x1a1a1a);
  const lpick = panel.locator("#pp-labelcolor + .pp-pick");
  await lpick.evaluate((p: HTMLInputElement) => { p.value = "#ff0000"; p.dispatchEvent(new Event("input", { bubbles: true })); });
  await expect.poll(labelOf).toBe(0xff0000);
  await lpick.evaluate((p: HTMLInputElement) => p.dispatchEvent(new Event("change", { bubbles: true })));
  await run(page, "print(a.labelcolor)");
  await expect(page.locator(".cell").last().locator(".cell-out")).toHaveText("red");

  // an edge too: only the shared fields
  const [x1, y1] = await nodePoint(page, "a"), [x2, y2] = await nodePoint(page, "b");
  await page.keyboard.down("Shift");
  await page.mouse.click((x1 + x2) / 2, (y1 + y2) / 2);
  await page.keyboard.up("Shift");
  await expect(panel.locator("h3").first()).toHaveText("Properties · 2 nodes, 1 edge");
  await expect(panel.locator("#pp-degree")).toHaveCount(0);
  await expect(panel.locator("#pp-labelcolor")).toHaveCount(1);
  await panel.locator("#pp-visible").uncheck();
  await expect(hidden).toHaveCount(edits + 6);       // + the label colour above
  await run(page, "print(a.visible, b.visible, (a - b).visible, c.visible)");
  await expect(page.locator(".cell").last().locator(".cell-out")).toHaveText("False False False True");
  expect(await lastError(page)).toBeNull();
});

test("the console collapses: by hand, and while Edit is on", async ({ page }) => {
  await boot(page);
  const collapsed = () => page.evaluate(() => document.body.classList.contains("console-collapsed"));
  await page.locator("#console-collapse").click();
  expect(await collapsed()).toBe(true);
  await expect(page.locator("#console")).toBeHidden();
  await page.locator("#console-expand").click();
  expect(await collapsed()).toBe(false);
  await page.keyboard.press("Control+`");
  expect(await collapsed()).toBe(true);
  await page.keyboard.press("Control+`");
  expect(await collapsed()).toBe(false);
  // Edit collapses it and puts it back
  await page.locator("#edit-mode").click();
  expect(await collapsed()).toBe(true);
  await page.locator("#edit-mode").click();
  expect(await collapsed()).toBe(false);
  // collapsed before Edit: stays collapsed after
  await page.locator("#console-collapse").click();
  await page.locator("#edit-mode").click();
  await page.locator("#edit-mode").click();
  expect(await collapsed()).toBe(true);
});

test("lists for shapes and label positions; the sampler; the Brush; new items look like the last edited", async ({ page }) => {
  await page.setViewportSize({ width: 1600, height: 900 });
  await boot(page);
  await run(page, "remove(g.nodes); addNode('a', x=0, y=0, color=red); addNode('b', x=300, y=0, color=blue, style='diamond'); addNode('c', x=300, y=220)\naddEdge(a, b); addEdge(b, c); center()");
  await page.waitForTimeout(800);
  await page.locator("#edit-mode").click();
  await page.locator("#edit-props").click();
  await page.waitForTimeout(800);
  const panel = page.locator("#side-props"), hidden = page.locator(".cell.hidden-move");
  const out = async (code: string) => {
    await run(page, code + "; center()");
    await page.waitForTimeout(800);
    return (await page.locator(".cell").last().locator(".cell-out").innerText()).replace(/\s+/g, " ").trim();   // colour swatches break lines
  };

  // labelpos and the shape are lists
  await clickNode(page, "a");
  await expect(panel.locator("select#pp-labelpos option")).toHaveText(["right", "left", "above", "below", "inside", "outside"]);
  await expect(panel.locator("select#pp-style")).toHaveValue("circle");
  let edits = await hidden.count();
  await panel.locator("#pp-labelpos").selectOption("inside");
  await expect(hidden).toHaveCount(++edits);

  // the sampler: a's colour and shape from b
  await panel.locator("#pp-color ~ .pp-sample").click();
  await expect(page.locator("#graph")).toHaveAttribute("data-sampling", "");
  await clickNode(page, "b");
  await expect(hidden).toHaveCount(++edits);
  await expect(page.locator("#graph")).not.toHaveAttribute("data-sampling", "");
  expect(await out("print(a.color, a.labelpos)")).toBe("blue inside");

  // a new node takes the look of the last edited (a): blue, label inside
  await page.locator("#edit-mode").click();
  await page.locator("#edit-mode").click();
  await page.locator("#edit-props").click();
  await page.waitForTimeout(800);
  await page.keyboard.press("n");
  const box = (await page.locator("#graph canvas").boundingBox())!;
  await page.mouse.click(box.x + box.width * 0.85, box.y + box.height * 0.85);
  await expect(hidden).toHaveCount(++edits);
  expect(await out("print(g.nodes[-1].color, g.nodes[-1].labelpos)")).toBe("blue inside");

  // the Brush: its fields in the panel; colour and size on a node, colour and width on an edge
  await page.locator("#edit-mode").click();
  await page.locator("#edit-mode").click();
  await page.keyboard.press("b");
  await expect(panel.locator("h3").first()).toHaveText("Brush");
  await panel.locator("#pb-color").fill("green");
  await panel.locator("#pb-color").press("Enter");
  await panel.locator("#pb-size").fill("33");
  await panel.locator("#pb-size").press("Enter");
  await panel.locator("#pb-width").fill("5");
  await panel.locator("#pb-width").press("Enter");
  await page.waitForTimeout(800);
  await clickNode(page, "c");
  await expect(hidden).toHaveCount(++edits);
  await expect(page.locator(".cell.hidden-move").last()).toContainText("setStyle(c, color=green, size=33, width=5)");
  const [x1, y1] = await nodePoint(page, "b"), [x2, y2] = await nodePoint(page, "c");
  await page.mouse.click((x1 + x2) / 2, (y1 + y2) / 2);
  await expect(hidden).toHaveCount(++edits);
  expect(await out("print(c.color, c.width, c.height, (b - c).color, (b - c).width)")).toBe("green 33.0 33.0 green 5.0");
  expect(await lastError(page)).toBeNull();
});

test("Ctrl/Cmd+D duplicates the selected nodes and the edges among them, as one undo step", async ({ page }) => {
  await boot(page);
  await run(page, "remove(g.nodes); addNode('a', x=0, y=0, color=red); addNode('b', x=300, y=0); addNode('c', x=300, y=220)\naddEdge(a, b); addEdge(b, c); center()");
  await page.waitForTimeout(800);
  await page.locator("#edit-mode").click();
  await page.waitForTimeout(800);   // the console collapses and the view settles
  await clickNode(page, "a");
  await page.keyboard.down("Shift");
  await clickNode(page, "b");
  await page.keyboard.up("Shift");
  await page.keyboard.press("ControlOrMeta+d");
  await expect.poll(() => counts(page)).toEqual([5, 3]);       // a_2, b_2 and the edge between them
  await expect.poll(() => page.evaluate(() => [...(window as any).__guess.renderer.selection].length)).toBe(2);
  await run(page, "print(a_2.color, a_2.x > a.x, a_2.y > a.y, sel)");
  await expect(page.locator(".cell").last().locator(".cell-out")).toContainText("True True");
  await page.locator("#tb-undo").click();
  await page.locator("#tb-undo").click();                      // the print, then the duplicate
  await expect.poll(() => counts(page)).toEqual([3, 2]);
  expect(await lastError(page)).toBeNull();
});

test("in Edit mode a visible label is edited on the canvas: double-click or F2, Enter sets it, Esc cancels", async ({ page }) => {
  await boot(page);
  await run(page, "remove(g.nodes); addNode('a', x=0, y=0, label='Alpha', labelvisible=true); addNode('b', x=300, y=0, labelvisible=false)\naddEdge(a, b); center()");
  await page.locator("#edit-mode").click();
  await page.waitForTimeout(800);
  const box = page.locator(".canvas-label"), hidden = page.locator(".cell.hidden-move");
  const edits = await hidden.count();
  const [ax, ay] = await nodePoint(page, "a");
  await page.mouse.dblclick(ax, ay);
  await expect(box).toBeFocused();
  await expect(box).toHaveValue("Alpha");
  await box.fill("Ant");
  await box.press("Enter");
  await expect(box).toHaveCount(0);
  await expect(hidden).toHaveCount(edits + 1);
  await expect(hidden.last()).toContainText('a.label = "Ant"');
  await expect.poll(() => page.evaluate(() => [...(window as any).__guess.renderer.nodes.values()].find((n: any) => n.name === "a").l)).toBe("Ant");

  // F2 with it selected; Esc changes nothing
  await clickNode(page, "a");
  await page.keyboard.press("F2");
  await expect(box).toHaveValue("Ant");
  await box.fill("Nope");
  await box.press("Escape");
  await expect(box).toHaveCount(0);
  // a hidden label isn't edited on the canvas
  await clickNode(page, "b");
  await page.keyboard.press("F2");
  await expect(box).toHaveCount(0);
  await expect(page.locator("#status")).toContainText("isn't showing");
  await run(page, "print(a.label, a.name)");
  await expect(page.locator(".cell").last().locator(".cell-out")).toHaveText("Ant a");
  expect(await lastError(page)).toBeNull();
});

test("Select similar: a dialog of the fields that differ, a query; Add field puts a new field on the selection", async ({ page }) => {
  await page.setViewportSize({ width: 1600, height: 900 });
  await boot(page);
  await run(page, "remove(g.nodes); addNodeField('dept', VARCHAR, 'x')\n" +
    "addNode('a', x=0, y=0, color=red, dept='d1', width=10, height=10); addNode('b', x=200, y=0, color=red, dept='d2', width=10, height=10)\n" +
    "addNode('c', x=0, y=200, color=blue, dept='d1', width=10, height=10); addNode('d', x=200, y=200, color=red, dept='d1', width=12, height=12, style='diamond')\n" +
    "addEdge(a, b); addEdge(c, d); center()");
  await page.locator("#edit-mode").click();
  await page.waitForTimeout(800);
  await clickNode(page, "a");
  await page.keyboard.press("s");
  const dlg = page.locator(".similar-dialog");
  await expect(dlg).toBeVisible();
  const names = await dlg.locator(".similar-name").allInnerTexts();
  expect(names).toContain("color");
  expect(names).toContain("dept");
  expect(names).toContain("width");
  expect(names).not.toContain("x");
  expect(names).toContain("style");                    // d is a diamond
  expect(names).not.toContain("y");
  expect(names).not.toContain("labelpos");             // every node has the same: not offered
  await expect(dlg.locator("input[data-field=color]")).toBeChecked();
  await expect(dlg.locator("select[aria-label='How close width must be']")).toHaveCount(1);
  await expect(dlg.locator("select[aria-label='How close style must be']")).toHaveCount(0);   // a shape is a kind, not an amount
  await dlg.locator("input[data-field=dept]").check();
  await dlg.getByRole("button", { name: "Select" }).click();
  const sel = () => page.evaluate(() => [...(window as any).__guess.renderer.selection].map((i: number) => (window as any).__guess.renderer.nodes.get(i).name).sort());
  await expect.poll(sel).toEqual(["a", "d"]);           // red and d1

  // a tolerance on a number: width within 25% of 10 takes d (12) too
  await clickNode(page, "c");
  await page.keyboard.press("s");
  await dlg.locator("input[data-field=color]").uncheck();
  await dlg.locator("select[aria-label='How close width must be']").selectOption("0.25");
  await dlg.locator("input[type=checkbox]").last().check();   // add to the selection
  await dlg.getByRole("button", { name: "Select" }).click();
  await expect.poll(sel).toEqual(["a", "b", "c", "d"]);

  // Add field: a new field with a value for the selected
  await clickNode(page, "b");
  await blur(page);
  await page.keyboard.press("p");
  await page.locator("#side-props").getByRole("button", { name: "Add field…" }).click();
  await page.locator("dialog input").fill("role");
  await page.locator("dialog input").press("Enter");
  await page.locator("dialog").getByRole("button", { name: "Text" }).click();
  await page.locator("dialog input").fill("boss");
  await page.locator("dialog input").press("Enter");
  await expect(page.locator("#side-props #pp-role")).toHaveValue("boss");
  await run(page, "print(b.role, a.role)");
  await expect(page.locator(".cell").last().locator(".cell-out")).toHaveText("boss None");
  expect(await lastError(page)).toBeNull();
});

test("in Edit mode a shape is selected by clicking it; Properties edits its look; Delete removes it", async ({ page }) => {
  await page.setViewportSize({ width: 1600, height: 900 });
  await boot(page);
  await run(page, "remove(g.nodes); addNode('a', x=0, y=0); addNode('b', x=60, y=0); addNode('c', x=400, y=300)\naddEdge(a, b); h = encircle([a, b], color=red, shape='box', padding=30); center()");
  await page.locator("#edit-mode").click();
  await page.waitForTimeout(800);
  // a point inside the box but off the nodes: just below the middle of a and b
  const [ax, ay] = await nodePoint(page, "a"), [bx] = await nodePoint(page, "b");
  const scale = await page.evaluate(() => (window as any).__guess.renderer.getView()[2]);
  await page.mouse.click((ax + bx) / 2, ay + 22 * scale);
  await expect.poll(() => page.evaluate(() => [...(window as any).__guess.renderer.hullSelection].length)).toBe(1);
  expect(await page.evaluate(() => (window as any).__guess.renderer.selection.size)).toBe(0);
  await blur(page);
  await page.keyboard.press("p");
  const panel = page.locator("#side-props");
  await expect(panel.locator("h3").first()).toContainText(/shape \d/i);
  await expect(panel.locator("select#pp-h-shape")).toHaveValue("box");
  await panel.locator("#pp-h-shape").selectOption("ellipse");
  await panel.locator("#pp-h-label").fill("Pair");
  await panel.locator("#pp-h-label").press("Enter");
  await run(page, "print(h.shape, h.label)");
  await expect(page.locator(".cell").last().locator(".cell-out")).toHaveText("ellipse Pair");
  // Delete removes the shape, not its nodes; undo brings it back
  await run(page, "center()");
  await page.waitForTimeout(800);
  const [ax2, ay2] = await nodePoint(page, "a"), [bx2] = await nodePoint(page, "b");
  const s2 = await page.evaluate(() => (window as any).__guess.renderer.getView()[2]);
  await page.mouse.click((ax2 + bx2) / 2, ay2 + 22 * s2);
  await expect.poll(() => page.evaluate(() => [...(window as any).__guess.renderer.hullSelection].length)).toBe(1);
  await blur(page);
  await page.keyboard.press("Delete");
  await expect.poll(() => page.evaluate(() => (window as any).__guess.renderer.hulls.length)).toBe(0);
  await expect.poll(() => counts(page)).toEqual([3, 1]);
  await page.locator("#tb-undo").click();
  await expect.poll(() => page.evaluate(() => (window as any).__guess.renderer.hulls.length)).toBe(1);
  expect(await lastError(page)).toBeNull();
});

test("the Brush paints shapes; a sampler takes from a shape and previews the hovered item's value", async ({ page }) => {
  await page.setViewportSize({ width: 1600, height: 900 });
  await boot(page);
  await run(page, "remove(g.nodes); addNode('a', x=0, y=0); addNode('b', x=60, y=0); addNode('c', x=400, y=300, color=green)\naddEdge(a, b); h = encircle([a, b], color=red, shape='box', padding=30); center()");
  await page.locator("#edit-mode").click();
  await page.locator("#edit-props").click();
  await page.waitForTimeout(900);
  const panel = page.locator("#side-props"), hidden = page.locator(".cell.hidden-move");
  const inShape = async () => {
    const [ax, ay] = await nodePoint(page, "a"), [bx] = await nodePoint(page, "b");
    const sc = await page.evaluate(() => (window as any).__guess.renderer.getView()[2]);
    return [(ax + bx) / 2, ay + 22 * sc] as const;
  };

  // hover preview: c's sampler for colour, hovering a shows a's colour in the field
  await clickNode(page, "c");
  await expect(panel.locator("#pp-color")).toHaveValue("green");
  await panel.locator("#pp-color ~ .pp-sample").click();
  const [ax, ay] = await nodePoint(page, "a");
  await page.mouse.move(ax, ay);
  await expect(panel.locator("#pp-color.pp-previewing")).toHaveCount(1);
  await expect(panel.locator("#pp-color")).not.toHaveValue("green");
  await page.mouse.move(5, 300);
  await expect(panel.locator("#pp-color")).toHaveValue("green");
  // ... and clicking the shape takes the shape's colour
  let edits = await hidden.count();
  await page.mouse.click(...(await inShape()));
  await expect(hidden).toHaveCount(++edits);
  await expect(hidden.last()).toContainText("c.color = getConvexHull(");

  // the Brush paints the shape's colour
  await blur(page);
  await page.keyboard.press("b");
  await panel.locator("#pb-color").fill("blue");
  await panel.locator("#pb-color").press("Enter");
  await page.waitForTimeout(600);
  await page.mouse.click(...(await inShape()));
  await expect(hidden).toHaveCount(++edits);
  await run(page, "print(h.color, c.color)");
  await expect(page.locator(".cell").last().locator(".cell-out")).toContainText("blue");
  expect(await lastError(page)).toBeNull();
});

test("edits on a long selection say sel; short ones spell the items; a big selection draws fast", async ({ page }) => {
  await page.setViewportSize({ width: 1600, height: 900 });
  await boot(page);
  await run(page, "remove(g.nodes)\nfor i in range(12): addNode('v%d' % i, x=(i % 4) * 60, y=(i // 4) * 60)\nfor i in range(11): addEdge(g.nodes[i], g.nodes[i + 1])\ncenter()");
  await page.locator("#edit-mode").click();
  await page.locator("#edit-props").click();
  await page.waitForTimeout(900);
  const hidden = page.locator(".cell.hidden-move"), panel = page.locator("#side-props");
  // everything selected (nodes and edges): Properties writes sel
  await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    r.setSelection([...r.nodes.keys()], [...r.edges.keys()]);
    r.events.selected([...r.nodes.keys()]);
  });
  await expect(panel.locator("#pp-color")).toBeVisible();
  let edits = await hidden.count();
  await panel.locator("#pp-color").fill("orange");
  await panel.locator("#pp-color").press("Enter");
  await expect(hidden).toHaveCount(++edits);
  await expect(hidden.last()).toContainText("sel.color = orange");
  // two nodes: spelled out
  await clickNode(page, "v0");
  await expect(page.locator("#status")).toHaveText(/^1 selected/);
  await page.keyboard.down("Shift");
  await clickNode(page, "v1");
  await page.keyboard.up("Shift");
  await expect(page.locator("#status")).toHaveText(/^2 selected/);
  await expect(panel.locator("h3").filter({ hasText: "Properties" })).toContainText("2 nodes");
  await panel.locator("#pp-color").fill("red");
  await panel.locator("#pp-color").press("Enter");
  await expect(hidden).toHaveCount(++edits);
  await expect(hidden.last()).toContainText("(v0, v1).color = red");
  // drawing 2000 selected nodes and their edges
  await run(page, "remove(g.nodes)\nfor i in range(2000): addNode('w%d' % i, x=(i % 50) * 20, y=(i // 50) * 20)\nfor i in range(1999): addEdge(g.nodes[i], g.nodes[i + 1])");
  const ms = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    r.setSelection([...r.nodes.keys()], [...r.edges.keys()]);
    const t = performance.now();
    for (let i = 0; i < 20; i++) r.drawOverlay();
    return (performance.now() - t) / 20;
  });
  console.log("OVERLAY_MS", ms.toFixed(2));
  expect(ms).toBeLessThan(16);
  expect(await lastError(page)).toBeNull();
});

test("clusters in the editor: Ctrl/Cmd+G makes one with a live shape; its field moves nodes in; Show clusters draws a field's groups", async ({ page }) => {
  await page.setViewportSize({ width: 1600, height: 900 });
  await boot(page);
  await run(page, "remove(g.nodes); addNodeField('dept', 'VARCHAR', None)\nfor i, d in enumerate('xxyyzz'): addNode('k%d' % i, x=(i % 3) * 80, y=(i // 3) * 80, dept=d)\ncenter()");
  await page.locator("#edit-mode").click();
  await page.locator("#edit-props").click();
  await page.waitForTimeout(900);
  const hidden = page.locator(".cell.hidden-move"), panel = page.locator("#side-props");
  const shapes = () => page.evaluate(() => (window as any).__guess.renderer.hulls.map((h: any) => h.nodes.length));
  // three nodes → cluster 1, with a shape around them
  await clickNode(page, "k0");
  for (const n of ["k1", "k2"]) {
    await page.keyboard.down("Shift");
    await clickNode(page, n);
    await page.keyboard.up("Shift");
  }
  await expect(page.locator("#status")).toHaveText(/^3 selected/);
  let edits = await hidden.count();
  await page.keyboard.press("ControlOrMeta+g");
  await expect(hidden).toHaveCount(++edits);
  await expect(hidden.last()).toContainText('labelCluster((k0, k1, k2), 1, "cluster"); encircle("cluster == 1", label="Cluster 1")');
  await expect.poll(shapes).toEqual([3]);
  // k3's cluster set to 1 in Properties: the shape takes it in
  await clickNode(page, "k3");
  await expect(panel.locator("h3").filter({ hasText: "Properties" })).toContainText("1 node");
  await panel.locator("#pp-cluster").fill("1");
  await panel.locator("#pp-cluster").press("Enter");
  await expect.poll(shapes).toEqual([4]);
  // nothing selected: Show clusters → dept
  await page.mouse.click(1500, 850);
  await expect(panel.getByRole("button", { name: "Show clusters…" })).toBeVisible();
  await panel.getByRole("button", { name: "Show clusters…" }).click();
  await page.locator("dialog button", { hasText: "dept" }).click();
  await expect(hidden.last()).toContainText('encircleBy("dept", label=True)');
  await expect.poll(async () => (await shapes()).length).toBe(4);
  await panel.getByRole("button", { name: "Remove all shapes" }).click();
  await expect.poll(async () => (await shapes()).length).toBe(0);
  expect(await lastError(page)).toBeNull();
});

test("Edit mode: double-click a shape selects its nodes; messages show by the pointer; Properties renames a node", async ({ page }) => {
  await page.setViewportSize({ width: 1600, height: 900 });
  await boot(page);
  await run(page, "remove(g.nodes); addNode('a', x=0, y=0); addNode('b', x=60, y=0); addNode('c', x=300, y=200)\naddEdge(a, b); encircle([a, b], shape='box', padding=30); center()");
  await page.locator("#edit-mode").click();
  await page.locator("#edit-props").click();
  await page.waitForTimeout(900);
  const [ax, ay] = await nodePoint(page, "a"), [bx] = await nodePoint(page, "b");
  const sc = await page.evaluate(() => (window as any).__guess.renderer.getView()[2]);
  await page.mouse.dblclick((ax + bx) / 2, ay + 22 * sc);
  await expect(page.locator("#status")).toHaveText(/^2 selected \(shape/);
  // a message from Duplicate with nothing selected shows near the pointer
  await page.mouse.click(1000, 90);
  await expect(page.locator("#status")).toHaveText("");
  await page.keyboard.press("ControlOrMeta+d");
  const note = page.locator(".pointer-note.on");
  await expect(note).toHaveText("Duplicate: select nodes first");
  const box = (await note.boundingBox())!;
  expect(Math.abs(box.x - 1014)).toBeLessThan(20);
  expect(Math.abs(box.y - 108)).toBeLessThan(20);
  // rename c from Properties; undo puts it back
  await clickNode(page, "c");
  const name = page.locator("#side-props #pp-name");
  await expect(name).toHaveValue("c");
  await name.fill("carol");
  await name.press("Enter");
  await expect(page.locator(".cell.hidden-move").last()).toContainText('renameNode(c, "carol")');
  await run(page, "print(carol.name, g.getNodeByName('c'))");
  await expect(page.locator(".cell").last().locator(".cell-out")).toContainText("carol None");
  await page.locator("#tb-undo").click();
  await run(page, "print(c.name)");
  await expect(page.locator(".cell").last().locator(".cell-out")).toContainText("c");
  expect(await lastError(page)).toBeNull();
});

test("Edit mode: Add edge dropped on empty canvas makes a connected node; dragging an edge's end reconnects it", async ({ page }) => {
  await page.setViewportSize({ width: 1600, height: 900 });
  await boot(page);
  await run(page, "remove(g.nodes); addNode('a', x=0, y=0); addNode('b', x=200, y=0); addNode('c', x=200, y=150)\naddEdge(a, b); center()");
  await page.locator("#edit-mode").click();
  await page.waitForTimeout(900);
  const hidden = page.locator(".cell.hidden-move");
  const edges = () => page.evaluate(() => { const r = (window as any).__guess.renderer; const nm = (i: number) => r.nodes.get(i).name;
    return [...r.edges.values()].map((e: any) => [nm(e.s), nm(e.t)].sort().join("-")).sort(); });
  // the end of a-b near b, dragged onto c
  const [ax, ay] = await nodePoint(page, "a"), [bx, by] = await nodePoint(page, "b"), [cx, cy] = await nodePoint(page, "c");
  let edits = await hidden.count();
  await page.mouse.move(ax + (bx - ax) * 0.8, ay + (by - ay) * 0.8);
  await page.mouse.down();
  await page.mouse.move((bx + cx) / 2, (by + cy) / 2, { steps: 4 });
  await page.mouse.move(cx, cy, { steps: 4 });
  await page.mouse.up();
  await expect(hidden).toHaveCount(++edits);
  await expect(hidden.last()).toContainText("reconnectEdge((a - b), b, c)");
  await expect.poll(edges).toEqual(["a-c"]);
  // Add edge from b, let go on empty canvas: a new node there, joined to b
  await page.keyboard.press("e");
  await page.mouse.move(bx, by);
  await page.mouse.down();
  await page.mouse.move(bx - 150, by + 150, { steps: 5 });
  await page.mouse.move(bx - 300, by + 300, { steps: 5 });
  await page.mouse.up();
  await expect(hidden).toHaveCount(++edits);
  await expect(hidden.last()).toContainText("addEdge(b, n");
  await expect.poll(async () => (await edges()).length).toBe(2);
  const fresh = await page.evaluate(() => [...(window as any).__guess.renderer.nodes.values()].find((n: any) => !["a", "b", "c"].includes(n.name)).name);
  const [nx, ny] = await nodePoint(page, fresh);   // centred where the drag ended
  expect(Math.abs(nx - (bx - 300))).toBeLessThan(8);
  expect(Math.abs(ny - (by + 300))).toBeLessThan(8);
  expect(await lastError(page)).toBeNull();
});

test("Edit mode: Align…, T/C/? keys, Esc says what it did, number fields step and scrub, grouped fields, path colour setting", async ({ page }) => {
  await page.setViewportSize({ width: 1600, height: 900 });
  await boot(page);
  await run(page, "remove(g.nodes); addNode('a', x=0, y=0); addNode('b', x=100, y=40); addNode('c', x=200, y=-30); addEdge(a, b); addEdge(b, c); center()");
  await page.locator("#edit-mode").click();
  await page.locator("#edit-props").click();
  await page.waitForTimeout(900);
  const hidden = page.locator(".cell.hidden-move"), panel = page.locator("#side-props");
  // T and C pick Note and Cluster; Esc says it went back to Select
  await page.mouse.click(1000, 90);
  await page.keyboard.press("t");
  await expect(page.locator('#edit-tools [data-tool="note"]')).toHaveAttribute("aria-pressed", "true");
  await page.keyboard.press("c");                     // asks for the field first, as the button does
  await page.locator("dialog input").press("Enter");
  await expect(page.locator('#edit-tools [data-tool="cluster"]')).toHaveAttribute("aria-pressed", "true");
  await page.keyboard.press("Escape");
  await expect(page.locator(".pointer-note.on")).toHaveText("Esc: back to Select");
  await page.keyboard.press("Escape");
  await expect(page.locator(".pointer-note.on")).toContainText("Nothing to cancel");
  // all three selected: Align… → Top edges
  await page.evaluate(() => { const r = (window as any).__guess.renderer; r.setSelection([...r.nodes.keys()]); r.events.selected([...r.nodes.keys()]); });
  await expect(panel.getByRole("button", { name: "Align…" })).toBeVisible();
  // grouped, with plain names (the Gython name in the tooltip)
  await expect(panel.locator(".pp-form .pp-group")).toHaveText(["Look", "Label", "Position", "Data"]);
  await expect(panel.locator('label[for="pp-strokecolor"]')).toHaveText("outline colour");
  let edits = await hidden.count();
  await panel.getByRole("button", { name: "Align…" }).click();
  await page.locator("dialog button", { hasText: "Top edges" }).click();
  await expect(hidden).toHaveCount(++edits);
  await expect(hidden.last()).toContainText('alignNodes("top", (a, b, c))');
  await run(page, "print(a.y == b.y == c.y)");
  await expect(page.locator(".cell").last().locator(".cell-out")).toContainText("True");
  // one node: ↑ in a number field steps it; dragging the name scrubs it
  await clickNode(page, "b");
  await expect(panel.locator("h3").first()).toHaveText("Properties · 1 node");
  edits = await hidden.count();
  await panel.locator("#pp-strokewidth").focus();
  await panel.locator("#pp-strokewidth").press("ArrowUp");
  await expect(hidden).toHaveCount(++edits);
  await expect(hidden.last()).toContainText("b.strokewidth = 1");
  const lab = (await panel.locator('label[for="pp-strokewidth"]').boundingBox())!;
  await page.mouse.move(lab.x + 10, lab.y + lab.height / 2);
  await page.mouse.down();
  await page.mouse.move(lab.x + 50, lab.y + lab.height / 2, { steps: 5 });
  await page.mouse.up();
  await expect(hidden).toHaveCount(++edits);
  await expect(hidden.last()).toContainText("b.strokewidth = 11");
  // ? opens the Edit keys card
  await page.mouse.click(1000, 90);
  await page.keyboard.press("?");
  await expect(page.locator("#gesture-editkeys, .gesture.flash, [data-gesture=editkeys]").first()).toBeVisible();
  // Settings → Tools: the Path colour
  await menu(page, "Edit", "Settings…");
  const dlg = page.locator(".settings-dialog");
  await dlg.locator(".settings-row", { hasText: "Path colour" }).locator("input").fill("#1e90ff");
  await dlg.getByRole("button", { name: "Save" }).click();
  expect(await page.evaluate(() => localStorage.getItem("guess.pathColor"))).toBe("#1e90ff");
  expect(await lastError(page)).toBeNull();
});

test("Select similar on many values gathers them once from sel", async ({ page }) => {
  await page.setViewportSize({ width: 1600, height: 900 });
  await boot(page);
  await run(page, "remove(g.nodes); addNodeField('dept', VARCHAR, 'x')\nfor i in range(14): addNode('m%d' % i, x=i * 30, y=0, dept='d%d' % (i % 12))\ncenter()");
  await page.locator("#edit-mode").click();
  await page.waitForTimeout(800);
  // m0–m9 (ten departments) selected: the same dept adds m12 and m13 (d0, d1), not m10, m11 (d10, d11)
  await page.evaluate(() => { const r = (window as any).__guess.renderer; const ids = [...r.nodes.values()].filter((n: any) => +n.name.slice(1) < 10).map((n: any) => n.i);
    r.setSelection(ids); r.events.selected(ids); });
  await page.mouse.move(1000, 90);
  await page.keyboard.press("s");
  const dlg = page.locator(".similar-dialog");
  await expect(dlg).toBeVisible();
  for (const b of await dlg.locator("input[type=checkbox][data-field]").all()) {
    if ((await b.getAttribute("data-field")) === "dept") await b.check();
    else await b.uncheck();
  }
  await dlg.getByRole("button", { name: "Select" }).click();
  await expect(page.locator(".cell.hidden-move").last()).toContainText("_like_n_dept = set(y.dept for y in sel); select(g.nodes.where(lambda x: x.dept in _like_n_dept)");
  await expect.poll(() => page.evaluate(() => (window as any).__guess.renderer.selection.size)).toBe(12);
  expect(await lastError(page)).toBeNull();
});

test("touch: a long press opens the context menu; a moving press doesn't", async ({ page }) => {
  await page.setViewportSize({ width: 1600, height: 900 });
  await boot(page);
  await run(page, "remove(g.nodes); addNode('a', x=0, y=0); addNode('b', x=100, y=0); addEdge(a, b); center()");
  const [ax, ay] = await nodePoint(page, "a");
  const touch = (type: string, x: number, y: number) => page.evaluate(([type, x, y]) => {
    const c = (window as any).__guess.renderer.app.canvas as HTMLCanvasElement;
    c.dispatchEvent(new PointerEvent(type as string, { clientX: x as number, clientY: y as number, pointerId: 7, pointerType: "touch", isPrimary: true, button: 0, buttons: 1, bubbles: true }));
  }, [type, x, y] as const);
  await touch("pointerdown", ax, ay);
  await page.waitForTimeout(700);
  await expect(page.locator("#menu")).toBeVisible();
  await expect(page.locator("#menu")).toContainText("Select similar…");       // the node's menu
  await touch("pointerup", ax, ay);
  await page.keyboard.press("Escape");
  await expect(page.locator("#menu")).toBeHidden();
  // a press that moves (a pan) doesn't open it
  await touch("pointerdown", 900, 450);
  await touch("pointermove", 940, 470);
  await page.waitForTimeout(700);
  await expect(page.locator("#menu")).toBeHidden();
  await touch("pointerup", 940, 470);
  expect(await lastError(page)).toBeNull();
});

test("stamps: save a node's or edge's look from the menu; its thumbnail gives it to the selection and to new items", async ({ page }) => {
  await page.setViewportSize({ width: 1600, height: 900 });
  await boot(page);
  await page.evaluate(() => localStorage.removeItem("guess.stamps"));
  await run(page, "remove(g.nodes); addNode('a', x=0, y=0, color=red, style=12, width=20, height=20); addNode('b', x=150, y=0); addNode('c', x=300, y=0)\ne = addEdge(a, b); e.color = blue; e.width = 4; center()");
  await page.locator("#edit-mode").click();
  await page.locator("#edit-props").click();
  await page.waitForTimeout(900);
  const hidden = page.locator(".cell.hidden-move"), panel = page.locator("#side-props");
  // save a's look: right-click → Save as stamp
  const [ax, ay] = await nodePoint(page, "a");
  await page.mouse.click(ax, ay, { button: "right" });
  await page.locator("#menu button", { hasText: "Save as stamp" }).click();
  await expect(page.locator(".pointer-note.on")).toContainText("Saved as a stamp");
  // and the edge's (the middle of a-b)
  const [bx, by] = await nodePoint(page, "b");
  await page.mouse.click((ax + bx) / 2, (ay + by) / 2, { button: "right" });
  await page.locator("#menu button", { hasText: "Save as stamp" }).click();
  await expect.poll(() => page.evaluate(() => JSON.parse(localStorage.getItem("guess.stamps") ?? "[]").map((s: any) => s.kind))).toEqual(["n", "e"]);
  // c selected: the node stamp's tile gives it a's look
  await clickNode(page, "c");
  await expect(panel.locator("h3").first()).toHaveText("Properties · 1 node");
  const tile = panel.locator(".pp-stamps[aria-label='Stamps for nodes'] .pp-stamp").nth(1);
  await expect(tile.locator("svg polygon")).toHaveCount(1);              // a diamond
  let edits = await hidden.count();
  await tile.click();
  await expect(hidden).toHaveCount(++edits);
  await expect(hidden.last()).toContainText("c.color = red");
  await expect.poll(() => page.evaluate(() => { const n = [...(window as any).__guess.renderer.nodes.values()].find((m: any) => m.name === "c"); return [n.s, n.w]; })).toEqual([12, 20]);
  // a new node takes the stamp too; an edge drawn takes the edge stamp
  const [cx, cy] = await nodePoint(page, "c");
  await page.keyboard.press("Escape");
  await page.keyboard.press("n");
  await page.mouse.click(800, 700);
  await expect(hidden.last()).toContainText(".style = 12");
  await page.keyboard.press("e");
  await page.mouse.click(bx, by);
  await page.mouse.click(cx, cy);
  await expect(hidden.last()).toContainText("_stamped = addEdge(b, c); _stamped.color = blue");
  // remove the node stamp: it's gone, and new nodes go back to the last edited
  await page.keyboard.press("Escape");
  await page.keyboard.press("Escape");
  await page.mouse.click(1000, 90);
  await panel.locator(".pp-stamps[aria-label='Stamps for nodes'] .pp-stamp-x").first().click({ force: true });
  await expect(panel.locator(".pp-stamps[aria-label='Stamps for nodes'] .pp-stamp")).toHaveCount(1);
  expect(await page.evaluate(() => JSON.parse(localStorage.getItem("guess.stamps")!).length)).toBe(1);
  // kept in the browser: still there after a reload
  await page.reload();
  await page.waitForFunction(() => (window as any).__guess?.renderer);
  expect(await page.evaluate(() => JSON.parse(localStorage.getItem("guess.stamps")!)[0].kind)).toBe("e");
  expect(await lastError(page)).toBeNull();
});
