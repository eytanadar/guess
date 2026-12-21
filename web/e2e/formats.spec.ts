import { expect, test } from "@playwright/test";
import { boot, lastError, run } from "./helpers";
test("dropping files in Cytoscape and biology formats opens them", async ({ page }) => {
  await boot(page);
  const drop = async (name: string, text: string) => {
    await page.evaluate(async ([n, t]) => {
      const dt = new DataTransfer();
      dt.items.add(new File([t], n));
      document.dispatchEvent(new DragEvent("drop", { dataTransfer: dt, bubbles: true, cancelable: true }));
    }, [name, text]);
  };
  const count = () => page.evaluate(() => (window as any).__guess.renderer.nodes.size);
  await drop("net.sif", "A pp B C\nB pd D\n");
  await expect.poll(count).toBe(4);
  await drop("model.xml", '<?xml version="1.0"?><sbml xmlns="http://www.sbml.org/sbml/level3/version1/core" level="3" version="1"><model id="m"><listOfSpecies><species id="A" compartment="c"/><species id="B" compartment="c"/></listOfSpecies><listOfReactions><reaction id="r1" reversible="false"><listOfReactants><speciesReference species="A"/></listOfReactants><listOfProducts><speciesReference species="B"/></listOfProducts></reaction></listOfReactions></model></sbml>');
  await expect.poll(count).toBe(3);
  await expect(page.locator(".cell-code").last()).toContainText('makeFromFile("upload/model.xml")');
  expect(await lastError(page)).toBeNull();
});
test("a dropped Pajek partition or vector adds a field to the graph instead of replacing it", async ({ page }) => {
  await boot(page);
  const send = (name: string, text: string) => page.evaluate(async ([n, t]) => {
    const dt = new DataTransfer();
    dt.items.add(new File([t], n));
    document.dispatchEvent(new DragEvent("drop", { dataTransfer: dt, bubbles: true, cancelable: true }));
  }, [name, text]);
  const drop = async (name: string, text: string) => {
    const before = await page.locator(".cell").count();
    await send(name, text);
    await expect.poll(() => page.locator(".cell").count()).toBeGreaterThan(before);
    await expect(page.locator(".cell").last()).not.toHaveClass(/running/);
  };
  await drop("tri.net", '*Vertices 3\n1 "a"\n2 "b"\n3 "c"\n*Edges\n1 2\n2 3\n');
  await drop("grp.clu", "% groups\n*Vertices 3\n1\n2\n2\n");
  await expect(page.locator(".cell-code").last()).toContainText('readPartition("upload/grp.clu")');
  await drop("w.vec", "*Vertices 3\n0.5\n1\n2.25\n");
  await expect(page.locator(".cell-code").last()).toContainText('readVector("upload/w.vec")');
  await drop("k.txt", "*Vertices 3\n7\n8\n9\n");                // the content says partition, whatever the extension
  await expect(page.locator(".cell-code").last()).toContainText('readPartition("upload/k.txt")');
  await drop("o.per", "*Vertices 3\n3\n1\n2\n");
  await expect(page.locator(".cell-code").last()).toContainText('readPermutation("upload/o.per")');
  await drop("c.cls", "2\n3\n");
  await expect(page.locator(".cell-code").last()).toContainText('readCluster("upload/c.cls")');
  await send("words.vec", "2 3\ncat 0.1 0.2 0.3\ndog 0.4 0.5 0.6\n");    // fastText embeddings: not a Pajek vector
  await expect(page.locator(".console-out")).toContainText("Saved upload/words.vec");
  const r = await page.evaluate(() => (window as any).__guess.renderer.nodes.size);
  expect(r).toBe(3);
  await run(page, 'print("vals", [n.grp for n in g.nodes], [n.w for n in g.nodes], [n.k for n in g.nodes])');
  await expect(page.locator(".cell").last()).toContainText("vals [1, 2, 2] [0.5, 1.0, 2.25] [7, 8, 9]");
  await run(page, 'print("more", [n.o for n in g.nodes], [n.c for n in g.nodes])');
  await expect(page.locator(".cell").last()).toContainText("more [3, 1, 2] [False, True, True]");
  // new graph formats open through makeFromFile: Tulip and NetDraw
  await drop("t.tlp", '(tlp "2.3"\n(nodes 0..3)\n(edge 0 0 1)\n(edge 1 1 2)\n)\n');
  await expect.poll(() => page.evaluate(() => (window as any).__guess.renderer.nodes.size)).toBe(4);
  await drop("n.vna", "*Tie data\nfrom to friend\nann bob 1\nbob cal 1\n");
  await expect(page.locator(".cell").last()).toContainText("loaded 3 nodes, 2 edges from n.vna (VNA)");
  expect(await lastError(page)).toBeNull();
});
test("a dropped file that could mean two things asks which", async ({ page }) => {
  await boot(page);                                          // sample.gdf: nodes v1, v2, ...
  await page.evaluate(() => {
    const dt = new DataTransfer();
    dt.items.add(new File(["gene,term\nv1,GO:1\nv2,GO:2\nv3,GO:1\n"], "go.csv"));
    document.dispatchEvent(new DragEvent("drop", { dataTransfer: dt, bubbles: true, cancelable: true }));
  });
  const dlg = page.locator("dialog.ask-dialog");
  await expect(dlg).toContainText("Open go.csv as");
  await expect(dlg.getByRole("button", { name: /new graph/ })).toBeVisible();
  await dlg.getByRole("button", { name: /readSets/ }).click();
  await expect(page.locator(".cell-code").last()).toContainText('go = readSets("upload/go.csv")');
  await expect(page.locator(".cell").last()).toContainText("2");      // two terms
  expect(await page.evaluate(() => (window as any).__guess.renderer.nodes.size)).toBeGreaterThan(3);   // the graph is still there
  expect(await lastError(page)).toBeNull();
});
