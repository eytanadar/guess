import { test } from "@playwright/test";
import { boot, run } from "./helpers";
test("tmp shot", async ({ page }) => {
  await page.setViewportSize({ width: 1300, height: 1300 });
  await boot(page);
  for (const [c, f] of [["bestLayout", "help1"], ["sampleGraph", "help2"], ["centralization", "help3"]]) {
    await run(page, `help(${c})`);
    await page.waitForTimeout(400);
    await page.locator("#side-help").screenshot({ path: `/private/tmp/claude-503/-Users-eadar-Documents-GitHub-guess/8a5cf0a4-a09f-45c1-a19f-da4afdadc839/scratchpad/${f}.png` });
  }
});
