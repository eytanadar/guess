import { expect, test, type Page } from "@playwright/test";

// scrolling stories: progress marker, #step= deep links, next/previous keys, reduced motion
const APP = "/app/?app=explainers/networks/ch11-giant-component-story/manifest.json";

async function open(page: Page, hash = "") {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto(APP + hash);
  await page.waitForFunction(() => (window as any).__guess?.renderer?.nodes?.size > 0, null, { timeout: 90000 });
  await expect(page.locator("#dock-right .w-step").first()).toBeVisible({ timeout: 30000 });
  return errors;
}

const step = (page: Page, title: string) => page.locator(`#dock-right .w-step[data-title="${title}"]`);

test("a #step= link opens at that step; keys move between steps and the URL follows", async ({ page }) => {
  const errors = await open(page, "#step=most");
  const n = await page.locator("#dock-right .w-step").count();
  await expect(step(page, "most")).toHaveClass(/current/);
  await expect(step(page, "most")).toHaveAttribute("aria-current", "step");
  await expect(page.locator(".w-story-bar [role=status]")).toHaveText(`Step 6 of ${n}`);
  await expect(page.locator(".w-story-keys")).toBeVisible();
  await expect(page.locator("#dock-right input[type=range]").first()).toHaveValue("3", { timeout: 20000 });  // its onEnter ran

  await page.locator(".w-story").focus();
  await page.keyboard.press("j");
  await expect(step(page, "why")).toHaveClass(/current/);
  await expect(step(page, "most")).not.toHaveAttribute("aria-current", "step");
  await expect.poll(() => page.evaluate(() => location.hash)).toBe("#step=why");
  await page.keyboard.press("ArrowUp");
  await page.keyboard.press("ArrowUp");
  await expect(step(page, "giant")).toHaveClass(/current/);
  await expect.poll(() => page.evaluate(() => location.hash)).toBe("#step=giant");
  expect(await page.evaluate(() => history.length)).toBeLessThanOrEqual(2);   // replaceState, not one entry per step

  // keys typed into the story's slider are the slider's, not the story's
  await step(page, "yours").evaluate((el) => el.scrollIntoView({ block: "center" }));
  await expect(step(page, "yours")).toHaveClass(/current/);
  await page.locator("#dock-right input[type=range]").first().focus();
  await page.keyboard.press("k");
  await expect(step(page, "yours")).toHaveClass(/current/);
  expect(errors).toEqual([]);
});

test("with reduced motion a step's glide jumps straight to its end", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  // count timer ticks sent to Python: a paced glide from c = 0 to 3 takes 60 of them
  await page.addInitScript(() => {
    const post = Worker.prototype.postMessage;
    (window as any).__fires = 0;
    Worker.prototype.postMessage = function (this: Worker, m: any, ...rest: any[]) {
      if (m?.type === "event" && m.name === "fire") (window as any).__fires++;
      return (post as any).call(this, m, ...rest);
    };
  });
  const errors = await open(page);
  await page.waitForTimeout(1000);
  const before = await page.evaluate(() => (window as any).__fires);
  await step(page, "most").evaluate((el) => el.scrollIntoView({ block: "center" }));
  await expect(step(page, "most")).toHaveClass(/current/);
  await expect(page.locator("#dock-right input[type=range]").first()).toHaveValue("3", { timeout: 20000 });
  expect(await page.evaluate(() => (window as any).__fires) - before).toBeLessThan(5);
  await expect(page.locator(".console-out .error")).toHaveCount(0);
  expect(errors).toEqual([]);
});
