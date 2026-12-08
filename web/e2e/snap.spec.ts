import { test, expect } from "@playwright/test";
import { boot, run } from "./helpers";
const CMDS = [
  "kf = kronFit()", "makeKronecker(kf, isolates=false)", "mf = magFit()", "makeMAG(mf)",
  "makeSample('karate')", "localCommunity(g.nodes[0])", "motifCensus(size=4, trials=3)", "keyPlayers(3, goal='fragment')",
  "rolxRoles()", "hopPlot()", "effectiveDiameter()", "motifClusters('triangle', count=3)", "ncpPlot(seeds=10)",
"makeForestFire(200)", "statsOverTime(born, steps=4)",
  "sampleGraph(50)", "makeRMat(256, 1000)", "makeGeoPrefAttach(300, 2, 0.1)", "makeHierarchical(3)",
  "makeRandomBipartite(20, 10, 40)", "makeRandomRegular(50, 4)",
  "makeSample('karate')",
  "spread([g.nodes[0]], beta=0.3, gamma=0.2, seed=1, show=false)", "fitEpidemic()",
  "c = cascadesFromEvents(infected_at, 2)",
  "bigclamClusters(count=4)", "showOverlaps(bigclam_classes)", "cesnaClusters([club], count=3)", "codaClusters(count=3)",
  "sharedItemGroups(club)", "Edge.sign = 1\nsignedTriads()",
  // random-walk and text methods (Mihalcea and Radev), also numpy-only
  "harmonicScores(g.nodes[0], g.nodes[33])", "walkDistance(g.nodes[0])", "walkDistance(g.nodes[0], 'resistance')",
  "pivotMDSLayout()", "polyominoLayout()", "forbidLayout()", "bubbleTreeLayout()", "alignNodes('left')", "distributeNodes('y')",
  "graphTests()", "isPlanar()", "strahler()", "secondOrderCentrality()", "edgeStrength()", "strengthClusters()",
  "convolutionClusters(degree)", "plotParallel(degree, pagerank, betweenness)", "plotScatterMatrix(degree, pagerank)",
  "makeRandomPlanar(30)\ntutteLayout()\ndagLevel() if isAcyclic() else None", "makeRandomTree(30)\ntreemapLayout()",
  "makeCompleteTree(3, 2)", "makeFromFolder('.', bundled=true)",
  "open('t.txt', 'w').write('Graphs model language. Language graphs link words. Walks rank graphs.')\nmakeFromSentences('t.txt')",
];
test("every SNAP-derived command runs in the browser build (32-bit numpy)", async ({ page }) => {
  test.setTimeout(400000);
  await boot(page);
  const bad: string[] = [];
  for (const c of CMDS) {
    await run(page, c);
    const cell = page.locator(".cell").last();
    const err = (await cell.getAttribute("class"))!.includes("failed") ? (await cell.innerText()).slice(0, 300) : null;
    if (err) bad.push(c);
  }
  expect(bad).toEqual([]);
});
