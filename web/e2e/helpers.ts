import { expect, type Page } from "@playwright/test";

export const input = ".console-in .cm-content";

/** Open the app and wait for the sample graph (or ?load target) to finish loading. */
export async function boot(page: Page, path = "/app/") {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto(path);
  await expect(page.locator(".console-out")).toContainText(/loaded/, { timeout: 90_000 });
  return errors;
}

/** Put code in the working cell. */
export async function type(page: Page, code: string) {
  if (await page.locator("body.console-collapsed").count()) {   // Edit mode collapses the console
    await page.locator("#console-expand").click();
    await page.waitForTimeout(400);   // the canvas widens and the view settles
  }
  await page.locator(input).click();
  await page.keyboard.press("ControlOrMeta+a");
  await page.locator(input).fill(code);
}

/** Run code as a cell (Shift+Enter) and wait for it to finish. */
export async function run(page: Page, code: string) {
  // a failed cell isn't kept (its error waits, unnumbered, until the next run), so count by data-seq
  const cells = page.locator(".cell");
  const seq = () => page.evaluate(() => Number([...document.querySelectorAll<HTMLElement>(".cell")].pop()?.dataset.seq ?? 0));
  const before = await seq();
  await type(page, code);
  await page.keyboard.press("Shift+Enter");
  await expect.poll(seq).toBeGreaterThan(before);
  await expect(cells.last()).not.toHaveClass(/running/);
}

export async function lastError(page: Page) {
  const errs = page.locator(".console-out .error");
  return (await errs.count()) ? errs.last().textContent() : null;
}

/** Choose a menu item: menu(page, "View", "#curved") or menu(page, "Edit", "Undo"). */
export async function menu(page: Page, title: string, item: string) {
  await page.locator(".menu-title", { hasText: title }).click();
  const pop = page.locator(".menu-root", { has: page.locator(".menu-title", { hasText: title }) }).locator(".menu-pop").first();
  const target = (item.startsWith("#") || item.startsWith("[") ? pop.locator(item) : pop.locator('[role^="menuitem"]', { hasText: item })).first();
  // an item in a submenu: open each submenu around it first, outermost first (hover its title)
  const titles = await target.evaluate((el) => {
    const out: string[] = [];
    for (let sub = el.closest(".menu-sub"); sub; sub = sub.parentElement?.closest(".menu-sub") ?? null) {
      out.unshift(sub.querySelector(".menu-sub-title")?.textContent ?? "");
    }
    return out;
  });
  for (const t of titles) await pop.locator(".menu-sub-title", { hasText: t }).first().hover();
  await target.click();
}

/** Click an item of the open right-click menu, opening its submenu first if it is in one. */
export async function ctxItem(page: Page, item: string | RegExp) {
  const target = page.locator("#menu button", { hasText: item }).first();
  const sub = await target.evaluate((el) => el.closest(".ctx-sub")?.querySelector(".ctx-sub-title")?.textContent ?? null);
  if (sub) await page.locator("#menu .ctx-sub-title", { hasText: sub }).first().hover();
  await target.click();
}

/** Click a node by name: waits for the camera to settle, then clicks a point
 *  inside the node that the renderer's own hit test gives to that node (so a
 *  bigger neighbor drawn on top can't steal the click). */
export async function clickNode(page: Page, name: string) {
  const [x, y] = await nodePoint(page, name);
  await page.mouse.click(x, y);
}

/** A point on the page inside a node that the renderer's hit test gives to it. */
export async function nodePoint(page: Page, name: string): Promise<number[]> {
  const at = await page.waitForFunction((name) => {
    const g = (window as any).__guess;
    const r = g.renderer;
    if (r.tween) return null;                       // still moving
    const n = [...r.nodes.values()].find((m: any) => m.name === name && m.v);
    if (!n) return null;
    const c = r.app.canvas.getBoundingClientRect();
    const v = r.getView();
    const s = v[2];
    for (const fy of [0.5, 0.35, 0.65, 0.2, 0.8]) {
      for (const fx of [0.5, 0.35, 0.65, 0.2, 0.8]) {
        const sx = c.width / 2 + (n.x + n.w * fx - v[0]) * s, sy = c.height / 2 + (n.y + n.h * fy - v[1]) * s;
        const hit = r.hitTest(sx, sy);
        if (hit?.kind === "n" && hit.id === n.i && sx > 0 && sy > 0 && sx < c.width && sy < c.height) return [c.left + sx, c.top + sy];
      }
    }
    return null;
  }, name, { timeout: 15000 });
  return (await at.jsonValue()) as number[];
}

/** Change one option in Edit → Settings and save: a checkbox (true/false) or a select's value. */
export async function setting(page: Page, label: string, value: boolean | string) {
  await page.locator("#open-settings").evaluate((b: HTMLElement) => b.click());
  const dlg = page.locator(".settings-dialog");
  const item = dlg.locator(".settings-item", { has: page.locator(".settings-name", { hasText: label }) }).first();
  if (typeof value === "boolean") await item.locator("input[type=checkbox]").setChecked(value);
  else await item.locator("select").selectOption(value);
  await dlg.getByRole("button", { name: "Save" }).click();
  await dlg.waitFor({ state: "detached" });
}
