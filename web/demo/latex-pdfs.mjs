// PDF figures for the LaTeX example (docs/tikz/make.py): a graph from exportPDF, a
// chart from .save("….pdf"), the graph again as a figure() with its legend beside it, and NodeTrix matrices as a figure(), made in the real app (both PDFs are drawn by the browser).
// Writes docs/tikz/pdf/<name>.pdf and figures.json (the code that drew each one).
//
//   cd web && npm run latex-pdfs
import { spawn } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "@playwright/test";

const here = dirname(fileURLToPath(import.meta.url));
const web = resolve(here, "..");
const outDir = resolve(web, "..", "docs", "tikz", "pdf");
mkdirSync(outDir, { recursive: true });
const PORT = 5325;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// The graph and the chart come from one session: the chart reads the graph's fields.
const FIGURES = {
  "lesmis-graph": `makeSample("lesmis")
louvainClusters(seed=1)
louvain_class >> color
totaldegree >> size(6, 30)
g.edges.color = "190,190,190"; g.edges.width = 0.6
(totaldegree >= 15).labelvisible = true
setDisplayBackground("white")
exportPDF("lesmis-graph.pdf")`,
  "lesmis-degree": `plotHistogram(totaldegree).save("lesmis-degree.pdf")`,
  "lesmis-legend": `legendFor(louvain_class, title="community")
figure("lesmis-legend.pdf", width=4.5, legends="right")`,
  "karate-nodetrix": `makeSample("karate")
louvainClusters(seed=1)
nodeTrix(louvain_class)
setDisplayBackground("white")
figure("karate-nodetrix.pdf", width=5)`,
};

const proc = spawn("npx", ["vite", "--port", String(PORT), "--strictPort"], { cwd: web, stdio: "ignore", detached: true });
process.on("exit", () => { try { process.kill(-proc.pid); } catch { /* already gone */ } });
for (let i = 0; ; i++) {
  try { if ((await fetch(`http://localhost:${PORT}/`)).ok) break; } catch { /* starting */ }
  if (i > 120) throw new Error("dev server did not start");
  await sleep(500);
}

const browser = await chromium.launch({ channel: process.env.CI ? undefined : "chrome" });
try {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, colorScheme: "light", acceptDownloads: true });
  await ctx.addInitScript(() => { try { localStorage.setItem("guess.theme", "light"); } catch {} });
  const page = await ctx.newPage();
  await page.goto(`http://localhost:${PORT}/app/`);
  await page.locator(".console-out").getByText(/loaded 402/).first().waitFor({ timeout: 120000 });
  for (const [name, code] of Object.entries(FIGURES)) {
    const got = page.waitForEvent("download", { timeout: 120000 });
    await page.locator(".console-in .cm-content").click();
    await page.locator(".console-in .cm-content").fill(code);
    await page.keyboard.press("Shift+Enter");
    const dl = await got;
    await dl.saveAs(join(outDir, `${name}.pdf`));
    console.log(`  docs/tikz/pdf/${name}.pdf`);
  }
  writeFileSync(join(outDir, "figures.json"), JSON.stringify(FIGURES, null, 2) + "\n");
} finally {
  await browser.close();
}
process.exit(0);
