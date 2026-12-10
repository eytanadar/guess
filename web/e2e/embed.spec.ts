import { test, expect, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";
import { boot, run } from "./helpers";

/** Run an export in the app and return the text of each file it downloads. */
async function exported(page: Page, code: string, count = 1): Promise<Record<string, string>> {
  const files: Record<string, string> = {};
  const got = new Promise<void>((done) => page.on("download", async (d) => {
    files[d.suggestedFilename()] = readFileSync((await d.path())!, "utf8");
    if (Object.keys(files).length === count) done();
  }));
  await run(page, code);
  await got;
  return files;
}

const nodes = (p: Page) => p.evaluate(() => (document.querySelector("guess-graph") as any).data.nodes);

test("exportHTML page: legend filter, slider, states", async ({ page, context }) => {
  await boot(page);
  const files = await exported(page,
    "saveState('a')\nv1.x = v1.x + 200\nv1.color = red\nsaveState('b')\nloadState('a')\n" +
    "lg = Legend()\nlg.add(v1, 'first')\nexportHTML('g.html', states=['a', 'b'], sliders=['degree'])");
  const p = await context.newPage();
  const errors: string[] = [];
  p.on("pageerror", (e) => errors.push(e.message));
  await p.setContent(files["g.html"]);
  await expect(p.locator("guess-graph .states span")).toHaveText("a");

  // a legend entry hides the nodes of its colour, and shows them again
  const hiddenCount = async () => (await nodes(p)).filter((n: any) => n.ok === false).length;
  await p.locator("guess-graph .le").click();
  expect(await hiddenCount()).toBeGreaterThan(0);
  await p.locator("guess-graph .le").click();
  expect(await hiddenCount()).toBe(0);

  // the degree slider hides nodes below it
  await p.locator("guess-graph .sliders input").fill("3");
  const below = (await nodes(p)).filter((n: any) => n.f.degree < 3);
  expect(below.length).toBeGreaterThan(0);
  expect(below.every((n: any) => n.ok === false)).toBe(true);
  await p.locator("guess-graph .sliders input").fill("0");

  // the next state moves v1 and turns it red
  const x0 = (await nodes(p)).find((n: any) => n.name === "v1").x;
  await p.locator("guess-graph .next").click();
  await expect(p.locator("guess-graph .states span")).toHaveText("b");
  await expect.poll(async () => (await nodes(p)).find((n: any) => n.name === "v1").x, { timeout: 3000 }).toBeCloseTo(x0 + 200);
  expect((await nodes(p)).find((n: any) => n.name === "v1").c).toBe(0xff0000);
  expect(errors).toEqual([]);
});

test("exportEmbed: <guess-graph src> in another page", async ({ page, context }) => {
  await boot(page);
  const files = await exported(page, "exportEmbed('g.json', title='Embedded')", 2);
  const p = await context.newPage();
  const errors: string[] = [];
  p.on("pageerror", (e) => errors.push(e.message));
  await p.route("http://embed.test/**", (r) => {
    const name = new URL(r.request().url()).pathname.slice(1);
    if (name === "index.html") return r.fulfill({ contentType: "text/html",
      body: '<p>Text above</p><script src="guess-view.js"></script><guess-graph src="g.json" style="height:400px"></guess-graph>' });
    return r.fulfill({ contentType: name.endsWith(".js") ? "text/javascript" : "application/json", body: files[name] });
  });
  await p.goto("http://embed.test/index.html");
  await expect(p.locator("guess-graph h1")).toHaveText("Embedded");
  await p.evaluate(() => (document.querySelector("guess-graph") as any).select("v1"));
  await expect(p.locator("guess-graph .info")).toBeVisible();
  expect(errors).toEqual([]);
});
