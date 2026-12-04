import { expect, test } from "@playwright/test";
import { boot, lastError } from "./helpers";

test("neighbourhood tool fades all but the k-hop neighbourhood of the hovered node", async ({ page }) => {
  await boot(page);
  // a visible node with neighbours, near the middle of the view, and its BFS neighbourhoods for k = 1, 2
  const pick = await page.waitForFunction(() => {
    const r = (window as any).__guess.renderer;
    if (r.tween) return null;
    const c = r.app.canvas.getBoundingClientRect();
    const adj = new Map<number, number[]>();
    for (const e of r.edges.values()) {
      if (!e.v) continue;
      for (const [a, b] of [[e.s, e.t], [e.t, e.s]]) (adj.get(a) ?? adj.set(a, []).get(a)!).push(b);
    }
    const hood = (id: number, k: number) => {
      const seen = new Set([id]);
      let ring = [id];
      for (let d = 0; d < k; d++) ring = ring.flatMap((v) => (adj.get(v) ?? []).filter((w) => r.nodes.get(w)?.v && !seen.has(w) && seen.add(w)));
      return seen.size;
    };
    let best: any = null;
    for (const n of r.nodes.values()) {
      if (!n.v || !adj.get(n.i)?.length) continue;
      const s = r.toScreen(n.x + n.w / 2, n.y + n.h / 2);
      const d = Math.hypot(s.sx - c.width / 2, s.sy - c.height / 2);
      if (!best || d < best.d) best = { d, id: n.i, x: c.left + s.sx, y: c.top + s.sy, k1: hood(n.i, 1), k2: hood(n.i, 2) };
    }
    return best;
  });
  const p = (await pick.jsonValue()) as any;
  const focus = () => page.evaluate(() => {
    const f = (window as any).__guess.renderer.focus;
    return f ? { id: f.id, n: f.nodes.size } : null;
  });

  const btn = page.locator('button[data-tool="hood"]');
  await btn.click();
  await expect(btn).toHaveAttribute("aria-pressed", "true");
  await page.mouse.move(p.x - 30, p.y - 30);
  await page.mouse.move(p.x, p.y, { steps: 4 });
  await expect.poll(focus).toEqual({ id: p.id, n: p.k1 });
  await expect(page.locator("#status")).toContainText("k = 1");

  // + widens it to two hops; - narrows it back (k stays within 1–4)
  await page.keyboard.press("+");
  await expect.poll(focus).toEqual({ id: p.id, n: p.k2 });
  await expect(page.locator("#status")).toContainText("k = 2");
  await page.keyboard.press("-");
  await page.keyboard.press("-");
  await expect.poll(focus).toEqual({ id: p.id, n: p.k1 });

  // clicking selects the neighbourhood through the console
  await page.mouse.click(p.x, p.y);
  await expect(page.locator(".cell").last()).toContainText("egoNetwork(");
  await expect(page.locator(".cell").last()).not.toHaveClass(/running/);
  expect(await lastError(page)).toBeNull();
  await expect.poll(() => page.evaluate(() => (window as any).__guess.renderer.selection.size)).toBe(p.k1);

  // off the nodes the view comes back; the button turns the tool off again
  await page.mouse.move(5, 5);
  await expect.poll(focus).toBeNull();
  await btn.click();
  await expect(btn).toHaveAttribute("aria-pressed", "false");
});
