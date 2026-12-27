import { expect, test } from "@playwright/test";
import { boot, ctxItem, input, lastError, menu, nodePoint, run, type } from "./helpers";

const focusInConsole = (page: import("@playwright/test").Page) =>
  page.evaluate(() => !!document.activeElement?.closest(".cm-editor"));

test("menu and toolbar commands leave focus off the console, so Esc still reaches the graph", async ({ page }) => {
  const errors = await boot(page);
  const cells = page.locator(".cell");
  const before = await cells.count();
  await menu(page, "Edit", "Select all nodes");
  await expect(cells).toHaveCount(before + 1);
  await expect(cells.last()).not.toHaveClass(/running/);
  await page.waitForFunction(() => (window as any).__guess.renderer.selection.size > 0);
  expect(await focusInConsole(page)).toBe(false);
  await page.keyboard.press("Escape");
  await page.waitForFunction(() => (window as any).__guess.renderer.selection.size === 0);
  expect(errors).toEqual([]);
});

test("the node menu works from the keyboard and gives focus back", async ({ page }) => {
  const errors = await boot(page);
  const [x, y] = await nodePoint(page, "v1");
  await page.mouse.click(x, y, { button: "right" });
  const m = page.locator("#menu");
  await expect(m).toBeVisible();
  await expect(m).toHaveAttribute("role", "menu");
  const items = m.locator(":scope > button, :scope > .ctx-sub > button");
  await expect(items.first()).toHaveAttribute("role", "menuitem");
  await expect(items.first()).toBeFocused();                // the first command, not a color swatch
  await page.keyboard.press("ArrowDown");
  await expect(items.nth(1)).toBeFocused();
  await page.keyboard.press("End");
  await expect(items.last()).toBeFocused();
  await page.keyboard.press("ArrowDown");
  await expect(items.first()).toBeFocused();
  await page.keyboard.press("ArrowUp");
  await expect(items.last()).toBeFocused();
  await page.keyboard.press("Home");
  await expect(items.first()).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(m).toBeHidden();
  expect(await page.evaluate(() => !!document.activeElement?.closest("#menu"))).toBe(false);
  expect(errors).toEqual([]);
});

test("Generate replaces the draft (kept in history) and says how to run it", async ({ page }) => {
  const errors = await boot(page);
  await type(page, "print('my draft')");
  await menu(page, "File", "Erdős–Rényi (edge probability p)…");
  await expect(page.locator(input)).toHaveText("makeErdosRenyiRandom(100, 0.05)");
  await expect(page.locator("#status")).toHaveText("Edit the values, then Shift+Enter to run");
  await expect(page.locator("#status")).toHaveAttribute("title", "Edit the values, then Shift+Enter to run");
  // ↑ brings the replaced draft back
  await page.locator(input).click();
  await page.keyboard.press("ControlOrMeta+Home");
  await page.keyboard.press("ArrowUp");
  await expect(page.locator(input)).toHaveText("print('my draft')");
  expect(errors).toEqual([]);
});

test("File has one Open-a-URL item, in Open from the web", async ({ page }) => {
  await boot(page);
  const file = page.locator(".menu-root", { has: page.locator(".menu-title", { hasText: "File" }) });
  await expect(file.getByRole("menuitem", { name: "Open from URL…", includeHidden: true })).toHaveCount(0);
  await expect(file.locator(".menu-sub", { hasText: "Open from the web" }).getByRole("menuitem", { name: "Open a URL…", includeHidden: true })).toHaveCount(1);
});

test("menubar: Enter opens on the first item, Home/End, Tab closes; checkboxes carry aria-checked", async ({ page }) => {
  await boot(page);
  const view = page.locator(".menu-root", { has: page.locator(".menu-title", { hasText: "View" }) });
  await view.locator(".menu-title").focus();
  await page.keyboard.press("Enter");
  const pop = view.locator(".menu-pop").first();
  await expect(pop).toBeVisible();
  await expect(pop.locator("#center")).toBeFocused();
  await page.keyboard.press("End");
  await expect(pop.locator("#btn-tethers")).toBeFocused();   // View's last item
  await page.keyboard.press("Home");
  await expect(pop.locator("#center")).toBeFocused();
  await expect(pop.locator(":scope > #btn-tethers")).toHaveAttribute("aria-checked", "false");
  await expect(pop.locator(":scope > #raise-changed")).toHaveAttribute("aria-checked", "true");
  await page.keyboard.press("Tab");
  await expect(pop).toBeHidden();
});

test("palette: Loading… while it fills, active option announced, focus returns after choosing", async ({ page }) => {
  await boot(page);
  const empty = await page.evaluate(() => {
    (document.querySelector("#search") as HTMLElement).click();
    return document.querySelector(".palette-empty")?.textContent;
  });
  expect(empty).toBe("Loading…");
  await page.keyboard.press("Escape");
  await page.locator(input).click();
  await page.keyboard.press("ControlOrMeta+k");
  const box = page.locator(".palette input");
  await expect(box).toHaveAttribute("role", "combobox");
  await expect(page.locator(".palette-item").first()).toHaveAttribute("aria-selected", "true");
  await box.fill("Fit graph");
  const first = page.locator(".palette-item").first();
  await expect(first).toContainText("Fit graph");
  await expect(box).toHaveAttribute("aria-activedescendant", (await first.getAttribute("id"))!);
  await page.keyboard.press("Enter");
  await expect(page.locator(".palette-backdrop")).toBeHidden();
  await expect(page.locator(".cell").last()).toContainText("center()");
  expect(await focusInConsole(page)).toBe(true);
});

test("right-click menus: the empty canvas, and an edge's submenus", async ({ page }) => {
  const errors = await boot(page);
  // a point with nothing under it, and a point on an edge
  const at = await page.waitForFunction(() => {
    const r = (window as any).__guess.renderer;
    if (r.tween) return null;
    const c = r.app.canvas.getBoundingClientRect();
    let empty = null, edge = null;
    for (let sx = 20; sx < c.width - 20 && !(empty && edge); sx += 7) {
      for (let sy = 20; sy < c.height - 20; sy += 7) {
        const hit = r.hitTest(sx, sy);
        if (!hit && !empty && r.hullAt(sx, sy) === null) empty = [c.left + sx, c.top + sy];
        if (hit?.kind === "e" && !edge) edge = [c.left + sx, c.top + sy];
      }
    }
    return empty && edge ? { empty, edge } : null;
  });
  const { empty, edge } = (await at.jsonValue()) as { empty: number[]; edge: number[] };
  const nodes = await page.evaluate(() => (window as any).__guess.renderer.nodes.size);
  await page.mouse.click(empty[0], empty[1], { button: "right" });
  await expect(page.locator("#menu .menu-head")).toContainText("graph");
  await ctxItem(page, "Add a node here");
  await expect.poll(() => page.evaluate(() => (window as any).__guess.renderer.nodes.size)).toBe(nodes + 1);
  await run(page, "undo()");
  await page.mouse.click(edge[0], edge[1], { button: "right" });
  await expect(page.locator("#menu .ctx-sub-title", { hasText: "Line style" })).toBeVisible();
  await ctxItem(page, /^dashed$/);
  await expect(page.locator(".cell").last()).toContainText('.linestyle = "dashed"');
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("Centrality: approximate betweenness is offered only on big graphs", async ({ page }) => {
  const errors = await boot(page);
  const approx = page.getByRole("menuitem", { name: "Betweenness, approximate (faster)" });
  await menu(page, "Analyze", "Show as size");
  await expect(page.getByRole("menuitem", { name: "Betweenness", exact: true })).toBeVisible();
  await expect(approx).toBeHidden();
  await page.keyboard.press("Escape");
  await run(page, "makeRandomRegular(20000, 2, layout=false)");
  await menu(page, "Analyze", "Show as size");
  await approx.click();
  await expect(page.locator(".cell").last()).toContainText("approxBetweenness(500) >> size");
  expect(errors).toEqual([]);
});

test("Centrality: size or color is chosen once for every measure; group links and the palette show state", async ({ page }) => {
  const errors = await boot(page);
  await page.evaluate(() => localStorage.removeItem("guess.centralityBy"));
  // choosing color keeps the menu open, and the measures then color nodes
  await menu(page, "Analyze", "Show as color");
  await expect(page.getByRole("menuitemradio", { name: "Show as color" })).toHaveAttribute("aria-checked", "true");
  await expect(page.getByRole("menuitemradio", { name: "Show as size" })).toHaveAttribute("aria-checked", "false");
  await page.getByRole("menuitem", { name: "Degree", exact: true }).click();
  await expect(page.locator(".cell").last()).toContainText('degree >> color("#fff3b0", "#d7263d")');
  await menu(page, "Analyze", "Show as size");
  await page.getByRole("menuitem", { name: "Betweenness", exact: true }).click();   // the menu stayed open
  await expect(page.locator(".cell").last()).toContainText("betweenness >> size");
  await expect(page.locator(".cell").last()).not.toHaveClass(/running/);
  // Links between groups: the mode in use is checked
  await run(page, "collapseBy(dept)");
  await menu(page, "Groups", "Every link");
  await expect(page.locator('[data-group-links="each"]')).toHaveAttribute("aria-checked", "true");
  await expect(page.locator('[data-group-links=""]')).toHaveAttribute("aria-checked", "false");
  // the palette lists a command that needs a selection, saying why it can't run yet
  await run(page, "select([])");
  await page.locator(input).click();
  await page.keyboard.press("ControlOrMeta+k");
  await page.locator(".palette input").fill("Show only the selection");
  await expect(page.locator(".palette-item").first()).toContainText("Not yet: Nothing selected");
  await page.keyboard.press("Escape");
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("groups: Draw groups as checks the look they share; Show as matrix and Ungroup in a group's menu", async ({ page }) => {
  await boot(page);
  const checked = async () => {
    await page.locator(".menu-title", { hasText: "Groups" }).click();
    const on = await page.locator('[data-group-show][aria-checked="true"]').evaluateAll((bs) => bs.map((b) => (b as HTMLElement).dataset.groupShow));
    await page.keyboard.press("Escape");
    return on;
  };
  await run(page, "inner = collapse(dept == 'dept1', 'inner')\nouter = collapse([inner] + list(dept == 'dept2'), 'outer')\ncollapse(dept == 'dept3', 'three')\ncenter()");
  expect(await checked()).toEqual(["node"]);
  await run(page, 'showGroupsAs("thumbnail", groups=three)');
  expect(await checked()).toEqual([]);                   // drawn two ways: nothing checked
  // a group's own menu: Show as → Matrix, and Ungroup only where groups nest
  const open = async (name: string) => {
    const [x, y] = await nodePoint(page, name);
    await page.mouse.click(x, y, { button: "right" });
  };
  await open("three");
  await expect(page.locator("#menu button", { hasText: "Ungroup" })).toHaveCount(0);
  await ctxItem(page, /^Matrix$/);
  await expect.poll(() => page.evaluate(() => [...(window as any).__guess.renderer.nodes.values()].some((n: any) => n.l.startsWith("three") && n.mx))).toBe(true);
  await open("outer");
  await ctxItem(page, /^Ungroup/);
  await expect.poll(() => page.evaluate(() => [...(window as any).__guess.renderer.nodes.values()].filter((n: any) => n.m && n.v).length)).toBe(1);
  expect(await lastError(page)).toBeNull();
  await run(page, 'showGroupsAs("matrix")');
  expect(await checked()).toEqual(["matrix"]);
});

test("Lay out just these: a right-click submenu and Layout → Lay out just the selection move only those nodes", async ({ page }) => {
  await boot(page);
  await run(page, "forceAtlas2Layout()\nsel = dept == 'dept1'");
  const outside = () => page.evaluate(() => JSON.stringify([...(window as any).__guess.renderer.nodes.values()]
    .filter((n: any) => !(window as any).__guess.renderer.selection.has(n.i)).map((n: any) => [Math.round(n.x), Math.round(n.y)])));
  await run(page, "select(dept == 'dept1')");
  const before = await outside();
  await menu(page, "Layout", "Lay out just the selection");
  await expect(page.locator(".cell-code").last()).toContainText("layoutOnly(");
  await expect(page.locator(".cell").last()).not.toHaveClass(/running/);
  expect(await outside()).toBe(before);
  const name = await page.evaluate(() => { const r = (window as any).__guess.renderer; return r.nodes.get([...r.selection][0]).l; });
  const [x, y] = await nodePoint(page, name);
  await page.mouse.click(x, y, { button: "right" });
  await ctxItem(page, /^Circle$/);
  await expect(page.locator(".cell-code").last()).toContainText("circleLayout)");
  await expect(page.locator(".cell").last()).not.toHaveClass(/running/);
  expect(await lastError(page)).toBeNull();
  expect(await outside()).toBe(before);
});

test("Help has Run self-check, which runs selfCheck()", async ({ page }) => {
  await boot(page);
  const help = page.locator(".menu-root", { has: page.locator(".menu-title", { hasText: "Help" }) });
  await expect(help.getByRole("menuitem", { name: "Run self-check", includeHidden: true })).toHaveAttribute("data-run", "selfCheck()");
});
