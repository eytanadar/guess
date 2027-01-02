import { expect, test, type Page } from "@playwright/test";
import { boot, input, lastError, run, type } from "./helpers";

async function edgeCount(page: Page) {
  await run(page, 'print("edges:", len(g.edges))');
  const text = await page.locator(".cell").last().textContent();
  return Number(/edges: (\d+)/.exec(text ?? "")?.[1]);
}

test("hovering the edge-editing operators in executed code never runs them", async ({ page }) => {
  await boot(page);
  await run(page, "added = v1 <+> v2\ngone = v1 </> v3\nv1 +> v2; v1 <+ v2; v1 /> v2; v1 </ v2");
  expect(await lastError(page)).toBeNull();
  const n = await edgeCount(page);
  const code = page.locator(".cell", { hasText: "added = v1" }).locator(".cell-code");
  const spans = code.locator("[data-from]");
  expect(await code.locator(".edge-op").count()).toBe(6);
  for (let i = 0; i < await spans.count(); i++) {
    await spans.nth(i).hover();
    await page.waitForTimeout(60);       // each hover asks Python to peek
  }
  await page.mouse.move(5, 5);
  await page.waitForTimeout(300);
  expect(await edgeCount(page)).toBe(n);
});

test("edge operators are drawn as arrows while ligatures are on; the text stays as typed", async ({ page }) => {
  await boot(page);
  await run(page, "e = v1 <+> v2");
  const op = page.locator(".cell-code").last().locator(".edge-op");
  await expect(op).toHaveText("<+>");
  await expect(op).toHaveAttribute("data-g", "\u2946\u2945");
  await type(page, "x = v1 </> v2");
  await expect(page.locator(".console-in .edge-op")).toHaveAttribute("data-g", "\u21AE");
  // the operator is one unit for Backspace
  await type(page, "v1 <+>");
  await page.keyboard.press("End");
  await page.keyboard.press("Backspace");
  await expect(page.locator(input)).toHaveText(/^v1\s?$/);
});

test("with ligatures off the edge operators stay plain text", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("guess.ligatures", "0"));
  await boot(page);
  await type(page, "x = v1 </> v2");
  await expect(page.locator(".console-in .cm-content")).toContainText("</>");
  await expect(page.locator(".console-in .edge-op")).toHaveCount(0);
});

test("set and pipe operators get glyphs too: & ∩, | ∪, ~ ¬, >> ↦, >/> ⇸ (not &=, |=, >>=)", async ({ page }) => {
  await boot(page);
  await run(page, "a_ = (dept == 'dept1') & (freq > 0) | ~(dept == 'dept2')\ndept >> color\ndept >/> color\nk_ = 1\nk_ |= 2");
  const glyphs = await page.locator(".cell-code").last().locator(".edge-op").evaluateAll((els) => els.map((e) => [e.textContent, (e as HTMLElement).dataset.g]));
  expect(glyphs).toEqual([["&", "\u2229"], ["|", "\u222A"], ["~", "\u00AC"], [">>", "\u21A6"], [">/>", "\u21F8"]]);
  await page.locator(".cell-code").last().screenshot({ path: test.info().outputPath("glyphs.png") });
});

test("the pipe's menu switches between showing a field (>>) and resetting it (>/>)", async ({ page }) => {
  await boot(page);
  await run(page, "dept >> color");
  const code = () => page.locator(".cell-code").last();
  const pop = page.locator(".live-pop");
  await code().locator(".live-val", { hasText: ">>" }).click();
  await expect(pop.getByRole("option")).toHaveText([">>", ">/>"]);
  await pop.getByRole("option", { name: ">/>", exact: true }).click();
  await expect(code()).toHaveText("dept >/> color");
  await code().locator(".live-val", { hasText: ">/>" }).click();
  await expect(pop.getByRole("option")).toHaveText([">>", ">/>"]);     // not == and !=
  expect(await lastError(page)).toBeNull();
});
