import { expect, test } from "@playwright/test";
import { boot, lastError, run } from "./helpers";

/** Python's x, y of a node, read back through the console. */
async function pyXY(page: import("@playwright/test").Page, name: string) {
  await run(page, `print("XY", ${name}.x, ${name}.y)`);
  const m = (await page.locator(".cell").last().innerText()).match(/XY (\S+) (\S+)/)!;
  return [Number(m[1]), Number(m[2])];
}

test("fisheye lens distorts the display only, and hit tests follow it", async ({ page }) => {
  await boot(page);
  // a visible node near the middle of the view, and its true centre on screen
  const pick = await page.waitForFunction(() => {
    const r = (window as any).__guess.renderer;
    if (r.tween) return null;
    const c = r.app.canvas.getBoundingClientRect();
    let best: any = null;
    for (const n of r.nodes.values()) {
      if (!n.v) continue;
      const s = r.toScreen(n.x + n.w / 2, n.y + n.h / 2);
      const d = Math.hypot(s.sx - c.width / 2, s.sy - c.height / 2);
      if (!best || d < best.d) best = { d, id: n.i, name: n.name, x: n.x, y: n.y, sx: s.sx, sy: s.sy, left: c.left, top: c.top };
    }
    return best;
  });
  const p = (await pick.jsonValue()) as any;
  const before = await pyXY(page, p.name);

  await run(page, "fisheyeLens(distortion=3, radius=250)");
  expect(await lastError(page)).toBeNull();
  const fx = p.sx + 14, fy = p.sy + 9;             // the focus, just beside the node
  await page.mouse.move(p.left + fx - 40, p.top + fy - 40);
  await page.mouse.move(p.left + fx, p.top + fy, { steps: 4 });
  const shown = (await (await page.waitForFunction(({ id, fx, fy, d0 }) => {
    const r = (window as any).__guess.renderer;
    const n = r.nodes.get(id);
    const s = r.toScreen(n.x + n.w / 2, n.y + n.h / 2);
    return Math.hypot(s.sx - fx, s.sy - fy) > 1.8 * d0 ? [s.sx, s.sy] : null;
  }, { id: p.id, fx, fy, d0: Math.hypot(14, 9) })).jsonValue()) as number[];

  // display only: Python's x and y, and the lens's record of the true box, are unchanged
  expect(await pyXY(page, p.name)).toEqual(before);
  const tb = await page.evaluate((id) => (window as any).__guess.fisheye.trueBox(id), p.id);
  expect(tb[0]).toBeCloseTo(p.x, 6);
  expect(tb[1]).toBeCloseTo(p.y, 6);
  // the node is hit where it is drawn, not where it really is
  const hit = await page.evaluate(([sx, sy]) => (window as any).__guess.renderer.hitTest(sx, sy), shown);
  expect(hit).toEqual({ kind: "n", id: p.id });

  // with the pointer over its true position the node is drawn there (the focus doesn't move);
  // dragging it 30px on screen moves it less than that for real (it's magnified here)
  await page.mouse.move(p.left + p.sx, p.top + p.sy, { steps: 4 });
  await page.waitForFunction(({ id, sx, sy }) => {
    const r = (window as any).__guess.renderer;
    const n = r.nodes.get(id);
    const s = r.toScreen(n.x + n.w / 2, n.y + n.h / 2);
    return Math.hypot(s.sx - sx, s.sy - sy) < 0.5;
  }, { id: p.id, sx: p.sx, sy: p.sy });
  await page.mouse.down();
  await page.mouse.move(p.left + p.sx + 30, p.top + p.sy, { steps: 5 });
  await page.mouse.up();
  // the move runs as a hidden cell
  await expect.poll(async () => (await pyXY(page, p.name))[0]).not.toBe(before[0]);
  const after = await pyXY(page, p.name);
  const scale = await page.evaluate(() => (window as any).__guess.renderer.scale);
  const moved = Math.hypot(after[0] - before[0], after[1] - before[1]) * scale;
  expect(moved).toBeGreaterThan(1);
  expect(moved).toBeLessThan(30);

  // off: the display goes back to the true positions
  await run(page, "fisheyeLens(false)");
  await page.waitForFunction(({ id, x, y }) => {
    const n = (window as any).__guess.renderer.nodes.get(id);
    return Math.abs(n.x - x) < 1e-6 && Math.abs(n.y - y) < 1e-6;
  }, { id: p.id, x: after[0], y: after[1] });
});

test("the toolbar's Fisheye button turns the lens on and off, in step with the View menu", async ({ page }) => {
  await boot(page);
  const btn = page.locator("#fisheye-tool");
  await expect(btn.locator("svg.ticon")).toBeVisible();
  await btn.click();
  await expect(btn).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator("#fisheye")).toHaveAttribute("aria-pressed", "true");
  expect(await page.evaluate(() => (window as any).__guess.fisheye.isActive())).toBe(true);
  await expect(page.locator(".cell").last()).toContainText("fisheyeLens(true)");
  await page.locator("header.toolbar").screenshot({ path: "/private/tmp/claude-503/-Users-eadar-Documents-GitHub-guess/8a5cf0a4-a09f-45c1-a19f-da4afdadc839/scratchpad/toolbar.png" });
  await btn.click();
  await expect(btn).toHaveAttribute("aria-pressed", "false");
  expect(await page.evaluate(() => (window as any).__guess.fisheye.isActive())).toBe(false);
});
