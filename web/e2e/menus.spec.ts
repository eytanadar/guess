import { expect, test } from "@playwright/test";
import { boot, input, menu, nodePoint, type } from "./helpers";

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
  const items = m.locator(":scope > button");
  await expect(items.first()).toHaveAttribute("role", "menuitem");
  await expect(items.first()).toBeFocused();                // the first command, not a colour swatch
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
  await expect(pop.locator(".menu-sub-title", { hasText: "Theme" })).toBeFocused();   // View's last item
  await page.keyboard.press("Home");
  await expect(pop.locator("#center")).toBeFocused();
  await expect(pop.locator(":scope > #fisheye")).toHaveAttribute("aria-checked", "false");   // top level of View now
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
