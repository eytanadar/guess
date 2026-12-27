import { expect, test } from "@playwright/test";
import { boot, run } from "./helpers";


test("repeated lines collapse to one with a count; Copy output copies them all", async ({ page, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await boot(page);
  await run(page, 'for k in range(50):\n    print("same line")');
  const box = page.locator(".cell").last().locator(".out-run");
  await expect(box).toHaveCount(1);
  await expect(box.locator(".run-toggle")).toHaveText("×50");
  await expect(box.locator(".run-more")).toBeHidden();
  await box.locator(".run-toggle").click();
  await expect(box.locator(".run-more .stdout")).toHaveCount(49);
  await expect(box.locator(".run-more")).toBeVisible();
  await page.locator(".cell").last().locator(".cell-more").hover();
  await page.locator(".cell").last().locator(".cell-actions button", { hasText: "Copy output" }).click();
  const copied = await page.evaluate(() => navigator.clipboard.readText());
  expect(copied.split("\n").filter((l) => l === "same line")).toHaveLength(50);
});

test("lines that differ in their numbers collapse; another kind of line ends the run", async ({ page }) => {
  await boot(page);
  await run(page, 'for k in range(20):\n    print("step", k)\nprint("warning: odd")\nfor n in [v1, v2, v3, v4, v5, v6]:\n    print("node", n)\nfor k in range(3):\n    print("few", k)');
  const runs = page.locator(".cell").last().locator(".out-run");
  await expect(runs).toHaveCount(2);                                  // three "few" lines stay as they are
  await expect(runs.nth(0).locator(".run-toggle")).toHaveText("… 19 similar lines");
  await expect(page.locator(".cell").last().locator(".cell-out")).toContainText("warning: odd");
  await expect(runs.nth(0)).not.toContainText("warning");
  // linked nodes stay linked, collapsed and expanded
  const nodes = runs.nth(1);
  await expect(nodes.locator(".run-toggle")).toHaveText("… 5 similar lines");
  await expect(nodes.locator(".obj.node").first()).toBeVisible();
  await nodes.locator(".run-toggle").click();
  await nodes.locator(".run-more .obj.node").last().hover();
  await expect(page.locator("#tip")).toContainText("v6");
});

test("output of a cell of several lines is labelled with its line, and hovering links them", async ({ page }) => {
  await boot(page);
  await run(page, 'print("a")\nv = 1\nprint("b")');
  const o = page.locator(".cell").last().locator(".cell-out");
  await expect(o).toHaveClass(/labelled/);
  await expect(o.locator(".at-start")).toHaveCount(2);
  await expect(o.locator(".at-start").nth(1)).toHaveAttribute("data-at", "3");
  await o.locator("[data-at='3']").hover();
  const lines = page.locator(".cell").last().locator(".cell-code .code-line");
  await expect(lines.nth(2)).toHaveClass(/line-hot/);
  await expect(lines.nth(0)).not.toHaveClass(/line-hot/);
  await lines.nth(0).hover();
  await expect(o.locator("[data-at='1']")).toHaveClass(/line-hot/);
  // the number itself (left of the gutter rule) links too, and its line gets a dot
  const label = await o.locator("[data-at='3']").evaluate((b) => {
    const r = b.closest(".cell-out")!.getBoundingClientRect(), t = b.getBoundingClientRect();
    return { x: r.left + 8, y: t.top + t.height / 2 };
  });
  await page.mouse.move(label.x, label.y);
  await expect(lines.nth(2)).toHaveClass(/line-hot/);
  expect(await lines.nth(2).evaluate((l) => getComputedStyle(l, "::before").width)).toBe("5px");
  await page.locator(".cell").last().screenshot({ path: test.info().outputPath("dot.png") });
  // one line prints, or one line of code: no labels
  await run(page, 'v = 1\nprint("b")');
  await expect(page.locator(".cell").last().locator(".cell-out")).not.toHaveClass(/labelled/);
  await run(page, 'print("a"); print("b")');
  await expect(page.locator(".cell").last().locator(".cell-out")).not.toHaveClass(/labelled/);
});
