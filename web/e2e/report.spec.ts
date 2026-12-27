import { existsSync, readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";
import { boot, input, lastError, menu, run, type } from "./helpers";

test("the HTML report keeps output as HTML: coloured tables, long ones in a scroll box; pictures larger", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "colorize(dept)\ndept == 'dept1' >> table(degree, color)");
  await run(page, "snapshot()");
  const dl = page.waitForEvent("download");
  await menu(page, "File", "#export-report");
  const html = readFileSync(await (await dl).path(), "utf8");
  expect(html).toContain('class="swatch"');
  expect(html).toContain("--swatch:");
  expect(html).toContain('class="obj node"');
  expect(html).toMatch(/class="tbl-box long"/);
  expect(html).toMatch(/<caption>\d+ rows<\/caption>/);
  expect(html).toContain('<td class="num">');
  expect(html).not.toContain("col-grip");
  expect(html).not.toMatch(/<button|<script| on\w+=/);
  expect(html).toContain(".tile{margin:0;width:360px");
  // what it looks like: the long table scrolls, its numbers sit right
  await page.setContent(html);
  const box = page.locator(".tbl-box.long");
  expect(await box.evaluate((b) => b.scrollHeight > b.clientHeight)).toBe(true);
  expect(await page.locator("td.num").first().evaluate((td) => getComputedStyle(td).textAlign)).toBe("right");
  expect((await page.locator(".tile").boundingBox())!.width).toBeGreaterThan(300);
  expect(errors).toEqual([]);
});

test("Report in a new window opens the report in a new tab", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "graphStats()");
  const popup = page.waitForEvent("popup");
  await menu(page, "File", "#export-report-window");
  const p = await popup;
  await expect(p.locator("h1")).toHaveText("GUESS report");
  await expect(p.locator(".cell")).not.toHaveCount(0);
  expect(errors).toEqual([]);
});

test("%md then Enter starts a new line, not a completion", async ({ page }) => {
  await boot(page);
  await type(page, "%md");
  await page.waitForTimeout(400);
  await expect(page.locator(".cm-tooltip-autocomplete")).toHaveCount(0);
  await page.keyboard.press("Enter");
  await page.keyboard.type("colo");
  await page.waitForTimeout(400);
  await expect(page.locator(".cm-tooltip-autocomplete")).toHaveCount(0);    // markdown text: no code completion
  await expect(page.locator(input)).toContainText("%md");
  await expect(page.locator(input)).not.toContainText("%mds");
});

test("snapshot(view=true) shows only what the view shows, in its shape", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "snapshot(live=true)");
  const pics = page.locator(".console-out .inline-pictures .tile");
  const all = await pics.last().locator("circle").count();
  const box = (await page.locator("#graph canvas").boundingBox())!;
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.wheel(0, -800);
  await page.waitForTimeout(600);
  await run(page, "snapshot(live=true, view=true)");
  const pic = pics.last();
  const some = await pic.locator("circle").count();
  expect(some).toBeGreaterThan(0);
  expect(some).toBeLessThan(all);
  await expect(pic.locator("figcaption")).toContainText(`${some} nodes in view`);
  const vb = (await pic.locator("svg").getAttribute("viewBox"))!.split(" ").map(Number);
  expect(Math.abs(vb[2] / vb[3] - box.width / box.height)).toBeLessThan(0.05);    // the view's shape
  // with a name the whole state is still saved
  await run(page, "snapshot('z', view=true)");
  await expect(page.getByRole("button", { name: "Load state z" })).toHaveCount(1);
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("?manual opens the manual in Help, &at= at a section", async ({ page }) => {
  test.skip(!existsSync("../docs/manual/build/GUESS-manual.html"), "manual not built");
  await boot(page, "/app/?manual");
  await expect(page.locator("#side-help button[data-tab=manual]")).toHaveAttribute("aria-selected", "true");
  await boot(page, "/app/?manual&at=nodes-edges-and-fields");
  await expect(page.locator("#side-help iframe.help-book")).toHaveAttribute("src", /GUESS-manual\.html#nodes-edges-and-fields$/);
});
