import { expect, test } from "@playwright/test";
import { boot, run, type } from "./helpers";
import { fitRuntime } from "../src/progress";

const BUSY = "def busy(s):\n    import time\n    t0 = time.time()\n    while time.time() - t0 < s:\n        pass";
const ring = ".cell.running .cell-ring";

test("the fit predicts from earlier runs", () => {
  const pts: [number, number][] = [1000, 4000, 16000].map((s) => [s, 2e-5 * (s + 1) ** 1.5]);
  expect(fitRuntime(pts, 64000)! / (2e-5 * 64001 ** 1.5)).toBeCloseTo(1, 3);
  expect(fitRuntime([[1000, 2]], 2000)).toBeCloseTo(4, 2);        // one run: linear
  expect(fitRuntime([], 10)).toBeNull();
  const steep: [number, number][] = [[10, 0.01], [100, 100]];      // b clamped to 3
  expect(fitRuntime(steep, 1000)! / fitRuntime(steep, 100)!).toBeLessThan(1001);
});

test("a slow command shows a ring with its time; clicking it stops the command", async ({ page }) => {
  await boot(page);
  await run(page, BUSY);
  await type(page, "busy(60)");
  await page.keyboard.press("Shift+Enter");
  const r = page.locator(ring);
  await expect(r).toBeVisible();
  await expect(r).toHaveAttribute("title", /\d+ s so far · click to stop/);
  await expect(r.locator("svg[role=progressbar]")).toHaveAttribute("aria-busy", "true");
  await expect(page.locator(".cell.running .cell-menu.ringed")).toHaveCount(1);
  await r.click();
  await expect(page.locator(".cell.running")).toHaveCount(0, { timeout: 10_000 });
  await expect(page.locator(".cell-ring")).toHaveCount(0);
  await expect(page.locator(".console-out .error").last()).toContainText("Interrupted");
});

test("a layout fills the ring", async ({ page }) => {
  await boot(page);
  await type(page, "forceAtlas2Layout(iterations=20000)");
  await page.keyboard.press("Shift+Enter");
  const bar = page.locator(`${ring} svg[role=progressbar]`);
  await expect(bar).toHaveAttribute("aria-valuenow", /\d+/);
  const first = Number(await bar.getAttribute("aria-valuenow"));
  await expect.poll(async () => Number(await bar.getAttribute("aria-valuenow")), { timeout: 30_000 }).toBeGreaterThan(first);
  await expect(page.locator(ring)).toHaveAttribute("title", /forceAtlas2Layout: \d+ of 20000 iterations/);
  await page.locator(ring).click();
  await expect(page.locator(".cell.running")).toHaveCount(0, { timeout: 10_000 });
});

test("the ring follows the running line", async ({ page }) => {
  await boot(page);
  await run(page, BUSY);
  await type(page, "a = 1\nbusy(4)\nb = 2");
  await page.keyboard.press("Shift+Enter");
  const r = page.locator(ring);
  await expect(r).toBeVisible();
  const line2 = page.locator(".cell.running .cell-code .code-line").nth(1);
  await expect.poll(async () => {
    const [a, b] = [await r.boundingBox(), await line2.boundingBox()];
    return !!a && !!b && a.y >= b.y - 2 && a.y + a.height <= b.y + b.height + 2;
  }).toBe(true);
  await expect(page.locator(".cell.running")).toHaveCount(0, { timeout: 20_000 });
  await expect(page.locator(".cell-ring")).toHaveCount(0);
});
