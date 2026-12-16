import { expect, test, type Page } from "@playwright/test";
import { boot, clickNode, lastError, nodePoint, run } from "./helpers";

const sel = (page: Page) => page.evaluate(() => [...(window as any).__guess.renderer.selection].length);
const nodeXY = (page: Page, name: string) => page.evaluate((name) => {
  const n = [...(window as any).__guess.renderer.nodes.values()].find((m: any) => m.name === name);
  return [n.x, n.y];
}, name);
const idOf = (page: Page, name: string) => page.evaluate((name) =>
  [...(window as any).__guess.renderer.nodes.values()].find((m: any) => m.name === name).i as number, name);
/** a point on the canvas with nothing under it */
const emptyPoint = (page: Page) => page.evaluate(() => {
  const r = (window as any).__guess.renderer;
  const c = r.app.canvas.getBoundingClientRect();
  for (let fy = 0.05; fy < 1; fy += 0.05) for (let fx = 0.05; fx < 1; fx += 0.05) {
    const sx = c.width * fx, sy = c.height * fy;
    if (!r.hitTest(sx, sy) && r.hullAt(sx, sy) === null) return [c.left + sx, c.top + sy];
  }
  return null;
}) as Promise<number[]>;

test("a plain click selects just the node; Cmd/Ctrl-click adds; the background clears; a double-click doesn't toggle back", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "center([v1, v2])");
  const v1 = await idOf(page, "v1");
  await clickNode(page, "v1");
  await expect.poll(() => page.evaluate(() => [...(window as any).__guess.renderer.selection])).toEqual([v1]);
  expect(await page.evaluate(() => (window as any).__guess.renderer.focused)).toBe(v1);
  await expect(page.locator("#status")).toContainText("1 selected");
  // Cmd/Ctrl-click extends, like Shift-click
  const [bx, by] = await nodePoint(page, "v2");
  await page.keyboard.down("ControlOrMeta");
  await page.mouse.click(bx, by);
  await page.keyboard.up("ControlOrMeta");
  await expect.poll(() => sel(page)).toBe(2);
  // the background clears
  const [ex, ey] = await emptyPoint(page);
  await page.mouse.click(ex, ey);
  await expect.poll(() => sel(page)).toBe(0);
  // a double-click on a node selects and focuses it (the second click does not undo the first)
  const [x, y] = await nodePoint(page, "v1");
  await page.mouse.dblclick(x, y);
  await expect.poll(() => sel(page)).toBe(1);
  expect(await page.evaluate(() => (window as any).__guess.renderer.focused)).toBe(v1);
  expect(errors).toEqual([]);
});

test("a slow drag moves a node; Esc mid-drag puts it back and keeps the selection", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "center(v1)");
  const [x, y] = await nodePoint(page, "v1");
  const before = await nodeXY(page, "v1");
  // 0.5 px per event: each step alone is below the threshold
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x, y + 30, { steps: 60 });
  await page.mouse.up();
  await expect.poll(async () => (await nodeXY(page, "v1"))[1]).toBeGreaterThan(before[1]);
  await run(page, "print(v1.y > " + before[1] + ")");
  await expect(page.locator(".cell").last()).toContainText("True");
  // Esc during a drag: back where it was, no move sent, the selection stays
  await run(page, "select([v2])");
  const start = await nodeXY(page, "v1");
  const [x2, y2] = await nodePoint(page, "v1");
  const cells = await page.locator(".cell").count();
  await page.mouse.move(x2, y2);
  await page.mouse.down();
  await page.mouse.move(x2 + 60, y2 + 40, { steps: 6 });
  expect((await nodeXY(page, "v1"))[0]).not.toBe(start[0]);
  await page.keyboard.press("Escape");
  await page.mouse.up();
  expect(await nodeXY(page, "v1")).toEqual(start);
  await page.waitForTimeout(300);
  expect(await page.locator(".cell").count()).toBe(cells);
  expect(await sel(page)).toBe(1);
  expect(errors).toEqual([]);
});

test("Shift-drag starting on a node draws a box instead of moving it", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "center()");
  await page.waitForTimeout(700);
  const [x, y] = await nodePoint(page, "v1");
  const before = await nodeXY(page, "v1");
  const box = (await page.locator("#graph canvas").boundingBox())!;
  await page.keyboard.down("Shift");
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width * 0.995, box.y + box.height * 0.995, { steps: 8 });
  await page.mouse.up();
  await page.keyboard.up("Shift");
  expect(await nodeXY(page, "v1")).toEqual(before);
  await expect.poll(() => sel(page)).toBeGreaterThan(1);
  expect(errors).toEqual([]);
});

test("the keyboard zooms, fits, pans, selects all and nudges the selection", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "center()");
  await page.waitForTimeout(700);
  const [ex, ey] = await emptyPoint(page);
  await page.mouse.click(ex, ey);                  // focus off the console
  const view = () => page.evaluate(() => (window as any).__guess.renderer.getView() as number[]);
  const v0 = await view();
  await page.keyboard.press("+");
  expect((await view())[2]).toBeGreaterThan(v0[2]);
  await page.keyboard.press("-");
  await page.keyboard.press("-");
  expect((await view())[2]).toBeLessThan(v0[2]);
  await page.keyboard.press("ArrowRight");
  const v1 = await view();
  await page.keyboard.press("ArrowRight");
  expect((await view())[0]).toBeGreaterThan(v1[0]);
  await page.keyboard.press("0");
  await expect.poll(async () => Math.abs((await view())[2] - v0[2]) / v0[2]).toBeLessThan(0.05);
  await page.keyboard.press("ControlOrMeta+a");
  const visible = await page.evaluate(() => [...(window as any).__guess.renderer.nodes.values()].filter((n: any) => n.v).length);
  await expect.poll(() => sel(page)).toBe(visible);
  await expect(page.locator("#status")).toContainText(`${visible} selected`);
  // Shift+arrow nudges the selected nodes, as one command
  await run(page, "select([v1, v2]); x1, x2 = v1.x, v2.x");
  await page.locator("#status").click();           // focus off the console
  const cells = await page.locator(".cell").count();
  await page.keyboard.press("Shift+ArrowRight");
  await expect(page.locator(".cell")).toHaveCount(cells + 1);
  await run(page, "print(v1.x > x1, v2.x > x2)");
  await expect(page.locator(".cell").last()).toContainText("True True");
  await run(page, "undo()");
  await run(page, "print(v1.x == x1, v2.x == x2)");
  await expect(page.locator(".cell").last()).toContainText("True True");
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("the Center toolbar button fits the graph in view again", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "center()");
  const view = () => page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    return r.tween ? null : r.getView().map((x: number) => Math.round(x * 100) / 100);
  });
  await expect.poll(view).not.toBeNull();
  const fitted = await view();
  const box = (await page.locator("#graph canvas").boundingBox())!;
  await page.mouse.move(box.x + box.width * 0.3, box.y + box.height * 0.3);
  await page.mouse.wheel(0, -600);                       // zoom in off-center
  await expect.poll(view).not.toEqual(fitted);
  await page.locator("#center-view").click();
  await expect.poll(view).toEqual(fitted);
  await expect(page.locator("#center-view .ticon")).toBeVisible();
  expect(errors).toEqual([]);
});

test("Cmd/Ctrl-drag carries a node, a selection or a console item into the input as code", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "center([v1, v2])");
  const editor = page.locator(".console-in .cm-content");
  const drag = async (x: number, y: number) => {
    const box = (await editor.boundingBox())!;
    await page.keyboard.down("ControlOrMeta");
    await page.mouse.move(x, y);
    await page.mouse.down();
    await page.mouse.move(x + 20, y + 20, { steps: 3 });
    await expect(page.locator(".carry-chip")).toBeVisible();
    await page.mouse.move(box.x + box.width - 10, box.y + box.height / 2, { steps: 5 });
    await expect(page.locator(".console-in")).toHaveClass(/drop-target/);
    await page.mouse.up();
    await page.keyboard.up("ControlOrMeta");
    await expect(page.locator(".carry-chip")).toHaveCount(0);
  };
  // a node: its name, at the drop point, with a space after the + before it
  await editor.click();
  await page.keyboard.type("x2 = 1 +");
  const [x, y] = await nodePoint(page, "v1");
  const before = await nodeXY(page, "v1");
  await drag(x, y);
  await expect(editor).toHaveText("x2 = 1 + v1");
  expect(await nodeXY(page, "v1")).toEqual(before);            // the node didn't move
  expect(await sel(page)).toBe(0);                              // and the release didn't select it
  // a node in a cell's output: its name
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.press("Backspace");
  await run(page, "dept == 'dept1'");
  const item = page.locator(".cell").last().locator('.cell-out [data-k="n"]').first();
  const name = (await item.innerText()).trim();
  const ib = (await item.boundingBox())!;
  await editor.click();
  await drag(ib.x + ib.width / 2, ib.y + ib.height / 2);
  await expect(editor).toHaveText(name);
  // a cell's code: the whole cell, or the part selected in it
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.press("Backspace");
  const code = page.locator(".cell").last().locator(".cell-code");
  const cb = (await code.boundingBox())!;
  await drag(cb.x + 10, cb.y + cb.height / 2);
  await expect(editor).toHaveText("dept == 'dept1'");
  // a legend row: its query
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.press("Backspace");
  await run(page, "dept >> color >> legend");
  const row = page.locator("#legends .live").first();
  await expect(row).toBeVisible();
  const rb = (await row.boundingBox())!;
  await editor.click();
  await drag(rb.x + rb.width / 2, rb.y + rb.height / 2);
  await expect(editor).toContainText("dept ==");
  // a near miss: the hint line under the code, or just above the box, still drops
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.press("Backspace");
  const inBox = (await page.locator(".console-in").boundingBox())!;
  for (const [hx, hy] of [[inBox.x + 60, inBox.y + inBox.height - 4], [inBox.x + 60, inBox.y - 10]]) {
    await page.keyboard.down("ControlOrMeta");
    await page.mouse.move(x, y);
    await page.mouse.down();
    await page.mouse.move(x + 20, y + 20, { steps: 3 });
    await page.mouse.move(hx, hy, { steps: 5 });
    await expect(page.locator(".console-in")).toHaveClass(/drop-target/);
    await page.mouse.up();
    await page.keyboard.up("ControlOrMeta");
  }
  await expect(editor).toHaveText("v1 v1");
  // Esc mid-drag cancels: nothing is inserted
  const text = await editor.innerText();
  await page.keyboard.down("ControlOrMeta");
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x + 30, y + 30, { steps: 3 });
  await page.keyboard.press("Escape");
  await expect(page.locator(".carry-chip")).toHaveCount(0);
  const box = (await editor.boundingBox())!;
  await page.mouse.move(box.x + 10, box.y + box.height / 2, { steps: 3 });
  await page.mouse.up();
  await page.keyboard.up("ControlOrMeta");
  await expect(editor).toHaveText(text);
  expect(errors).toEqual([]);
});
