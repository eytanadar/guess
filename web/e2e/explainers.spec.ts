import { expect, test } from "@playwright/test";
import { readdirSync, existsSync } from "node:fs";
import { join } from "node:path";

const DIR = join(process.cwd(), "public", "explainers", "networks");
const NAMES = readdirSync(DIR).filter((d) => existsSync(join(DIR, d, "main.gy"))).sort();

for (const name of NAMES) {
  test(`explainer ${name} opens without errors`, async ({ page }) => {
    const errors: string[] = [];
    page.on("pageerror", (e) => errors.push(e.message));
    await page.goto(`/app/?app=explainers/networks/${name}/manifest.json`);
    await page.waitForFunction(() => (window as any).__guess?.renderer?.nodes?.size > 0, null, { timeout: 90000 });
    await expect(page.locator("#dock-right .w-markdown").first()).toBeVisible({ timeout: 30000 });
    await page.waitForTimeout(1500);
    await expect(page.locator(".console-out .error")).toHaveCount(0);
    if (process.env.SHOT) await page.screenshot({ path: `${process.env.SHOT}/${name}.png` });
    expect(errors).toEqual([]);
  });
}

test("the explainers index links every built explainer", async ({ page }) => {
  await page.goto("/explainers/networks/index.html");
  const links = page.locator("#list a", { hasText: "Open" });  // #list: not the nav's "Open GUESS"
  await expect(links).toHaveCount(NAMES.length);
  const href = await links.first().getAttribute("href");
  expect(href).toContain("?app=explainers/networks/");
});

// scrollytelling versions (<id>-story): scrolling a step to the middle makes it current and changes the graph
const STORIES = readdirSync(DIR).filter((d) => existsSync(join(DIR, d, "story.gy"))).sort();
for (const name of STORIES) {
  test(`story ${name}: scrolling through the steps drives the graph`, async ({ page }) => {
    const errors: string[] = [];
    page.on("pageerror", (e) => errors.push(e.message));
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto(`/app/?app=explainers/networks/${name}/manifest.json`);
    await page.waitForFunction(() => (window as any).__guess?.renderer?.nodes?.size > 0, null, { timeout: 90000 });
    const steps = page.locator("#dock-right .w-step");
    await expect(steps.first()).toBeVisible({ timeout: 30000 });
    const n = await steps.count();
    expect(n).toBeGreaterThanOrEqual(5);
    const status = () => page.locator(".app-statusbar").innerText();
    const seen: string[] = [];
    for (let i = 0; i < n; i++) {
      await steps.nth(i).evaluate((el) => el.scrollIntoView({ block: "center" }));
      await expect(steps.nth(i)).toHaveClass(/current/);
      await page.waitForTimeout(2500);                       // the step's animation
      seen.push(await status());
      if (process.env.SHOT) await page.screenshot({ path: `${process.env.SHOT}/${name}-${i}.png` });
    }
    expect(new Set(seen).size).toBeGreaterThan(2);           // the graph changed along the way (its status line)
    await expect(page.locator(".console-out .error")).toHaveCount(0);
    expect(errors).toEqual([]);
  });
}
