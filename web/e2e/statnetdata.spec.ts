import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { test, expect } from "@playwright/test";
import { boot, run, lastError } from "./helpers";

// GitHub is mocked with the test objects (py/tests/data/statnet-objects.rda), and the
// dataset table with one entry whose checksum is theirs: no real network is used
const rda = readFileSync(new URL("../../py/tests/data/statnet-objects.rda", import.meta.url));
const sha = createHash("sha256").update(rda).digest("hex");
const fakeTable = `from guess import statnetdata\nstatnetdata.PACKAGES = {"ergm": ("${"f".repeat(40)}", {"test.rda": ("${sha}", ["flo"])})}`;

test("loadStatnetData downloads once and keeps the file in this browser across reloads", async ({ page }) => {
  let fetched = 0;
  await page.context().route("https://raw.githubusercontent.com/statnet/**", (route) => {
    fetched++;
    return route.fulfill({ body: rda, headers: { "Access-Control-Allow-Origin": "*" } });
  });
  await boot(page);
  await run(page, `${fakeTable}\nloadStatnetData("flo")`);
  expect(await lastError(page)).toBeNull();
  await expect(page.locator(".cell").last().locator(".cell-out")).toContainText("loaded 15 nodes, 20 edges");
  expect(fetched).toBe(1);
  const kept = () => page.evaluate(() => new Promise<boolean>((resolve) => {
    const req = indexedDB.open("guess", 1);
    req.onsuccess = () => {
      const get = req.result.transaction("kv").objectStore("kv").getKey("upload/statnet-ergm-test.rda");
      get.onsuccess = () => resolve(get.result !== undefined);
    };
  }));
  await expect.poll(kept).toBe(true);
  await boot(page, "/app/?new");
  await run(page, `${fakeTable}\nloadStatnetData("flo")`);
  expect(await lastError(page)).toBeNull();
  await expect(page.locator(".cell").last().locator(".cell-out")).toContainText("kept from before");
  expect(fetched).toBe(1);
});
