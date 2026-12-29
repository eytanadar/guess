import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";
import { run } from "./helpers";

// The ERGM Workbench app (web/public/apps/ergm): statnetWeb's tabs over GUESS's ERGM commands.
test("the ERGM Workbench loads, describes, fits, checks and simulates a network", async ({ page }) => {
  test.setTimeout(240_000);
  await page.goto("/app/?app=apps/ergm/manifest.json");
  await page.waitForFunction(() => (window as any).__guess?.renderer?.nodes?.size > 0, null, { timeout: 90000 });
  await expect(page).toHaveTitle("ERGM Workbench");
  const left = page.locator("#dock-left");
  const tab = (name: string) => left.locator(".w-tabbar button", { hasText: name }).click();
  const button = (name: string) => left.locator(".w-tab:visible button", { hasText: name }).first().click();
  const panels = page.locator("#dock-right .panel header");
  const pick = (label: string, value: string) => left.locator(".w-tab:visible .w-select")
    .filter({ has: page.locator("span", { hasText: new RegExp(`^${label}$`) }) }).locator("select").selectOption(value);
  await expect(left.locator(".w-tabbar button")).toHaveText(
    ["Data", "Descriptives", "Fit model", "Goodness of fit", "Simulate", "TERGM", "SAOM", "Help"]);

  // Data: florentine (no Pucci: 15 families, 20 marriages) is loaded at start; load it again from the picker
  await pick("dataset", "Florentine families: marriages");
  await expect(left.locator(".w-tab:visible")).toContainText("ships with GUESS");
  await button("Load");
  const summary = left.locator(".w-tab:visible .w-markdown", { hasText: "nodes ·" });
  await expect(summary).toContainText("15 nodes · 20 edges · undirected");
  await expect(summary).toContainText("wealth");

  // Descriptives: the degree distribution opens in the chart dock
  await tab("Descriptives");
  await button("Degree distribution");
  await expect(panels.filter({ hasText: "Distribution of degree" })).toBeVisible();
  await expect(left.locator(".w-tab:visible")).toContainText("plotFrequency(degree)");

  // Fit model: edges is the starting formula; add nodecov(wealth) from the pickers
  await tab("Fit model");
  const fitTab = left.locator(".w-tab:visible");
  await pick("term", "nodecov");
  await expect(fitTab).toContainText("nodecov(field): the sum of a numeric field");
  await pick("attribute", "wealth");
  await button("Add to formula");
  await expect(fitTab.locator("input[type=text]").nth(1)).toHaveValue("edges + nodecov(wealth)");
  await button("Fit");
  const coef = fitTab.locator(".md-table");
  await expect(coef).toContainText("nodecov.wealth");
  await expect(coef.locator("tr", { hasText: "edges" }).first()).toContainText("-2.296");      // R, with Pucci: -2.59
  await expect(coef.locator("tr", { hasText: "nodecov.wealth" })).toContainText("0.0088");
  await expect(fitTab).toContainText("ergm(edges + nodecov(wealth))");
  await button("MCMC diagnostics");
  await expect(fitTab).toContainText("No MCMC diagnostics");     // dyad-independent: fitted by MPLE

  // Goodness of fit: the table and statnet's box-plot chart
  await tab("Goodness of fit");
  await button("Run goodness of fit");
  await expect(left.locator(".w-tab:visible .md-table")).toContainText("model nodecov.wealth");
  await expect(panels.filter({ hasText: "Goodness of fit" })).toBeVisible();

  // Simulate: one network onto the graph, back to the observed one, then a table of five
  await tab("Simulate");
  await button("Simulate");
  await expect(left.locator(".w-tab:visible")).toContainText("now shows a simulated network");
  await button("Show observed");
  await expect(page.locator("#app-statusbar")).toContainText("15 nodes · 20 edges");
  await left.locator(".w-tab:visible input[type=range]").fill("5");
  await button("Simulate");
  await expect(left.locator(".w-tab:visible .md-table tr")).toHaveCount(6);
});

test("the ERGM Workbench downloads a statnet dataset and shows where it came from", async ({ page }) => {
  // GitHub is mocked with the test objects, as in statnetdata.spec.ts
  const rda = readFileSync(new URL("../../py/tests/data/statnet-objects.rda", import.meta.url));
  const sha = createHash("sha256").update(rda).digest("hex");
  await page.context().route("https://raw.githubusercontent.com/statnet/**",
    (route) => route.fulfill({ body: rda, headers: { "Access-Control-Allow-Origin": "*" } }));
  await page.goto("/app/?app=apps/ergm/manifest.json");
  await page.waitForFunction(() => (window as any).__guess?.renderer?.nodes?.size > 0, null, { timeout: 90000 });
  await page.keyboard.press("Control+`");
  await run(page, `from guess import statnetdata\nstatnetdata.PACKAGES = {"ergm": ("${"f".repeat(40)}", {"test.rda": ("${sha}", ["flo"])})}\n` +
    `dataset.options = ["flo"]\ndataset.value = "flo"`);
  const data = page.locator("#dock-left .w-tab:visible");
  await data.locator("button", { hasText: /^Load$/ }).click();
  await expect(data).toContainText("raw.githubusercontent.com/statnet/ergm/");
  await expect(data).toContainText("from the R package ergm");
  await expect(data).toContainText("15 nodes · 20 edges");
});

test("the ERGM Workbench's SAOM tab fits Sampson's waves and steps through a simulated path", async ({ page }) => {
  test.setTimeout(240_000);
  await page.goto("/app/?app=apps/ergm/manifest.json");
  await page.waitForFunction(() => (window as any).__guess?.renderer?.nodes?.size > 0, null, { timeout: 90000 });
  const left = page.locator("#dock-left");
  await left.locator(".w-tabbar button", { hasText: "SAOM" }).click();
  const tab = left.locator(".w-tab:visible");
  await tab.locator("button", { hasText: "Sampson's waves" }).click();
  await expect(tab).toContainText("w1, w2, w3");
  await expect(tab.getByLabel("recip")).toBeChecked();
  await tab.locator("button", { hasText: /^Fit SAOM$/ }).click();
  await expect(tab.locator(".md-table")).toContainText("transTrip", { timeout: 120000 });
  await expect(tab).toContainText("Overall maximum convergence ratio");
  await expect(tab).toContainText("saom(outdegree + recip + transTrip, waves=['w1', 'w2', 'w3'], seed=1)");

  await tab.locator("button", { hasText: "Simulate a path" }).click();
  await expect(tab).toContainText(/\d+ changes\. Move the slider/);
  const step = tab.getByLabel("change");
  await step.fill("3");
  await expect(tab).toContainText(/Change 3 of \d+: \S.* (names|drops) /);
  await tab.locator("button", { hasText: "Play" }).click();
  await expect(tab).toContainText(/Change ([4-9]|[1-9]\d) of/);   // playing moves on from change 3
  await tab.locator("button", { hasText: "Pause" }).click();

  await tab.locator("button", { hasText: "Run SAOM goodness of fit" }).click();
  await expect(tab).toContainText("indegree: joint p");
  await expect(tab.locator(".md-table").last()).toContainText("indegree <=0");
});

test("the ERGM Workbench loads a panel as waves, fits a TERGM and compares the fits", async ({ page }) => {
  test.setTimeout(240_000);
  await page.goto("/app/?app=apps/ergm/manifest.json");
  await page.waitForFunction(() => (window as any).__guess?.renderer?.nodes?.size > 0, null, { timeout: 90000 });
  const left = page.locator("#dock-left");
  const tab = left.locator(".w-tab:visible");
  await tab.getByLabel("to fit").selectOption("TERGM or SAOM: one group over time");
  await tab.getByLabel("dataset").selectOption("Sampson's monks over three times (sample file)");
  await tab.locator("button", { hasText: /^Load$/ }).click();
  await expect(tab).toContainText("Saved 3 waves as states w1 to w3");
  await left.locator(".w-tabbar button", { hasText: "TERGM" }).click();
  await expect(tab).toContainText("Waves: w1, w2, w3");
  await tab.locator("button", { hasText: "Fit tergm" }).click();
  await expect(tab.locator(".md-table")).toContainText("Persist~edges", { timeout: 120000 });
  await tab.locator("button", { hasText: "Fit btergm" }).click();
  await expect(tab.locator(".md-table").first()).toContainText("memory.stability", { timeout: 120000 });
  await left.locator(".w-tabbar button", { hasText: "Fit model" }).click();
  await tab.locator("button", { hasText: "Compare kept fits" }).click();
  await expect(tab).toContainText("m2 estimate");
  await expect(tab).toContainText("btergm(edges + mutual");
});
