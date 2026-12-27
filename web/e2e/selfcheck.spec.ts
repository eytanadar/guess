import { expect, test } from "@playwright/test";
import { readFileSync } from "node:fs";
import { inflateRawSync } from "node:zlib";
import { boot, menu, run } from "./helpers";

/** The entries of a zip: name and content (as in images.spec.ts). */
function entries(zip: Buffer): [string, Buffer][] {
  const out: [string, Buffer][] = [];
  let i = 0;
  while (zip.readUInt32LE(i) === 0x04034b50) {
    const size = zip.readUInt32LE(i + 18), nlen = zip.readUInt16LE(i + 26), xlen = zip.readUInt16LE(i + 28);
    const start = i + 30 + nlen + xlen;
    const body = zip.subarray(start, start + size);
    out.push([zip.subarray(i + 30, i + 30 + nlen).toString("utf8"), zip.readUInt16LE(i + 8) === 8 ? inflateRawSync(body) : body]);
    i = start + size;
  }
  return out;
}

// Help > Run self-check (selfCheck(), py/guess/selfcheck.py): every check passes in the browser,
// with the same seeded results as CPython on the Mac, and the user's graph comes back.
test("Help > Run self-check passes and downloads the log and images", async ({ page }) => {
  test.setTimeout(180_000);
  await boot(page);
  await expect.poll(async () => {        // igraph and the kernel load in the background
    await run(page, "import guess.ergmkernel as K, guess.igr as I\nprint('ready', K.backend() is not None and I.module() is not None)");
    return page.locator(".cell").last().textContent();
  }, { timeout: 60_000 }).toContain("ready True");
  const files: Record<string, Buffer> = {};
  page.on("download", async (d) => { files[d.suggestedFilename()] = readFileSync((await d.path())!); });
  await menu(page, "Help", "Run self-check");
  await expect(page.locator(".cell").last()).toContainText("selfCheck:", { timeout: 120_000 });
  await expect.poll(() => Object.keys(files).length, { timeout: 30_000 }).toBe(2);
  const logName = Object.keys(files).find((n) => /^guess-selfcheck-\d{8}-\d{4}\.log$/.test(n))!;
  const log = files[logName].toString("utf8");
  console.log(log.split("\nManual checks")[0]);
  expect(log).toContain("Pyodide");
  expect(log).toContain("compiled kernel: wasm, sha1 ");
  expect(log.match(/^FAIL .*$/gm) ?? []).toEqual([]);
  expect(log).toContain("[ ] Double-clicking a .guess file");
  const imgs = entries(files["guess-selfcheck-images.zip"]);
  expect(imgs.map(([n]) => n.split(".").pop())).toEqual(["svg", "png", "pdf"]);
  const png = imgs[1][1];
  expect(png.subarray(1, 4).toString()).toBe("PNG");
  expect(png.length).toBeGreaterThan(5000);                      // a blank canvas compresses to almost nothing
  await run(page, "print('back', graphNames(), len(g.nodes))");
  await expect(page.locator(".cell").last()).toContainText("back ['main'] 402");
  await expect(page.locator("svg.chart")).toHaveCount(0);        // nothing left open
  await expect(page.locator("#table-pane")).toBeHidden();
});
