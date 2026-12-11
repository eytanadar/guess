import { test } from "@playwright/test";
import { boot, run } from "./helpers";
test("tmp", async ({ page, context }) => {
  await context.grantPermissions(["local-fonts"]);
  page.on("console", (m) => (m.type() === "error" || m.type() === "warning") && console.log("CONSOLE", m.text().slice(0, 400)));
  page.on("pageerror", (e) => console.log("PAGEERR", e.message));
  await boot(page);
  await run(page, 'labelFont("Georgia", "bold")\n(degree > 10).labelvisible = true');
  const [dl] = await Promise.all([page.waitForEvent("download"), run(page, "exportPDF(\"g.pdf\")")]); await dl.saveAs("/private/tmp/claude-503/s/521932576949/scratchpad/f-graph.pdf");
  const [d2] = await Promise.all([page.waitForEvent("download"), run(page, "plotHistogram(degree).save(\"h.pdf\")")]); await d2.saveAs("/private/tmp/claude-503/s/521932576949/scratchpad/f-hist.pdf");
});
