import { test } from "@playwright/test";
import { boot, run } from "./helpers";
test("shot", async ({ page }) => {
  await boot(page);
  await run(page, "v4 -> g.nodes");
  await page.locator(".cell-code [data-k]").filter({ hasText: "->" }).last().click();
  await page.waitForTimeout(400);
  await page.locator(".live-pop").screenshot({ path: "/private/tmp/claude-503/s/521932576949/scratchpad/pop.png" });
});
