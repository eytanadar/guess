import { readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";
import { boot, lastError, run } from "./helpers";

// Semantic zoom (docs/archive/SEMANTIC_ZOOM_PLAN.md): what is drawn changes with the zoom, never the graph.

/** Zoom to z (relative to the whole graph fitted) around graph point (cx, cy), or the middle. */
async function zoomTo(page: import("@playwright/test").Page, z: number, at?: [number, number]) {
  await page.evaluate(([z, at]) => {
    const r = (window as any).__guess.renderer;
    const home = r.scale / r.zoomLevel();
    const [cx, cy] = at ?? r.getView();
    r.setView([cx, cy, home * z], 0);
  }, [z, at ?? null] as const);
  // two frames: the first decides what opens, the second draws it; then any opening or closing ends
  await page.evaluate(() => new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(ok))));
  await page.waitForTimeout(500);
}

const shownIds = (page: import("@playwright/test").Page) => page.evaluate(() => {
  const r = (window as any).__guess.renderer;
  return [...r.nodes.values()].filter((n: any) => r.shown(n)).map((n: any) => n.name).sort();
});

test("labelzoom and minzoom: labels and nodes appear as you zoom in", async ({ page }) => {
  await boot(page);
  await run(page, "g.nodes.labelvisible = true\ng.nodes.labelzoom = 3\n(degree > 8).labelzoom = 0\n(degree < 3).minzoom = 2\ncenter()");
  expect(await lastError(page)).toBeNull();
  await page.evaluate(() => (window as any).__guess.renderer.settled());
  const labels = () => page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    return [...r.labelPool.entries()].filter(([k, t]: any) => k[0] === "n" && t.visible).length;
  });
  const hubs = await page.evaluate(() => [...(window as any).__guess.renderer.nodes.values()].length);
  await zoomTo(page, 1);
  const far = await labels();
  const farNodes = (await shownIds(page)).length;
  await zoomTo(page, 4);
  const near = await labels();
  const nearNodes = (await shownIds(page)).length;
  expect(far).toBeGreaterThan(0);                 // the hubs, labeled always
  expect(near).toBeGreaterThan(far);
  expect(farNodes).toBeLessThan(hubs);           // low-degree nodes wait for zoom 2
  expect(nearNodes).toBe(hubs);
  // the status bar shows the zoom while rules are on
  await expect(page.locator("#zoom-status")).toHaveText(/zoom 4\.0×/);
});

test("zoomGroups: groups far away, members up close, and only near where you zoom", async ({ page }) => {
  await boot(page);
  await run(page, "zoomGroups(dept)\ncenter()");
  expect(await lastError(page)).toBeNull();
  await page.evaluate(() => (window as any).__guess.renderer.settled());
  await zoomTo(page, 1);
  const state = () => page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    return {
      groups: [...r.zn.values()].filter((n: any) => n.v).map((n: any) => n.name).sort(),
      shown: [...r.nodes.values()].filter((n: any) => r.shown(n)).length,
      edges: r.ze.size,
    };
  });
  const far = await state();
  expect(far.groups.length).toBeGreaterThan(2);
  expect(far.edges).toBeGreaterThan(0);          // links between the groups
  // zoom in on one group: it opens, the others (off screen) stay closed
  const [k, cx, cy] = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const n: any = [...r.zn.values()][0];
    return [-1 - n.i, n.x + n.w / 2, n.y + n.h / 2];
  });
  const s = await page.evaluate((k) => (window as any).__guess.renderer.openScale(k), k);
  await page.evaluate(([cx, cy, s]) => (window as any).__guess.renderer.setView([cx, cy, s * 1.5], 0), [cx, cy, s] as const);
  await page.evaluate(() => new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(ok))));
  await page.waitForTimeout(500);
  const near = await state();
  expect(near.groups.length).toBeLessThan(far.groups.length);
  expect(near.groups.length).toBeGreaterThan(0);
  expect(near.shown).toBeGreaterThan(far.shown);
  // the graph itself is untouched
  await run(page, "len(g.nodes)");
  expect(await lastError(page)).toBeNull();
});

test("zoomGroups: clicking a group zooms in until it opens; centering on a member opens its group", async ({ page }) => {
  await boot(page);
  await run(page, "zoomGroups(dept)\ncenter()");
  await page.evaluate(() => (window as any).__guess.renderer.settled());
  await zoomTo(page, 1);
  const pt = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const n: any = [...r.zn.values()].find((x: any) => x.v);
    const p = r.toScreen(n.x + n.w / 2, n.y + n.h / 2);
    const box = r.app.canvas.getBoundingClientRect();
    return { x: box.left + p.sx, y: box.top + p.sy, name: n.name };
  });
  await page.mouse.move(pt.x, pt.y);
  await expect(page.locator(".tip-title").first()).toHaveText(pt.name);
  await page.mouse.click(pt.x, pt.y);
  await page.evaluate(() => (window as any).__guess.renderer.settled());
  await page.evaluate(() => new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(ok))));
  await page.waitForTimeout(500);
  const open = await page.evaluate((name) => [...(window as any).__guess.renderer.zn.values()].some((n: any) => n.name === name && n.v), pt.name);
  expect(open).toBe(false);
  // zoomTo / center on a node: close enough to see it, not its group
  await zoomTo(page, 1);
  await run(page, "center(v1)");
  await page.evaluate(() => (window as any).__guess.renderer.settled());
  await page.evaluate(() => new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(ok))));
  expect(await shownIds(page)).toContain("v1");
});

test("zoomGroups: nested levels, pies, the SVG export, and off again", async ({ page }) => {
  await boot(page);
  await run(page, 'zoomGroups(louvainLevels(), show="pie", by=dept)\ncenter()');
  expect(await lastError(page)).toBeNull();
  await page.evaluate(() => (window as any).__guess.renderer.settled());
  await zoomTo(page, 1);
  const info = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const gs = r.zgTree.zg.groups;
    return { pies: gs.every((g: any) => g.gl?.m?.length), svg: r.exportSVG() };
  });
  expect(info.pies).toBe(true);
  expect(info.svg).toContain("louvain_level");
  await run(page, "zoomGroups(None)");
  await page.evaluate(() => new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(ok))));
  const after = await page.evaluate(() => (window as any).__guess.renderer.zn.size);
  expect(after).toBe(0);
  expect((await shownIds(page)).length).toBeGreaterThan(20);
});

test("exportHTML: the page applies labelzoom and minzoom as you zoom it", async ({ page, context }) => {
  await boot(page);
  const got = new Promise<string>((done) => page.on("download", async (d) => done(readFileSync((await d.path())!, "utf8"))));
  await run(page, "g.nodes.labelvisible = true\ng.nodes.labelzoom = 3\n(degree < 3).minzoom = 2\nexportHTML('z.html')");
  const html = await got;
  const p = await context.newPage();
  const errors: string[] = [];
  p.on("pageerror", (e) => errors.push(e.message));
  await p.setContent(html);
  const el = p.locator("guess-graph");
  const data = await p.evaluate(() => (document.querySelector("guess-graph") as any).data.nodes);
  expect(data.every((n: any) => n.lz === 3)).toBe(true);
  expect(data.some((n: any) => n.zn === 2)).toBe(true);
  await expect.poll(() => el.evaluate((e: any) => e.zoom)).toBeCloseTo(1, 1);
  const box = (await el.boundingBox())!;
  await p.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
  for (let i = 0; i < 12; i++) await p.mouse.wheel(0, -200);
  await expect.poll(() => el.evaluate((e: any) => e.zoom)).toBeGreaterThan(2);
  expect(errors).toEqual([]);
});

test('zoomGroups(show="hull"): closed groups are their shapes, open ones a faint shape behind the members', async ({ page }) => {
  await boot(page);
  await run(page, 'zoomGroups(dept, show="hull")\ncenter()');
  expect(await lastError(page)).toBeNull();
  await page.evaluate(() => (window as any).__guess.renderer.settled());
  await zoomTo(page, 1);
  await page.waitForTimeout(500);                      // any opening animation ends
  const hulls = () => page.evaluate(() => (window as any).__guess.renderer.groupHulls().map((h: any) => ({ i: h.i, a: h.a })));
  const far = await hulls();
  expect(far.length).toBeGreaterThan(2);
  expect(far.every((h: any) => h.a > 0.3)).toBe(true);
  // zoom into one group: its shape stays, faint
  const [k, cx, cy, s] = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const n: any = [...r.zn.values()][0];
    const k = -1 - n.i;
    return [k, n.x + n.w / 2, n.y + n.h / 2, r.openScale(k)];
  });
  await page.evaluate(([cx, cy, s]) => (window as any).__guess.renderer.setView([cx, cy, s * 1.5], 0), [cx, cy, s] as const);
  await page.waitForTimeout(600);
  const near = await hulls();
  const mine = near.find((h: any) => h.i === -1 - k);
  expect(mine && mine.a).toBeCloseTo(0.07, 2);
});

test("zoomGroups: members spread out of a group as it opens, and gather back as it closes", async ({ page }) => {
  await boot(page);
  await run(page, "zoomGroups(dept)\ncenter()");
  await page.evaluate(() => (window as any).__guess.renderer.settled());
  await zoomTo(page, 1);
  const [k, cx, cy, s, home] = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const n: any = [...r.zn.values()][0];
    const k = -1 - n.i;
    return [k, n.x + n.w / 2, n.y + n.h / 2, r.openScale(k), r.scale];
  });
  // watch one member: how far it is drawn from where it really is, frame by frame
  const watch = () => page.evaluate((k) => new Promise<number[]>((done) => {
    const r = (window as any).__guess.renderer;
    const id = r.zgTree.zg.groups[k].n[0], out: number[] = [];
    const tick = () => {
      const n = r.nodes.get(id), d = r.zpos(n);
      out.push(Math.hypot(d.x - n.x, d.y - n.y) * (r.zgMotion(n) ? 1 : 0) + (r.zgMotion(n) ? 0 : -1));
      if (out.length < 40) requestAnimationFrame(tick); else done(out);
    };
    requestAnimationFrame(tick);
  }), k);
  const opening = watch();
  await page.evaluate(([cx, cy, s]) => (window as any).__guess.renderer.setView([cx, cy, s * 1.5], 0), [cx, cy, s] as const);
  const o = await opening;
  const moving = o.filter((d) => d >= 0);
  expect(moving.length).toBeGreaterThan(3);              // it moved for a while ...
  expect(moving[0]).toBeGreaterThan(moving[moving.length - 1]);   // ... toward its place
  expect(o[o.length - 1]).toBe(-1);                       // and the animation ended
  const closing = watch();
  await page.evaluate(([cx, cy, s]) => (window as any).__guess.renderer.setView([cx, cy, s], 0), [cx, cy, home] as const);
  const c = (await closing).filter((d) => d >= 0);
  expect(c.length).toBeGreaterThan(3);
  expect(c[c.length - 1]).toBeGreaterThan(c[0]);           // away from its place, into the group
});

test("collapse gathers the members into the group node, and expand spreads them out again", async ({ page }) => {
  await boot(page);
  await page.evaluate(() => (window as any).__guess.renderer.settled());
  // watch v1, frame by frame: how far it is drawn from its place, its opacity, and the group node's
  const watch = () => page.evaluate(() => new Promise<{ d: number; a: number; g: number }[]>((done) => {
    const r = (window as any).__guess.renderer, out: { d: number; a: number; g: number }[] = [];
    let frames = 0;
    const v1 = () => [...r.nodes.values(), ...r.ghostN.values()].find((n: any) => n.name === "v1");
    const tick = () => {
      const n = v1(), mv = n && r.moveOf(n.i);
      if (n) {
        const p = r.zpos(n), meta = mv && r.node(mv.m.meta);
        out.push({ d: Math.hypot(p.x - n.x, p.y - n.y), a: r.zfade(n), g: meta ? r.zfade(meta) : -1 });
      }
      if (++frames < 60) requestAnimationFrame(tick); else done(out);
    };
    requestAnimationFrame(tick);
  }));
  const closing = watch();
  await run(page, "grp = collapse(dept == v1.dept)");
  expect(await lastError(page)).toBeNull();
  const c = (await closing).filter((f) => f.g >= 0);
  expect(c.length).toBeGreaterThan(3);                                 // it moved for a while ...
  expect(c[c.length - 1].d).toBeGreaterThan(c[0].d);                    // ... into the group,
  expect(c[c.length - 1].a).toBeLessThan(c[0].a);                       // fading out as the group fades in
  expect(c[c.length - 1].g).toBeGreaterThan(c[0].g);
  await page.waitForTimeout(300);
  expect(await page.evaluate(() => (window as any).__guess.renderer.ghostN.size)).toBe(0);
  const opening = watch();
  await run(page, "expand(grp)");
  const o = (await opening).filter((f) => f.g >= 0);
  expect(o.length).toBeGreaterThan(3);
  expect(o[o.length - 1].d).toBeLessThan(o[0].d);                       // out of the group to its place
  expect(o[o.length - 1].a).toBeGreaterThan(o[0].a);
  expect(o[o.length - 1].g).toBeLessThan(o[0].g);                       // the group fades out
});

test("zoomGroups: a group opens while its members still fit on screen", async ({ page }) => {
  await boot(page);
  await run(page, "zoomGroups(dept)\ncenter()");
  await page.evaluate(() => (window as any).__guess.renderer.settled());
  await zoomTo(page, 1);
  const worst = await page.evaluate(() => {
    const r = (window as any).__guess.renderer, view = Math.min(r.app.screen.width, r.app.screen.height);
    let worst = 0;
    r.zgTree.zg.groups.forEach((g: any, k: number) => {
      if (g.n.length < 5) return;
      const ns = g.n.map((id: number) => r.nodes.get(id)).filter(Boolean);
      const ext = Math.max(Math.max(...ns.map((n: any) => n.x + n.w)) - Math.min(...ns.map((n: any) => n.x)),
                           Math.max(...ns.map((n: any) => n.y + n.h)) - Math.min(...ns.map((n: any) => n.y)));
      // the members' span on screen when it opens: at most 60% of it, or (a group spread across the whole
      // layout) what it already spans at 1.2x the fitted zoom, when groups may first open
      r.zoomLevel();
      const limit = Math.max(0.6, (ext * r.homeS * 1.2) / view);
      worst = Math.max(worst, (ext * r.openScale(k)) / view / limit);
    });
    return worst;
  });
  expect(worst).toBeGreaterThan(0);
  expect(worst).toBeLessThan(1.1);         // openScale adds 5% so a click lands just past the threshold
});

test('zoomGroups(show="hull"): members fade in where they are, without moving', async ({ page }) => {
  await boot(page);
  await run(page, 'zoomGroups(dept, show="hull")\ncenter()');
  await page.evaluate(() => (window as any).__guess.renderer.settled());
  await zoomTo(page, 1);
  const [k, cx, cy, s] = await page.evaluate(() => {
    const r = (window as any).__guess.renderer;
    const n: any = [...r.zn.values()].find((n: any) => r.zgTree.zg.groups[-1 - n.i].n.length > 4);
    const k = -1 - n.i;
    return [k, n.x + n.w / 2, n.y + n.h / 2, r.openScale(k)];
  });
  const watch = page.evaluate((k) => new Promise<{ d: number; a: number }[]>((done) => {
    const r = (window as any).__guess.renderer, id = r.zgTree.zg.groups[k].n[0], out: { d: number; a: number }[] = [];
    let frames = 0;
    const tick = () => {
      const n = r.nodes.get(id);
      if (r.zgMotion(n)) { const p = r.zpos(n); out.push({ d: Math.hypot(p.x - n.x, p.y - n.y), a: r.zfade(n) }); }
      if (++frames < 60) requestAnimationFrame(tick); else done(out);
    };
    requestAnimationFrame(tick);
  }), k);
  await page.evaluate(([cx, cy, s]) => (window as any).__guess.renderer.setView([cx, cy, s * 1.5], 0), [cx, cy, s] as const);
  const o = await watch;
  expect(o.length).toBeGreaterThan(3);
  expect(Math.max(...o.map((f) => f.d))).toBe(0);                  // never moved
  expect(o[o.length - 1].a).toBeGreaterThan(o[0].a);                // faded in
});
