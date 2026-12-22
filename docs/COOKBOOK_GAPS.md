# Cookbook coverage audit (2026-12-22)

`python3 cookbooks/tools/uncovered.py` lists the commands no cookbook names:
341 of 798. Most need no recipe of their own: export formats, low-level
helpers, interface widgets, older layouts. The families below are analyses
a reader would look for and not find.

## Worth a recipe (in priority order)

| # | Family | Commands | Where | Recipe idea |
|---|---|---|---|---|
| 1 | Dependency transforms | `collapseBy(strongcomponent)` (not `condenseGraph`, which removes leaves and chains), `transitiveReduction`, `transitiveClosure`, `isAcyclic` | software | Collapse import cycles into single nodes, then keep only the imports that aren't implied by others: the layer diagram architects draw |
| 2 | Communities that use attributes or overlap | `cesnaClusters`, `bigclamClusters`, `codaClusters`, `egoSplitClusters`, `louvainLevels` | sna / social | Communities from links and profile fields together (CESNA); overlapping memberships (BigCLAM); in- and out-communities on a directed network (CoDA); communities at several scales (`louvainLevels`) |
| 3 | What kind of graph is this? | `graphTests`, `isTree`, `isBiconnected`, `isTriconnected`, `isOuterplanar`, `girth`, `cycleCounts`, `isSimple` | core | One table of graph properties, and what each means for layout and analysis (trees, planar, 2-/3-connected) |
| 4 | Find a pattern | `findPattern`, `findNodes`, `findEdges` | investigations | Search for a suspicious template (two people, one phone, claims through the same doctor) by subgraph matching |
| 5 | Predict or rank from the network | `nodeRegression`, `rankFromPreferences` | sna / organizations | Does network position predict an attribute (tenure, performance)? Rank nodes from a few known comparisons |
| 6 | Influence and complex contagion | `collectiveInfluence`, `bootstrapPercolation`, `secondOrderCentrality` | epidemiology / sna | Add to "Whom to vaccinate first?" and "Simple and complex contagion" as variations |
| 7 | Layouts for particular shapes | `treemapLayout`, `bubbleTreeLayout`, `concentricLayout`, `multipartiteLayout`, `centralityLayout`, `focusLayout`, `tutteLayout`, `pivotMDSLayout`, `drlLayout`/`lglLayout`/`sgdLayout`, `routeEdges` | core | "Which layout for which network": trees, levels, a focus node, very large graphs, and clean edge routes |
| 8 | Classic random-graph models | `makeWattsStrogatz`, `makeGeometricRandom`, `makeRandomRegular`, `makeRMat`, `makeBarabasiAlbertAging` | sna "Which random graph does it look like?" | Variations: small worlds, spatial networks, regular graphs |
| 9 | Figures for a paper | `drawText`/`drawLine`/`drawRect`, `labelPlacement`, `labelOutlines`, `Legend`/`GradientLegend`, `exportTikZ`, `exportEPS`, `printFigure` | core "Export a figure" | Annotate, place a legend, export vector or LaTeX |
| 10 | More than color | `shapeBy`, `lineStyleBy`, `arrowheadBy`, `edgeMarkBy`, `borderBy`, `labelSizeBy`, `defineStyle`/`applyStyle` | core "Color, size and shape by data" | Variations: shapes, dashes, markers and saved styles |
| 11 | Moving networks between tools | `makeFromMatrix`, `makeFromGephi`, `makeFromJSON`, `makeFromFolder`, `exportGraphML`, `exportGEXF`, `exportPajek`, `exportGML` | core "Open a network file" | Variation: the formats other tools read and write, and what each keeps |
| 12 | Two-mode charts and comparisons | `correspondenceAnalysis`, `plotUpset`, `plotParallel`, `plotScatterMatrix` | sna two-mode / core charts | Correspondence analysis of women × events; UpSet for overlapping groups |
| 13 | Roles beyond RolX | `roleClusters`, `roleEmbed` | sna roles | Variation on the RolX recipe |
| 14 | Existence intervals | `searchOverlap`, `searchContained`, `getRange`, `setNodeAppearAfter`, `sideBySide` | core "Show a network as of a date" | Who was present at the same time |

## Fine without a recipe

- The remaining export and import formats (`exportDL`, `exportDOT`, `exportSIF`,
  `exportTGF`, `exportTLP`, `exportVNA`, `exportXGMML`, `exportRDF`,
  `exportMermaid`, `makeFromTGF`, `makeFromTLP`, `makeFromVNA`,
  `makeFromMermaid`, Pajek `read*`/`export*` partition files): one
  representative in recipe 11 is enough; the manual lists them.
- Older and duplicate layouts (`jSpringLayout`, `jfrLayout`, `jkkLayout`,
  `isomLayout`, `gemLayout`, `springLayout`, `sugiyamaLayout2`,
  `weighted*Layout`, `physicsLayout`) and layout plumbing (`moveLayout`,
  `rotateLayout`, `translateLayout`, `stopLayout`, `centerAfterLayout`).
- Interface widgets and events (`Menu`, `Tabs`, `TextField`, `onSelect`,
  `getTimer`): covered by the manual and the capstones' own code.
- Housekeeping (`redo`, `saveHistory`, `setTimeLimit`, `extensions`,
  `installPackage`, `setApiKey`, message queue commands, slide editing).

## Status (2026-12-22)

Items 1–14 done, as new recipes or variations ("From cycles to layers",
"What kind of graph is this?", "Layouts for particular shapes", "Groups made
of ties and traits", plus variations across core, sna, software,
investigations and epidemiology). `rankFromPreferences` followed Agarwal's
own test cases: "Rank papers from a few judgements" (text) and "Rank genes
from a few known ones" (biology). Skipped: `setNodeAppearAfter` (a morph timing knob),
`condenseGraph` (only a pitfall note).

Second pass (2026-12-22): new recipes "How sure is the ranking?" and
"Advice, work and friendship: kinds of tie compared" (sna), "What if some
links are wrong?" (investigations), "Thin a dense network" (core);
variations for spinglassClusters (signed), generalizedCore, kBrace,
edgeStrength/strengthClusters, fluid/eigenvector/voronoi/biComponent/
convolution/dbscan/optimalClusters, groupsOfSize, mds, makeBlockModel and
the random generators, keepStrongest/removeLeaves/shortcutNodes, strahler.
oraStats (rewritten to ORA's definitions): "The chart, the advice and the
friendships as architectures" (organizations). Skipped: lombardiness.

