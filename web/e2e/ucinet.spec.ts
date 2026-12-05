import { test, expect } from "@playwright/test";
import { boot, run } from "./helpers";
// the UCINET-style commands (inference.py, egostats.py, cohesion.py) use numpy and networkx only
const CMDS = [
  "qapCorrelation('edges', dept, permutations=50)",
  "qapRegression('edges', [dept], permutations=50)",
  "qapRegression('edges', [dept], permutations=20, logistic=true)",
  "permutationTest('eiIndex', dept, permutations=50)",
  "permutationTest('assortativity', dept, permutations=50)",
  "permutationTest('modularity', dept, permutations=50)",
  "nodeAnova(degree, dept, permutations=50)",
  "nodeRegression(degree, [pagerank], permutations=50)",
  "autocorrelation(degree, permutations=50)",
  "joinCounts(dept, permutations=50)",
  "blockDensity(dept, permutations=50)",
  "centralization(degree)",
  "centralization(betweenness)",
  "reachCentrality(2)",
  "kBetweenness(2)",
  "powerCentrality(0.01)",
  "groupCentrality(g.nodes[:3])",
  "egoStats(jobfun)",
  "print(g.nodes[0].information, g.nodes[0].efficiency, g.nodes[0].burt_hierarchy)",
  "reciprocity(method='dyad') if any(e.directed for e in g.edges) else None",
  "makeSample('karate')",
  "nTTest = nodeTTest(degree, club, permutations=50)",
  "nCliques(2)",
  "nClans(2)",
  "kPlexes(2)",
  "lambdaSets(2)",
  "simmelianTies()",
  "localBridges()",
  "cyclicity()",
  "krackhardt()",
  "concor()",
  "rege(g.nodes[0])",
  "hierarchicalClusters()",
  "showMatrix(order='dendrogram')",
  "transitivity(directed=true)",
  "lineGraph()",
  "makeSample('karate')",
  "transitiveClosure()",
  // ORA-style (orastats.py)
  "opinionInfluence(degree, 0.8)",
  "opinionInfluence(degree, 0.5, steps=3)",
  "changePoints([5, 6, 5, 5, 6, 5, 9, 9, 10])",
  "kCloseness(2)",
  "immediateImpact(g.nodes[:2], perNode=true)",
  "immediateImpact(2, trials=3)",
  "fitDistribution(degree)",
  "ksTest(degree, g.nodes[:10], nodes=g.nodes[10:])",
  "print(g.nodes[0].radiality, g.nodes[0].integration, g.nodes[0].is_interlocker, g.nodes[0].is_radial)",
  "modularityVitality(club)",
  "boundarySpanners(club)",
  "superFriends()",
  "oraStats()",
  "makeSample('davis')",
  "correspondenceAnalysis(bipartite, layout=true)",
  // ORA meta-networks (metanet.py)
  "makeSample('org')",
  "metaNetwork()",
  "metaStyle()",
  "metaLayout()",
  "print(metaMatrix('agent', 'task')[0].shape)",
  "composeNetworks('agent', 'task', 'knowledge')",
  "composeNetworks('agent', 'task', 'agent', tab=true)",
  // ORA organisation design (orgdesign.py)
  "makeSample('org')",
  "congruence()",
  "workload()",
  "exclusivity()",
  "taskCompletion()",
  "situationAwareness()",
  "potentialErrors()",
  "saveState('before')",
  "keyEntities(3, compare='before')",
];
test("every UCINET-style command runs in the browser build", async ({ page }) => {
  test.setTimeout(400000);
  await boot(page);
  const bad: string[] = [];
  for (const c of CMDS) {
    await run(page, c);
    const cell = page.locator(".cell").last();
    if ((await cell.getAttribute("class"))!.includes("failed")) bad.push(`${c}: ${(await cell.innerText()).slice(0, 200)}`);
  }
  expect(bad).toEqual([]);
});
