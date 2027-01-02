# Gython API reference

Generated from the docstrings by `py/tools/gen_api_docs.py`; do not edit by hand.
In the console, `help(name)` shows the same text, and hovering a command name
in an executed cell shows it as a tooltip.

Commands can be called without parentheses when they take no arguments
(`gemLayout` is `gemLayout()`). Colors are names (`red`), `"r,g,b[,a]"` or `"#rrggbb"`.

## Contents

- [Graph structure, loading and saving, mapping, view](#graph-structure-loading-and-saving-mapping-view) (525)
- [Undo, redo, history and logging](#undo-redo-history-and-logging) (6)
- [Statistics, communities, filters and paths](#statistics-communities-filters-and-paths) (32)
- [Clustering and generators](#clustering-and-generators) (12)
- [More measures: Katz, prestige, bridging, cliques, MDS, k-brace; field tools and generators](#more-measures-katz-prestige-bridging-cliques-mds-k-brace;-field-tools-and-generators) (19)
- [More clustering: Chinese Whispers, MCL, DBSCAN, MCODE, overlapping communities](#more-clustering-chinese-whispers-mcl-dbscan-mcode-overlapping-communities) (12)
- [Comparing layers (multiplex), edge curvature, how sure a centrality ranking is](#comparing-layers-multiplex-edge-curvature-how-sure-a-centrality-ranking-is) (2)
- [Structure: bridges, cut nodes, backbones, directed graphs, mixing, comparing partitions](#structure-bridges-cut-nodes-backbones-directed-graphs-mixing-comparing-partitions) (19)
- [Cohesive subgroups, Krackhardt hierarchy, CONCOR/REGE positions, line graphs, sliding windows](#cohesive-subgroups-krackhardt-hierarchy-concor/rege-positions-line-graphs-sliding-windows) (19)
- [Centralization, reach, power and group centrality; ego-network composition (UCINET)](#centralization-reach-power-and-group-centrality;-ego-network-composition-ucinet) (7)
- [Signed networks: balance scores, signed degree and centralities, signed blockmodels (signnet)](#signed-networks-balance-scores-signed-degree-and-centralities-signed-blockmodels-signnet) (11)
- [Bayesian block models: nested SBM, posterior sampling of partitions (Peixoto)](#bayesian-block-models-nested-sbm-posterior-sampling-of-partitions-peixoto) (2)
- [Entropy analysis of multivariate network data: dyad and triad variables, divergence tests (netropy)](#entropy-analysis-of-multivariate-network-data-dyad-and-triad-variables-divergence-tests-netropy) (6)
- [Adjacency matrix and walk counts, complement graph, distances between graphs, Euler paths](#adjacency-matrix-and-walk-counts-complement-graph-distances-between-graphs-euler-paths) (5)
- [sna: Gil-Schmidt, prestige, flow and load betweenness, structure statistics, informant consensus, bbnam](#sna-gil-schmidt-prestige-flow-and-load-betweenness-structure-statistics-informant-consensus-bbnam) (7)
- [networkx bridge and sample graphs](#networkx-bridge-and-sample-graphs) (4)
- [igraph: communities, large-graph layouts, similarity, patterns, cuts and flows](#igraph-communities-large-graph-layouts-similarity-patterns-cuts-and-flows) (32)
- [Graphviz layouts: dot, neato, sfdp, fdp, circo, twopi, osage; overlap removal](#graphviz-layouts-dot-neato-sfdp-fdp-circo-twopi-osage;-overlap-removal) (10)
- [ELK layouts (Eclipse Layout Kernel): layered, trees, radial, stress, force, packing](#elk-layouts-eclipse-layout-kernel-layered-trees-radial-stress-force-packing) (1)
- [Cola layout (WebCola): constrained stress layout, no overlaps, flow](#cola-layout-webcola-constrained-stress-layout-no-overlaps-flow) (1)
- [CiSE: clusters drawn as circles](#cise-clusters-drawn-as-circles) (1)
- [Layouts](#layouts) (38)
- [Spatial networks: proximity graphs (Gabriel, Delaunay, nearest neighbors) and interaction models (gravity, Rihll-Wilson, radiation)](#spatial-networks-proximity-graphs-gabriel-delaunay-nearest-neighbors-and-interaction-models-gravity-rihll-wilson-radiation) (3)
- [Structure-aware layout (motifLayout, after LUMINA)](#structure-aware-layout-motiflayout-after-lumina) (1)
- [More layouts: multipartite, concentric, ordered, circle packing, isometric layers](#more-layouts-multipartite-concentric-ordered-circle-packing-isometric-layers) (8)
- [Display: hulls, legends, background, edges, labels, selection, export](#display-hulls-legends-background-edges-labels-selection-export) (55)
- [Styles and visual mappings](#styles-and-visual-mappings) (15)
- [Pie nodes, borders and edge bundling](#pie-nodes-borders-and-edge-bundling) (6)
- [Grouping: collapse and expand](#grouping-collapse-and-expand) (10)
- [Several graphs: subgraphs and tabs](#several-graphs-subgraphs-and-tabs) (9)
- [Time: ranges, years and the timeline](#time-ranges-years-and-the-timeline) (1)
- [Presentations (slides)](#presentations-slides) (6)
- [Data from the web: URLs, SPARQL, NDEx, Neo4j, packages](#data-from-the-web-urls-sparql-ndex-neo4j-packages) (18)
- [Standalone web pages (exportHTML)](#standalone-web-pages-exporthtml) (2)
- [Live graph streams (Gephi streaming protocol)](#live-graph-streams-gephi-streaming-protocol) (2)
- [AI assistants (MCP bridge)](#ai-assistants-mcp-bridge) (2)
- [Cytoscape formats: SIF, NNF, Cytoscape.js JSON, CX/CX2, XGMML, .cys sessions](#cytoscape-formats-sif-nnf-cytoscape.js-json-cx/cx2-xgmml-.cys-sessions) (7)
- [Biology formats: PSI-MI (MITAB, XML), SBML, BioPAX, KEGG KGML, WikiPathways GPML](#biology-formats-psi-mi-mitab-xml-sbml-biopax-kegg-kgml-wikipathways-gpml) (7)
- [Import and export: Excel, RDF, Bluesky, JSON, KML, shapefiles, standalone HTML](#import-and-export-excel-rdf-bluesky-json-kml-shapefiles-standalone-html) (8)
- [States and morphing](#states-and-morphing) (21)
- [Ranges (existence intervals)](#ranges-existence-intervals) (14)
- [Charts](#charts) (12)
- [Interface building (panels, widgets, timers, events)](#interface-building-panels-widgets-timers-events) (29)
- [Sessions and apps](#sessions-and-apps) (3)
- [Checking an install (selfCheck)](#checking-an-install-selfcheck) (1)
- [Statistical results: fit >> table, compare models](#statistical-results-fit->>-table-compare-models) (1)
- [Tests and scores: ROC and AUC, adjusted p-values, local false discovery rates, ranks](#tests-and-scores-roc-and-auc-adjusted-p-values-local-false-discovery-rates-ranks) (4)
- [SQL](#sql) (1)
- [Output formats: tables, summaries and counts in the console](#output-formats-tables-summaries-and-counts-in-the-console) (4)
- [Colors](#colors) (5)
- [Color scales: ColorBrewer, viridis, turbo, Tableau and more](#color-scales-colorbrewer-viridis-turbo-tableau-and-more) (3)
- [Examples](#examples)
- [Fields](#fields)
- [Gython syntax](#gython-syntax)

## Graph structure, loading and saving, mapping, view

### `add(seq)`

Re-add removed nodes/edges.

**Arguments**

- `seq`: the removed node, edge, or set or list of them

Example: add(g.deleted)

### `addCycle(nodes, directed=False, **attrs)`

Add edges around a list of nodes, as addPath does, and one more from
the last back to the first (networkx's add_cycle). Returns the new
edges.

**Arguments**

- `nodes`: the nodes in order (nodes or names)
- `directed`: true points each edge to the next node

Example: addCycle([0, 1, 2, 3])

### `addDirectedEdge(source, target, **attrs)`

Add a directed edge from source to target. Extra keyword arguments
set its fields. A name with no node yet adds the node.

**Arguments**

- `source`: the node the edge starts at (a node or its name)
- `target`: the node the edge points to (a node or its name)

### `addEdge(source, target, **attrs)`

Add an undirected edge between two nodes. Extra keyword arguments
set its fields. A name with no node yet adds the node.

**Arguments**

- `source`: one end: a node or a node's name
- `target`: the other end: a node or a node's name

Example: addEdge(v1, v2, weight=3)

### `addEdgeField(name, type='VARCHAR', default=None)`

Create an edge field (or return the one already there).

**Arguments**

- `name`: the field's name (a valid identifier)
- `type`: VARCHAR (text), INTEGER, DOUBLE, BOOLEAN or LIST
- `default`: value for edges that have not set it

Example: addEdgeField("kind", VARCHAR, "")

### `addNode(name, **attrs)`

Add a node (or return the existing one with that name). Extra
keyword arguments set its fields, e.g. addNode("a", color=red); a
field that doesn't exist yet is made, typed by the value.

**Arguments**

- `name`: the new node's name, or a removed node to put back with its field values

Example: addNode("zed", website="zed.org")

### `addNodeField(name, type='VARCHAR', default=None)`

Create a node field (or return the one already there).

**Arguments**

- `name`: the field's name (a valid identifier)
- `type`: VARCHAR (text), INTEGER, DOUBLE, BOOLEAN or LIST
- `default`: value for nodes that have not set it

Example: addNodeField("score", DOUBLE, 0)

### `addPath(nodes, directed=False, **attrs)`

Add edges along a list of nodes: the first to the second, the
second to the third, and so on (networkx's add_path). Names with no
node yet add the nodes. Extra keyword arguments set the edges'
fields. Returns the new edges.

**Arguments**

- `nodes`: the nodes in order (nodes or names)
- `directed`: true points each edge to the next node

Example: addPath(["a", "b", "c", "d"])

### `addTwoMode(filename, a, b, classes=('agent', 'task'), weight=None, relation=None)`

Adds a table of ties, one row per pair, to the current graph as one block
of a meta-network. A value matches an existing node of its class by label
or name; others become new nodes with their class set. Unlike
makeFromTwoMode, which replaces the graph, this adds to it.

**Arguments**

- `filename`: the table (CSV) of ties
- `a`: column whose values are nodes of the first class
- `b`: column whose values are nodes of the second class
- `classes`: the two classes, (class of a, class of b)
- `weight`: a numeric column to use as the edge weight (repeated rows add up) (default: none)
- `relation`: value for the edges' `relation` field (default: none)

Example: addTwoMode("assignments.csv", "person", "task")

### `addUndirectedEdge(source, target, **attrs)`

Add an undirected edge between two nodes, as addEdge does. Extra
keyword arguments set its fields. A name with no node yet adds the
node.

**Arguments**

- `source`: one end: a node or a node's name
- `target`: the other end: a node or a node's name

### `adoptionCurve(time, weight=None, direction=None, exposure='share', periods='trend', covariates=None)`

Follow an innovation through the network. Returns a table with a
row per period (each distinct adoption time): adopters, cumulative,
share (of all nodes: the S-shaped curve), atRisk (not yet adopted),
hazard (adopters / atRisk) and exposure (the mean share of contacts
who had already adopted, among those at risk). Prints a Bass fit
(p: adopting on one's own, q: by imitation) and a discrete-time
logistic regression of adopting in a period on exposure at its start,
with a linear time trend, among those at risk: is exposure tied to
adopting beyond the general rise over time? As netdiffuseR's
diffreg, the regression starts at the second period (the first has
no earlier adopters to be exposed to) and nodes without contacts
are in it with exposure 0.

**Arguments**

- `time`: node field with when each node took the innovation up (a number or a date; empty: never)
- `weight`: edge field that weighs each contact (default: all count the same)
- `direction`: on directed ties, which nodes count as contacts: "out" (the nodes it points to, the default), "in" (those pointing to it) or "both"; on undirected ties, all neighbours
- `exposure`: in the regression: "share" of contacts who had adopted (the default) or "count", their number (total weight), as netdiffuseR's exposure(normalized=FALSE)
- `periods`: in the regression: "trend" (a linear time trend, the default) or "fixed" (a dummy for each period: period fixed effects, as factor(per))
- `covariates`: node fields to add to the regression (numbers), e.g. [city]

Example: adoptionCurve(adopted)

### `adoptionInfluence(time, window=3, direction=None)`

Ask, for each adopter, how closely its adoption follows its
contacts' and leads theirs (Myers 2000; Valente et al. 2015), counting
an adoption k periods away as 1/k:

```
susceptibility   of those who adopted 1..window periods before
                 it, the (1/k-weighted) share who were its contacts
infectiousness   of those who adopted 1..window periods after it,
                 the share who count it as a contact
```

Each runs 0..1; empty when nobody adopted in the window, or for
non-adopters. A high infectiousness with many adopters in the
window is telling; with one or two it is noise. Contacts are
unweighted. Returns the adopters, most infectious first.

**Arguments**

- `time`: node field with when each node adopted (a number or a date; empty: never)
- `window`: how many periods back and ahead to look (days, for dates)
- `direction`: which nodes count as contacts, as in adoptionCurve: "out", "in" or "both"

Example: adoptionInfluence(adopted, window=3)

### `adoptionThresholds(time, weight=None, direction=None)`

Store in `threshold` each adopter's exposure when it adopted
(Valente 1996): the share of its contacts who had adopted strictly
before it. Empty for those who never adopted or have no contacts. Each
adopter's `adopter_type` crosses time with threshold: "early, low
threshold", "early, high threshold", "late, low threshold" or "late,
high threshold", early and low meaning below the adopters' mean.
Early adopters with high thresholds held out against little;
late ones with low thresholds held out though their contacts had
adopted. Returns the adopters in order of adoption.

**Arguments**

- `time`: node field with when each node adopted (a number or a date; empty: never)
- `weight`: edge field that weighs each contact (default: all count the same)
- `direction`: which nodes count as contacts, as in adoptionCurve: "out", "in" or "both"

Example: adoptionThresholds(adopted) >> table(adopted, threshold, adopter_type)

### `alignNodes(side='left', nodes=None)`

Lines up nodes along one side, like the align buttons of a drawing
program.

**Arguments**

- `side`: "left" (default), "right" or "center" give them the same x; "top", "bottom" or "middle" the same y. left lines them up on the leftmost left edge (and so on); center and middle use the middle of the nodes' bounding box
- `nodes`: the nodes to align (default: the selected nodes, or all nodes if none are selected)

### `anova(*fits)`

The analysis of deviance of one or more ergm fits, as R's anova: a
row for the null model (every coefficient 0), then one per fit with its
degrees of freedom and the deviance it explains over the row before,
its residual degrees of freedom and deviance, and the chi-squared test
of the change. Fits of the same network, simplest first. Poisson
fits with terms linear in the values (fit as a Poisson regression)
start from glm's null model instead, the intercept alone, as R's
anova of the glm. Show it with >> table.

**Arguments**

- `fits`: one or more ergm(...) fits (or a list of them)

Example: anova(fit) >> table

### `autocorrelation(field, permutations=1000, seed=0)`

Measure whether tied nodes have similar values of a numeric node
field: Moran's I (like a correlation across the ties: above its
expected value -1/(n-1) when neighbors are alike) and Geary's C (from
squared differences across the ties: below 1 when neighbors are
alike). p-values from shuffling the values among the nodes. Returns
{"moran": {...}, "geary": {...}}, each with observed, expected,
nullMean, range95 and p.

**Arguments**

- `field`: the numeric node field
- `permutations`: how many shuffles for the p-values
- `seed`: random seed, for repeatable results

### `autologistic(y, predictors=None, centered=True, name='autologistic_p')`

Fit an autologistic model to a 0/1 node field: a logistic
regression in which each node's chance of a 1 also leans towards its
neighbours' values, logit P(y_i = 1 | the rest) = intercept + x_i b
+ eta sum_j (y_j - mu_j) over i's neighbours. Centred (the default,
Caragea and Kaiser 2009; R's ngspatial::autologistic), mu_j is node
j's chance with no neighbour effect, so b keeps its plain logistic
meaning; not centred (Besag 1975), mu_j = 0 and eta counts the
neighbours with a 1. Fitted by maximum pseudolikelihood; ties count
in both directions; nodes missing a value are left out with their
ties. Stores each node's fitted chance given its neighbours in a
node field and returns the coefficients (eta among them), the log
pseudolikelihood and the training error (share of nodes on the wrong
side of 0.5). No standard errors: pseudolikelihood ones are too
small; simulate from the fit with simulateAutologistic to judge.

**Arguments**

- `y`: the 0/1 (or true/false) node field
- `predictors`: a list of numeric node fields (default: none, only an intercept)
- `centered`: false fits Besag's uncentred model
- `name`: the node field that gets the fitted chances

Example: autologistic(ICSC), autologistic(ICSC, [degree], centered=false)

### `averageEdgeColor(edges=None)`

Color edges the average of their endpoint colors.

**Arguments**

- `edges`: the edges to color (default: all edges)

### `backboneLayout(keep=0.2, length=50)`

Lays the graph out by its backbone, the edges most embedded in dense
groups (quadrilateral Simmelian backbone, Nocaj, Ortmann & Brandes 2015;
graphlayouts' layout_as_backbone): edges are weighted by the quadrangles
they're in, re-weighted by how much their ends' strongest neighbors
overlap, and the strongest share plus every maximum spanning tree is laid
out by stress. Hidden groups in a hairball come apart. Every edge stays
drawn; the edge field backbone says which ones shaped the layout, e.g.
(backbone == false).color = '200,200,200,60'.

**Arguments**

- `keep`: the share of the strongest edges kept (default 0.2)
- `length`: pixels per hop (default 50)

### `backboneShuffle(methods=None, runs=20, alpha=0.05, seed=0, weight='weight', inline=False)`

Chart how many edges each backbone keeps from the real weights
against the same edges with their weights shuffled (the same
topology, the weights' signal gone): a filled dot for the real
weights, a hollow one for the shuffles' mean and a bar for their
range. A method that keeps about as much from shuffled weights is
finding noise. Methods that keep a set share (threshold,
strongest, ...) keep the same number either way and are left out.
The graph isn't changed.

**Arguments**

- `methods`: the bestBackbone methods to try (default: those bestBackbone tries whose size depends on the weights)
- `runs`: how many shuffles
- `alpha`: the significance level of the methods with p-values
- `seed`: random seed of the shuffles
- `weight`: the edge field holding the weights
- `inline`: true draws the chart in the console under the cell, not in the dock

Example: backboneShuffle(["disparity", "noise", "marginal"], runs=50)

### `backboneSweep(methods=None, measure='giant', points=20, weight='weight', inline=False)`

Chart how a backbone measure changes as each backbone grows from a
few edges to all of them (after Keegan's "How large should the
backbone be?"): a line per ranked method, the share of edges kept
across, the measure up. Methods with a size of their own (spanning,
pathfinder, metric, ultrametric, pmfg, doubly_stochastic) are single
squares; a cross marks where the methods with p-values stop at
alpha = 0.05. The graph isn't changed.

**Arguments**

- `methods`: the bestBackbone methods to draw (default: those bestBackbone tries)
- `measure`: one of bestBackbone's measures (default "giant", the share of nodes in the largest component)
- `points`: how many sizes each ranked method is cut at
- `weight`: the edge field holding the weights
- `inline`: true draws the chart in the console under the cell, not in the dock

Example: backboneSweep(["disparity", "noise", "threshold"], "communities")

### `bergm(formula, priorMean=0, priorSD=10, chains=None, iterations=1000, burnin=100, aux=1000, gamma=0.5, seed=0, constraints=None, bipartite=None, chart=False)`

Fits a Bayesian ERGM, as statnet's Bergm: instead of one estimate
per term it samples the posterior distribution of the coefficients
given the network and a normal prior, by Caimo & Friel's (2011)
exchange algorithm. Several chains move together (adaptive direction
sampling); each step simulates a network at the proposed
coefficients, so no likelihood is ever computed. The result prints
Bergm's summary: posterior mean, sd, the naive and time-series
(autocorrelation-aware) standard errors of the mean, and quantiles.
fit.coef and fit.se are the posterior means and sds, fit.draws the
sample; ergmGOF(fit) is Bergm's bgof (each simulated network from
its own posterior draw) and ergmDiagnostics(fit) draws the traces.

**Arguments**

- `formula`: the model's terms, as in ergm (no offset() or curved terms: gwesp(0.5) with its decay fixed works)
- `priorMean`: the prior means: a number for every coefficient, a list, or {"edges": -2} (default 0)
- `priorSD`: the prior standard deviations, likewise (default 10, Bergm's prior.sigma of 100)
- `chains`: how many chains (default twice the coefficients, at least 4)
- `iterations`: draws kept from each chain
- `burnin`: iterations dropped from each chain first, while the move size gamma is tuned toward 25% acceptance
- `aux`: tie toggles per auxiliary network: raise it for larger networks
- `gamma`: the starting move size
- `seed`: random seed
- `constraints`: as in ergm
- `bipartite`: as in ergm
- `chart`: true draws each coefficient's trace and density

Example: fit = bergm(edges + kstar(2), iterations=2000)

### `bestAttack(methods=None, target=0.1, reinsert=False, weights=None)`

Runs several dismantling attacks (dismantle) and ranks them by how fast
they break the network: auc (area under the largest-piece curve up to the
target; lower) and removed (the share of nodes it took; lower). Each
attack's order is kept in the field attack_1, attack_2, ...; click a
method's name to color by it. The graph isn't changed.

**Arguments**

- `methods`: your own list of dismantle calls as strings, e.g. paramGrid(dismantle, method=["ci", "corehd"], reinsert=[false, true]) (default: degree, adaptive degree, betweenness, adaptive betweenness, collective influence with l=1 and 2, CoreHD and random failures)
- `target`: passed to each attack that doesn't set its own (default 0.1)
- `reinsert`: true passes reinsert=true to each attack that doesn't set it
- `weights`: how much each measure counts in the ranking, as in bestLayout: a dict such as {"auc": 2, "removed": 1}, or one measure's name to rank by it alone

### `bestBackbone(methods=None, keep=0.2, weight='weight', weights=None, apply=True, name='backbone', alpha=None, fdr=False, gallery=False)`

Extract several backbones (the edges that matter most) and rank them
by what they preserve. Direction is ignored and parallel edges are
added up. Each backbone is kept as the edge field backbone_<method>
(click a method's name to highlight it over the faded graph).

**Arguments**

- `methods`: the methods to try, from the list below (default: all that suit the graph)
- `keep`: the share of edges the ranked methods keep (0 to 1), so they're compared at the same size
- `weight`: the edge field holding the weights
- `weights`: how much each measure counts, as in bestLayout, or a measure's name to rank by that alone
- `apply`: true copies the winner into the edge field name and highlights its edges over the faded graph (showAll() ends that)
- `name`: the edge field the winner is copied into
- `alpha`: a significance level: the filters with p-values (disparity, noise, marginal, lans, ecm, polya) then keep every edge whose p-value is below it (marginal: at most it) instead of a share, and store the p-values in the edge fields pvalue_<method>
- `fdr`: true adjusts those p-values for testing every edge at once (Benjamini-Hochberg false discovery rate) before alpha is applied and before they are stored
- `gallery`: true opens a picture of each backbone, best first, its edges dark over the light gray graph; click one to highlight it

Methods:

```
disparity      edges carrying an unusual share of a node's strength
               (Serrano et al. 2009): p = (1 - w/s)^(k - 1) at the
               end where it is smallest
noise          the noise-corrected backbone (Coscia & Neffke
               2017): weight beyond what the ends' strengths
               predict, in standard deviations of its Bayesian
               estimate; with alpha, the paper's binomial p-value
               (weights rounded to whole numbers)
marginal       the marginal likelihood filter (Dianati 2016), for
               weights that count something: p = the chance of w or
               more of the T = total weight draws landing on the
               pair, each with probability s_i s_j / 2T^2 (weights
               rounded to whole numbers; tried only when named)
lans           each edge against its own ends' weights, no model
               assumed (Foti et al. 2011): p = the share of an
               end's edges that are heavier; keeps every node
threshold      the heaviest edges
strongest      each edge's best rank among either end's edges
               (as keepStrongest)
quadrilateral  edges embedded in many 4-cycles (Nocaj et al. 2015;
               ignores weights; as backboneLayout)
local_degree   each node keeps its links to its best-linked
               neighbors (Hamann et al. 2016; ignores weights)
lspar          each node keeps its links to the neighbors it shares
               most neighbors with (L-Spar, Satuluri et al. 2011;
               ignores weights)
spanning       a maximum spanning tree (its own size)
pathfinder     PFNET(r=inf), the union of maximum spanning trees
               (its own size, as pathfinder)
```

threshold and lans are tried only when the weights differ,
local_degree and lspar only when they don't. Tried only when named:

```
ecm            the enhanced configuration model filter (Gemmetto
               et al. 2017): the chance of the weight under a
               model keeping every node's degree and strength
               (counts; up to 1500 nodes)
polya          the Polya urn filter (Marcaccioli & Livan 2019),
               with its reinforcement fitted by maximum
               likelihood (counts)
metric         the metric backbone (Simas et al. 2021): edges no
               indirect path beats, distance = 1/weight (its own
               size; as pathfinder(r=1))
ultrametric    the ultrametric backbone, the same edges as
               pathfinder under its other name
doubly_stochastic  weights scaled so every node's sum is 1, then
               the strongest until each component holds together
               (Slater 2009); fails when no scaling exists, as
               when two leaves hang off one node
pmfg           the planar maximally filtered graph (Tumminello et
               al. 2005): heaviest edges first, each kept if the
               graph stays planar (3(n - 2) edges; slow past a few
               thousand edges)
```

Measures (higher is better):

```
edges        share of edges kept (lower: a backbone should be small)
weight       share of the total weight kept
nodes        share of linked nodes still linked
giant        share of nodes in the largest component
strength     how well node strengths keep their order (Spearman)
communities  how alike Louvain communities are before and after (NMI)
reachability share of node pairs still joined by a path, over the
             share before
components   components before over components after (isolated
             nodes count)
entropy      how close the weight values' Shannon entropy stays
             (the smaller over the larger)
weight_ks    1 - the Kolmogorov-Smirnov distance between the
             weights before and after
degree_ks    the same for the degrees
transitivity how close transitivity stays (smaller over larger)
```

The last six follow Yassin et al.'s comparisons of backbone methods
(2023, 2025). When the edges' weights are all the same, weight,
entropy and weight_ks aren't scored. With weights, each method's
row also keeps the measures of a weight cut keeping as many edges
(what it should beat), which plotBest draws as its baseline;
backboneSweep and backboneShuffle chart the methods further.

### `bestBundling(methods=None, strength=0.85, weights=None, apply=True, gallery=False)`

Bundle the edges with several methods (as bundleEdges) and keep the
best. The whole search is one undo step.

**Arguments**

- `methods`: the methods to try, from: mingle, fdeb, path (default: all)
- `strength`: 0 to 1: how far each pulls toward its bundles
- `weights`: how much each measure counts, as in bestLayout, or a measure's name to rank by that alone
- `apply`: false only compares: the edges stay as they were
- `gallery`: true opens a picture of each method's bundled edges, side by side, best first; click one to bundle with it

Measures (higher is better):

```
ink         the share of ink saved over straight edges: the drawing
            is cut into a grid (500 cells across) and the cells the
            edges pass through are counted
distortion  how much longer edges get: the mean ratio of each drawn
            edge's length to its straight length (lower)
```

time (seconds) is reported but not scored.

Example: bestBundling(["mingle", "path"])

### `bestClusters(methods=None, weights=None, apply=True, truth=None, seeds=3, each=None, name='best_class', consensus=False, weight=None, gallery=False)`

Run several community-detection methods and rank their partitions,
returning a table best first (score 1 = best on every measure, 0 =
worst). Each method keeps its own field (louvain_class, ...); click a
method's name in the table to color by it.

**Arguments**

- `methods`: the methods to try, as commands: ["louvainClusters(resolution=2)", "sbmClusters(count=4)"] (default: louvainClusters, leidenClusters, infomapClusters, walktrapClusters, fastGreedyClusters, labelPropagationClusters and eigenvectorClusters)
- `weights`: how much each measure counts, as in bestLayout: {"modularity": 2, "agreement": 0}, or a measure's name to rank by that alone (default: balanced as below)
- `apply`: true copies the winner into the field name
- `truth`: a node field of known groups; scores the truth measure (and only it, unless you give weights)
- `seeds`: runs per method for stability (1 skips it)
- `each`: stop a method after this many seconds (only methods that report progress notice it; default: no limit)
- `name`: the node field the winner is copied into
- `consensus`: true also ranks a "consensus" row: the methods' partitions combined as consensusClusters(fields=...) does (each method counts once), stored in consensus_class. Its stability comes from combining each seed's reruns. It sits in the middle of the methods, so it tends to win on agreement; weights={"agreement": 0} drops that edge
- `weight`: an edge field of tie strengths, passed to the methods that take weight= and used by the measures (default: unweighted, every edge 1)
- `gallery`: true opens a picture of each method's clusters, side by side, best first: nodes in its cluster colors, each cluster outlined by its convex hull ("ellipses" draws ellipses 2 standard deviations out instead); click one to color the graph by it

Measures (undirected; weighted with weight=):

```
modularity   edges inside clusters beyond chance (higher)
conductance  share of each cluster's edges that leave it, mean over
             nodes (lower)
coverage     share of the edge weight inside clusters (higher; not
             scored unless weighted: one big cluster covers everything)
singletons   share of nodes alone in a cluster (lower)
stability    how alike runs with other seeds are (NMI; higher);
             a method without a seed= option counts as 1
agreement    how alike it is to the other methods (mean NMI; higher)
truth        NMI with known groups, with truth=field (higher)
```

Modularity favors methods that maximize modularity, so the default
balances it against conductance, singletons, stability and agreement.

### `bestCommunication(target, measures=None, weight='weight', length=None, position=None, pairs='all', weights=None)`

Asks which model of communication best explains a relation between
nodes, e.g. functional connectivity read with readMatrix: it computes
each communication matrix and ranks them by the Spearman correlation with
the target over pairs of nodes (the sign is flipped for measures where
less means more, such as path length, so higher is always better). Click
a measure to compute its matrix as m.

**Arguments**

- `target`: the matrix to explain, e.g. readMatrix("fc.csv")
- `measures`: a list of communication measures to try, or one (default: all of them)
- `weight`: the edge field of connection strengths, as in communication
- `length`: the lengths path measures use, as in communication
- `position`: for "navigation": node fields giving the position, as in communication
- `pairs`: "all" pairs of nodes, or "unconnected": only pairs with no direct edge, where the models differ most (Goni et al. 2014)
- `weights`: how much each measure counts in the ranking, as in bestLayout (there is one, r)

Example: bestCommunication(fc)

### `bestEmbedding(methods=None, dims=8, hide=0.1, weights=None, apply=True, name='emb', seed=0)`

Embed the graph with several methods (as embed) and rank them by
how well the coordinates describe it. Direction and edge weights are
ignored.

**Arguments**

- `methods`: the methods to try, from: node2vec, spectral, svd, gsvd, random (default: all)
- `dims`: how many dimensions
- `hide`: the share of edges hidden for the link test (0 to 1)
- `weights`: how much each measure counts, as in bestLayout, or a measure's name to rank by that alone
- `apply`: true keeps the winner's coordinates in the node fields name0, name1, ...
- `name`: the fields' prefix
- `seed`: random seed for the hidden edges and the methods

Measures (higher is better):

```
auc          link prediction: each method embeds the graph with the
             hidden edges removed, and the cosine of two nodes'
             vectors scores the pair; the chance a hidden edge
             outscores an unlinked pair
communities  how alike k-means on the full graph's coordinates (as
             many groups as Louvain finds) and Louvain communities
             are (NMI)
```

time (seconds, both embeddings) is reported but not scored.

Example: bestEmbedding(["spectral", "svd"])

### `bestLayout(layouts=None, weights=None, apply=True, tries=1, gallery=False, cache=True)`

Tries several layouts from the current positions, measures each with
layoutStats(), and keeps the best one, returning a table of every
layout's statistics and score (1 = best on every measure, 0 = worst).
Every layout tried is kept as a saved state named after it, so
morph(kkLayout) (or clicking its name in the table) goes back to
it. The whole search is one undo step.

**Arguments**

- `layouts`: a list of layouts to try: commands, e.g. [kkLayout, frLayout, lglLayout], or calls with options in quotes, e.g. "forceAtlas2Layout(linLog=true)", "circleLayout(dept)" (the two can be mixed); default: up to 2,000 nodes, one quick layout from each family: forceAtlasGLayout (spring), forceAtlas2Layout(linLog=true) (energy), kkLayout (stress), lglLayout (multilevel) and motifLayout (structure first); above that, forceAtlasGLayout, frLayout, openOrdLayout and openOrdLayout(multilevel=true), plus forceAtlas2Layout(linLog=true) up to 20,000 nodes
- `weights`: how much each measure counts, e.g. {"crossings": 3, "overlaps": 0} (the others keep their defaults: 1, and 0 for edgeOrthogonality), or a measure's name to rank by that alone, e.g. "stress"
- `apply`: false only compares: the graph stays as it was
- `tries`: runs each layout that many times, the first from the current positions and the others from random ones, and keeps its best run
- `gallery`: true opens pictures of every layout tried, side by side, best first (stateGallery); click one to go back to it
- `cache`: false runs everything again instead of reusing remembered runs (for a layout with seed=None, say)

When labels are showing, labelClutter (labels sitting on a node,
edge or another label) is scored too, with every layout scaled to
the size of the drawing you started from, so spreading nodes far
apart doesn't win by shrinking the labels in comparison.
Columns: time (seconds) and displacement (how far the layout moved
nodes from where they started, after allowing for shifting, scaling
and turning; give it a weight to prefer layouts that keep your
drawing's shape) are reported but not scored.
Each layout is kept as a state named after it, so you can look:
morph(kkLayout) or loadState(kkLayout) (these restore the
whole graph as it was during the search).
Runs are remembered: running the same layout again from the same
positions, on a graph whose nodes, edges and data haven't changed
(colors don't count), reuses the result, so changing weights= or
adding layouts to the list only runs what's new. Running bestLayout
again on the drawing the last search left starts from where that
search started, so the layouts are compared from the same place.
To compare settings, give a grid: bestLayout(paramGrid(bigAngleLayout,
cosine=[0, 1, 3], sine=[0, 1, 3])); the table gets a column per
setting.

Example: bestLayout(weights={"crossings": 3})

### `bestLinks(methods=None, hide=0.1, folds=3, weights=None, count=20, add=False, seed=0)`

Compare link-prediction methods: for each of several rounds it hides
a share of the edges, scores the unlinked pairs from what's left with
every method, and measures how well the hidden edges come out on top,
as evaluateLinks does. Returns a table, best first; it then lists the
winner's top predictions (predictLinks). Click a method's name to list
its predictions. The graph isn't changed unless add=true.

**Arguments**

- `methods`: a list of predictLinks methods (default: "adamic_adar", "jaccard", "common", "resource"; "pa" also works)
- `hide`: the share of edges hidden in each round (0 to 1)
- `folds`: how many rounds to run
- `weights`: how much each measure counts, as in bestLayout, or a measure's name to rank by that alone
- `count`: how many of the winner's predictions to list
- `add`: true adds the winner's listed predictions as edges
- `seed`: random seed for which edges are hidden (round i uses seed + i)

Measures:

```
auc        how often a hidden edge outscores a pair that was never
           linked (0.5 is chance; higher)
precision  of the top-scored pairs, as many as were hidden, the
           share that are hidden edges (higher)
```

Both are means over the folds (aucSpread and precisionSpread give
their standard deviation).

### `bestModel(models=None, samples=5, weights=None, seed=0, each=None)`

Fit several random-graph models to the graph, draw sample graphs
from each and rank the models by how well their graphs match this one
(direction ignored; up to 2000 nodes). Returns a table, best first;
click a model's name to draw one of its graphs in a new tab (the
degree-corrected model has no generator).

**Arguments**

- `models`: the models to try: names from the list below, and/or generator calls (see below) (default: all built-in models)
- `samples`: graphs drawn from each model (or runs of each call)
- `weights`: how much each measure counts, as in bestLayout, or a measure's name to rank by that alone
- `seed`: random seed for the sampled graphs
- `each`: stop one generator call after this many seconds (default: no limit)

Models:

```
random         every pair joined with the same probability (Erdos-Renyi)
same degrees   expected degrees as in the graph (Chung-Lu)
blocks         stochastic block model, blocks from Louvain
degree blocks  degree-corrected block model (Karrer & Newman 2011)
scale-free     preferential attachment (Barabasi-Albert)
small-world    a rewired ring (Watts-Strogatz), rewiring chosen to
               match the clustering
```

Measures, each a gap between the models' graphs and this one (0 =
matches; lower is better):

```
degree         degree distributions (Kolmogorov-Smirnov distance)
clustering     mean clustering coefficient
paths          mean shortest-path length (relative)
assortativity  degree assortativity
giant          share of nodes in the largest component
modularity     the best (Louvain) modularity
aic            Akaike information criterion, for the models with a
               likelihood (not scored unless weighted; then the
               models without one rank last on it)
```

The block models' blocks are found, not counted as parameters, which
flatters their aic.
models can also hold generator calls, to fit a model's parameters
by trying them: bestModel(paramGrid(makeWattsStrogatz, n=34, k=[2, 4, 6],
p=[0.01, 0.1, 0.3])) runs each call `samples` times (with seed=0,
1, ... when it takes a seed, and without a layout) on a scratch graph,
so yours isn't touched, and ranks them with the built-in models
you list; the table has a column per parameter that varies. This is a
search by simulation, not a likelihood fit.

### `bestSample(methods=None, n=0.15, samples=3, seed=0, weights=None, gallery=False)`

Draws samples of the graph with several sampleGraph methods and ranks
them by how well a sample keeps the whole graph's shape (Leskovec &
Faloutsos 2006): each measure is 1 minus the Kolmogorov-Smirnov distance
between the sample's distribution and the whole graph's, averaged over
the samples. Direction is ignored. The graph isn't changed; click a
method's name to highlight one of its samples over the faded graph.

**Arguments**

- `methods`: the sampleGraph methods to try (default: all of them)
- `n`: how many nodes each sample has, or a share of the nodes (below 1; default 0.15)
- `samples`: how many samples each method draws (default 3)
- `seed`: random seed of the first sample (the next ones add 1)
- `weights`: how much each measure counts, as in bestLayout, or a measure's name to rank by that alone
- `gallery`: true opens a picture of each method's first sample, best first: its nodes and edges in color, the rest gray; click one to highlight it

Measures (higher is better):

```
degree      how alike the degree distributions are
clustering  how alike the local clustering coefficients are
hops        how alike the shortest path lengths are (from up to 50
            sources each)
components  how alike the component sizes are, as shares of the
            nodes (each node counts its own component)
```


Example: bestSample(["forestfire", "nodes", "randomwalk"])

### `bestSeeds(k=5, methods=None, model='cascade', beta=0.1, weight=None, samples=10000, seed=0, gallery=False)`

Picks k seed nodes several ways and ranks them by how far something
spreading from them is expected to reach: influenceMax's greedy picks
against simple rules (the k nodes with the highest degree, PageRank,
coreness, collective influence or betweenness, and k random nodes).
Reach is estimated, as in influenceMax, from reverse-reachable sets
(Borgs et al. 2014) drawn afresh, the same ones for every method.
Each method's seeds are kept in the node field seeds_<method> (1 for
its first pick, 2 for the next; 0 for the rest); hovering a method's
name previews them over the faded graph, clicking keeps that.

**Arguments**

- `k`: how many seed nodes each method picks (default 5)
- `methods`: the methods to try (default: all of them): influenceMax, degree, pagerank, coreness (k-core number, ties broken by degree), ci (collective influence, radius 2), betweenness, random. The rules ignore direction; the spread follows it
- `model`: "cascade" or "linear", as in influenceMax
- `beta`: the chance of passing it along an edge, for "cascade" (default 0.1)
- `weight`: an edge field of contact weights, as in influenceMax
- `samples`: how many reverse-reachable sets estimate reach (default 10000)
- `seed`: random seed
- `gallery`: true opens a picture of each method's seeds, best first: the seeds in red, the other nodes from gray to orange by how likely they are to be reached; click one to highlight its seeds

Measures (higher is better):

```
spread  the expected number of nodes reached, seeds included
```


Example: bestSeeds(10, model="linear")

### `bestSummary(methods=None, k=10, by=None, weights=None, apply=True, seed=0, gallery=False)`

Summarize the graph several ways and rank the summaries by how well
they describe it. Each summary is a model of which pairs are linked:
structures (VoG) predicts the cells of its cliques, stars, chains and
cores; snapGroups (k-SNAP) and supergraph group the nodes, and two
groups (or one with itself) count as linked when more than half
their pairs are. Direction is ignored.

**Arguments**

- `methods`: the summaries to try, from: structures, snapGroups, supergraph (default: all)
- `k`: how many groups snapGroups ends with
- `by`: a node field snapGroups starts from (without one it splits only where members link differently, so it may stop at one or two groups)
- `weights`: how much each measure counts, as in bestLayout, or a measure's name to rank by that alone
- `apply`: true runs the winner's command, so its node field (structure, snap_class or supernode) is kept
- `seed`: random seed for supergraph
- `gallery`: true opens a picture of each summary, best first, its nodes colored by group (structures: by the first structure each is in, gray when in none); click one to run it

Measures (higher is better):

```
compression  how much shorter the network's description is with
             the summary than as noise (1 - bits / bits as noise);
             the summary's own bits (VoG's code for structures; the
             group of each node and the linked group pairs for the
             others) plus its errors, in VoG's code for all three
wrong        pairs the summary gets wrong without corrections, as a
             share of the edges (lower)
size         structures, or groups plus linked group pairs (lower;
             not scored unless weighted: a structure and a group
             aren't the same unit)
```

time (seconds) is reported but not scored.

Example: bestSummary(k=20)

### `betheHessianClusters(count=None, seed=0, name='bethe_class')`

Finds communities with the Bethe Hessian H = (r^2 - 1)I - rA + D,
r = sqrt(<d^2>/<d> - 1) (Saade, Krzakala and Zdeborova 2014): like
nonBacktrackingClusters it works in sparse networks down to the limit
where communities can be found at all, and the number of its negative
eigenvalues says how many there are, but H is n x n and symmetric, so
it is quicker. k-means (best of 10 starts) groups the nodes by the
eigenvectors of the count smallest eigenvalues. Visible nodes;
direction and weights ignored. Returns the communities.

**Arguments**

- `count`: how many communities (default: the number of negative eigenvalues)
- `seed`: seed for k-means
- `name`: node field for the community, 0 = largest

Example: betheHessianClusters()

### `bicluster(field, k=2, weight=None, seed=0, name='bicluster_class')`

Groups both sides at once into blocks whose rows and columns link mostly
to each other (spectral co-clustering, Dhillon 2001), as biclustering does
for genes and conditions. Nodes without links get -1. Returns the blocks;
showMatrix(order=bicluster_class) shows them.

**Arguments**

- `field`: node field with two values saying which side each node is on, e.g. kind
- `k`: how many blocks
- `weight`: edge field of link weights (default: none, all 1)
- `seed`: random seed
- `name`: node field to store each node's block in

Example: bicluster(kind, 3)

### `bigAngleLayout(length=80, iterations=300, cosine=1.0, sine=1.0, seed=0)`

Runs BIGANGLE (Huang, Eades, Hong and Lin, 2013) from the current
positions: a spring layout with two more forces, one that opens edge
crossings toward right angles and one that spreads each node's edges
evenly around it. In the authors' study it gave fewer crossings, wider
crossing angles and more even edges than the plain spring layout, and
people read its drawings faster and more accurately. It suits small
graphs (the paper drew 10-50 nodes); crossings are checked between
every pair of edges.

**Arguments**

- `length`: natural edge length (above 0)
- `iterations`: how many steps to run (1 or more)
- `cosine`: strength of the force that opens crossings toward right angles (0 turns it off)
- `sine`: strength of the force that spreads each node's edges evenly around it (0 turns it off; both 0 is the plain spring layout)
- `seed`: random seed for nudging apart nodes that sit on the same spot

### `bigclamClusters(count=None, seed=0, name='bigclam', minStrength=None)`

Finds overlapping communities with BigCLAM (Yang & Leskovec 2013,
ported from SNAP): every node gets a strength of membership in every
community, and two nodes are likelier to be linked the more
communities they share strongly (P = 1 - exp(-sum of products of
strengths)). Stores bigclam_classes ("0;2"), bigclam_count and the raw
strengths bigclam0, bigclam1, ... (0 = none); returns the
communities, largest first (members strongest first).
showOverlaps(bigclam_classes) draws them; resize(bigclam0) shows one
community's core. Direction and weights are ignored.

**Arguments**

- `count`: how many communities to fit (default: chosen by hiding some edges and keeping the count that predicts them best, which is slower)
- `seed`: random seed (None varies the result)
- `name`: prefix for the stored fields
- `minStrength`: strength a node needs to count as a member (default: sqrt(-log(1 - density)))

### `bipartivity(method='spectral', seed=0, name='bipartivity_beta')`

Measures how close the network is to two-mode (1 = it is; ignoring
direction, weights and loops). Returns the value. Methods:

```
"spectral"     Estrada and Rodriguez-Velazquez's beta (2005): the share
               of closed walks of even length; also stores each node's
               own beta
"frustration"  Holme et al. (2003): 1 - the share of edges inside a
               side, for the best split found by annealing
"szeged"       Pisanski and Randic's Sz/Sz* (2008), from the Szeged
               index and its revised form, within each connected piece
               (all-pairs distances; up to about 3,000 nodes)
```

**Arguments**

- `method`: "spectral", "frustration" or "szeged"
- `seed`: random seed for "frustration"'s annealing
- `name`: node field for each node's beta ("spectral" only; default bipartivity_beta)

### `bipartize(edges=False, seed=0)`

Finds nodes whose removal leaves a two-mode network (the odd cycle
transversal problem), or edges (edge bipartization). Both are
NP-complete, so these are heuristics: for edges, those inside a side of
the best two-way split found by annealing; for nodes, the best-connected
node of each odd cycle, keeping only those still needed. Returns the set.

**Arguments**

- `edges`: false finds nodes; true finds edges instead
- `seed`: random seed for the annealing (edges only)

Example: bipartize().color = red, or remove(bipartize(true))

### `biRank(field, alpha=0.85, beta=0.85, weight=None, query=None, count=5, name='birank')`

Ranks both sides of a two-mode network together (BiRank, He et al.
2017): a woman ranks high when she goes to high-ranked events, and an
event when high-ranked women go. Each tie's push is divided by the
square root of both ends' degrees, so a busy node can't win on activity
alone. Returns a table of the top nodes of each kind.

**Arguments**

- `field`: the node field that says which kind each node is
- `alpha`: how much the first kind's scores (the field's first value) come from their ties rather than from the prior, 0 to below 1 (default 0.85)
- `beta`: the same for the other kind (default 0.85)
- `weight`: an edge field to use as tie strength (default: every tie counts 1)
- `query`: a node or set of nodes to personalise the ranking to: each side's query nodes share its prior, and a side with none in the query gets none (default: a uniform prior)
- `count`: how many top nodes of each kind the table shows (default 5)
- `name`: node field for the scores; with the uniform prior the scores of each kind sum to about 1 (default "birank")

### `bitriangles(field=None)`

Counts the bitriangles of a two-mode network: cycles of six, three nodes
from each side (Opsahl 2013's two-mode analog of a triangle). Counted from
the triangles of one side's projection, with the nodes each pair shares
(inclusion-exclusion; no exhaustive search, unlike cycleCounts(6)).

**Arguments**

- `field`: node field with two values saying which side each node is on, e.g. kind (default: found by two-coloring the graph)

### `blockDensity(field, permutations=1000, seed=0, weight=None)`

Print the density of ties within and between the groups of a node
field (the share of possible ties present; the diagonal is within each
group) with the expected density, that of the whole network. It tests
whether ties stay within groups: the difference between the density
within groups and between them, against shuffling the field's values
among the nodes. Returns {"density": {value: {value: d}}, "expected",
"within", "between", "difference", "nullMean", "range95", "p",
"permutations"}. With weight, each "density" is the mean tie value over
the possible pairs (sna's blockmodel on a valued matrix).

**Arguments**

- `field`: the node field whose values are the groups
- `permutations`: how many shuffles for the p-value; 0 gives the densities only, with no test
- `seed`: random seed, for repeatable results
- `weight`: an edge field of tie values (parallel edges add up); default: each tie counts 1

Example: blockDensity(party, permutations=0)

### `blockmodel(count=None, model='structural', restarts=10, seed=0, name='block', density=0.5, minSize=1, maxSize=None)`

Find a generalized blockmodel (Doreian, Batagelj & Ferligoj,
Generalized Blockmodeling, 2005; Pajek's Operations > Blockmodeling):
split the nodes into clusters so that the ties between every pair of
clusters (a block) fit an ideal block type as closely as possible, and
report the error: how many ties would have to be added or removed for
a perfect fit. Returns the result (print it, or .error, .image,
.clusters, .sizes).

**Arguments**

- `count`: how many clusters (default: 3, or the size of a prespecified model)
- `model`: "structural": every block is null (no ties) or complete (all ties), i.e. structural equivalence. "regular": null or regular (every node in the row cluster sends a tie into the column cluster and every node there receives one), i.e. regular equivalence: same kind of ties to the same kinds of others (bosses each have some workers). Or a prespecified model, as in Pajek's MDL files: a count x count list of rows, each cell a block type or a list of allowed types, e.g. [["com", "com"], ["com", "nul"]] for core-periphery (cluster 0 the core)
- `restarts`: how many random starting partitions to try
- `seed`: random seed, for repeatable results
- `name`: the node field that gets each node's cluster: with "structural"/"regular" 0 is the largest cluster; with your own model, cluster i is row i of it
- `density`: the least density a "den" block needs (0 to 1)
- `minSize`: the fewest nodes a cluster may have (blockmodeling's mingr)
- `maxSize`: the most nodes a cluster may have (maxgr; default: no limit). minSize = maxSize fixes the sizes: then only swaps change the partition

Block types: "nul" null, "com" complete, "reg" regular, "rre"
row-regular (every row has a tie), "cre" column-regular, "rdo"
row-dominant (one row node tied to every column node), "cdo"
column-dominant, "den" density at least density=, "dnc" don't care.
Self-ties are ignored, so a complete diagonal block needs every tie
except to itself.
The error is minimized by relocation (moving a node to another cluster
or swapping two, keeping improvements) from each random partition,
stopping early at error 0. It is a local search: more restarts can
find a lower error, and regular models especially have many
near-optimal partitions. Undirected graphs count each tie once.
Unlike blockModelClusters (structural equivalence only, by
correlating tie profiles and clustering them: fast, but no error and
no choice of model), this fits the model you choose and reports how
well it fits. Time: about 0.1-2 s per restart at 400 nodes and 3
clusters, growing with nodes squared and with count; up to 1500 nodes.
Self-ties and edge weights are ignored (binary blockmodeling).

### `bootstrapPercolation(k=2, trials=10, seed=0, show=True)`

Asks how much of the network ends up active when a random share f of the
nodes starts active and any node with at least k active neighbors
becomes active too, until nothing changes. Returns [(f, final active
share)] for f from 0 to 1 in 40 steps: for k >= 2 the jump to (nearly)
everything is sudden, a discontinuous transition (Artime et al. 2024,
Fig. 1d). The graph isn't changed.

**Arguments**

- `k`: how many active neighbors make a node active (default 2)
- `trials`: how many random starts to average at each f (default 10)
- `seed`: random seed
- `show`: true charts the result

### `boundarySpanners(field, name='spanner')`

Finds ORA's boundary spanners: nodes that are their group's only tie to
some other group, so the two groups lose touch without them. Stores the
number of groups each node alone connects its group to (0 for most
nodes) and returns the spanners. Direction is ignored.

```
boundarySpanners(dept)
spanner >> color
```

**Arguments**

- `field`: the node field of groups
- `name`: the node field to store the count in (default spanner)

### `bowTie(name='bowtie')`

bowTie() splits a directed network the way the Web was described in
2000: the largest strongly connected component ("core"), the nodes that
can reach it but not be reached from it ("in"), those reached from it
that can't reach back ("out"), "tube" nodes on paths from in to out that
bypass the core, "tendril" nodes hanging off in or out, and "other"
for nodes outside the core's weakly connected component. Returns the
field, with the part sizes in .sizes, e.g. {"core": 224, "in": 89,
...}. Undirected edges count both ways.

**Arguments**

- `name`: the node field that gets each node's part

### `bridgeCentrality(field, weight=None)`

Finds the nodes that tie one group to another (Jones, Ma & McNally 2019),
for symptoms that link two disorders or people who link two teams. It
stores bridge_strength (total size of a node's edges into other groups),
bridge_ei (their signed sum: one-step expected influence),
bridge_closeness (1 / average distance to the nodes of other groups, edges
as long as 1/size) and bridge_betweenness (shortest paths between other
groups that pass through it). Returns the nodes by bridge strength.

**Arguments**

- `field`: node field giving each node's group, e.g. community
- `weight`: edge field of edge weights (default: pcor if there is one, else weight, else 1)

Example: bridgeCentrality(community)

### `brokerage(field, name='brokerage')`

Counts, for every node, the five brokerage roles of
Gould and Fernandez (1989): each time it is the middle of a path a -> b -> c
with no direct tie a -> c, the groups (values of field) of a, b and c
say which role b plays:

```
coordinator     all three in the same group
itinerant       a and c in one group, b in another (a consultant)
representative  a and b in one group, c in another (b speaks for the group)
gatekeeper      b and c in one group, a in another (b lets outsiders in)
liaison         all three in different groups
```

Undirected edges count both ways. Each role goes into a node field
brokerage_coordinator, ..., with the total in brokerage_total. Returns a
table of the nodes with any brokerage, most first.

**Arguments**

- `field`: the node field giving each node's group
- `name`: the prefix of the fields the roles are stored in

### `btergm(formula, states=None, R=500, seed=0)`

Fits a temporal ERGM to a panel of networks by bootstrapped
pseudolikelihood, as statnet's btergm (Desmarais & Cranmer 2012;
Leifeld, Cranmer & Desmarais 2018). Each wave is a saved state of
the graph; the model's terms are counted on each wave (node fields
as saved there) and one logistic pseudolikelihood is fitted over
all of them. The confidence intervals come from refitting on
time steps drawn with replacement, R times (percentile intervals),
which, unlike the MPLE's own standard errors, allow for the
dependence between ties. Besides ergm's terms the formula takes
btergm's temporal ones: memory(type=...) (ties carried over from
the wave before), delrecip (reciprocity a wave later) and
timecov(...) (time trends); a lagged term drops the first waves
as outcomes. Prints the estimates and intervals; fit.draws holds
the bootstrap estimates. ergmGOF(fit) simulates each wave from
the pooled coefficients and compares it with the observed one.

**Arguments**

- `formula`: the model: ergm terms (dyad-dependent ones too, with fixed decays: gwesp(0.5)) and memory(type="stability", lag=1) ("autoregression", "stability", "innovation" or "loss"), delrecip(mutuality=false, lag=1), timecov(x, minimum=1, maximum=, transform="t") (an expression in t, e.g. "t^2" or "sqrt(t)"; with a relation x, its interaction with time)
- `states`: the saved states' names in time order, at least two (default: all, in the order saved)
- `R`: bootstrap replications
- `seed`: random seed for the bootstrap

Example: fit = btergm(edges + mutual + memory(type="stability") + delrecip, states=["w1", "w2", "w3"])

### `bubbleTreeLayout(root=None)`

Draw each component as a Bubble Tree (Grivet et al. 2006) of its
breadth-first spanning tree: every node sits at the center of a circle
(its bubble) holding its subtree, with its children's bubbles on a
ring around it, leaving an opening toward its parent, so edges stay
short and subtrees never overlap. The bubbles are outlined; any later
layout removes them.

**Arguments**

- `root`: the node (or a list, one per component) the tree grows from (default: the best-connected node of each component)

### `burstiness(gaps)`

The burstiness index B = (sd - mean) / (sd + mean) of inter-event
times (Goh and Barabasi 2008): -1 for perfectly regular events, about
0 for a Poisson process, towards 1 for bursts separated by long
silences.

**Arguments**

- `gaps`: the inter-event times (a list of numbers, e.g. from interEventTimes), or an edge field of contact times, whose interEventTimes are used

Example: burstiness(interEventTimes(time))

### `butterflies(field=None, name='butterfly_count')`

Counts the butterflies of a two-mode network: two nodes on one side both
linked to the same two on the other (a 2x2 biclique, the smallest cycle a
two-mode network can have; Robins-Alexander clustering is built on them).
Each node and edge gets the number of butterflies it is in. Counted
through wedges, from whichever side has fewer (Sanei-Mehri et al. 2018):
fast on large sparse networks. Returns the total.

**Arguments**

- `field`: node field with two values saying which side each node is on, e.g. kind (default: found by two-coloring the graph)
- `name`: node and edge field to store the counts in

### `cascadesFromEvents(events, window, name='cascade', minSize=2, show=True)`

Finds cascades in a log of events (posts, purchases, calls,
infections): an event at node v follows an event at a neighbor u (an
edge u - v, or u -> v when directed) that happened before it, at most
`window` earlier (0 < t_v - t_u <= window); chains of such events form a
cascade (SNAP's CascGraph / CascFind; Leskovec et al. 2007). Returns the
cascades, largest first, each a set of its nodes and the edges it
traveled (c.edges is every edge touching its nodes, as for any set);
.times is [{node: time}, ...] for inferNetwork(c.times) to guess who
passed it to whom without the graph. Time grows with events x degree.

**Arguments**

- `events`: the events, one of (nodes are nodes or names):

  ```
  a node field              one event per node (blank or
                            negative: none)
  [(node, time), ...]       several events per node allowed
  [(item, node, time), ...] item = what spread (a meme, a
                            product, a URL): only events of
                            the same item chain
  [(item, node, time, src)] src = the node it replied to /
                            reshared from: follows src's
                            event instead of the graph (no
                            edge needed; None = graph)
  "events.csv"              rows node,time or
                            item,node,time[,source]
  ```
- `window`: the longest gap between an event and the one it follows, above 0
- `name`: node field for each node's cascade, 0 = largest, -1 = none; a node in several takes the largest (default "cascade"). The edges events traveled along get <name>_edge
- `minSize`: cascades with fewer events than this are left out (default 2)
- `show`: true (default) prints a table (size = nodes, events, depth = longest chain of hops, duration, start node; point at a row to see the cascade) and charts the size distribution

### `center(*d)`

center() fits the whole graph; center(seq) zooms to the given elements.

### `centralityLayout(field='degree', group=None, shrink=10, length=50)`

Puts the node with the highest value of a numeric field in the center
and every other node at a distance that grows as its value falls, then
arranges the angles by stress so linked nodes stay near each other
(Brandes & Pich 2011, graphlayouts' layout_with_centrality). Unlike
concentricLayout, the radius follows the value exactly instead of a few
rings.

**Arguments**

- `field`: the numeric node field (degree, pagerank, betweenness, ...)
- `group`: a node field: each group keeps its own angular sector (default: no sectors)
- `shrink`: degrees of gap between sectors (default 10)
- `length`: pixels per hop, which sets the overall size (default 50)

Example: centralityLayout(pagerank)

### `cesnaClusters(fields, count=None, alpha=0.5, seed=0, name='cesna', minStrength=None)`

Finds overlapping communities from the links and from node
attributes together, with CESNA (Yang, McAuley & Leskovec 2013,
ported from SNAP): like bigclamClusters, but each community also
predicts attributes (a logistic model per attribute), so nodes that
share attributes are drawn together and each community is described
by the attributes it raises. Stores cesna_classes, cesna_count and
strengths cesna0, cesna1, ...; prints and labels each community with
its most characteristic attributes.

**Arguments**

- `fields`: a node field or a list of them, e.g. [dept, jobfun]; text fields become one yes/no attribute per value (dept=sales), true/false fields stay as they are, numbers become "above the median"
- `count`: how many communities to fit (default: chosen by cross-validation, which is slower)
- `alpha`: weight of the attributes against the links, from 0 (links only) up to but not including 1
- `seed`: random seed (None varies the result)
- `name`: prefix for the stored fields
- `minStrength`: strength a node needs to count as a member (default: sqrt(-log(1 - density)))

### `changePoints(series, column=None, baseline=None, k=0.5, h=None, method='cusum', show=True)`

Finds when a measure over time changed, as ORA's change detection does:
it takes the mean and standard deviation of the first `baseline` values
and flags the points that stray from them. Plots the series with the
flagged points marked and returns {"change": x of the first flagged point
(None: no change), "index", "flags": every flagged x, "mean", "sd"}.

```
changePoints([5, 6, 5, 5, 6, 5, 9, 9, 10])
changePoints(statsOverTime(year, show=false), "density")
changePoints(values, method="shewhart", baseline=10)
```

**Arguments**

- `series`: a list of numbers, of (x, y) pairs, or a table such as statsOverTime's
- `column`: for a table: the column to watch
- `baseline`: how many of the first values set the mean and standard deviation (default: a third of them, at least 3)
- `k`: for "cusum": the standardized deviation ignored as noise (default 0.5)
- `h`: the threshold: for "cusum" the sum that flags a point (default 4), for "shewhart" the standard deviations from the mean (default 3)
- `method`: "cusum" (Page 1954) adds up standardized deviations beyond k in each direction and flags a point when either sum passes h: small lasting shifts show up; "shewhart" flags a single value more than h standard deviations from the mean: sudden jumps
- `show`: true plots the series

### `classificationScores(truth, predicted, positive=None)`

Compares predicted classes with the true ones over the nodes that
have both (e.g. classifyNodes' result against a held-out field):
prints the confusion matrix (a row per true class, a column per
predicted one) and each class's precision, recall and F1. Returns a
dictionary: accuracy, f1 (the positive class's), macro_f1 (the mean
of the classes' F1), micro_f1 (over all nodes; equal to the accuracy
when each node has one class), per_class ({class: {precision, recall,
f1, support}}), confusion ({true: {predicted: count}}) and n.

**Arguments**

- `truth`: the node field of true classes
- `predicted`: the node field of predicted classes
- `positive`: the class whose F1 is f1 (default with two classes: the later in sorted order; otherwise f1 is None)

Example: classificationScores(club, side_diffusion)

### `classifyNodes(field, kernel='laplacian', C=1.0, beta=1.0, weight=None, name=None, method='svm', alpha=None, k=5, fields=None)`

Predicts a node field where it is missing (None) from the nodes
where it is known (semi-supervised: a few known labels are enough).
Nodes close in the graph get the same class. Every visible node gets
the method's class, known nodes included, so the printed training
error says how well the classes follow the network. Two classes also
get a score in <name>_score for roc() (higher: the later class in
sorted order). Visible nodes only; direction ignored. Nodes the method
can't reach from a known node get None. Returns the field.

**Arguments**

- `field`: the node field to learn (two or more classes)
- `kernel`: for "svm": "laplacian", "diffusion" or "regularized" (as for kernelMatrix), or a kernel matrix: kernelMatrix's result or a numpy array in the order of the visible nodes
- `C`: for "svm": the cost of a training node on the wrong side; larger fits the known nodes more closely
- `beta`: for "diffusion" and "regularized" kernels
- `weight`: an edge field used as the edge weights
- `name`: the node field for the predictions (default: field name + "_" + method, e.g. club_svm)
- `method`: "svm" (a support vector machine on a graph kernel, as R's kernlab ksvm with a kernel matrix; Platt's SMO; more classes vote one against one; score: the decision value), "diffusion" (per class, the harmonic function of Zhu, Ghahramani and Lafferty 2003: the chance that a random walk reaches a known node of the class first, as networkx's harmonic_function), "pagerank" (a personalized PageRank from the known nodes of each class), "propagation" (local and global consistency, Zhou et al. 2004, as networkx's local_and_global_consistency, solved exactly) or "knn" (a vote of the k nearest known nodes in fields)
- `alpha`: "pagerank"'s damping (default 0.85) or "propagation"'s share of a node's score that comes from its neighbors (default 0.99)
- `k`: for "knn": how many neighbors vote; ties go to the class first in sorted order
- `fields`: for "knn": the node fields giving each node's position, e.g. embed()'s result; distances are Euclidean

Example: classifyNodes(club, method="diffusion")

### `clearMessages()`

clearMessages() removes every message.

### `cliqueCensus(maxSize=None, perNode=False, limit=50000000)`

Counts the cliques of every size from 3 up (groups where everyone is
linked to everyone; a triangle is a 3-clique), every clique, not just the
largest ones, which largestCliques() gives. Each clique is found once,
grown only toward later nodes of a degeneracy order (kClist, Danisch et
al. 2018): quick on sparse graphs, but dense ones can have very many
cliques. Direction is ignored. Returns {size: count}.

**Arguments**

- `maxSize`: the largest clique size to count, e.g. 5 (default: no limit)
- `perNode`: true also stores in each node how many cliques of each size it is in, in fields cliques3, cliques4, ...
- `limit`: stop with an error after this many cliques (default 50 million)

### `clusterAgreement(fields, name='agreement')`

Gives every node an agreement (0-1): across each pair of results, the
share of the nodes grouped with it in one that are grouped with it in
the other too. 1 = the results agree where it belongs; low values are
boundary nodes the methods dispute (agreement >> color shows them).
Returns the mean.

**Arguments**

- `fields`: a list of node fields of groups (community results)
- `name`: node field to store the agreement in (default "agreement")

Example: clusterAgreement([louvain_class, leiden_class, infomap_class])

### `clusterGallery(field=None, relayout=False, count=60, order='size', columns=None, live=False, images=False, side='right')`

Open a gallery with a small drawing of each group of a node field,
each scaled to fit its tile. Hovering a tile highlights its nodes,
clicking selects them; pointing at nodes in the graph lights up their
tiles. Any groups can go in a gallery too: groupBy(dept) >> gallery.
(clusterView is its old name.)

**Arguments**

- `field`: the node field whose groups to show (default: the newest clustering, a *_class field)
- `relayout`: true lays each group out on its own (a spring layout of just its nodes and the edges among them) instead of keeping its place in the whole drawing
- `count`: the most tiles to show
- `order`: the order of the tiles: "size" (largest first), "value" (by the field's value), a numeric node field (highest group average first, e.g. order=pagerank), or a list of values; a leading "-" reverses it ("-size": smallest first)
- `columns`: tiles per row, e.g. 1 for wider tiles (default: as many as the panel allows)
- `live`: true redraws it after every change to the graph (or click Live on the panel)
- `images`: true draws each tile as a picture (PNG) instead of SVG, much lighter with many or big clusters (count=500)
- `side`: "right" (a panel beside the graph) or "bottom" (one long row of tiles under the graph)

Example: clusterGallery(louvain_class)

### `clusterSignificance(samples=20, resolution=1.0, seed=0)`

Asks whether the communities are more than chance: modularity is high
even in random networks (Guimera et al. 2004), so it compares the
modularity Louvain finds here with what it finds in random networks with
the same degrees (edge-end swaps). Reports both, the z-score and an
empirical p-value (the null isn't normal, so trust p over z). Edge
weights and direction are ignored.

**Arguments**

- `samples`: how many random networks (default 20)
- `resolution`: Louvain's resolution, as in louvainClusters (default 1)
- `seed`: seed for Louvain and the random networks (default 0)

### `clusterStates(states=None, resolution=1.0, smooth=True, seed=0, name='leiden_class')`

Find communities (Leiden) in every saved state; then
trackCommunities(leiden_class) and plotFlow follow them. Returns a row
per state: its groups and how much they agree with the state before
(NMI: 1 the same, 0 unrelated).

**Arguments**

- `states`: the saved states, in order (default: all of them)
- `resolution`: above 1 gives more, smaller communities
- `smooth`: true starts each state from the communities of the one before, so groups only change where the graph does, instead of reshuffling at every step
- `seed`: random seed
- `name`: the node field each state's communities are saved into

### `codaClusters(count=None, seed=0, name='coda', minStrength=None)`

Finds communities in a directed network with CoDA (Yang, McAuley &
Leskovec 2014, ported from SNAP): each node gets a sending and a
receiving strength for every community, and u -> v is likelier the
more u sends to communities v receives in. A community can be
cohesive (its senders are its receivers: a group that talks among
itself) or 2-mode (senders differ from receivers: fans and stars,
buyers and sellers). Stores coda_classes (communities a node sends or
receives in), coda_count, and strengths coda_out0, coda_in0, ...;
prints each community's kind, senders and receivers; returns the
communities, largest first. Undirected edges count both ways.

**Arguments**

- `count`: how many communities to fit (default: chosen by cross-validation, which is slower)
- `seed`: random seed (None varies the result)
- `name`: prefix for the stored fields
- `minStrength`: strength a node needs to count as a sender or receiver (default: sqrt(-log(1 - density)))

### `collapseMotifs(kind='fan', smallest=3)`

Collapses every motif found by findMotifs into one meta-node (labeled
with the kind and its size), which simplifies the drawing without
losing anything: expand(node) or expandAll() bring the members back.
Returns the meta-nodes.

**Arguments**

- `kind`: "fan", "connector" or "clique", as in findMotifs
- `smallest`: the fewest members a motif can have

Example: collapseMotifs("fan")

### `collectiveInfluence(l=2, name='ci')`

Stores each node's collective influence (Morone and Makse 2015): (k - 1)
times the sum of (k - 1) over the nodes exactly l steps away, where k is
degree. High CI marks the nodes whose removal breaks the network apart
soonest, including ones that are not hubs but sit next to many;
dismantle("ci") removes them one at a time, recomputing as it goes.
Returns the field.

**Arguments**

- `l`: how many steps out to look (default 2)
- `name`: the node field to store the scores in (default ci)

### `colorBy(field, start=None, end=None, middle=None, palette=None, transform='linear', midpoint=None)`

Color elements along a gradient in proportion to a numeric field's
value. Compare colorize, which spaces distinct values evenly.

**Arguments**

- `field`: the number field to color by
- `start`: color for the lowest value, or a palette name (then leave end out): colorBy(field, "viridis")
- `end`: color for the highest value
- `middle`: a color for the middle of the gradient
- `palette`: a palette name instead of start and end (see palettes), e.g. "viridis", or "RdBu" with midpoint=0 for diverging data
- `transform`: "linear", "log", "sqrt" or "rank" (evenly spaced distinct values)
- `midpoint`: a value that gets the middle color (white unless given), with the ends equally far from it, so equal changes up and down look equally strong (linear transform only)

Example: colorBy(lfc, blue, red, midpoint=0)

### `colorByPhase(field, period=None, saturation=0.75, lightness=0.55)`

Color elements around a color wheel by a cyclic value such as an
oscillator's phase or an angle, so values a whole period apart get the
same color and nearby values similar ones (unlike colorBy, whose ends
differ).

**Arguments**

- `field`: the number field holding the cyclic value
- `period`: the length of one cycle (default: 2*pi; 360 for degrees, 24 for hours)
- `saturation`: color saturation, 0 to 1
- `lightness`: color lightness, 0 to 1

Example: colorByPhase(phase)

### `colorGraph(strategy='DSATUR', show=True, name='color_class')`

Gives every node a color class (0, 1, 2, ...) so that no two neighbors
share one, using as few as it can find (greedy coloring). Returns the
classes (as groups, largest first: len(colorGraph()) is the number of
colors). Planar networks (maps) never need more than four, though greedy
methods sometimes use five.

**Arguments**

- `strategy`: the order nodes are colored in: "DSATUR" (default), "largest_first", "smallest_last" or "random_sequential"
- `show`: true (default) also colors the nodes by class
- `name`: node field to store the class in (default "color_class")

### `colorize(field, *cs, palette=None, transform=None, order=None, adjacent=False)`

Pick colors to suit a field: each value its own clearly different
color for text, true/false and group ids (louvain_class and the like;
the largest group first, see distinctColors), a gradient for numbers
(plasma_mid, the middle half of plasma, which shows on light and dark
backgrounds; diverging around 0 when the values cross it, and a sqrt or
log transform when they are skewed). colorize(field, start, end) or
colorize(field, start, middle, end) makes a gradient over the sorted
values. colorize(field, {"dept1": red, "dept2": blue}) colors the
listed values (as field >> color({...}) does); the rest keep their
color. Classes take colors in the field's order (dept.order =
["dept3", "dept1"], "value", "text", "rank"; the largest group first
when it has none).

**Arguments**

- `field`: the node or edge field to color by
- `palette`: a palette name (see palettes): a categorical one ("Set2", "tableau10") gives the largest group its first color; a sequential or diverging one ("Blues", "viridis", "RdBu") runs over the sorted values; "distinct" treats any field, numbers included, as classes, each value its own color. colorize(field, "Set2") is the same
- `transform`: for numbers: "linear", "log", "sqrt" or "rank" (default: chosen from the values)
- `order`: the class order for this call, as for the field's order: a list of values, "value", "text" or "rank" (sorted, the palette's colors from its first; with "pajek", whole-number classes otherwise get the color of their number)
- `adjacent`: true: for classes of a node field, groups tied by more edges get more different colors (the same palette, handed out by ties between groups instead of by size), so neighbouring communities stand apart

With "pajek", whole-number classes get Pajek's color for their number,
as Pajek draws a partition (class 0 cyan, 1 yellow, 2 lime green, ...),
whichever classes there are; order="rank" gives the smallest class
the first color instead.

Example: colorize(dept, "pajek", order="value")

### `combineGraphs(other, how='union', name=None)`

Combines this graph with another graph of the session into a new one,
matching nodes by name, as Pajek's Networks menu does. Edges are
matched with their direction (undirected ones either way). The result
opens in a new tab; use(name) goes back.

**Arguments**

- `other`: the name of the other graph (a tab; see graphNames())
- `how`: how to combine them:

  ```
  "union"         nodes and edges of both; weights of
                  matching edges add up
  "intersection"  edges in both (weight: the smaller)
  "difference"    edges of this graph that the other lacks
  "multiply"      the matrix product: an edge a -> c weighted
                  by the sum over b of weight(a, b) x
                  weight(b, c), e.g. authors x papers times
                  papers x papers gives authors x papers
                  cited; undirected inputs give undirected
                  edges when the product is symmetric
  ```
- `name`: the new graph's name (default: "<this> <how> <other>")

Edges keep the fields of the graph they come from (this graph's
when both have the edge); the other graph's edge fields are added.

Example:  combineGraphs("business", "union")

### `communication(measure='spe', weight='weight', length=None, position=None, show=True)`

Computes a communication matrix: for every pair of nodes, how well a
signal could travel from one to the other under a model of how signals
move (Seguin, Sporns and Zalesky 2023). Returns a matrix m: m.row(v) puts
v's values to every node in a node field (colorize it: where would
stimulating v reach?), m.column(v) those into v, m.at(a, b) one value,
m.mean() the average, m.show() draws it; qapCorrelation(m, fc) compares
it with another relation. Direction is ignored.

**Arguments**

- `measure`: the model, from routing to diffusion: "spe": shortest path efficiency, 1/length (the default); "spl": the length itself; "hops": the fewest steps; "navigation": greedy routing, each node passing the signal to its neighbor nearest the target in space (prints the share of pairs it reaches and how its paths compare with the shortest; failed pairs are None); "search": search information, the bits a random walk would need to follow the shortest path (lower = easier to find); "transitivity": path transitivity, how many local detours surround the shortest path; "mfpt": mean first passage time of a random walk (steps); "diffusion": its inverse; "communicability": all walks, shorter ones counting more
- `weight`: the edge field of connection strengths (more = stronger; None counts each edge as 1)
- `length`: the lengths path measures use: 1/weight by default, "log" for -log(weight/max), or an edge field of physical lengths (e.g. fiber_length)
- `position`: for "navigation": a list of node fields giving the position (default x, y and z if there is a z)
- `show`: true prints a summary

### `compareGraphs(*states, models=True, seed=0)`

Says how alike whole graphs are, by NetLSD (Tsitsulin et al. 2018): how
heat spreads over each graph at 250 time scales, from within a
neighborhood to the whole graph, compared as a distance (0 =
indistinguishable; only the order and relative size of distances mean
anything). It compares the current graph with saved states (saveState):
name some as the first arguments, or all are used. The nearest model
hints at what kind of network this is. Returns a table, nearest first.
Up to 2000 nodes; direction is ignored.

**Arguments**

- `models`: true (default) also compares with random graphs of the same size: "random" (same nodes and edges), "same degrees" (edges rewired, degrees kept), "scale-free" (Barabasi-Albert) and "small-world" (Watts-Strogatz); false compares states only
- `seed`: seed for the random graphs (default 0)

### `complement(seq)`

Everything not in seq: nodes if seq has nodes, edges if it has edges.

**Arguments**

- `seq`: a node, an edge, or a set or list of them

### `composeNetworks(a, b, c, relation=None, weight='count', tab=False, name=None)`

Derives a-c ties through b, as ORA's matrix algebra does: block agent x
task times block task x knowledge gives the knowledge each agent's tasks
need. Each nonzero product becomes an edge with relation
"derived:agent-task-knowledge" and a weight. Running it again replaces
that set; undo() removes it. a == c (agent, task, agent: agents sharing
tasks) gives ties between different nodes only.

**Arguments**

- `a`: the class the derived ties start from, e.g. "agent"
- `b`: the class they go through, e.g. "task"
- `c`: the class they end at, e.g. "knowledge"
- `relation`: use only ties with this relation (see metaMatrix)
- `weight`: "count": the product (how many b nodes link them); "binary": every weight 1
- `tab`: true puts just the a and c nodes and the derived ties in a new graph instead (use() goes back)
- `name`: name of that new graph (default: "a-c via b")

Example: composeNetworks("agent", "task", "knowledge")

### `condenseGraph()`

removeDisconnected, removeSelfLoops, then alternate removeLeaves and
shortcutNodes until nothing changes. Returns [removed, added].

### `conductance(nodes, weight=None)`

Returns the conductance of a set of nodes: the edges leaving it over
the smaller of the two volumes (the sum of degrees on each side), as
networkx's conductance. Low means a well-separated group. Visible nodes
and edges; direction ignored.

**Arguments**

- `nodes`: the set (a list, a set of nodes, or one cluster of a clustering's result)
- `weight`: an edge field used as the weights; default: 1 per linked pair

Example: conductance(club == "Officer")

### `congruence(agent='agent', task='task', knowledge='knowledge', resource='resource', relation=None)`

Measures how well who-knows-what and who-has-what match
what the tasks need, as ORA does on a meta-network (see metaNetwork):

```
node fields, on agents and on tasks:
  knowledge_needs   share of the knowledge needed (by an agent's tasks;
                    by a task) that is missing (0 = nothing missing)
  knowledge_waste   share of the knowledge held (by an agent; brought to
                    a task by its agents) that is not needed
  resource_needs, resource_waste   the same for resources
node fields on agents:
  agent_communication   share of other agents it talks to or must (handoff,
                        shared task, negotiation)
  individual_congruence, weighted_congruence   share of its coordination
                    needs (AT*TT*AT') met by an actual tie
```

Returns and prints the network values: the organization's needs and
waste (agent and task views), strict knowledge/resource congruence
(1 = knowledge supplied to tasks exactly when needed), communication
congruence and social technical congruence.
Formulas from ORA's technical reports (CMU-ISRI-04-106, CMU-ISR-13-108,
CMU-ISR-20-110); help in the module orgdesign for each formula.

**Arguments**

- `agent`: the class name of agents (the value of the meta-network's class field)
- `task`: the class name of tasks
- `knowledge`: the class name of knowledge
- `resource`: the class name of resources
- `relation`: only ties with this relation value count, or a dict by block, e.g. {"AA": "advice"} (A agent, T task, K knowledge, R resource: only advice ties between agents, every tie in the other blocks); default: every tie

### `consensusClusters(fields=None, runs=10, threshold=0.5, resolution=1.0, seed=0, name='consensus_class', weight=None)`

Combines many community detections into one (Lancichinetti & Fortunato
2012): it counts for every pair of nodes the share of results that group
them together, keeps the pairs at or above a threshold as a weighted
network and clusters that, repeating until every run agrees. The result
is steadier than any single run. Also stores agreement (as
clusterAgreement, for the starting results). Returns the communities.

**Arguments**

- `fields`: community results you already have, e.g. [louvain_class, infomap_class] (each method then counts once; nodes the methods split are settled by Louvain on the shared network). Default: run Louvain `runs` times with different seeds
- `runs`: how many Louvain runs per round (default 10)
- `threshold`: the share of runs a pair must be grouped together in to be kept, above 0 up to 1 (default 0.5)
- `resolution`: Louvain's resolution, as in louvainClusters (default 1)
- `seed`: seed for the first run; later runs add 1, 2, ... (default 0)
- `name`: node field to store the community in (default "consensus_class")
- `weight`: an edge field of tie strengths for the Louvain runs and modularity (default: unweighted, every edge 1)

### `constrainedStressLayout(x=None, y=None, length=50)`

Puts every node at its value of a numeric field along one axis and
arranges the other axis by stress, so it reads as a timeline or a
ranking and still as a network (graphlayouts'
layout_with_constrained_stress). The field's range is spread over as many
hops as the graph is wide. Give one of x or y.

**Arguments**

- `x`: a numeric node field placed left to right
- `y`: a numeric node field placed upwards
- `length`: pixels per hop (default 50)

Example: constrainedStressLayout(x=year)

### `convolutionClusters(field, width=None, name='convolution_class')`

Split nodes into classes by the values of a numeric node field
(Melancon and Sallaberry 2008): the values are histogrammed, the
histogram is smoothed with a Gaussian, and it is cut at the valleys (local minima) of the
smoothed curve; nodes between two cuts share a class. Try
plotHistogram(field) to see the valleys. Nodes without a number get -1.
Stores the class (0 = largest) and returns the classes.

**Arguments**

- `field`: the numeric node field to split by
- `width`: the Gaussian's standard deviation (default: Silverman's rule of thumb); smaller gives more classes
- `name`: name of the node field to write

Example: convolutionClusters(pagerank)

### `copyNode(template, name, **extra)`

Create a node with all field values copied from another. Extra
keyword arguments set fields on the new node.

**Arguments**

- `template`: the node to copy
- `name`: the new node's name

### `corePeriphery(name='core', method='flip')`

corePeriphery() splits the nodes into a densely connected core and a
periphery that links to the core but hardly to itself (Newman, Networks,
section 14.7.3; Borgatti and Everett's discrete model): the split that
best matches the ideal pattern where every pair involving a core node
is linked and no pair of peripheral nodes is. Returns the field, with
.size (the core's size) and .fit (the correlation with the ideal
pattern). Direction is ignored.

**Arguments**

- `name`: the node field set to 1 in the core, 0 outside
- `method`: "flip" (the pattern above: start from the top nodes by degree, then flip single nodes while the fit improves). The others use netUtils' pattern, where core-periphery pairs don't count either way, only that the core is complete and the periphery empty: "degree" (rk1_dc) and "eigenvector" (rk1_ec) try every cut of the nodes by degree or eigenvector centrality and keep the best; "search" starts from the better of those two and flips single nodes while the fit improves (in place of netUtils' genetic algorithm, GA)

Example: corePeriphery(method="search").fit

### `correspondenceAnalysis(field, rows=None, weight=None, name='ca', layout=False, dims=2, details=False)`

Places both sides of a two-mode network on the same map (Greenacre 1984;
ORA's Correspondence Analysis): rows and columns (the other side) that
share ties sit close together, and the first axis is the strongest
pattern in who goes with what. It is the SVD of the standardized
residuals of the row x column table. Coordinates (principal) go in
<name>1, <name>2, ... (nodes with no ties get none). Prints each axis's
share of the inertia (how much of the pattern it shows) and returns the
fields; with details=true returns a dict as R's ca package reports it.

```
correspondenceAnalysis(kind)
correspondenceAnalysis(kind, layout=true)    # also draw it
correspondenceAnalysis(kind, dims=4, details=true)
```

**Arguments**

- `field`: the node field saying which side each node is on
- `rows`: the value of field that marks the row side (default: its first value)
- `weight`: an edge field that counts ties by weight (default: each tie 1)
- `name`: the prefix of the coordinate fields (default ca: ca1, ca2)
- `layout`: true also places the nodes at their coordinates (the first two)
- `dims`: how many axes to keep (default 2)
- `details`: true returns {"fields", "eigenvalues" (every axis's principal inertia), "shares", "inertia" (their total), "chisq" (the table's chi-square, total x inertia), "df", "mass" ({node: share of the ties}), "contributions" ({node: [share of each kept axis's inertia]}), "cos2" ({node: [share of the node's inertia on each kept axis]})}

### `countPattern(pattern, at=None, name='pattern_count', without=None, **conditions)`

Counts, for every node, the matches of a pattern it takes part in, and
stores the count in a field, as Cypher's COUNT { } does. Conditions are
given as name=condition, as in match(). Returns the field.

```
countPattern("(n)-(m)", m=dept == 'dept9', name="dept9_ties")
countPattern("(n)-(a)-(b)-(n)", name="triangles")
```

**Arguments**

- `pattern`: the pattern, as in match()
- `at`: the name in the pattern whose node gets the count (default: the pattern's first named node)
- `name`: the node field for the count (default pattern_count)
- `without`: a pattern that must not also occur, as in match()

### `coverTime(start=None, runs=1, seed=0)`

How many steps a random walker takes to visit every node (the
cover time), averaged over runs, each starting from `start` or a new
random node. Directions are ignored; the graph must be connected.

**Arguments**

- `start`: the node to start from (default: a random node each run)
- `runs`: how many walks to average over
- `seed`: random seed

Example: coverTime(runs=30)

### `cugTest(measure, models=('density', 'degrees'), field=None, samples=200, seed=0, chart=False, method=None)`

A conditional uniform graph (CUG) test: is a statistic of this
network unusual for random networks that share some of its features?
Returns a table, a row per model: observed, nullMean, range95 (middle
95% of the random networks), pGreater and pLess (shares at least / at
most as extreme, counting the observed network). Direction is kept;
parallel edges count once. The table's .draws holds each model's
random networks' values ({model: [...]}) for a chart of your own.

**Arguments**

- `measure`: "transitivity", "clustering" (average local; both follow direction in a directed network, as transitivity(directed=true) and averageClustering( directed=true)), "centralization" (of degree, as centralization(degree)), "reciprocity", "degreeAssortativity", "averagePathLength" and "diameter" (over pairs that can reach each other), "components", or with field: "eiIndex" and "assortativity" (the nodes keep their values, the edges move). A count works too: an ergm term ("mutual", "triangle", "nodematch(gender)", "kstar(2)") or, directed, a triad type ("030T", "300"). Or a function: it gets a networkx graph and returns a number
- `models`: which random networks to compare with, each on the same nodes: "density" (the same number of edges, placed at random, G(n, m)), "gnp" (each pair tied with the network's density as its chance, G(n, p): the edge count varies), "degrees" (every node keeps its degree, edges rewired by swaps) and, directed, "man" (the same dyad census, U|MAN: as many mutual, one-way and empty pairs, placed at random); "size" (only the number of nodes: every pair tied with chance 1/2, as sna's cmode="size"); and "sbm" and "dcsbm", a posterior predictive check of a block model fitted to the partition in field= (e.g. sbmClusters' sbm_class): every pair of groups keeps its number of edges and, with "dcsbm", every node its degree ("sbm" draws that many distinct pairs; "dcsbm" swaps the observed edges' ends between edges joining the same two groups, so every replicate is simple)
- `field`: the node field for "eiIndex" and "assortativity", and the groups for "sbm" and "dcsbm"
- `samples`: random networks drawn per model
- `seed`: random seed, for repeatable results
- `chart`: true draws a histogram per model with the observed value marked
- `method`: for "reciprocity": as reciprocity(method=), "arc" (default), "dyad", or sna's "dyadic", "dyadic.nonnull" (grecip's default), "edgewise", "edgewise.lrr", "correlation"

Example: cugTest("mutual", models=["gnp", "density"], chart=true)

### `cycleCounts(maxLength=6, limit=5000000)`

Counts the simple cycles of each length from 3 up, ignoring direction:
{length: count}. In a two-mode network only even lengths occur. The search
is exhaustive.

**Arguments**

- `maxLength`: longest cycle to count
- `limit`: most search steps before it stops with an error (then try a smaller maxLength)

### `dagLevel(name='dag_level')`

Give each node of a directed acyclic graph its level: 0 for a
source (no incoming edges), otherwise one more than the highest level
among the nodes with an edge into it, i.e. the length of the longest path
reaching it. Useful as a layer for hierarchical drawings. Raises an
error when an edge is undirected or the graph has a cycle. Returns
the field.

**Arguments**

- `name`: name of the node field to write

### `degroot(alpha=0.35, noise=0.15, steps=200, start=None, seed=0, name='value', show=True)`

Noisy linear diffusion (DeGroot averaging): every node holds a
number, and at each step all at once move alpha of the way to their
neighbors' average and get a normal shock of sd noise,
x(t+1) = (1 - alpha) x(t) + alpha W x(t) + noise e, W the
adjacency divided by degree (a node without neighbors only decays).
Without noise the numbers settle on a consensus; with it they keep
moving together along the edges, which makeFromTimeSeries can read
back. Edge directions and weights are ignored. Stores the last
values in a node field, charts their mean and sd per step and
returns the history (h[t] is {node: value} after t steps).

**Arguments**

- `alpha`: the share of the way to the neighbors' average per step
- `noise`: the sd of each node's shock per step
- `steps`: how many steps to run
- `start`: the starting values: a node field or {node: value} (default: random normal, sd 1)
- `seed`: random seed
- `name`: the node field for the values
- `show`: false skips the summary line and the chart

Example: runs = [degroot(seed=s, show=false) for s in range(5)]; saveRuns(runs, "runs.csv")

### `demo(step=None)`

Starts a guided tour of GUESS for newcomers, from selecting nodes to
communities, what-if analysis, Altair charts, a contagion model and a
small app. Each step explains an idea and runs its code as a normal
console cell. If you have a graph of your own, the tour opens the sample
in a new graph tab and leaves yours alone.

**Arguments**

- `step`: where to start: a step number (1 starts again, 9 at step 9) or a level, "basic", "intermediate" or "advanced", for its first step (default: where you left the tour)

Example: demo(), demo(1), demo("advanced")

### `densification(time, steps=20, show=True)`

Asks whether a growing network gets denser: as it grows, edges e(t) ~
nodes(t)^a (Leskovec, Kleinberg & Faloutsos 2005). The network at time t
is the edges up to t and the nodes they touch; repeated ties between the
same two nodes count once. a = 1: mean degree stays the same as it grows
(sparse, as most models assume); a > 1: it densifies (1.1-1.7 in citation,
patent and collaboration networks); a = 2: a fixed share of all pairs
(dense, as graphon models imply). Returns {"a", "points"}.

**Arguments**

- `time`: edge field (a number or date) saying when each edge appeared
- `steps`: at how many times to measure the network
- `show`: true draws the log-log line with its fit

Example: densification(year)

### `density()`

The share of all possible node pairs that are linked: linked pairs
divided by n(n-1)/2 (parallel edges count once, self-loops not at all).
Direction counts: when any edge is directed, linked ordered pairs
divided by n(n-1), an undirected edge linking both ways (so a -> b
alone is 1/2 of the pair, a -> b plus b -> a all of it).

### `densityMap(weight=None, radius=None, levels=4, palette='Blues', heat=True, lines=True, opacity=0.6)`

Shades the space under the graph by how crowded it is with nodes (a
heatmap) and draws contour lines around the dense areas. It follows
layouts and hidden nodes. removeDensityMap() takes it away.

**Arguments**

- `weight`: a numeric node field to weight each node by (missing or negative values count 0); default: each node counts once
- `radius`: how far each node spreads, in graph units (default: from the spacing of the nodes)
- `levels`: the number of contour lines (0 to 20), or a list of levels as fractions of the peak, e.g. [0.25, 0.5, 0.75]
- `palette`: any palette name (see palettes())
- `heat`: false draws only the contour lines
- `lines`: false draws only the heat
- `opacity`: the heat's strongest opacity, 0 to 1

Example: densityMap(sales)

### `differenceTest(a=None, b=None, measure='strength')`

Asks whether node a's strength (or another measure) really differs from
node b's, from networkStability()'s resamples (bootnet's bootstrapped
difference test): the middle 95% of the resampled differences, significant
when it leaves out 0. Returns {"difference", "low", "high", "significant"}
(a list of them for all pairs).

**Arguments**

- `a`: a node, or an edge for measure="edge" (default: with b omitted too, prints every significantly different pair)
- `b`: the node (or edge) to compare it with
- `measure`: "strength", "expected influence", or "edge" to compare two edges' weights

### `diffuseValues(field, steps=3, damping=0.5, weight='weight', name='diffused')`

Spreads known values to their neighbors for a few steps, as heat
spreads (scikit-network's Diffusion). Nodes with a value in the field
start with it; the others start at the average of the known values.
At each step every node, known ones included, moves part of the way
toward the weighted average of its neighbors. Unlike
harmonicScores, the known values drift too and nothing is solved to
the end: few steps keep values local, many smooth them out to one
average per connected part. Directions are ignored. Returns the field.

**Arguments**

- `field`: node field with the known values (None: unknown)
- `steps`: how many steps of spreading
- `damping`: how far each step moves a node toward its neighbors' average (0: not at all, 1: all the way)
- `weight`: edge field used as the edge weights; edges with weight 0 or less are left out (None: every edge counts 1)
- `name`: node field the spread values are stored in

Example: diffuseValues(score, steps=5)

### `diffusionCentrality(p=None, T=None, name='diffusion')`

How many times, in expectation, the network hears a piece of news that
starts at a node, when each informed node tells each neighbour with
probability p in each of T rounds (Banerjee, Chandrasekhar, Duflo &
Jackson 2013): DC = sum over t = 1..T of (pA)^t 1. Directed edges carry
the news from source to target. As T grows, with p below 1/lambda1 (the
largest eigenvalue of A) it approaches Katz-Bonacich centrality
(up to scale); with p above 1/lambda1 it becomes proportional to
eigenvector centrality. Stores the node field and returns {node: value},
highest first.

```
diffusionCentrality()
diffusionCentrality(p=0.2, T=3)
```

**Arguments**

- `p`: the chance a node passes the news to each neighbour per round (default 1/lambda1, the paper's critical value)
- `T`: the number of rounds (default: the diameter, the longest shortest path following direction; on more than 2,000 nodes, the longest found from 50 starting nodes)
- `name`: the node field for the result

### `disableExtension(name)`

Turns an extension off: its commands go away now and it doesn't load
at start-up, but it stays installed (enableExtension brings it back).

**Arguments**

- `name`: the extension's name, as extensions() lists it

Example: disableExtension("brokerage")

### `dismantle(method='ci', target=0.1, reinsert=False, l=2, seed=0, name='attack_order', show=True)`

Removes nodes, as an attacker would, until the largest connected piece
holds at most `target` of the nodes, and says how many it took. The graph
isn't changed. Stores the order of removal in a node field (1 = first;
attack_order >> color shows it), charts the largest piece against the
share removed, and returns {"nodes": removed nodes in order, "removed":
how many, "share": as a share of all nodes, "auc": area under the curve
up to the target (lower means a faster break-up; the measure in Artime
et al. 2024), "curve": [(share removed, largest piece share)]}. Direction
is ignored. bestAttack() compares the methods.

**Arguments**

- `method`: the attack, or a node field (highest first): "degree", "betweenness", "pagerank": highest first, ranked once; "adaptive degree", "adaptive betweenness", "adaptive pagerank": ranked again as nodes go (betweenness and PageRank every 1% of the nodes); "ci": collective influence (Morone and Makse 2015), recomputed as nodes go; "corehd": the highest degree in the 2-core until there is no core, then trees cut at their centers (Zdeborova et al. 2016), fast and among the best; "random": failures, for comparison
- `target`: stop when the largest piece holds at most this share of the nodes, between 0 and 1 (default 0.1)
- `reinsert`: true puts back the removed nodes the attack didn't need, those that join the smallest pieces first (Braunstein et al. 2016); it lowers the count for every method
- `l`: for "ci": how many steps out to look (default 2)
- `seed`: random seed, for "random" and tie-breaking
- `name`: the node field for the order of removal (default attack_order)
- `show`: true prints the result and draws the chart

### `dissolutionCoef(duration, deathRate=0)`

The Persist(edges) coefficient that makes ties last `duration`
steps on average, as EpiModel's dissolution_coefs(~offset(edges)):
a tie survives a step with chance 1 - 1/duration, so its coefficient
is log(duration - 1) (crude). With deathRate, each partner also
leaves with that chance per step, so the tie itself must last
longer: chance (1 - 1/duration) / (1 - deathRate)^2 (adjusted).
Subtract it from the formation coefficient of edges fitted on a
cross-section (EpiModel's edges-dissolution approximation). Returns
{"crude": ..., "adjusted": ...}.

**Arguments**

- `duration`: the mean length of a tie, in steps (above 1)
- `deathRate`: the chance per step that a node leaves (default 0)

Example: dissolutionCoef(25, deathRate=0.001)

### `distance(source, target)`

The straight-line distance between two nodes' positions on screen.

**Arguments**

- `source`: the first node
- `target`: the second node

### `distributeNodes(axis='x', nodes=None)`

Spreads nodes so their centers are evenly spaced between the two
outermost ones, keeping their order.

**Arguments**

- `axis`: "x" (default) spreads them horizontally, "y" vertically
- `nodes`: the nodes to spread (default: the selected nodes, or all nodes if none are selected)

### `dominance()`

dominance() finds what every centrality index agrees on. v
dominates u when all of u's neighbours (other than v) are also v's
neighbours; then degree, closeness, betweenness, eigenvector and
most other indices never rank u above v. Stores `dominates` (how
many nodes it strictly dominates) and `dominated_by` (how many
strictly dominate it); nodes with the same neighbours are tied and
count for neither. Prints the share of pairs that are ordered this
way (1 only for a threshold graph, where every index gives the same
ranking) and returns a table of the nodes nobody dominates: every
such index puts one of them first. Undirected graphs only.
Example: dominance(), then colorize(dominates).

### `driverNodes(name='driver')`

Finds a smallest set of nodes from which a linear dynamic system on the
network can be steered to any state (structural controllability, Liu,
Slotine and Barabasi 2011): the nodes left unmatched by a maximum matching
of the edges' heads to their tails. Edges should be directed (an
undirected edge counts both ways). Marks them, prints their share n_D and
returns them.

**Arguments**

- `name`: node field marking the driver nodes

### `duplicate(items, dx=20, dy=20)`

Copy nodes, every field, with the edges among them, and return the
copies. A copy of bob is bob_2 (or bob_3, ...); a label that was the
name becomes the new name, one set by hand is kept. Edges to nodes
outside items are not copied. Edit mode's Ctrl/Cmd+D runs it on the
selection.

**Arguments**

- `items`: the nodes to copy (a node, or a set or list; edges in it are ignored)
- `dx`: how far to the right of each original its copy goes
- `dy`: how far below each original its copy goes

### `edgeBetween(a, b)`

The set of edges joining two nodes, in either direction; usually one
edge, empty when they aren't linked. edgeBetween(a, b).color = red
styles it; edgeBetween(a, b)[0] is the edge itself.

**Arguments**

- `a`: one node, or its name
- `b`: the other node, or its name

Example: edgeBetween("Alice", "Bob")

### `edgeBoostClusters(method='louvain', link='common', runs=50, share=None, threshold=None, seed=0, name='edgeboost_class', weight=None)`

Finds communities that survive missing ties (EdgeBoost: Burgess, Adar &
Cafarella 2016). It adds a random batch of likely-but-absent ties to the
network, scored by link prediction, clusters it, and repeats. Nodes
grouped together in many runs form the communities; nodes in no steady
group of three or more join the group they share most runs with. Helps
most on sparse or partly observed networks. Returns the communities.

**Arguments**

- `method`: the clustering: "louvain" (default), "leiden", "infomap", "walktrap" or "labelpropagation"
- `link`: the link prediction score: "common" neighbours (default), "jaccard", "adamic_adar" or "local_path"
- `runs`: how many runs (default 50, at least 3)
- `share`: add ties equal to this share of the edges each run (e.g. 0.1 for 10%; default: a random number each run)
- `threshold`: the share of runs a pair must be grouped together in (e.g. 0.8; default: the cutoff that best separates steady groups)
- `seed`: seed for the random choices (default 0)
- `name`: node field to store the community in (default "edgeboost_class")
- `weight`: an edge field of tie strengths for the clustering (default: unweighted, every edge 1)

Example: edgeBoostClusters(method="infomap", link="jaccard")

### `edgeConnectivity()`

The fewest edges whose removal disconnects the graph (R's
edge_connectivity; 0 if it is already disconnected; parallel edges
count once). Follows edge direction when there is any.

### `edgeCrossings(pairs=False)`

Counts the pairs of edges that cross in the current drawing, with edges
as they are drawn: straight, routed through bends (bundling, orthogonal
routing) or curved (curvedEdges); edges sharing a node don't count. A
planar network can be drawn with no crossings; finding such a drawing is
another matter.

**Arguments**

- `pairs`: true returns the crossing pairs of edges instead of the count

Example: for e1, e2 in edgeCrossings(pairs=true): e1.color = red

### `edgeData(*args)`

edgeData(field, ...) or edgeData(edges, field, ...): one row per edge
(`name` is "a-b"), with `_edge`, the edge's id, for linking.

### `edgeStrength(name='edge_strength')`

Measure how embedded each edge is in its neighborhood
(Auber, Chiricota, Jourdan and Melancon 2003): it counts the triangles
and squares through the edge, relative to how many there could be. Edges
inside dense groups score high; a bridge between groups scores 0, so
hiding or cutting weak edges reveals the groups (see strengthClusters).
Directions are ignored. Returns the field.

**Arguments**

- `name`: name of the edge field to write

### `effectiveDiameter(q=0.9, samples=None, approx=False)`

The number of hops within which most of the connected pairs of
nodes lie, interpolated between whole hops (Leskovec, Kleinberg,
Faloutsos 2005; SNAP's definition). Less sensitive to a few long
paths than the diameter. Direction is ignored.

**Arguments**

- `q`: the share of connected pairs (0 to 1)
- `samples`: search from this many random nodes (default: every node, or 1000 when there are over 2000 nodes)
- `approx`: true estimates it from every node with HyperANF (Boldi, Rosa, Vigna 2011; ~1% error, for millions of nodes)

Example: effectiveDiameter(approx=true)

### `effectiveDistance(node, weight='weight', name='eff_distance')`

Measures how 'close' every node is to the given one through a travel
network, as an epidemic would see it (Brockmann and Helbing, Science
2013). From node m, the share of m's traffic (weight) that goes to n is
P; the step m -> n costs 1 - ln P, so busy routes are short and a route
among many is long. Marks the edges of the shortest-path tree in the edge
field `eff_tree`. Arrival times of real epidemics grow almost linearly
with it. Returns the field.

**Arguments**

- `node`: where the epidemic starts
- `weight`: the edge field of traffic (None: every edge 1)
- `name`: the node field for the shortest total (unreachable nodes get None; default eff_distance)

### `egoData(egos, alters, aaties=None, egoID='egoID', alterID='alterID', source='Source', target='Target')`

Ego data from survey tables, as egor() reads them: one row per
ego, one row per alter an ego named (with that ego's id), and
optionally the ties among each ego's alters. Columns other than
the ids are fields. ergmEgo fits an ERGM to the result. With alters
a number, egos is one wide file instead (egor's onefile_to_egor): a
row per ego, alter k's fields in columns ending in k (age1 .. age5
give the alters' age), and aaties the prefix of the alter-alter tie
columns (close12, close13, ... or close1_2: a tie unless empty or 0).

```
e = egoData("gss.csv", 5, aaties="close", egoID="id")
```

**Arguments**

- `egos`: the egos: a CSV file's path or a list of rows ({column: value})
- `alters`: the alters, one row each, as egos; or how many alter slots the wide file egos has
- `aaties`: the ties among an ego's alters: ego id, and the two alters' ids (needed for triangle, esp, gwesp); for a wide file, the tie columns' prefix
- `egoID`: the column holding the ego's id (in all three)
- `alterID`: the alters' column of their ids (used by aaties)
- `source`: aaties' column of the first alter
- `target`: aaties' column of the second alter

Example: e = egoData("egos.csv", "alters.csv", "aaties.csv")

### `egoDegrees(data, by=None, scaleto=None, prob=False)`

The egos' degree distribution (the number of alters each named),
as egor's degreedist. Returns a table: a row per degree.

**Arguments**

- `data`: ego data (egoSample or egoData)
- `by`: an ego field: a column per value
- `scaleto`: scale the counts to a population of this size
- `prob`: true gives proportions (of each column's egos)

Example: egoDegrees(e, by="sex")

### `egoHomophily(data, field)`

How much more often egos name alters like themselves than chance
would give: the odds that an ego-alter pair matches on field, over the
odds that two egos paired at random (every ego with every other) match.
1 is no homophily; 2 means matching is twice as likely in the odds.
Pairs with a value missing are left out. Returns {"oddsRatio",
"observed" (share of ego-alter pairs that match), "chance" (share of
random pairs that match)}.

**Arguments**

- `data`: ego data (egoSample or egoData)
- `field`: a field of egos and alters

Example: egoHomophily(e, "race")

### `egoMixing(data, field, rowprob=False, show=True)`

Mixing by a field from the egos' reports: how many of each value's
egos' alters have each value. A tie between two sampled egos counts
once from each. Returns {ego value: {alter value: count}}.

**Arguments**

- `data`: ego data (egoSample or egoData)
- `field`: a field of egos and alters
- `rowprob`: true divides each row by its total
- `show`: true prints the table

Example: egoMixing(e, "race", rowprob=true)

### `egoSample(n=None, seed=0, replace=False, fields=None, data=None)`

Ego data from the graph, as a survey of egos would collect it
(egor's as.egor): for each ego its fields, its alters (neighbours,
with their fields) and the ties among its alters. Ties' direction
is ignored. With data= it samples egos from ego data instead (the
workshop's resampling). ergmEgo fits an ERGM to the result.

**Arguments**

- `n`: how many egos (default: every node, or every ego of data=)
- `seed`: random seed for the sample
- `replace`: true samples with replacement (an ego may repeat)
- `fields`: the node fields to keep (default: all but the built-in ones such as color and x)
- `data`: ego data to sample egos from, instead of the graph

Example: e = egoSample(50, seed=1)

### `egpHazard(formula, coef=None, process=None, rate=1, duration=None, toggles='all', bipartite=None)`

The rate at which each pair of nodes would toggle next (form or
end its tie) under an ERGM generating process, from the graph as it
is (ergmgp's EGPHazard). Returns a table, fastest first: from, to,
formation (true for a tie that would form) and logHazard (the log
rate; exp(logHazard) is the expected toggles per unit of time).

**Arguments**

- `formula`: the model, as in simulateEGP
- `coef`: the coefficients, as in simulateEGP
- `process`: "LERGM" (default), "CRSAOM", "CI", "DS" or "CTERGM", as in simulateEGP
- `rate`: multiplies every rate
- `duration`: the mean tie duration of a CDCSTERGM, as in simulateEGP
- `toggles`: "all" pairs, "edges" (ties that would end) or "nulls" (ties that would form)
- `bipartite`: for a two-mode network, the node field saying which side each node is on: only pairs across the sides

Example: egpHazard(edges + esp(0), coef=[-1.5, 0.3]) >> table

### `eigengenes(traits=None)`

Each module's eigengene from the last makeFromCoexpression: {module: [one
value per sample]}, the module's main up-and-down pattern. With traits it
instead prints and returns the correlation of every module with every
trait and its p-value (Fisher z), WGCNA's module-trait table.

**Arguments**

- `traits`: a dict {name: [one number per sample]} (default: none, return the eigengenes)

### `eiIndex(field)`

Krackhardt and Stern's E-I index: (external ties - internal ties) /
all ties, where internal ties join two nodes in the same group. -1: every tie stays inside its group; +1: every tie
crosses groups. Returns {"overall": ..., "groups": {value: index}} (a
group's index counts the ties of its members) and stores each node's own
index in the node field ei.

**Arguments**

- `field`: the node field giving each node's group

### `einverse(seq)`

All edges not in seq.

**Arguments**

- `seq`: an edge or a set or list of edges

### `embed(dims=8, walks=10, length=40, window=5, p=1.0, q=1.0, seed=0, name='emb', method='node2vec', twoMode=None)`

Gives every node coordinates such that nodes in similar network
positions are close. The default is node2vec (Grover and Leskovec
2016): random walks from every node, then a factorization of how often
nodes co-occur within a few steps of each other. The other methods
factor a matrix of the network directly, as scikit-network does, and
are exact and quick. The coordinates are ready for
scatterLayout(emb0, emb1), similarity searches or a classifier
(toNetworkX(), or export the table). Fine up to a few thousand nodes.
Directions and edge weights are ignored.

**Arguments**

- `dims`: how many dimensions (coordinates per node)
- `walks`: how many random walks start from each node (node2vec)
- `length`: how many nodes long each walk is (node2vec)
- `window`: how many steps apart two nodes can be and still count as co-occurring (node2vec)
- `p`: return bias: below 1 the walks tend to step back to where they came from (node2vec)
- `q`: explore bias: below 1 the walks tend to move away to new nodes (node2vec)
- `seed`: random seed for the walks or the random projection
- `name`: the fields' prefix: emb gives emb0, emb1, ...
- `method`: "node2vec"; "spectral" (the eigenvectors of the normalized Laplacian after the constant one, as a random walk sees the graph; each node's vector has length 1); "svd" (the singular vectors of the adjacency matrix, scaled by the singular values); "gsvd" (the same after dividing each row and column by the square root of its degree, so hubs don't dominate; vectors of length 1); or "random" (FastRP: a random projection smoothed over three steps of neighbors, very fast; vectors of length 1)
- `twoMode`: with "svd" or "gsvd", a node field with two values saying which side each node is on, e.g. kind: the matrix is the two-mode one (rows one side, columns the other) and both sides get coordinates in the same space, so a person sits near the events they attend

Example: embed(dims=8)

### `enableExtension(name)`

Turns an extension back on and loads it.

**Arguments**

- `name`: the extension's name, as extensions() lists it

Example: enableExtension("brokerage")

### `enrichment(seq, sets, background=None, count=10, smallest=2, show=True)`

Test which sets are over-represented among some nodes. For each set
it gives the overlap k of n nodes, the set's size K among the N
background nodes, the fold enrichment (k/n)/(K/N), the hypergeometric
p-value and the Benjamini-Hochberg q-value (the false discovery rate
over all sets tested). Returns all rows as dicts, best first.

**Arguments**

- `seq`: the nodes to test, e.g. leiden_class == 0
- `sets`: the sets, from readSets or any {name: [node names or labels]}
- `background`: the nodes to compare against (default: every node in the graph that is in at least one set)
- `count`: how many rows to print, by p-value
- `smallest`: skip sets with fewer background members than this
- `show`: false prints nothing (just returns the rows)

### `ergm(formula, estimate=None, samples=500, interval=None, burnin=None, seed=0, bipartite=None, constraints=None, offsetCoef=None, missing=None, init=None, target=None, maxit=None, verbose=False, loglik=True, response=None, reference=None, layers=None, networks=None, timeout=600, engine='auto', directed=None)`

Fits an exponential random graph model to the graph: how likely each
tie is given the rest of the network and the nodes' fields. A positive
estimate means networks with more of that statistic are more likely
(homophily for nodematch, closure for gwesp). The network is directed
if any edge is. Returns the fit (fit.coef, fit.se, fit.table);
ergmGOF(fit) checks it and simulateERGM(fit) draws a network from it.
fit.loglik and fit.aic are on statnet's scale (relative to the
model with every coefficient 0); a Poisson fit of dyad-independent
terms also has R glm's numbers: fit.glm_loglik, fit.glm_aic,
fit.deviance, fit.null_deviance.
Written from the published methods (Hunter & Handcock 2006 and
others; see the manual), up to 3000 nodes.

**Arguments**

- `formula`: the model's terms joined by +, named as in statnet's ergm: edges, density, mutual, asymmetric, sender, receiver, triangle, ttriple, ctriple, transitive, intransitive, m2star, cycle(k), triadcensus, balance, kstar(k), istar(k), ostar(k), degree(k), idegree(k), odegree(k), degrange(from, to), idegrange, odegrange, concurrent, isolates, gwdegree(decay), gwidegree, gwodegree, esp(k), dsp(k), nsp(k), gwesp(decay), gwdsp(decay), gwnsp(decay), nodematch(field), nodemix(field), nodefactor(field), nodeifactor, nodeofactor, nodecov(field), nodeicov, nodeocov, absdiff(field), absdiffcat(field), edgecov(x), dyadcov(x), and for two-mode networks b1factor(field), b2factor, b1cov(field), b2cov, b1star(k), b2star(k), gwb1degree(decay), gwb2degree. Operators: F(terms, filter) counts terms on the dyads a filter passes (absdiff(grade) < 1, not nodematch(group)); S(terms, group == "a") on a subgraph; Symmetrize(terms, "weak") on a directed network made undirected; a:b and a*b interact dyad-independent terms; Sum(terms, label). A field expression is a covariate: nodecov(wealth^2). k may be a list, e.g. esp([0, 1, 2]), for one term each. nodematch(field, diff=true) gives each value its own homophily term. Factor terms (nodefactor, nodeifactor, nodeofactor, nodemix, nodematch, b1factor, b2factor) take levels=[values to keep]; levels=-1 drops the first value, levels=true keeps all. On directed networks the shared-partner terms (esp, dsp, nsp, gwesp, gwdsp, gwnsp) count partners k of i->j with i->k->j (type="OTP", the default), or type="ITP" (j->k->i), "OSP" (i->k, j->k), "ISP" (k->i, k->j). transitive and intransitive count two-paths i->j->k closed or not by i->k, as statnet computes them. edgecov(x) and dyadcov(x) are a value for each pair of nodes, given as qapRegression takes a relation (an edge field, another graph's name, a matrix), or edgecov(graph, field) for an edge field of another graph. sender and receiver give each node (but the first) its own out-tie and in-tie effect, so "edges + sender + receiver + mutual" is Holland & Leinhardt's p1 model (directed networks, up to 200 nodes). offset(term) fixes a term's coefficient at its value in offsetCoef, e.g. "offset(edges) + triangle". gwesp(0.5) and the other gw terms hold the decay fixed; gwesp(0.5, fixed=false) or gwesp() estimate it too (coefficients gwesp and gwesp.decay, a curved model; 0.5 is then the starting value; cutoff= caps the counts, 30 by default). triangles is triangle
- `estimate`: "MPLE" (pseudo-likelihood, fast; the exact MLE when no term depends on other ties) or "MLE" (by MCMC); default: "MLE" when a term depends on other ties, else "MPLE"
- `samples`: how many simulated networks each MCMC step uses
- `interval`: how many tie toggles between simulated networks (default: from the number of node pairs)
- `burnin`: how many toggles before the first simulated network (default: from the number of node pairs)
- `seed`: random seed for the MCMC
- `bipartite`: for a two-mode network, the node field saying which side each node is on (its first value is statnet's first mode, as in twoModeStats); only ties between the sides vary
- `constraints`: which networks the model ranges over, as statnet's constraints joined by +: "edges" (the tie count is fixed), "degrees" (every degree is fixed), "bd(maxout=3)" (degrees bounded: maxout, maxin, minout, minin; undirected networks use the out ones), "blockdiag(dept)" (only ties within a group vary), "blocks(dept, levels2=[[a, b]])" (ties between those values stay as observed), "fixallbut(x)" (only the dyads of relation x vary), "Dyads(fix=nodematch(dept))" or "Dyads(vary=...)" (dyad-independent terms say which dyads vary), "egocentric(field)" (dyads of nodes where field is true stay as observed), "observed" (missing dyads stay empty). Statistics a constraint holds constant get 0, as in statnet
- `offsetCoef`: the coefficients of the offset(...) terms, in order: a number or a list; -inf forbids the statistic (no network has more than the least possible), inf forces it
- `missing`: the ties nobody observed (statnet's NA edges): an edge field, whose edges with the value true or no value mark their pair of nodes unobserved (they aren't ties), or nodes whose ties are unknown (directed: the ties they send). The MPLE leaves those dyads out and the MLE samples them (Handcock & Gile 2010)
- `init`: where the MCMC starts: "MPLE" (default), "CD" (contrastive divergence), or the starting coefficients (a list in the fit's order, or {"edges": -2})
- `target`: fit to these statistics instead of the network's: one per statistic (a list) or {"edges": 40}; exact when every term is dyad-independent. The graph may be empty (then say directed=true if it is)
- `maxit`: the most MCMC iterations; by default 20, and if they don't converge from the MPLE, up to 30 more with Hummel, Hunter & Handcock's (2012) stepping
- `verbose`: true prints a line per MCMC iteration
- `loglik`: false skips the log-likelihood (AIC, BIC) of a fit by MCMC, which takes 16 more samples (bridge sampling)
- `response`: an edge field of counts: fits a valued ERGM (Krivitsky 2012) to its values (no edge: 0), exactly when every term is dyad-independent, else by MCMC, with the valued terms sum, nonzero (edges is nonzero), atleast(k), atmost(k), greaterthan(k), equalto(k, tolerance=0), ininterval(lower, upper, open=[true, true]), CMP, mutual(form="min") (also "nabsdiff", "product", "geometric"), transitiveweights(twopath, combine, affect) and cyclicalweights (twopath "min" or "geomean", combine "max" or "sum", affect "min" or "geomean"), nodecovar, nodeocovar, nodeicovar (center=true, transform="sqrt"), B(terms) for binary terms of the network of nonzero values, and nodematch, nodemix, nodefactor, nodeifactor, nodeofactor, nodecov, nodeicov, nodeocov, absdiff, absdiffcat, edgecov, sender, receiver with form="sum" (the values, default) or form="nonzero". Constraints that fix dyads work; missing=, target= and the edges, degrees and bd constraints don't yet
- `reference`: a valued model's reference measure, the distribution of a dyad's value when every coefficient is 0: "Poisson" (default), "Binomial(3)" (3 trials), "Geometric" or "DiscUnif(0, 3)"
- `layers`: a multilayer model (Krivitsky, Koehly & Marcum 2020; statnet's ergm.multi): the edge field whose values are the layers (relation = advice, friends, ...), one network per value on the same nodes, or a list of 0/1 edge fields, a layer each (layers=[advice, friendship, cowork], as loadStatnetData("Lazega") gives them). Terms inside L(terms, layer) count on one layer, e.g. L(edges, friends), or on a logical one: advice & friends (both), advice | friends (either), advice & ~friends (not), xor(a, b), t(advice) (reversed), sums and comparisons ((a + b + c) > 1); a list, L(edges, [advice, friends]), sums the layers, and L(edges) counts on every layer. Cross-layer terms: CMBL(layers) (Conway-Maxwell-Binomial dependence of a dyad's layers), mutualL([a, b]) (a tie in a reciprocated in b), twostarL([a, b], "out") (two-stars across layers; "in", "path"). A term outside L is summed over the layers, as statnet's
- `networks`: a model of several networks (Krivitsky, Coletti & Hens 2023; ergm.multi's Networks): the node field saying which network each node is in (no ties between networks). N(terms) sums the terms over the networks (one pooled coefficient); N(terms, ~lm) makes the coefficients depend on network covariates, an R-style formula of n (the network's size) and node fields with one value per network: N(edges, ~log(n)), N(edges, ~I(n <= 20) + region), N(mutual, ~0 + factor(network)) (one coefficient per network). ergmGOF(fit) checks each network (statnet's gofN)
- `timeout`: the most seconds the fit may take (default 600; None: no limit): a fit that hasn't converged by then stops with an error. A model whose simulated networks fill up (or empty out) stops sooner, with a message saying it looks degenerate
- `engine`: the MCMC sampler: "auto" (default) the compiled one when every term has a compiled version, else Python's; "python" always Python's; "kernel" the compiled one or an error saying why not
- `directed`: true or false: whether the network is directed (default: directed if any edge is), e.g. for an empty graph and target=

Example: ergm("edges + nodematch(dept) + gwesp(0.5)", constraints="bd(maxout=5)")

### `ergmDiagnostics(fit, chart=True, top=8)`

Checks the MCMC behind an ERGM fit, as statnet's mcmc.diagnostics:
for each statistic of the last iteration's sample of networks, its
observed value, the sample mean and spread, the autocorrelation at
lag 1 (and lag5, lag10, lag50), the effective sample size (how many
independent networks the correlated sample is worth), Geweke's test
that the sample's start (first 10%) and end (last 50%) have the same
mean (gewekeZ, gewekeP; as coda's geweke.diag), and a test that the
sample mean equals the observed value (diffZ, diffP), each mean's
variance from the chain's spectral density at 0. A good fit's sample
centres on the observed values; a trace that drifts, a small Geweke
p or a small effective size asks for more interval= or burnin=.
Prints the joint Geweke and mean tests (chi-squared over all the
statistics) and the statistics' cross-correlations; the table
carries them as .geweke, .meanTest ({"chi2", "df", "p"}) and
.crosscorr ({statistic: {statistic: r}}). Draws a trace and a
density chart per statistic. Returns the table.

**Arguments**

- `fit`: the result of ergm(...) or tergm(...) fitted by MCMC, or of bergm(...) or ergmm(...) (the posterior's traces)
- `chart`: false skips the charts
- `top`: the most statistics to chart (the table has all)

Example: ergmDiagnostics(fit)

### `ergmEgo(data, formula, popsize=1, ppopsize=None, samples=500, interval=None, burnin=None, seed=0, init=None, maxit=None, verbose=False)`

Fits an ERGM from ego data (Krivitsky & Morris 2017, as statnet's
ergm.ego): each ego's share of the model's statistics, averaged and
scaled to a pseudo-population of the egos, gives the statistics the
model must match. An offset, netsize.adj = -log(N'/popsize), keeps
the mean degree as the network grows, so the coefficients hardly
depend on the pseudo-population's size N' once it is a few hundred
(a larger ppopsize helps with few egos). Standard errors count the
sampling of egos. The terms are those a node's ego network fixes:
edges, nodecov, nodefactor, nodematch, nodemix, absdiff, absdiffcat,
degree, degrange, concurrent, isolates, kstar, gwdegree, and with
alter-alter ties triangle, esp, gwesp and transitiveties. ergmGOF
and simulateERGM take the fit. Undirected only.

**Arguments**

- `data`: ego data (egoSample or egoData)
- `formula`: the model's terms joined by +
- `popsize`: the population's size; 1 (the default) gives the edges coefficient per capita; the population's size gives the log-odds of a tie in it
- `ppopsize`: the pseudo-population's size N' (default popsize, or the number of egos when popsize is 1): each ego appears round(N'/egos) times
- `samples`: MCMC networks per iteration (degree and closure terms are fitted by MCMC; the rest exactly)
- `interval`: MCMC steps between networks
- `burnin`: MCMC steps before the first
- `seed`: random seed
- `init`: starting coefficients (MCMC)
- `maxit`: the most MCMC iterations
- `verbose`: true prints a line per MCMC iteration

Example: f = ergmEgo(e, edges + degree(0) + nodematch(race), popsize=1000)

### `ergmGOF(fit, samples=50, seed=0, coef=None, chart=False, GOF=None, engine='auto')`

Checks an ERGM fit (Hunter, Goodreau & Handcock 2008): it simulates
networks from the fitted model (within its constraints) and compares
them with the observed one: first on the model's own statistics
("model edges", ...), which a converged fit reproduces on average, then
on the degree distribution, edgewise shared partners (ESP) and geodesic
distances, statistics the model wasn't fitted to (for a valued fit,
of the network of nonzero values). Each row gives the
observed count, the simulated mean and middle 95%, and a p-value: small
p (and observed outside the range) marks where the model misses.
For a tergm fit it draws each observed transition again from the wave
before it and compares the model's statistics, a row per transition
("<state> Form~edges"). Returns the table.

**Arguments**

- `fit`: the result of ergm(...), bergm(...) (each network from its own posterior draw, as Bergm's bgof), ergmm(...) (likewise, as latentnet's gof.ergmm), tergm(...) or btergm(...) (each wave simulated from the pooled coefficients, rows "<state>.degree 2"), or a model formula with coef=
- `samples`: how many networks to simulate
- `seed`: random seed for the simulation
- `coef`: the coefficients of a formula given as fit, one per statistic (a list, or {"edges": -2, ...})
- `chart`: true also draws statnet's GOF plot: a panel per kind of statistic, the simulated values as boxes and the observed ones as a black line through them
- `GOF`: for a multi-network fit (networks=), the statistics to check in each network (default: the model's own, inside N), as ergm.multi's gofN: rows "<network> <statistic>" with a Pearson residual, (observed - simulated mean) / simulated sd. A multilayer fit (layers=) gets each layer's degrees, shared partners and distances ("advice.outdegree 3")
- `engine`: the MCMC sampler, as in ergm: "auto", "python" or "kernel"

Example: ergmGOF(fit, chart=true)

### `ergmm(formula, response=None, family='Bernoulli', trials=None, priorVar=None, priorVarDf=None, samples=1000, burnin=10000, interval=5, seed=0, layout=True, engine='auto')`

Fits a Bayesian latent space model, as statnet's latentnet ergmm:
each node gets a position in an unseen social space and ties are
likelier between close nodes, beside the dyad-independent ERGM terms
of the formula and an intercept. euclidean(d=2, G=3) clusters the
positions into 3 groups (Handcock, Raftery & Tantrum 2007);
rsender, rreceiver and rsociality add each node's random effect
(Krivitsky et al. 2009). The posterior is sampled by MCMC with
latentnet's default priors. Prints the coefficients' posterior
means, sds and 95% intervals (and the random effects' variances)
and their minimum Kullback-Leibler estimates (fit.mkl: coef,
positions and random effects closest to the posterior's tie
distribution); stores the posterior mean positions in latent0, latent1, ..., and
with clusters the most likely one in latent_group and each
cluster's membership probability in latent_p0, latent_p1, ...
(pieChart([latent_p0, latent_p1, latent_p2]) draws latentnet's pie
plot). ergmDiagnostics(fit) draws the traces; ergmGOF(fit) compares
the degrees, shared partners and distances of networks simulated
from posterior draws with the observed ones (latentnet's
gof.ergmm). Dyad-dependent terms (mutual, triangle) enter as in
latentnet, through their change statistics in the observed network:
in effect a pseudo-likelihood. latentSpace is the quick maximum
likelihood version.

**Arguments**

- `formula`: euclidean(d, G=0) and the random effects, plus ergm terms (nodematch(group), nodefactor(leader), absdiff(age), ...; not curved ones)
- `response`: an edge field of counts for the binomial or Poisson family, or of values for the normal (no edge: 0)
- `family`: "Bernoulli" (ties, default), "binomial" (counts out of trials=), "Poisson" (counts) or "normal" (values, Gaussian with the linear predictor as mean)
- `trials`: the binomial family's number of trials
- `priorVar`: the normal family's prior scale for the values' variance (scaled inverse chi-squared; latentnet's fam.par prior.var)
- `priorVarDf`: its degrees of freedom (prior.var.df)
- `samples`: posterior draws kept
- `burnin`: iterations dropped first, while the proposals tune
- `interval`: iterations between kept draws
- `seed`: random seed
- `layout`: true (default) moves the nodes to their positions
- `engine`: the sampler: "auto" (default) the compiled one when there is one, "python" or "kernel"

Example: fit = ergmm(euclidean(d=2, G=3) + rreceiver)

```
ergmm(euclidean(d=2), response=weight, family="normal", priorVar=1, priorVarDf=2)
```

### `ergmStats(formula, states=None, response=None, bipartite=None, layers=None, networks=None)`

The observed statistics of a model formula, without fitting it (as
statnet's summary(net ~ terms)): for the graph, or for each saved
state. Returns {statistic: value}, or a table with a row per state.

**Arguments**

- `formula`: the terms, as in ergm
- `states`: saved states' names (saveState): a row for each
- `response`: an edge field of counts: the statistics of valued terms (as ergm's response=)
- `bipartite`: for two-mode terms, the node field saying which side each node is on (as in ergm)
- `layers`: for multilayer terms (L, CMBL, mutualL, twostarL), the edge field whose values are the layers, or a list of 0/1 edge fields (as in ergm)
- `networks`: for N(...), the node field saying which network each node is in (as in ergm)

Example: ergmStats(edges + triangle + nodematch(club))

### `estimateGraphon(k=None, show=True)`

Estimates the graphon behind the graph by a simplified sort-and-smooth
(Chan & Airoldi 2014): the nodes are put in order of degree (lowest
first), the ordered adjacency matrix is cut into k x k equal blocks, and
each block's density estimates W there. That works when nodes with
different u have different expected degrees (W's row averages differ),
the method's assumption. Returns the k x k matrix and stores each node's
block in the node field `graphon_block`. As Crane (2018, chapter 6)
stresses, graphon models imply dense graphs (a positive share of all
pairs tied), which real large networks rarely are: use it for dense
networks or for teaching. Edge direction, weights and repeats are
ignored.

**Arguments**

- `k`: number of blocks per side (default: sqrt(n)/2, at least 2)
- `show`: true (default) draws the estimate as a matrix chart

### `evolveGame(game, rule='fermi', beta=1.0, payoff='sum', start=0.5, steps=100, sync='random', seed=0, name='strategy', show=True)`

Evolutionary game theory on the network: every node plays a 2 x 2
game (a prisoner's dilemma, snowdrift, stag hunt, ...) with each of
its neighbours, cooperating (C) or defecting (D), and its payoff is
the sum (or mean) of what it gets. Nodes then revise their strategy:
"fermi" copies a random neighbour with probability 1 / (1 + exp(-beta
(neighbour's payoff - own))); "imitate" copies the best-paid of itself
and its neighbours (Nowak and May's spatial games, with sync=true);
"best" plays the best response to what the neighbours play now (ties
keep the current strategy); "logit" picks D with probability 1 / (1 +
exp(-beta (gain from D over C))). It stops early when one strategy is
left ("fermi", "imitate") or no one would change ("best", "imitate").
Edge directions and weights are ignored. Stores the strategies in a
node field, charts the share of nodes playing each at each step and
returns the history: h[t] is {node: "C" or "D"} after t steps.

```
evolveGame([[1, -1], [2, 0]])                 # donation game, b = 2, c = 1
makeLattice([50, 50], neighbors=8)
evolveGame([[1, 0], [1.8, 0]], "imitate", sync=true)   # weak PD
```

**Arguments**

- `game`: the payoffs [[R, S], [T, P]]: what a player playing C gets against C and against D, then what D gets against C and against D
- `rule`: how nodes revise: "fermi", "imitate", "best" or "logit"
- `beta`: how strongly "fermi" and "logit" follow payoff differences (0: coin flips)
- `payoff`: "sum" over the neighbours, or "mean" (divided by degree)
- `start`: the share of nodes that start with C (placed at random), or a node field or {node: "C" or "D"}
- `steps`: the most steps to run
- `sync`: "random" (a step is N updates of nodes picked at random), false (every node once per step, in a random order) or true (every node at once from the last step)
- `seed`: random seed
- `name`: the node field for the strategies
- `show`: false skips the summary line and the chart

Example: h = evolveGame([[1, -1], [2, 0]]); h.counts()

### `exclusivity(agent='agent', task='task', knowledge='knowledge', resource='resource', relation=None, count=10)`

Finds single points of failure among the agents of a
meta-network (see metaNetwork), as node fields:

```
knowledge_exclusivity, resource_exclusivity, task_exclusivity
    sum over its items of exp(1 - how many agents have that item):
    1 for each item only it has, less the more others share it
knowledge_access, resource_access   1 if it alone has some item and
    has a single contact, and for that contact (the access index)
```

Prints the top agents and returns the knowledge_exclusivity field.

**Arguments**

- `agent`: the class name of agents (the value of the meta-network's class field)
- `task`: the class name of tasks
- `knowledge`: the class name of knowledge
- `resource`: the class name of resources
- `relation`: only ties with this relation value count, or a dict by block, e.g. {"AA": "advice"} (A agent, T task, K knowledge, R resource: only advice ties between agents, every tie in the other blocks); default: every tie
- `count`: how many agents to print

### `execfile(filename)`

Run a Gython script file in the current namespace. A GUESS extension
file is offered for installation instead.

**Arguments**

- `filename`: path of the script to run

### `expandLayers(field, order=None, directed=False, name='layers')`

Turns a multiplex network (one set of nodes, several kinds of edge, told
apart by an edge field) into a multilayer one in a new graph tab: a copy
of every node in each layer it has edges in, the layer's edges between
the copies, and "interlayer" edges joining each node's copies in
consecutive layers. Copies keep the node's position and get `layer` and
`original`; run isometricLayout(layer) to stack the layers. use(name)
goes back to the original (the message names it).

**Arguments**

- `field`: the edge field whose values are the layers
- `order`: a list of the layer values, in order (default: sorted); edges with other values are left out
- `directed`: true points the interlayer edges forward, as for time: a temporal network where nothing travels back in time
- `name`: the new graph's name (default "layers")

Example: expandLayers(kind)

### `exportCluster(nodes, filename='cluster.cls', bom=False)`

Writes a Pajek cluster (.cls): the vertex numbers of some nodes, in the
vertex order exportPajek uses. readCluster reads it back. Offered as a
download.

**Arguments**

- `nodes`: the nodes: a set, a list, or a true/false node field (its true nodes)
- `filename`: the name to save under (default "cluster.cls")
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

Example: exportCluster(degree > 3)

### `exportCSV(filename='edges.csv', table='edges', bom=False)`

Write the edge table (Source, Target, Type, Weight, Label and edge
fields) or the node table as CSV. Offered as a download.

**Arguments**

- `filename`: file to write
- `table`: "edges" or "nodes"
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

Example: exportCSV("nodes.csv", "nodes")

### `exportDL(filename='graph.dl', bom=False)`

Writes the graph as UCINET DL (an edge list with weights). UCINET ties
are directed, so an undirected edge is written both ways. Offered as a
download.

**Arguments**

- `filename`: the name to save under (default "graph.dl")
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

### `exportDOT(filename='graph.dot', clusters='cluster', layout=True, bom=False)`

Write the graph for Graphviz: positions (fixed nodes pinned with !),
sizes, shapes, colors, labels, hidden elements and every user field.
makeFromDOT reads it back. Offered as a download.

**Arguments**

- `filename`: file to write
- `clusters`: name of the node field that groups nodes into cluster subgraphs, e.g. "louvain_class"
- `layout`: false leaves positions out so Graphviz lays the graph out itself
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

Example: exportDOT("graph.dot", clusters="louvain_class")

### `exportExcel(filename='graph.xlsx')`

Writes an Excel workbook with an Edges sheet (Source, Target, Type,
Weight, Label, edge fields) and a Nodes sheet (Id, Label, node fields),
as exportCSV writes them; makeFromExcel reads it back. Offered as a
download.

**Arguments**

- `filename`: the name to save under (default "graph.xlsx")

### `exportGDF(filename, bom=False)`

Write the graph to a GDF file (offered as a download in the browser).

**Arguments**

- `filename`: file to write
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

### `exportGEXF(filename='graph.gexf', bom=False)`

Write the graph as GEXF 1.3 for Gephi (offered as a download).

**Arguments**

- `filename`: file to write
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

### `exportGML(filename, bom=False)`

Write the graph as GML (networkx, igraph, yEd, Cytoscape and Gephi read
it): fields, positions, colors and sizes. Offered as a download.

**Arguments**

- `filename`: file to write
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

### `exportGraphML(filename, bom=False)`

Write the graph as GraphML (offered as a download in the browser).

**Arguments**

- `filename`: file to write
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

### `exportMermaid(filename='graph.mmd', direction='LR', clusters='cluster', bom=False)`

Write the graph as a Mermaid flowchart, to paste into Markdown
(GitHub, GitLab, Notion, Obsidian) or the Mermaid live editor: node
labels and shapes, directed (-->) and undirected (---) links with
labels, dotted and thick lines, and colors as classDef classes.
Mermaid lays the chart out itself, so positions are not kept. Hidden
elements are left out. Offered as a download.

**Arguments**

- `filename`: file to write
- `direction`: flow direction: "TB", "BT", "LR" or "RL"
- `clusters`: name of the node field that groups nodes into subgraphs
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

Example: exportMermaid("graph.mmd")

### `exportNNF(filename='graph.nnf', network='graph', bom=False)`

Writes the graph as Cytoscape's nested network format: each edge in its
network with its interaction. Offered as a download.

**Arguments**

- `filename`: the name to save under (default "graph.nnf")
- `network`: the network name for unconnected nodes and for edges with no `network` field value (default "graph")
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

### `exportPajek(filename=None, partitions=None, vectors=None, bom=False)`

Write the graph for Pajek: vertices with labels and positions,
directed edges as *Arcs and undirected ones as *Edges with their
weights (and time ranges). Offered as a download.

**Arguments**

- `filename`: file to write (default: graph.net, or graph.paj when partitions or vectors are given); a name ending in .zip writes a zip of Pajek files (as exportPajekZip)
- `partitions`: node fields (one, or a list) to write as Pajek partitions; giving any makes a Pajek project (.paj). A text field is numbered 1, 2, ... in sorted order
- `vectors`: number node fields (one, or a list) to write as Pajek vectors in the project
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

Example: exportPajek("graph.net")
Example: exportPajek("g.paj", partitions=[cluster], vectors=pagerank)

### `exportPajekZip(filename='graph.zip', partitions=None, vectors=None, clusters=None, permutations=None, bom=False)`

Writes a zip of Pajek files: the network (graph.net), a project with
everything in it (graph.paj, which Pajek opens in one go), and a file
per node field. By default every field is written: a partition (.clu)
for whole numbers and for text that groups nodes (fewer distinct values
than half the nodes), a vector (.vec) for decimals, a cluster (.cls) for
true/false fields. Giving any of the field arguments writes just those
instead. Offered as a download.

**Arguments**

- `filename`: the name to save under (default "graph.zip")
- `partitions`: node field(s) to write as partitions (.clu)
- `vectors`: node field(s) to write as vectors (.vec)
- `clusters`: true/false node field(s) to write as clusters (.cls)
- `permutations`: node field(s) to write as permutations (.per)
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

Example: exportPajekZip("g.zip", partitions=[dept], vectors=pagerank)

### `exportPartition(field, filename=None, bom=False)`

Write a node field as a Pajek partition, in the vertex order
exportPajek uses. A text field is numbered 1, 2, ... in sorted order;
no value is 0. Offered as a download.

**Arguments**

- `field`: the node field to write (a field or its name)
- `filename`: file to write (default: the field's name + .clu)
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

Example: exportPartition(cluster)

### `exportPermutation(field, filename=None, bom=False)`

Writes a Pajek permutation: each vertex's place, 1 to n, when the nodes
are sorted by a field (smallest first), in the vertex order exportPajek
uses. readPermutation reads it back. Offered as a download.

**Arguments**

- `field`: the node field to sort by
- `filename`: the name to save under (default: the field's name plus ".per", e.g. degree.per)
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

Example: exportPermutation(degree)

### `exportProject(filename='project.zip', files=None, script=None)`

Save a project (openProject reopens it): a zip of data files and
scripts with __init__.gy as the main script. Files given by a full
path are stored by their name alone, and the script is changed to
match. Offered as a download.

**Arguments**

- `filename`: the .zip file to write
- `files`: the files to include (data, other scripts), a list or one name (default: the files the open graphs were loaded from)
- `script`: the main script, as source text or the name of a file (default: every command run this session, as saveHistory writes them)

Example: exportProject("study.zip", files=["edges.csv", "helpers.py"])

### `exportRDF(filename='graph.nt', bom=False)`

Writes the graph as RDF N-Triples (also valid Turtle): each node is a
resource (its `uri` field, or urn:guess:node:<name>) with an rdfs:label
and its fields as typed values; each edge a triple whose property is the
edge's `predicate` (or its label). Edge fields aren't written.
makeFromRDF reads it back. Offered as a download.

**Arguments**

- `filename`: the name to save under (default "graph.nt"; "graph.ttl" works too)
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

### `exportSIF(filename='graph.sif', bom=False)`

Writes the graph as Cytoscape's SIF: one line per edge (source,
interaction, target; the interaction from the edge field `interaction`,
`relation` or `predicate`, or the label) and each unconnected node on
its own. Names only: no fields or positions. Offered as a download.

**Arguments**

- `filename`: the name to save under (default "graph.sif")
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

### `exportTGF(filename='graph.tgf', bom=False)`

Writes the graph as Trivial Graph Format (yEd): node names and labels,
then edges with their labels. makeFromTGF reads it back (as directed
edges). Offered as a download.

**Arguments**

- `filename`: the name to save under (default "graph.tgf")
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

### `exportTikZ(filename='graph.tex', width=8, bom=False)`

Write the graph as a TikZ picture for LaTeX, from the node and
edge fields: positions, sizes, shapes,
colors, visible labels, line styles, arrows and arcs (hidden elements are
left out). Include it with `\input{fig.tex}` after `\usepackage{tikz}` and
`\usetikzlibrary{shapes.geometric, arrows.meta, backgrounds, decorations.markings}`.
Screen-only effects (bundled edges, hulls) and annotations (drawText and other
drawings, legends) are not drawn; use the SVG export for those.
Offered as a download.

**Arguments**

- `filename`: file to write
- `width`: width of the picture in cm
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

Example: exportTikZ("fig.tex")

### `exportTLP(filename='graph.tlp', bom=False)`

Writes the graph as a Tulip TLP file: labels, positions, colors, sizes
and every user field as properties. Tulip edges are directed, so an
undirected edge is written both ways. Offered as a download.

**Arguments**

- `filename`: the name to save under (default "graph.tlp")
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

### `exportVector(field, filename=None, bom=False)`

Write a number node field as a Pajek vector, in the vertex order
exportPajek uses. Offered as a download.

**Arguments**

- `field`: the number node field to write (a field or its name)
- `filename`: file to write (default: the field's name + .vec)
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

Example: exportVector(pagerank)

### `exportVNA(filename='graph.vna', bom=False)`

Writes the graph as NetDraw VNA: node fields, positions, colors, sizes,
labels and hidden nodes, and ties with their weight and text fields
(number edge fields are left out: VNA reads a tie's only number as its
weight). Ties are directed, so an undirected edge is written both ways.
Offered as a download.

**Arguments**

- `filename`: the name to save under (default "graph.vna")
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

### `exportXGMML(filename='graph.xgmml', bom=False)`

Writes the graph as XGMML (Cytoscape): names, labels, every user field,
positions, sizes, shapes, colors and edge widths. makeFromXGMML reads it
back. Offered as a download.

**Arguments**

- `filename`: the name to save under (default "graph.xgmml"); its stem also becomes the graph's title
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

### `exposureClasses(treated, share=0)`

Sorts the nodes by their exposure in a networked experiment: their
own treatment crossed with having treated neighbors (Aronow and
Samii's exposure mapping). Stores the node field `exposure`: "c11"
(treated, with a treated neighbor), "c10" (treated, none), "c01"
(not treated, with a treated neighbor) or "c00" (neither), and
returns {class: nodes}. Edges count either way.

**Arguments**

- `treated`: the treated nodes, or a node field true for them
- `share`: the share of a node's neighbors that must be treated to count as exposed (default 0: at least one)

Example: exposureClasses(treated == 1)

### `exposureEffects(outcome, treated, probs, show=True)`

Estimates the average effect of each exposure on an outcome in a
networked experiment (Aronow and Samii 2017): the mean outcome had
every node been in c11, c10 or c01, minus had every node been in c00
(see exposureClasses). Horvitz-Thompson estimates weight each node by one
over its chance of the exposure it got; Hájek estimates divide by
the sum of those weights instead of the number of nodes (steadier,
slightly biased). Standard errors are the paper's conservative ones
(too large rather than too small), the Hájek ones linearized; nan
when the variance estimate comes out negative, as it can when an
exposure is rare (raise samples= or treat more nodes). Stores
the field `exposure`. Returns a row per effect: contrast, ht,
ht_se, hajek, hajek_se.

**Arguments**

- `outcome`: a node field of outcomes (numbers)
- `treated`: the treated nodes, or a node field true for them
- `probs`: what exposureProbabilities returned for this design, on this graph
- `show`: false skips the table

Example: exposureEffects(score, treated == 1, p)

### `exposureProbabilities(treated, samples=10000, share=0, seed=0)`

Each node's chance of each exposure class (see exposureClasses) under a
randomized design, by simulating the design (Aronow and Samii 2017):
what exposureEffects weights by. Stores the node fields p_c11,
p_c10, p_c01 and p_c00 and returns them all, with the joint
chances of pairs of nodes for the standard errors (up to 2000
nodes). Chances are smoothed as in the paper, (count + 1) /
(samples + 1), so none is 0.

**Arguments**

- `treated`: the design: a whole number m treats m nodes chosen at random (complete randomization); a number between 0 and 1 treats each node with that chance (Bernoulli)
- `samples`: how many random designs to draw (default 10000)
- `share`: the share of treated neighbors that counts as exposed, as in exposureClasses (default 0: at least one)
- `seed`: random seed

Example: p = exposureProbabilities(4)

### `extensions()`

extensions() lists the installed extensions: name, version, whether
it's on, its commands, with links to turn each off or on and to remove
it. It returns a list of extensions with .name, .version, .enabled,
.loaded, .commands, .description and .error (why it didn't load).

### `extinctions(orders=('random', 'degree'), trials=10, seed=0, show=True)`

Simulate species loss in a food web: species are
removed one at a time ("primary" extinctions) and any species left
with nothing to eat dies out too ("secondary" extinctions; species
that eat nothing in the web, the basal ones, never starve). Plots the
share of species surviving against the share removed, and prints R50,
the share of primary removals that brings total losses to half the
species (higher = more robust). The graph isn't changed. Returns
{order: [(removed, surviving)...]}.

**Arguments**

- `orders`: the removal orders to compare (one, or a list): "random", "degree" (most connected first), "least" (least connected first), "basal" (producers first) or a node field (highest first)
- `trials`: how many random orders to average over for "random"
- `seed`: random seed for the "random" order
- `show`: false skips the plot and the printed R50 values

### `fieldCorrelations(fields)`

Pearson correlations between numeric node fields, every pair (R's
cor() on a table of node measures, such as several centralities).
Nodes missing a value in any field are left out. Prints the table and
returns {field: {field: r}} (None where a field doesn't vary).

**Arguments**

- `fields`: the node fields, e.g. [degree, betweenness, closeness]

Example: fieldCorrelations([indegree, outdegree, betweenness, pagerank])

### `financialContagion(model='egj', exposure='weight', value=None, shock=None, threshold=0.9, integration=None, failureCost=0.5, name='failed_wave', show=True)`

Follows a cascade of failures through a network of financial claims.
An edge u -> v with weight w means u holds a claim of w on v: v owes u
w, or u owns that much of v (an undirected edge is a claim each way).
The shock lowers some nodes' value; the nodes it pushes over the edge
fail in wave 0, their losses hit the nodes with claims on them, and so
on until no more fail. The wave each node failed in is stored in a node
field (-1 for none). Returns a result with .failed (the nodes failing in
each wave) and the model's numbers.

```
financialContagion("egj", value=gdp, shock={greece: 303}, integration=0.33, threshold=0.93)
financialContagion("eisenberg-noe", value=cash, shock=[bank1])
financialContagion("debtrank", value=equity, shock=[bank1])
```

**Arguments**

- `model`: which model, one of:

  ```
  "egj"            Elliott, Golub & Jackson (2014): the
                   weights are the shares C[u, v] of v
                   held by u (or, with integration, are
                   scaled into them); each node's value
                   is v = A (p - failure costs), A =
                   diag(1 - shares of it held by others)
                   (I - C)^-1, p the value field after
                   the shock. A node fails when v drops
                   below threshold x its value before
                   the shock, and then loses
                   failureCost x that threshold value
                   (the paper's example: half). Result:
                   .after, .before, .thresholds
  "eisenberg-noe"  Eisenberg & Noe (2001): the weights
                   are debts, value the outside assets;
                   each node pays what it owes, or all
                   it has if that is less, by the
                   fictitious default algorithm (waves
                   are its rounds). Stores the share of
                   its debts each node pays in the
                   field paid. Result: .paid, .shortfall
  "debtrank"       Battiston et al. (2012): value is
                   equity; a claim of w on a distressed
                   node costs w / equity of the
                   holder's distress per unit of the
                   debtor's (at most 1). Each node
                   passes its distress on once. Failing
                   is distress 1; distress is stored in
                   the field distress. Result:
                   .debtRank (the share of total equity
                   lost beyond the initial shock),
                   .distress
  ```

  Default: egj
- `exposure`: the edge field of claim sizes (default weight; each edge 1 if the graph has no such field)
- `value`: the node field of each node's own assets (egj: e.g. GDP; eisenberg-noe: outside assets; debtrank: equity); default 1 for every node
- `shock`: {node: new value}, or a node or list of nodes whose value drops to 0
- `threshold`: egj: the share of its pre-shock value below which a node fails (default 0.9)
- `integration`: egj: c, the share of each node held by the others: the exposures into each node are scaled to add up to c (the rest held by outsiders). Default: the weights are the shares themselves
- `failureCost`: egj: the loss when a node fails, as a share of its threshold value (default 0.5)
- `name`: the node field for the wave each node failed in
- `show`: true prints each wave

### `findCycles(maxLength=5, among=None, limit=1000)`

Finds directed cycles (A -> B -> ... -> A), e.g. money sent round a
ring of accounts back to where it started. Each cycle is a set of its
nodes and edges, shortest first. Undirected edges count both ways.

**Arguments**

- `maxLength`: the most nodes a cycle can have
- `among`: only cycles through these nodes (default: all nodes)
- `limit`: the most cycles to return

Example: findCycles(maxLength=5)

### `findDuplicates(field=None, threshold=0.85, among=None, count=50, show=True)`

Lists pairs of nodes whose values of a text field look like the same
entity: compared after normalizing (case, accents, punctuation, word
order, company suffixes and titles like Ltd, Inc, Mr), scored 0..1 by
string similarity, best first. Returns them all as (node, node, score)
for review and mergeNodes; it never merges anything itself.

**Arguments**

- `field`: the text field to compare (default: label)
- `threshold`: the lowest similarity, 0 to 1, that counts as a pair
- `among`: only these nodes are compared, e.g. one kind of entity (default: all nodes)
- `count`: how many pairs to print
- `show`: false prints nothing

Example: findDuplicates(name)

### `findEdges(seq)`

The edges among the members of a (possibly mixed) set.

**Arguments**

- `seq`: a set or list that may hold nodes, edges and other values

### `findMotifs(kind='fan', smallest=3, show=True)`

Finds NodeXL-style motifs, the small repeated shapes that clutter big
drawings. Returns the groups (members only); collapseMotifs(kind)
replaces each with one meta-node.

**Arguments**

- `kind`: "fan" (several leaves, nodes with one neighbor, on the same node), "connector" (several nodes linked to exactly the same 2-4 others and nothing else, e.g. people who all know the same two) or "clique" (groups where everyone is linked to everyone; each node in at most one, largest first)
- `smallest`: the fewest members a motif can have
- `show`: false skips the summary line

Example: findMotifs("fan")

### `findNodes(seq)`

The nodes among the members of a (possibly mixed) set.

**Arguments**

- `seq`: a set or list that may hold nodes, edges and other values

### `fitDistribution(field='degree', xmin=None)`

Fits a power law, a lognormal and an exponential to some values from xmin
up, by maximum likelihood, and compares each pair by Vuong's
log-likelihood ratio test, as Clauset, Shalizi & Newman (2009)
recommend: R > 0 favors the first, and p says whether the difference
could be chance (p > 0.1: the data can't tell them apart). Whole numbers
are fitted as continuous values from xmin - 1/2 (their approximation).
Returns {"xmin", "n", "powerlaw": {"alpha", "loglik"}, "lognormal":
{"mu", "sigma", "loglik"}, "exponential": {"rate", "loglik"}, "compare":
[{"pair", "R", "p", "favors"}, ...]}.

```
fitDistribution(degree)
fitDistribution(strength, xmin=2)
```

**Arguments**

- `field`: a numeric node field, or a list of numbers (default degree)
- `xmin`: the smallest value fitted (default: chosen as fitPowerLaw does)

### `fitEpidemic(cases=None, model='SIR', population=None, kind='incidence', show=True, seed=0)`

Fits a compartmental epidemic model to an outbreak's curve by least
squares, assuming a well-mixed population (everyone equally likely to
meet everyone: compare with spread() and outbreaks() on the contact
network, where clusters and hubs bend the curve). The fit starts at the
first case, with I0 (fitted) infected. Returns the parameters and R0
= beta / gamma (.beta .gamma .sigma .R0 .I0 .N .rmse .fitted). Note the rates are per day of a continuous model, not
spread()'s chances per contact per step. A few seconds for a few hundred
days (SNAP's sir.cpp).

**Arguments**

- `cases`: the outbreak, one of:

  ```
  [3, 5, 9, ...]  counts per day (day 0 first)
  {day: count}    missing days count 0
  a node field    onset days, counted per day (e.g. onset,
                  or infected_at after spread(); negative
                  = never)
  ```

  Default: infected_at from the last spread()
- `model`: "SIR" (default; beta = transmission rate, gamma = recovery rate per day) or "SEIR" (+ sigma = 1 / mean latent period; cases counted when infected)
- `population`: N (default: the number of nodes for a node field; for counts, estimated too, poorly determined until the curve has turned)
- `kind`: "incidence" (default): the cases are new cases per day; "prevalence": the number currently infected each day
- `show`: true (default) prints the parameters and plots observed vs fitted
- `seed`: seed for the fit's random starting points (default 0)

### `fitHollywood(edges=None)`

Estimates the Hollywood model's alpha and theta by maximum likelihood
(Crane 2018, eq. 9.13), treating the graph's edges as a sequence of
interactions: every edge counts once, parallel edges included, a
self-loop adds 2 to its node's degree, and only nodes with an edge
count. The likelihood depends only on the number of nodes, of edges and
of nodes of each degree. Returns a result with alpha, theta, loglik,
vertices, edges and exponent (1 + alpha, the implied power-law degree
exponent); fit.predictNew(m) gives the expected number of new nodes in
the next m edges.

**Arguments**

- `edges`: fit only these edges (default: all edges)

Example: fitHollywood(arrival <= 100)

### `fitHybridGrowth(degree=None, show=True)`

Estimates how a network grew in Jackson & Rogers's model
(makeHybridGrowth): r, the ratio of links made at random to links made
through neighbours, from the in-degree distribution, by their method.
The model's distribution is F(d) = 1 - ((d0 + r m)/(d + r m))^(1 + r),
m the mean degree and d0 the smallest; for each trial r, 1 - F(d) is
compared with the data's share of nodes with in-degree at least d (on
a log scale), and the r with the least squared error is kept (the
paper solves for r by regression, which can also settle on a spurious
r near 0). Returns {"r", "randomShare" (r / (1 + r)), "R2", "m",
"d0"}. The formula is a mean-field approximation, so the estimate is
rough: on simulated networks of 3000 nodes it ranks the shares
correctly, reads a true share of 0 as about 0.1, 0.3 as 0.25, 0.5 as
0.4, 0.8 as 0.75 and 1 as 0.95.

```
fitHybridGrowth()
fitHybridGrowth(indegree, show=false)
```

**Arguments**

- `degree`: the degrees: a node field or a list of numbers (default the in-degree, or the degree of an undirected graph)
- `show`: true charts the data's and the fit's share of nodes with in-degree at least d

### `fitNodesToLabels(seq=None, padding=4)`

Put each node's label inside it (labelpos = "inside") and resize the
node to fit the label, as in a flowchart or a Graphviz drawing. Labels
with line breaks (`\n`) make taller nodes.

**Arguments**

- `seq`: the nodes to fit (default: all nodes)
- `padding`: the space around the text

Example: fitNodesToLabels(dept == 'dept3')

### `fitPowerLaw(field='degree', kmin=None, shift=0)`

Fit a power law p(k) ~ k^-alpha to some values from kmin up, by
maximum likelihood (Newman, Networks, eq. 10.9, with the -1/2
correction for whole numbers), not by drawing a line through a log-log
plot. Returns {"alpha", "sigma" (its standard error), "kmin", "n"
(values in the tail), "ks"}. plotFrequency(degree, cumulative=true,
log=true, fit=true) draws the fit.

**Arguments**

- `field`: a numeric node field, or a list of numbers
- `kmin`: the smallest value in the tail that is fitted (default: the value that makes the fitted distribution closest to the data, the smallest Kolmogorov-Smirnov distance; Clauset, Shalizi and Newman 2009)
- `shift`: a: fit a power law in k + a rather than k, as Price's model gives (p_k ~ (k + a)^-alpha); kmin and the returned kmin stay in units of k

Example: fitPowerLaw(degree)

### `floatRange(a, b, inc)`

Like range() but for floats: a list from a up to (not including) b.

**Arguments**

- `a`: the first value
- `b`: the end (not included)
- `inc`: the step between values

### `flowCentrality(chain, outcome=None, success=True, name='flow')`

Stores each node's share of the chains (edges grouped by an edge field,
e.g. possession) it takes part in as passer or receiver (Duch, Waitzman &
Amaral 2010), and returns the field.

```
flowCentrality(possession)
flowCentrality(possession, outcome=shot)              # chains ending in a shot
flowCentrality(possession, outcome=result, success=["goal", "saved"])
```

**Arguments**

- `chain`: edge field whose values group edges into chains
- `outcome`: edge field: count only the chains in which some edge's outcome matches success (default: all chains)
- `success`: the outcome that counts: true means any true-ish value, a list any of its values, anything else that value
- `name`: node field to store the result in

### `focusLayout(node, group=None, shrink=10, length=50, rings=False)`

Puts a node in the center and every other node on a ring at its distance
(in hops) from it, arranging each ring by stress so the whole graph stays
readable, not just a spanning tree (Brandes & Pich 2011, graphlayouts'
layout_with_focus). The rings are spread further when needed so every
ring has room for its nodes. Nodes not connected to the focus stay where
they are.

**Arguments**

- `node`: the node at the center
- `group`: a node field: each group keeps its own angular sector (default: no sectors)
- `shrink`: degrees of gap between sectors (default 10)
- `length`: the least pixels per hop (default 50)
- `rings`: true draws a circle at each distance (the next layout clears them)

Example: focusLayout(v1, rings=true)

### `forbidLayout(margin=5)`

forbidLayout() removes node overlaps while keeping the layout's shape
(FORBID, Giovannangeli et al. 2022): it finds the smallest enlargement of
the layout from which a stress minimization can separate the nodes,
moving overlapping pairs just apart and keeping the distances of the
others. Nodes are treated as discs; fixed nodes stay put. Compared with
noverlapLayout(), neighborhoods and relative positions change less.

**Arguments**

- `margin`: the gap left between nodes that overlapped

### `forceAtlasGLayout(linLog=False, scaling=None, gravity=1.0, strongGravity=False, iterations=None, multilevel=True, stress=0.0, preventOverlap=True, dissuadeHubs=False, edgeWeightInfluence=1.0, gravitySources=None, continuous=False, seed=0)`

ForceAtlas for GUESS: ForceAtlas2's forces on a multilevel scheme,
for large graphs (tens of thousands of nodes in seconds). Each
connected piece is laid out on its own, starting from a pivot-MDS
sketch of a coarsened graph, and the pieces are packed side by side.

**Arguments**

- `linLog`: true draws clusters tighter and further apart (fewer crossings, less even spacing); default false
- `scaling`: repulsion strength (default 2, or 10 under 100 nodes)
- `gravity`: pull toward each piece's center (default 1)
- `strongGravity`: true makes gravity grow with distance
- `iterations`: most steps at each level (default 500); it stops sooner once nodes settle
- `multilevel`: false lays out the whole graph at once from the pivot-MDS sketch (slower on large graphs)
- `stress`: above 0 also pulls nodes toward distances in hops from 100 spread-out nodes, evening out edge lengths (try 1)
- `preventOverlap`: true (default) ends with a pass that pushes overlapping nodes apart (ForceAtlas2's adjust sizes), then nudges any still overlapping (Noverlap)
- `dissuadeHubs`: true pulls hubs less toward their neighbors, so they go to the periphery (authorities central)
- `edgeWeightInfluence`: 0 ignores weights, 1 (default) uses them, more than 1 exaggerates them
- `gravitySources`: nodes that act as extra centers of gravity: every node is pulled toward the nearest of them (in hops) instead of the center (MultiGravity ForceAtlas2)
- `continuous`: true keeps it running between cells from where the nodes are, in one level (stopLayout() or Esc ends it): drag nodes or change the graph and it carries on from there
- `seed`: any number repeats the layout; None varies it

Pinned nodes (fixed = true) stay where they are and the others are laid
out around them from where they are, in one level; the layout then keeps
your coordinates (no packing of pieces).

Example: forceAtlasGLayout(linLog=true, stress=1)
Example: forceAtlasGLayout(gravitySources=[v1, v2], dissuadeHubs=true)

### `freeMemory()`

Forgets what GUESS keeps only for undoing and previewing: the undo
and redo history (which holds a whole graph after a load, so the load
can be undone) and what hovering best* table rows previews. Then
Python's garbage collector runs. The graph, saved states, other graph
tabs and your variables stay. In the browser, Python reuses the freed
memory, but the page doesn't shrink until it's reloaded.

Example: freeMemory()

### `freshStart(execute=False)`

Does what Settings → Start fresh does: forgets what GUESS saved in this
browser (the autosaved session, the command history, settings and panel
sizes, uploaded files) and reloads the page with the sample graph. Only
freshStart(execute=true) does it; without it, nothing happens.

**Arguments**

- `execute`: true to clear everything and reload (default false)

Example: freshStart(execute=true)

### `generalizedCore(method='degree', mode='all', weight='weight', name='gcore')`

Gives each node its generalized core number (Batagelj and Zaversnik
2002): the largest t such that the node is in a group where every
member scores at least t on the group's internal ties.
showOnly(gcore >= t) shows the t-core. coreness is the undirected
degree version.

**Arguments**

- `method`: "degree" (the usual k-core), "sum" (sum of the weights of ties inside: a weighted core) or "max" (strongest tie inside)
- `mode`: which ties count, for directed networks: "all", "in" or "out"
- `weight`: the edge field for "sum" and "max"
- `name`: the node field for the core number

### `geoDistance(name='km', lat=None, lon=None)`

Store each edge's great-circle length in kilometres, from its ends'
latitude and longitude. Use it as a cost: shortestPath(source, target,
weight=km) is the shortest route by distance. Returns the field.

**Arguments**

- `name`: name of the edge field to write
- `lat`: node field holding latitude (default: found by name, as geoLayout does)
- `lon`: node field holding longitude (default: found by name)

### `geoLayout(lat=None, lon=None, projection='mercator', map='auto', width=1000, land=None, borders=None, parallels=(29.5, 45.5), center=(-96.0, 37.5))`

Place nodes by their latitude and longitude and draw a map
underneath. Nodes without coordinates are set in a row below.
Outlines: Natural Earth 1:110m, public domain.

**Arguments**

- `lat`: node field holding latitude (default: found by name, latitude or lat)
- `lon`: node field holding longitude (default: found by name, longitude, lon or lng)
- `projection`: "mercator" (shapes kept, high latitudes enlarged), "equirectangular" (longitude and latitude as x and y) or "albers" (equal-area conic, set by parallels and center)
- `map`: "world" (land outlines), "usa" (the states), None for no map, or "auto" (usa when every node is in the US, else world)
- `width`: how many units across the layout fits the nodes into
- `land`: the map's land color (default: light or dark gray to suit the theme)
- `borders`: the map's border color (default: to suit the theme)
- `parallels`: the two standard parallels for "albers" (default suits the lower 48 US states)
- `center`: (longitude, latitude) of the center for "albers"

Example: geoLayout(lat, lon)

### `getEdgeSchema()`

The edge fields.

### `getMessages()`

getMessages(): every message, in the order sent.

### `getNodeSchema()`

The node fields.

### `girth()`

girth(): the length of the shortest cycle (0 if there is none),
ignoring direction, self-loops and repeated edges; prints the cycle.
In a two-mode network it is even.

### `graphletAgreement(other)`

Compares this graph with another open graph by graphlet degree
distribution agreement (Przulj 2007): for each of the 15 orbits, how
alike the two distributions of "how many nodes touch the orbit k times"
are (1 = identical, 0 = nothing in common), then their arithmetic and
geometric means. Networks of the same kind (two protein networks, say)
agree more than a network and a random graph of the same size. An orbit
no node touches in either graph counts as agreeing fully. Returns
{"arithmetic", "geometric", "orbits": the 15 agreements}.

**Arguments**

- `other`: the other graph's name (see graphNames())

Example: graphletAgreement("main")

### `graphletOrbits()`

graphletOrbits() counts, for every node, how many times it touches
each of the 15 orbits of the connected shapes with 2 to 4 nodes
(Przulj 2004): orbit0 is the degree, orbit3 the triangles, orbit7 how
often it is the center of a 3-leaf star, orbit14 its 4-cliques, and so
on (help(graphletOrbits) lists them all). Shapes are induced (a square
is a square only without diagonals); direction, repeated edges and
self-loops are ignored. Stores orbit0 .. orbit14 on every node and
returns a table: each orbit, its shape, total count and how many
nodes touch it. Example: graphletOrbits(); (orbit13 > 100).color = red

### `graphletSimilar(node, count=10)`

Finds the nodes whose graphlet orbit counts (their graphlet degree
signature) are most like the given node's, by Milenkovic and Przulj's
(2008) signature similarity: 1 means the same counts in every orbit;
orbits that other orbits don't already imply weigh more, and counts are
compared on a log scale so hubs aren't all alike. Stores gdv_similarity
on every node and returns the most similar (not the node itself). Nodes
in the same position in the wiring tend to score high even when far
apart.

**Arguments**

- `node`: the node to compare with
- `count`: how many similar nodes to return (default 10)

Example: graphletSimilar(v1, count=5)

### `graphTests()`

graphTests() prints every test (simple, connected, acyclic, tree,
biconnected, triconnected, planar, outerplanar) as one yes/no table, with
the counts behind them; point at a count to see those nodes or edges.

### `greedyRoute(source=None, target=None, pairs=200, by=None, seed=0, show=True)`

Passes a message as in Kleinberg's decentralised search (2000): each
holder hands it to the neighbour closest to the target, judging
closeness only by where the nodes are, not by the network's paths. It
stops at the target, or fails when no neighbour is closer than the
holder (a dead end). Directed edges are followed forward. Closeness is
lattice distance (Manhattan, on the grid fields gx and gy that
makeKleinbergRandom stores) when the graph has them, otherwise straight
distance between the nodes' positions. With source and target it
returns the path (nodes and edges, empty if it failed); without, it
routes `pairs` random pairs and returns {"pairs", "delivered" (share),
"meanSteps", "medianSteps", "meanShortest", "stretch"}, the step counts
of delivered messages and the shortest-path lengths of the same pairs.

```
makeKleinbergRandom(30, 2)
greedyRoute()
greedyRoute(nd0, nd899).color = red
```

**Arguments**

- `source`: the node the message starts at (with target)
- `target`: the node it is meant for
- `pairs`: how many random pairs to route when no source is given
- `by`: node fields of coordinates, e.g. ["gx", "gy"], compared by Manhattan distance (default: gx and gy if present, else positions)
- `seed`: random seed for the pairs
- `show`: true prints the outcome

### `groupAndSortBy(*d)`

Like groupBy, with the groups ordered by value.

### `groupBy(*d)`

groupBy(field) or groupBy(seq, field): groups of elements sharing a value.

### `groupEdges(by=None, count='count', **combine)`

Turns the parallel edges between each pair of nodes (same direction)
into one edge. Other fields are combined as you say, field="how":
amount="sum", date="min" (earliest), "mean", "max", "first", "last",
"mode" (most common), "unique" (the different values as text, e.g.
"wire, cash"). weight is summed unless you say otherwise; any other
field keeps the first edge's value. Self-loops are grouped too. One
undo step: undo() brings the separate edges back. Returns the number
of edges removed.

**Arguments**

- `by`: an edge field, or a list of them: keeps one edge per pair and value (default: one edge per pair)
- `count`: the edge field that says how many edges each stands for (grouping again adds them up); None leaves it out

Example: groupEdges(by=kind, amount="sum")

### `groupRepresentation(name, draw, prepare=None, legend=None, size=None, fill=True, shape=None)`

Adds a way to draw collapsed groups, for showGroupsAs(name, ...).

**Arguments**

- `name`: the representation's name, as given to showGroupsAs
- `draw`: a function draw(group, **options) that returns marks made with Glyph.wedge, Glyph.rect, Glyph.line and Glyph.dot, in the node's box (0 to 1 across and down); group.members, group.edges (the links among them) and group.count(field) describe the group. Its docstring's first line is what groupRepresentations() shows
- `prepare`: a function prepare(groups, **options) that returns the options to draw every group with (default: the options as given)
- `legend`: a function legend(**options) that returns the legend's [(label, color), ...] (default: no legend)
- `size`: a function size(n) that returns the node's side for n members (default: GUESS's usual group size)
- `fill`: false draws on the canvas color instead of the node's
- `shape`: a node style for the group node (2 is a circle; default: 3)

Example: groupRepresentation("bars", draw)

### `groupRepresentations()`

The ways collapsed groups can be drawn (showGroupsAs).

### `groupStats(field, count=12, show=True)`

Profiles each group of nodes sharing a value of a field: size, internal edges, density (the share of its
node pairs that are linked; parallel edges count once), boundary edges (to the rest), conductance (boundary
/ all edges touching the group: low = well separated), and the
group's most connected member. Returns a row per group, largest first;
a dense, isolated group of entities that should be unrelated is a
classic red flag.

**Arguments**

- `field`: the node field whose values define the groups
- `count`: how many of the largest groups to print
- `show`: false prints nothing

Example: groupStats(louvain_class)

### `harden(swaps=1000, seed=0, show=True)`

Rewires the network to survive attacks on its hubs better, keeping every
node's degree (Schneider et al. 2011): it picks two edges a-b and c-d at
random, tries a-d and c-b instead, and keeps the swap if the robustness R
against a degree attack goes up. The result tends toward an "onion": hubs
linked to each other, rings of lower degree around them. Returns
{"before", "after", "accepted"}. Changes the graph's edges (undo() takes
it back); swapped edges lose their field values. Direction is ignored.

**Arguments**

- `swaps`: how many swaps to try (default 1000)
- `seed`: random seed
- `show`: true prints R before and after

### `harmonicScores(positive, negative, weight='weight', name='hscore')`

Learns from a few labeled nodes (Zhu, Ghahramani and Lafferty
2003): the positive nodes are held at 1, the negative ones at 0, and
every other node gets the weighted average of its neighbors. A node's
score is the chance that a random walk from it reaches a positive node
before a negative one, so it says how far each node leans to each
side; e.g. seed words "good" and "bad" in a word network give every
other word a sentiment. Directions are ignored. Nodes in parts of the
graph with no seed get no score (None). Returns the field.

**Arguments**

- `positive`: the seed node or nodes held at 1 (a node, list or set)
- `negative`: the seed node or nodes held at 0; none may also be positive
- `weight`: edge field used as the edge weights; edges with weight 0 or less are left out (None: every edge counts 1)
- `name`: node field the scores are stored in

### `help(obj=None, console=False)`

Open the help browser (searchable commands and examples; also F1 or
Cmd/Ctrl+K for the command palette). Outside the app (a Python
kernel), the documentation is printed.

**Arguments**

- `obj`: a command or its name (its documentation is shown) or a field (its type and default are printed); default: open the help browser
- `console`: true also prints a command's documentation in the console

Example: help(colorize)

### `hideDisconnected()`

Hide nodes with no edges other than self loops.

### `highest(field, count=10, seq=None)`

The nodes (or edges, for an edge field) with the largest values of
a field, largest first. Elements without a value are left out.

**Arguments**

- `field`: the field to rank by (a field or its name)
- `count`: how many to return
- `seq`: the elements to choose from (default: all nodes, or all edges for an edge field)

Example: highest(degree, 5)

### `hopPlot(samples=None, show=True, approx=False)`

Plot, for each number of hops h, the share of (node, node) pairs
that are within h hops of each other (each node counts itself at h =
0, as in SNAP), from a breadth-first search from every node or from a
sample. The curve flattens at the share of pairs that are connected
at all; the effective diameter (printed) is where it reaches 90% of
that. Direction is ignored. Returns [(h, share), ...].

**Arguments**

- `samples`: search from this many random nodes (default: every node, or 1000 when there are over 2000 nodes)
- `show`: false prints and plots nothing (just returns the points)
- `approx`: true estimates it from every node with HyperANF (Boldi, Rosa, Vigna 2011; ~1% error, for millions of nodes)

### `immediateImpact(nodes, trials=20, seed=0, perNode=False)`

Measures the whole network with and without the given nodes (ORA's
immediate impact: what is lost if they leave), on a copy; the graph is
not changed. Measures: nodes, edges, density, components, largest share
(of the nodes left), average distance (between connected pairs),
diameter, clustering, and Freeman's degree and betweenness
centralization. Direction is ignored. Returns a table: measure, before,
after, change.

```
immediateImpact([v1])
immediateImpact(dept == "IT")
immediateImpact(3, trials=50)      # 3 random nodes, averaged over 50 draws
```

**Arguments**

- `nodes`: the nodes to remove, or a number to remove that many random nodes, giving the mean after and its spread (sd), to compare a chosen set with chance
- `trials`: for a number: how many random draws (default 20)
- `seed`: for a number: random seed
- `perNode`: true also stores, per remaining node, the change in degree and betweenness in impact_degree and impact_betweenness

### `imputeTies(missing=None, respondent='respondent', method='reconstruct', covariates=None, imputations=1, seed=0, name='imputed', chance=None)`

imputeTies() fills in the outgoing ties of non-respondents in a
directed network: people who were named by others but never filled in
the survey themselves. Leaving their ties out makes them look like
isolates who name nobody; imputing guesses them. Any outgoing ties
non-respondents already have are left alone and not used. Returns the
new edges; one undo step.

**Arguments**

- `missing`: the non-respondents, a node or list of nodes (default: the nodes whose respondent field is false)
- `respondent`: the node field that is true for people who answered
- `method`: "reconstruct" adds i -> j wherever j named i, on the idea that ties are mostly mutual; ties between two non-respondents are drawn at the observed density. "symmetric" is the same with no ties between two non-respondents. "probabilistic" keeps each such reverse tie with a chance (chance=, default the respondents' reciprocity), none between two non-respondents. "preferential" draws ties to popular people: j is picked with chance proportional to its in-degree + 1, about as many ties per person as the respondents report. "model" fits a logistic model on the dyads that were observed, tie ~ reciprocity + log(1 + target's in-degree) (+ covariates), prints its coefficients and draws ties by its probabilities (Huisman 2009; Krause, Huisman and Snijders 2018)
- `covariates`: for method="model", node fields to add to the model: same value for text, absolute difference for numbers
- `imputations`: how many times to draw: with more than 1, keeps the ties drawn in at least half of them, with the name field the share of draws that had the tie
- `seed`: random seed, to fix the draws
- `name`: the edge field set to 1 on new edges and 0 on observed ones, so colorize(imputed) shows them and remove(imputed > 0) takes them out
- `chance`: for method="probabilistic", the chance each reverse tie is kept (default: the share of ties among respondents that are returned, as reciprocity())

Example: imputeTies(method="model", covariates=[dept])

### `inferNetwork(time, model='netinf', edges=None, alpha=1.0, delay='exponential', horizon=None, name='inferred')`

Guesses who infected whom (or who copied whom) from nothing but when each
node was infected, in many cascades (outbreaks, rumors, adoptions,
citations of one idea). It opens a new tab with the current graph's nodes
(and any new names in the data) and the inferred directed edges, from
likely infector to infected, with `weight` (see model) and `rank` (1 =
strongest). Cascades can be:

```
a node field             one cascade: infected_at from spread()
                         (missing or negative = never infected)
[field1, field2, ...]    one cascade per field
[{v1: 0, v7: 2.5}, ...]  one dict of node (or name) -> time per cascade
[(c, node, time), ...]   events; c names the cascade
"events.csv"             rows cascade,node,time (or node,time: one cascade)
```

A node can be in many cascades; only the earliest time in each counts.
Only infections strictly later than the infector count. If the graph you
came from has edges, says how many inferred edges it contains (precision)
and how many of its edges were found (recall). A few hundred nodes and
cascades take seconds.

**Arguments**

- `time`: the cascades, in any of the forms above
- `model`: "netinf": NetInf (Gomez-Rodriguez, Leskovec & Krause 2010) greedily adds the edges that best explain every cascade as a tree, each infection blamed on its likeliest earlier infector; weight = the edge's gain in log-likelihood when it was added. "netrate": NetRate (Gomez-Rodriguez, Balduzzi & Schoelkopf 2011) finds a transmission rate for every pair, the convex maximum likelihood that also uses who was NOT infected; weight = the rate (expected transmissions per unit of time)
- `edges`: how many edges to keep (default: as many as nodes seen in the cascades)
- `alpha`: the delay's parameter: for "exponential" the rate (1 / the mean delay), for "powerlaw" the exponent (above 1), for "rayleigh" its rate; used by netinf only
- `delay`: how long transmission takes: "exponential", "powerlaw" or "rayleigh"
- `horizon`: for netrate, the observation window: a cascade is watched until its first infection + horizon (default: until its last infection); give it when you know it, it helps
- `name`: name of the new tab

Example: inferNetwork(infected_at)

### `influenceMax(k, model='cascade', beta=0.1, weight=None, samples=20000, seed=0, name='influencer')`

Picks the k seed nodes that together reach the most nodes, on average,
when something spreads from them (Kempe, Kleinberg and Tardos 2003): who
to give free samples, or whom to brief first. Picks are greedy, each
adding the most expected reach, which is within 63% of the best possible
set; reach is estimated from reverse-reachable sets (Borgs et al. 2014):
random nodes and everyone who could have reached each. Directed edges are
followed in their direction. Stores `influence` (a node's own expected
reach, itself included) and the pick order, prints the expected reach as
seeds are added (estimated again on fresh samples, since the picks look
best on the samples they were chosen with), and returns the seeds in the
order chosen.

**Arguments**

- `k`: how many seed nodes to pick
- `model`: "cascade" (independent cascade, as spread(model="cascade")): each newly reached node gets one chance, beta, to pass it to each neighbor; "linear" (linear threshold): each node has a random threshold and is reached when the reached share of its neighbors (by weight) passes it
- `beta`: the chance of passing it along an edge, for "cascade" (default 0.1)
- `weight`: an edge field of contact weights: an edge of weight w passes it with chance 1 - (1 - beta)**w (default: every edge 1)
- `samples`: how many reverse-reachable sets estimate reach (default 20000)
- `seed`: random seed
- `name`: the node field for the pick order (1 for the first pick, 2 for the next; 0 for the rest; default influencer)

Example: influenceMax(5)

### `installExtension(filename, confirm=False)`

Shows what an extension would add (its commands, any GUESS commands
it takes over, its code) and a link that installs it. Installed
extensions load every time GUESS starts (in the browser they're kept by
this browser; in the desktop app in ~/.guess/extensions).

A file is an extension only if it starts with a docstring holding the
lines `extension: <name>` and `version: <number>` (also, optionally,
`guess: >=2.0` and `requires: <packages>`). In it, @command makes a
function a command, @command(replaces="name") takes over GUESS's command
of that name, and export(value) makes a value visible in the console;
everything else stays inside the extension. Installing a newer version
replaces the old one. See extensions(), disableExtension(), removeExtension().

**Arguments**

- `filename`: the extension's file (.gy or .py)
- `confirm`: true installs it at once, without showing it first

Example: installExtension("brokerage.gy")

### `interEventTimes(time, minimum=0)`

The gaps between a node's successive contacts (inter-event times),
pooled over every node: for each node, the distinct times of the edges
it is on, sorted, and the differences between neighbors in that list.
Returns the gaps as a list (in seconds when the times are dates);
burstiness(gaps) tells how bursty they are.

**Arguments**

- `time`: the edge field holding each contact's time
- `minimum`: gaps of this length or less are left out (e.g. 20 when contacts are logged every 20 seconds, so a contact that goes on isn't counted as new ones)

Example: gaps = interEventTimes(time, minimum=20); burstiness(gaps)

### `internalLinks(field, side, name='internal')`

Marks the links that the projection onto one side doesn't need (Allali,
Magnien and Latapy 2013): removing an internal link leaves project(kind,
side) unchanged, because every pair it joins also shares another partner.
Sets the edge field (true/false) and each side node's internal_degree,
prints how many links are internal and how many absent links are internal
pairs (adding one wouldn't change the projection either), and returns the
internal links.

**Arguments**

- `field`: node field with two values saying which side each node is on, e.g. kind
- `side`: the value of field whose projection to keep unchanged
- `name`: edge field marking internal links

Example: internalLinks(kind, "person")

### `inverseParticipationRatio(values)`

Returns sum(v^4) / (sum(v^2))^2 of a vector: 1/n when spread evenly
over n nodes, 1 when all on one. A large value means an eigenvector is
localized on a few nodes (often a hub).

**Arguments**

- `values`: a node field or {node: value}, e.g. a vector from spectrum(vectors=true)

Example: vals, vecs = spectrum("adjacency", vectors=true)

```
inverseParticipationRatio(vecs[0])
```

### `isAcyclic()`

isAcyclic() is True when there is no cycle. With directed edges it
follows only the directed edges (no directed cycle: a DAG; undirected
edges are ignored, as in feedbackEdges()); with only undirected edges it
means a forest (no cycle, self-loop or parallel edge).

### `isBiconnected()`

isBiconnected() is True when the graph is connected and stays connected
after removing any one node (no cutNodes(); direction ignored). A single
edge counts; a lone node does not.

### `isBipartite()`

isBipartite() is true when the nodes can be split in two so that every
edge joins the two sides (no cycle of odd length), ignoring direction
and self-loops. When false it prints an odd cycle (oddCycle() returns it).

### `isConnected(mode='weak')`

isConnected() is True when every node can reach every other, ignoring
direction (weakly connected). An empty graph is not connected.

**Arguments**

- `mode`: "weak" (default) ignores direction; "strong" follows it: every node reaches every other along directed edges (undirected edges go both ways), as R's is_connected(g, mode="strong")

### `ising(beta=0.2, steps=100, start=None, sync='random', seed=0, name='spin', show=True)`

The Ising model under Glauber (heat-bath) dynamics: every node
holds a spin, +1 or -1. A node that updates adds up its neighbors'
spins (h) and picks +1 with probability 1 / (1 + exp(-2 beta h)), so
it tends to agree with them, more so the larger beta (the inverse
temperature). A step is a sweep of N updates of nodes picked at
random. Edge directions and weights are ignored. Stores the final
spins in a node field, charts the share of nodes at each spin per
step and returns the history: h[t] is {node: spin} after t steps.

**Arguments**

- `beta`: the inverse temperature: 0 ignores the neighbors, large values make neighbors agree
- `steps`: how many steps (sweeps) to run
- `start`: the starting spins: a node field or {node: spin} of +1 and -1 (default: random)
- `sync`: "random" (N random picks per step, as Glauber dynamics), false (every node once per step, in a random order) or true (every node at once from the last step's spins)
- `seed`: random seed
- `name`: the node field for the spins
- `show`: false skips the summary line and the chart

Example: h = ising(0.2, steps=300)

### `isIsomorphic(other)`

isIsomorphic("g2") is True when this graph and another of this
session have the same shape: the nodes of one can be renamed to give
exactly the edges of the other (R's isomorphic). Fields, self-loops
and repeated edges are ignored; direction counts.

**Arguments**

- `other`: the other graph's name (see graphNames())

### `islands(weight='weight', smallest=2, largest=None, name='island')`

Finds the islands of a valued network (Zaversnik and Batagelj 2004), Pajek's way to find the cohesive parts of a big weighted
network: an island is a connected group whose internal ties (a spanning
tree of them) are all stronger than any tie leaving it. With an edge
field they are line islands; with a node field, vertex islands (every
member's value above that of any neighbor outside). Islands nest; this
keeps the largest ones within the size limits, so each node is in at
most one. Stores each node's island in a node field (0 = the largest,
-1 = in none) and returns the islands.

**Arguments**

- `weight`: an edge field (line islands) or node field (vertex islands)
- `smallest`: the fewest members an island may have
- `largest`: the most members an island may have (default: a third of the nodes)
- `name`: the node field for each node's island

### `isOuterplanar()`

isOuterplanar() is True when the graph can be drawn with no crossings
and every node on the outer face, e.g. with all nodes on a circle and
edges inside it: a cycle is, K4 is not.

### `isPlanar()`

isPlanar() is True when the graph can be drawn in the plane with no
edges crossing (direction, self-loops and parallel edges ignored). Uses
the Left-Right planarity test; K5 and K3,3 are not planar.

### `isSimple()`

isSimple() is True when the graph has no self-loops and no parallel
edges (two edges joining the same pair; a -> b with b -> a is fine).

### `isTree()`

isTree() is True when the graph, ignoring direction, is connected with
one edge fewer than nodes (so no cycles).

### `isTriconnected()`

isTriconnected() is True when the graph has at least 4 nodes and stays
connected after removing any two (direction ignored): K4 is, a cycle is
not. Tries removing each node in turn, so time grows with nodes times
edges; fine for thousands of nodes.

### `joinCounts(field, permutations=1000, seed=0)`

Count the ties between each pair of values of a node field (join
counts, Cliff and Ord 1981) next to the count expected if the values
were spread at random over the nodes, their ratio (above 1: more ties
than chance) and a p-value from shuffling the values among the nodes.
It is mixingMatrix(field) with expected counts, except that a tie
inside a value counts once. Direction counts when the ties are
directed. Returns the table.

**Arguments**

- `field`: the categorical node field
- `permutations`: how many shuffles for the p-values
- `seed`: random seed, for repeatable results

### `joinGraphs(others, how='parallel', tag='graph', name=None)`

Joins this graph with one or more other graphs of the session into a
new one, keeping every graph's node and edge fields (tidygraph's
graph_join and bind_graphs). The result opens in a new tab; use(name)
goes back. combineGraphs does set arithmetic on edges instead.

**Arguments**

- `others`: the name of another graph, or a list of names (see graphNames())
- `how`: how to join them:

  ```
  "parallel"  nodes matched by name; every edge kept, so
              a tie in two graphs becomes two parallel
              edges (multiEdges("lanes") draws them)
  "disjoint"  nodes kept apart, the graphs side by side;
              a name already taken gets " (graph)" added
  "sum"       nodes matched by name; one edge per pair,
              its weight the sum over the graphs
  ```
- `tag`: a text field naming the graph each edge ("parallel") or node ("disjoint") came from; None for none
- `name`: the new graph's name (default: "<this> + <others>")

Example:  joinGraphs("business", tag="relation")

### `katzCentrality(alpha=None, beta=1.0, name='katz', weight=None)`

Give each node x = alpha A x + beta: the importance its in-neighbors
pass on (scaled by alpha) plus a free amount beta, so even nodes no
one points to count. Edges follow their direction (undirected ones
both ways). Returns the field, with .alpha (the alpha used) and .limit
(1/kappa1, kappa1 being the largest eigenvalue of A).

**Arguments**

- `alpha`: how much importance passes along each edge; must be below 1/kappa1 for the sum to converge. Small alpha ranks nodes almost by degree, alpha near 1/kappa1 almost like eigenvector centrality (default: 0.85/kappa1)
- `beta`: the free amount every node gets
- `name`: the node field that gets the values
- `weight`: an edge field scaling what each edge passes on; signs (+1/-1 or "+"/"-") give signed Katz, where a negative tie passes on the opposite (default: every edge 1)

Example: katzCentrality(alpha=0.1, weight=sign)

### `kCloseness(k=2, mode='out', name='kcloseness')`

Closeness counting only the nodes within k steps (radius-limited
closeness): with r of the n - 1 other nodes within k steps at total
distance s, it is (r / (n - 1)) x (r / s), so a node close to many nodes
nearby scores high, and the graph beyond k steps does not matter. Stored
and returned.

```
kCloseness(2)
highest(kcloseness, 5)
```

**Arguments**

- `k`: how many steps out to count (default 2)
- `mode`: "out" follows directed edges forwards, "in" backwards, "both" either way (as reachCentrality)
- `name`: the node field to store it in (default kcloseness)

### `kComponents(k=2, name='kcomponent_class')`

Find the k-components: the largest groups of nodes in which every
pair is joined by at least k node-independent paths. Unlike k-cores
they need the paths, not just the degrees. Returns them as groups,
largest first. Direction is ignored. Exact for k <= 2; for k >= 3 uses
networkx's k_components (Moody and White), which can be slow on big
graphs.

**Arguments**

- `k`: the number of independent paths (1: components; 2: bicomponents; 3: tricomponents)
- `name`: the node field that gets each node's group (-1 for none). A node can belong to more than one, e.g. a cut node shared by two bicomponents: the field holds the largest

### `keepStrongest(k=3, weight='weight')`

Removes every edge that is not among the k strongest of at least one
of its two nodes, Pajek's "all lines except
k highest per vertex": a quick backbone for dense similarity networks.
Ties at the k-th weight are kept. undo() brings the edges back.

**Arguments**

- `k`: how many strongest edges each node keeps
- `weight`: the edge field that measures strength

### `kernelMatrix(kernel='laplacian', beta=1.0, weight=None)`

Returns a graph kernel: a similarity for every pair of nodes built
from the Laplacian L (visible nodes; direction ignored), for
classifyNodes or qapCorrelation. m.values is the numpy matrix (rows in
the order of m.nodes), m.row(v) puts v's row in a node field.

**Arguments**

- `kernel`: "laplacian" (the pseudo-inverse L+, Kolaczyk and Csardi 8.34), "diffusion" (exp(-beta L), Kondor and Lafferty 2002) or "regularized" ((I + beta L)^-1, Smola and Kondor 2003)
- `beta`: how far similarity spreads, for "diffusion" and "regularized"
- `weight`: an edge field used as the Laplacian's weights; default: 1 per linked pair

Example: K = kernelMatrix("diffusion", beta=0.5)

### `keyEntities(count=5, compare=None, agent='agent', task='task', knowledge='knowledge', resource='resource', relation=None)`

ORA's Key Entities report for a meta-network (see metaNetwork): for
each class, the top nodes by the measures that matter for it -

```
agents      degree, betweenness, eigenvector (agent ties), cognitive
            demand, workload, knowledge/resource/task exclusivity
knowledge, resources   share of agents holding it, share of tasks
            needing it, sole holder (1 if one agent has it),
            shortfall (share of tasks needing it whose agents lack it)
tasks       share of agents on it, knowledge and resource needs,
            precedence ties
other classes   degree
```

A value more than 1 sd above its class's mean is marked "+". Returns
{class: {measure: [{"node", "value", "high", "before", "change"}]}}.

**Arguments**

- `count`: how many top nodes per measure
- `compare`: a saved state (saveState): recomputes everything there and adds the value then and the change
- `agent`: the class name of agents (the value of the meta-network's class field)
- `task`: the class name of tasks
- `knowledge`: the class name of knowledge
- `resource`: the class name of resources
- `relation`: only ties with this relation value count, or a dict by block, e.g. {"AA": "advice"} (A agent, T task, K knowledge, R resource: only advice ties between agents, every tie in the other blocks); default: every tie

### `keyPlayers(k, goal='reach', name='key', beta=None)`

Pick a set of nodes that together matter most
(Borgatti's key player problem, 2006), greedily one at a time as SNAP's
MaxCPGreedyBetter does: each pick is the node that improves the set's
score most. Marks the set in a node field and returns its nodes in
the order chosen. Direction is ignored. reach and fragment handle tens of thousands of nodes (fragment
recomputes the cut points for each pick: about k x a second per
100,000 edges); closeness and intercentrality need a full n x n
table and stop at 5,000 nodes.

**Arguments**

- `k`: how many nodes to pick
- `goal`: "reach": reach the most nodes in one step (the set plus its neighbors: group degree, e.g. who to tell so news spreads). "fragment": break the network apart the most when the set is removed, scored by the share of the remaining node pairs that can no longer reach each other (Borgatti's F; 1 = all cut off). "closeness": be close to everyone, scored by the average of 1/distance from the set to each other node (0 if unreachable); also reports the average distance. "intercentrality": remove the most total Bonacich centrality (Ballester, Calvo-Armengol & Zenou 2006, the key player in crime or peer-effect games): with M = (I - beta A)^-1 and b = M 1, node i's intercentrality is b_i^2 / M_ii, how much sum(b) drops without it; each pick is removed before the next is scored
- `name`: name of the node field marking the set
- `beta`: for "intercentrality": how fast influence decays with path length, below 1/lambda1 (lambda1 the largest eigenvalue of the adjacency matrix; default 0.5/lambda1)

Example: keyPlayers(5)

### `kronFit(size=2, iterations=50, samples=20, warmup=None, seed=0)`

Fit a stochastic Kronecker graph to the graph (KronFit, Leskovec et
al. 2010): a small size x size initiator matrix whose k-th Kronecker
power gives every pair of the size^k nodes its probability of an edge
(the graph is padded with isolated nodes up to the next power of size,
as SNAP does). The fit climbs the log-likelihood by gradient steps,
averaging over ways of matching the graph's nodes to the model's
(sampled by Metropolis node swaps).
A cell 0 near 1 with small others means a core-periphery hierarchy.
Returns the fit (fit.initiator, fit.loglik) and shows the graph
against one generated from it; makeKronecker(fit) generates more.
Undirected edges count both ways. Ported from SNAP (BSD, Leskovec).

**Arguments**

- `size`: the initiator's size (2 or more)
- `iterations`: how many gradient steps
- `samples`: batches of node swaps averaged per step
- `warmup`: batches of swaps before each step (default: about 10 tries per node)
- `seed`: random seed

### `ksTest(field, other, nodes=None)`

Asks whether a node field has the same distribution in two samples, by
the two-sample Kolmogorov-Smirnov test: D is the largest gap between
their cumulative distributions, p (asymptotic) how often two samples from
one distribution differ that much. Returns {"D", "p", "n1", "n2"}.

```
ksTest(degree, "other graph")
ksTest(degree, dept == "B", nodes=dept == "A")
ksTest([1, 2, 3, 4], [2, 3, 4, 5])
```

**Arguments**

- `field`: the node field (or a list of numbers) for the first sample
- `other`: the second sample: the name of another graph of the session (same field there; degree, indegree and outdegree are counted from its edges), a set of nodes, or a list of numbers
- `nodes`: limits the first sample to these nodes, so two groups can be compared (default: all nodes)

### `labelCluster(nodes, value, field='cluster', relabel=True)`

Put a value in a node field for each of the given nodes, making the
field if needed: INTEGER for a whole number, DOUBLE for a decimal,
VARCHAR for text; nodes not labeled hold None. The Cluster tool writes
one of these per selection. Returns the nodes labeled.

**Arguments**

- `nodes`: a node, a set of nodes, or a list of nodes or node names
- `value`: the cluster label to store (a number or text)
- `field`: name of the node field to write
- `relabel`: false leaves nodes that already have a value alone

Example: labelCluster(selected, 2)

### `labelSizeBy(field, smallest=0.8, largest=2.0, transform='linear')`

Scale labels (of nodes, or of edges for an edge field) in proportion
to a numeric field, setting the labelsize field (1 is the normal size).

**Arguments**

- `field`: the number field to scale by
- `smallest`: label scale for the lowest value
- `largest`: label scale for the highest value
- `transform`: "linear", "log", "sqrt" or "rank" (evenly spaced distinct values)

Example: labelSizeBy(degree, 0.8, 2)

### `laplacianMatrix(matrix='laplacian', weight=None)`

Returns a matrix of the graph (visible nodes; direction ignored) as a
matrix object: m.values is the numpy matrix, rows in the order of
m.nodes; m.at(a, b), m.row(v) and m.show() as for kernelMatrix.

**Arguments**

- `matrix`: "laplacian" (default), "normalized", "adjacency", "randomwalk", "lazy" or "bethe", as for spectrum()
- `weight`: an edge field used as the entries of A; default: 1 per linked pair

Example: L = laplacianMatrix("normalized")

### `lastClick()`

lastClick() is where the display was last clicked, as (x, y) in graph
coordinates, or None before the first click.

### `latentSpace(dims=2, covariates=None, groups=None, layout=True, seed=0, model='distance', missing=None, folds=None)`

Fits Hoff, Raftery and Handcock's latent space model: every node gets a
position in an unseen "social space", and the chance of a tie falls with
distance, logit P(tie) = alpha - |z_i - z_j|. Positions are stored in
latent0, latent1 (one field per dimension). Prints alpha, the
log-likelihood, AIC/BIC and the AUC (how well the fitted probabilities
separate ties from non-ties), and the absent ties the model finds most
likely. Positions are identified only up to rotation, reflection and
shift; they are centred at 0.

model="eigen" fits Hoff's latent eigenmodel (2007) instead, for
undirected networks: logit P(tie) = alpha + u_i' L u_j, where each
dimension of L can be positive (alike nodes tie: homophily) or
negative (unlike nodes tie, as between the two sides of a bipartite
network), so it also captures nodes that are tied alike without
being tied to each other. Fitted by penalised maximum likelihood
(standard normal priors on u and L), not by MCMC as R's eigenmodel
does, and on the logit scale (R's probit coefficients are about
1/1.7 of these). latent0, latent1, ... then hold the eigenvectors U
(as R's eigen(ULU)$vectors) and the result L under "eigenvalues".

**Arguments**

- `dims`: number of dimensions of the social space (default 2)
- `covariates`: node fields to add a term for (default: none): for text, 1 when the two share a value ("same.office"); for numbers, the absolute difference ("absdiff.seniority"). Their beta says how much the field matters beyond position
- `groups`: cluster the positions into this many Gaussian groups, stored in latent_group (a two-stage stand-in for Handcock et al.'s clustered model; default: none)
- `layout`: true (default) moves the nodes to their positions; false leaves them
- `seed`: seed for the fitting (default 0)
- `model`: "distance" (default) or "eigen"
- `missing`: dyads to leave out of the fit, a list of node pairs (for cross-validation); their fitted probabilities come back under "missing" as (node, node, p)
- `folds`: k-fold cross-validation (default: none): splits the dyads into k random folds (by seed), refits with each fold left out and prints the AUC of the held-out probabilities; they come back under "cv" as (node, node, tie, p). Costs k more fits

Example: r = latentSpace(covariates=[gender], groups=2),
latentSpace(model="eigen", missing=[(a, b), (c, d)]),
latentSpace(model="eigen", folds=5)["cv"]["auc"]

### `layoutStats()`

layoutStats() measures how readable the current drawing is (visible
nodes and edges; edges as straight lines between node centers, except
crossings, which follow edges as drawn: curved or routed through bends):

```
crossings          pairs of edges that cross (lower is better)
crossingAngle      mean angle at which edges cross, in degrees; 70-90 reads
                   well (higher)
overlaps           pairs of nodes that overlap (lower)
nodeEdgeOverlaps   edges passing through a node that isn't one of their ends (lower)
stress             how far distances on screen are from the number of
                   hops between nodes, at the best scale (lower)
neighborhoodPreservation  how many of each node's neighbors are the
                   nodes drawn nearest to it, 0-1 (higher)
nodeSpreadCV       how unevenly nodes are spread: the spread of each node's
                   distance to its nearest neighbor, std / mean (lower)
edgeLength         mean edge length as a share of the drawing's diagonal (lower)
edgeLengthCV       spread of edge lengths: standard deviation / mean (lower)
angularResolution  how evenly each node's edges spread around it, 0-1 (higher)
aspectRatio        the drawing's short side / long side, 0-1 (higher)
edgeOrthogonality  how close edges are to horizontal or vertical, 0-1 (higher;
                   not scored by bestLayout unless weighted)
flow               share of directed edges pointing the same way: down, up,
                   left or right (higher; only when there are directed edges)
labelClutter       visible node labels sitting on another node, an edge or
                   another label, so hard to read (lower; only when labels
                   show; "outside" labels take their clearest side)
```

bestLayout() uses these to compare layouts, and adds displacement (how
much each layout changed the shape you started from) and time.

### `lesion(nodes, measure='communicability', weight='weight', length=None, name='lesion_effect')`

Asks what losing some nodes would do to communication between the rest
(Grayson et al. 2016, where removing a monkey's amygdala in silico
predicted the change in its brain activity): it computes a communication
matrix with and without them, prints the overall change, and stores each
surviving node's change in its mean communication with the others (as a
share: -0.2 = 20% less). For lengths and times the sign is flipped, so
negative always means worse. The graph isn't changed. Returns the matrix
of changes.

**Arguments**

- `nodes`: the nodes to remove
- `measure`: the communication measure, as in communication (default "communicability")
- `weight`: the edge field of connection strengths, as in communication
- `length`: the lengths path measures use, as in communication
- `name`: the node field for each node's change (default lesion_effect)

### `loadExtension(filename)`

Loads an extension for this session only, without installing it: for
trying one out while writing it (run it again after each edit).

**Arguments**

- `filename`: the extension's file (.gy or .py)

Example: loadExtension("draft.gy")

### `localCommunity(seeds, alpha=0.15, motif=None, name='local')`

Find the best-separated group of nodes around one or more seed
nodes: a random walk that keeps
jumping back to the seeds (approximate personalized PageRank,
Andersen, Chung & Lang 2006) ranks the nearby nodes, then the group
is grown one node at a time in that order and the size with the lowest
conductance (edges leaving the group / edges touching it; low = well
separated) is kept, as in Leskovec et al.'s network community
profile (2009). Marks the members in a node field, charts conductance
against group size, and returns the members. Direction is ignored.
Seeds in different parts of the network give one combined group.

**Arguments**

- `seeds`: a node, a list or a set of nodes to grow the group from
- `alpha`: the chance of jumping back to the seeds at each step: larger keeps the community smaller and tighter
- `motif`: "triangle" weights each edge by the triangles it is in and minimizes triangle conductance instead (MAPPR, Yin, Benson, Leskovec & Gleich 2017), so the group cuts as few triangles as possible; the seeds must then be in a triangle (default: plain edges)
- `name`: name of the node field marking the members

Example: localCommunity(v1)

### `lombardiEdges(iterations=300, maxAngle=70, live=None)`

Turns the edges into circular arcs, without moving any node, so that
each node's edges leave it as evenly spread as possible (a
"near-Lombardi" drawing, after the artist Mark Lombardi; Chernobelskiy
et al., GD 2011). Each edge's bend is the angle, in degrees, at which it
leaves its ends, stored in its `arc` field (0 = straight). Returns
lombardiness() before and after. straightenEdges() undoes it.

**Arguments**

- `iterations`: how many rounds of adjusting the arcs (default 300)
- `maxAngle`: the largest bend, in degrees (default 70)
- `live`: true also keeps it so: dragging a node refits the arcs of its edges as it moves; false stops that (the arcs stay, and nothing else is done). Default: leave as it is

### `lombardiLayout(iterations=400, seed=0)`

Makes a Lombardi-style drawing: circular-arc edges, with each node's
edges leaving it at (nearly) equal angles. It is the tangent-based
spring embedder of Chernobelskiy et al. (GD 2011): attraction (d - k)/d
along edges and repulsion k^2/d^3 between all pairs place the nodes,
while a tangential force turns each edge's chord so that the angles both
ends want for it agree, and each node's fan of edge tangents turns to
fit; edges then get the arc that matches (stored in `arc`, as by
lombardiEdges). Returns lombardiness() of the straight-line drawing it
starts from and of the result. Best for small and medium graphs (up to a
few hundred nodes).

**Arguments**

- `iterations`: how many steps to run (default 400)
- `seed`: seed for the random starting positions (default 0)

### `lombardiness()`

lombardiness() scores how close the drawing is to a Lombardi drawing,
0-100: 100 when every node's edges leave it at equal angles (as
measured by their tangents, so arcs count; see lombardiEdges). Nodes
with one edge are always perfect (Chernobelskiy et al., GD 2011).

### `louvainLevels(resolution=1.0, seed=0, weight=None)`

Runs Louvain and keeps every level it passes through: louvain_level1 is
the coarsest communities, then finer ones, each inside one of the level
above. It returns the fields from coarse to fine, so
zoomGroups(louvainLevels()) opens communities into smaller ones as you
zoom in.

**Arguments**

- `resolution`: Louvain's resolution: higher gives more, smaller communities
- `seed`: random seed
- `weight`: an edge field of tie strengths (default: unweighted, every edge 1)

### `lowest(field, count=10, seq=None)`

The nodes (or edges, for an edge field) with the smallest values of
a field, smallest first (see highest).

**Arguments**

- `field`: the field to rank by (a field or its name)
- `count`: how many to return
- `seq`: the elements to choose from (default: all nodes, or all edges for an edge field)

Example: lowest(degree, 5)

### `magFit(attributes=4, iterations=20, estep=3, seed=0)`

Fit a Multiplicative Attribute Graph model (Kim & Leskovec 2012):
every node has hidden yes/no attributes, attribute l being 1 with
probability mu_l, and a node
links to another with probability the product over attributes of
theta_l[its value][the other's value], so each attribute can make
like link to like (large diagonal) or form a core and periphery.
Fitted by variational EM in the spirit of SNAP's MagFit (a simpler
mean-field version; see the manual). Returns the fit (fit.mu,
fit.thetas, fit.loglik, a lower bound on the log-likelihood) and
shows the graph against one generated from it; makeMAG(fit)
generates more. Undirected edges count both ways.

**Arguments**

- `attributes`: how many hidden attributes
- `iterations`: rounds of EM
- `estep`: inner passes over the attributes in each E-step
- `seed`: random seed

### `makeActivityDriven(n=100, steps=50, m=3, activity=(0.1, 0.5), seed=0, layout=True)`

Makes a temporal network by the activity-driven model (Perra et
al. 2012): every node has an activity a, drawn at random. At each
step each node is active with probability a, and an active node
makes contacts with m other nodes picked at random; contacts last
one step. Each contact is an edge with its step in the field `time`
(repeated contacts are parallel edges: simplify("sum") gives the
aggregate network, slidingWindow(time, 1) the snapshots); the field
`activity` holds each node's activity.

**Arguments**

- `n`: how many nodes
- `steps`: how many steps
- `m`: how many contacts an active node makes per step
- `activity`: the activities: (low, high) draws them uniformly in that range, or a list gives one per node
- `seed`: random seed
- `layout`: true lays the result out when it is small enough

Example: makeActivityDriven(100, 50, 3)

### `makeBlockModel(sizes, p_in=None, p_out=None, seed=0, layout=True, edges=None)`

Replace the graph with a stochastic block model: nodes in groups,
each pair joined with a probability set by the two nodes' groups, so
the network has community structure (Newman, Networks, section
12.11.6). With edges= instead, the microcanonical model: exactly the
given number of edges between each two groups, placed uniformly at
random on distinct pairs (a simple graph; Peixoto's fixed e_rs). The
node field `block` gives each node's group (0, 1, ...).

**Arguments**

- `sizes`: the number of nodes in each group, a list (a group may be empty, as in a draw of the sizes)
- `p_in`: the probability of a tie inside a group; or a matrix of probabilities between every pair of groups
- `p_out`: the probability of a tie between groups (needed unless p_in is a matrix)
- `seed`: random seed
- `layout`: false skips laying out the new network
- `edges`: a symmetric matrix of block edge counts e_rs, as mixingMatrix gives them: the edges between groups r and s, and on the diagonal twice the edges inside a group (mixingMatrix(block, show=false) gives it back, and is taken here too, its groups in its order: sizes follow the same order)

Example: makeBlockModel([30, 30, 40], 0.3, 0.02)

### `makeCompleteTree(depth=3, children=2)`

Makes a complete (balanced) tree, replacing the current graph:
every node down to the last level has the same number of children.
Nodes are nd0 (the root), nd1, ... level by level; drawn with
treeLayout. At most 100,000 nodes.

**Arguments**

- `depth`: how many levels below the root (0 or more)
- `children`: how many children each node has (1 or more)

Example: makeCompleteTree(3, 2) has 15 nodes

### `makeConfigurationModel(degrees, simple=False, seed=0, layout=True, method='stubs')`

Replace the graph with a random network with exactly the given
degrees: each node gets that many "stubs" (half-edges) and the stubs
are paired up uniformly at random (Newman, Networks, section 12.1).
Some pairs make self-loops or join nodes already joined. The node
field `stubs` keeps each node's intended degree. Returns the counts of
self-loops and repeated edges. (A self-loop adds 2 to the degree, so
degree equals `stubs`.)

**Arguments**

- `degrees`: a list of degrees, one per node, adding up to an even number; or a node field of the current graph, e.g. makeConfigurationModel(degree), which randomizes a network keeping its degrees
- `simple`: true deletes self-loops and repeated edges afterward (so some degrees come out lower)
- `seed`: random seed
- `layout`: false skips laying out the new network (for when you lay it out yourself)
- `method`: "stubs" (default) as above; "simple" keeps every degree with no self-loop or repeated edge, uniform over such graphs: it draws again until a draw is simple (R's sample_degseq method "configuration.simple"), or, when that would take more than about 10^5 draws (hubs, as on the karate club), randomizes a graph with these degrees by 10m random edge swaps (igraph's "edge_switching_simple"; close to uniform); "connected" gives a simple connected graph by random edge swaps (Viger & Latapy 2005; R's method "vl"). Both need igraph

Example: makeConfigurationModel([3, 2, 2, 1], method="connected")

### `makeCopyingModel(n, c=3, copy=0.5, seed=0, layout=True)`

Replace the graph with a directed network grown by node copying
(Newman, Networks, section 13.5, after Kleinberg et al.): each new
node picks an existing node at random and goes through its out-links;
each one is copied or else replaced by a link to a node chosen
uniformly at random. Without any preference this gives a power-law
in-degree distribution with exponent 1 + 1/copy (it is Price's model
with a = c(1 - copy)/copy). Starts from c + 1 nodes each linking to
all the others. Fields: `born` (arrival step, on nodes and edges) and
`copied` (the index of the node copied, -1 for the first nodes).

**Arguments**

- `n`: how many nodes
- `c`: out-links per node
- `copy`: the probability (0 to 1) that each link is copied rather than made at random
- `seed`: random seed
- `layout`: false skips laying out the new network

### `makeExpectedDegree(weights, seed=0, layout=True)`

Replace the graph with a random network in which each pair i, j is
joined independently with probability w_i w_j / sum(w) (at most 1),
so node i's expected degree is about w_i: the Chung-Lu model, the
configuration model's cousin with independent edges (Newman, Networks,
section 12.1.2). No self-loops or repeated edges. The node field
`expected` keeps w.

**Arguments**

- `weights`: each node's expected degree w: a list, or a node field of the current graph
- `seed`: random seed
- `layout`: false skips laying out the new network

Example: makeExpectedDegree([5.5, 3, 1.2])

### `makeForestFire(n, forward=0.37, backward=0.32, seed=0, directed=True, layout=True)`

Grows a network by the forest fire model (Leskovec, Kleinberg & Faloutsos
2005; ported from SNAP): each new node picks a random existing node as its
ambassador and links to it, then "burns" outwards: from every node reached
it follows a random number of that node's out-links (geometric, mean
forward / (1 - forward)) and in-links (mean backward / (1 - backward)) to
nodes not yet reached, and links to every node the fire reaches. Like real
networks it gets heavy-tailed degrees, communities and densification
(edges grow faster than nodes, so the mean degree rises) with a shrinking
diameter. The field `born` gives every node's and edge's arrival step, so
revealUpTo(step) replays the growth.

**Arguments**

- `n`: how many nodes
- `forward`: forward burning probability (0.37 is the paper's value; higher values give much denser graphs)
- `backward`: backward burning probability (0.32 is the paper's value)
- `seed`: random seed (the same seed gives the same graph)
- `directed`: true: edges point from the new node to the old one; false: undirected
- `layout`: true lays the new graph out (frLayout up to 3000 nodes)

### `makeFromAdjList(filename, directed=False, comments='#', delimiter=None)`

Replace the graph with an adjacency list, as networkx's read_adjlist
reads it: each line is a node followed by its neighbours (a line with
one name is a node without edges here). Compressed files (.gz, .bz2, .xz,
.zst) are unpacked.

**Arguments**

- `filename`: path of the adjacency list (.adjlist, .txt, ...), or a dict of lists ({node: [its neighbours]}) or a list of lists (each a node, then its neighbours)
- `directed`: true makes the edges directed, from each line's first node
- `comments`: text that starts a comment, to the end of the line
- `delimiter`: text between the names (default: spaces or tabs)

Example: makeFromAdjList("friends.adjlist")
Example: makeFromAdjList({0: [1, 2], 1: [2], 3: []})

### `makeFromBibTeX(filename, mode='coauthor')`

Builds a network from a BibTeX file, replacing the current graph.
By default it is a co-authorship network: a node per author, linked
when they wrote a paper together; the edge weight is the number of
papers they share. Nodes get `papers` (how many papers) and
`first_year` and `last_year` (from the entries' years). "Last, First"
and "First Last" are the same person, and LaTeX accents ({\"u}, \'e)
are turned into letters, so Müller, M{\"u}ller and M\"uller match. The
two-mode version links papers and authors, with `kind` ("paper" or
"author"), ready for bipartiteLayout(kind) or project(kind, "author");
papers get `title`, `year` and `type` (article, inproceedings, ...).
@string abbreviations are applied; @comment and @preamble are ignored.

**Arguments**

- `filename`: the .bib file to read
- `mode`: "coauthor" (authors linked to each other) or "papers" (a two-mode network of papers and their authors)

Example: makeFromBibTeX("refs.bib")

### `makeFromCalls(target)`

Builds a call graph of a module: a node per function and method, an
edge from each to the functions it calls. Calls are matched by name
(f(), self.f(), cls.f(), Class.f()), so it's an approximation: calls
through variables, other modules or dynamic dispatch are missed. Nodes
get `function` (Class.name or name), `cls`, `lines`, `params` and
`public` (no leading underscore); edges get `weight`, the number of call
sites.

**Arguments**

- `target`: a module name (e.g. "package.module") or a .py file

### `makeFromCoexpression(filename, power=None, minSize=20, mergeCut=0.25, signed=False, count=5, id=None, columns=None)`

Finds co-expression modules as WGCNA does (Zhang & Horvath 2005): one row
per gene, one numeric column per sample. Genes are correlated across
samples and the correlations raised to a power that makes connectivity
roughly scale-free. Topological overlap (how many strong partners two
genes share) is clustered by average linkage and the tree cut top-down;
modules whose eigengenes (first principal component) correlate closely
are merged. Nodes get `module` (0 = largest; -1 = in no module, WGCNA's
grey) and `kME` (correlation with their module's eigengene: hubs are near
1); edges carry weight = overlap. eigengenes() then relates modules to
sample traits. Up to 3000 genes: keep the most variable ones. Returns the
modules.

**Arguments**

- `filename`: the expression table (CSV), one row per gene
- `power`: the power correlations are raised to (default: the smallest of 1-10, 12, ..., 20 whose scale-free fit R^2 reaches 0.8)
- `minSize`: the tree is cut while both halves keep at least this many genes
- `mergeCut`: modules whose eigengenes correlate above 1 - mergeCut are merged
- `signed`: true keeps only positive co-expression
- `count`: each gene is linked to this many highest-overlap partners
- `id`: the column naming each gene (default: the first column)
- `columns`: the sample columns to use (default: every numeric column)

Example: makeFromCoexpression("expression.csv")

### `makeFromCSV(filename, nodes=None, directed=None, source=None, target=None, interaction=None, weight=None, header=True, id=None, delimiter=None)`

Replace the graph with a spreadsheet table as Gephi reads it: an
edge table (Source, Target[, Type, Weight, Label, ...]), an adjacency
matrix, a two-mode incidence matrix (names down and other names
across, numbers inside, as people by groups: kind = "row" or
"column") or an adjacency list. Opening just a node table adds its columns
to the current graph's nodes (matched by Id). Other columns become
fields. As in Cytoscape, any columns can hold the edges (source=,
target=). A node table needs an Id column (or id=); a name column
becomes the label when there is no Label column. A first column with
an empty header holding 1, 2, 3, ... (R's write.csv row names) is
skipped.

**Arguments**

- `filename`: path of the CSV/TSV file (an .xlsx is passed to makeFromExcel); a SAS transport file (.xpt) is read as a table too, with N1/N2, from/to or ego/alter as its first two columns taken as source and target
- `nodes`: path of a node table (Id[, Label, ...]) to read too
- `directed`: true makes edges without a Type column directed; false leaves them undirected (the default, but an adjacency matrix that isn't symmetric is directed unless directed=false). "NA" cells of a matrix are no tie; a node whose row is all NA gets respondent = false (for imputeTies)
- `source`: column holding each edge's source, by header or number from 0
- `target`: column holding each edge's target, as for source
- `interaction`: column holding the type of interaction (stored in the edge field `interaction`)
- `weight`: column holding the edge weight
- `header`: false reads a table without a header row, edge or node table (columns col0, col1, ... numbered as source=0, target=1 pick them; a node table's names in col0 unless id= says otherwise)
- `id`: in a node table, the column (header or number) that holds the nodes' names; "Tri-R Pueblo" also matches the node Tri_R_Pueblo; "row": row 1 is node 1, row 2 node 2, ... (when the edges number the table's rows)
- `delimiter`: what separates the file's columns, when guessing goes wrong: " " (spaces, as R's write.table and pandas' sep=" " write), "      ", ";", "|", ...

Example: makeFromCSV("edges.csv", "nodes.csv")
Example: makeFromCSV("ppi.tsv", source="gene_a", target="gene_b", interaction="type")
Example: makeFromCSV("sites.csv", id="Site")
Example: makeFromCSV("nodes.xpt", id="NID")
Example: makeFromCSV("s_nodes.xpt", id="row")
Example: makeFromCSV("languages.txt", source="Meaning", target="Word", delimiter=" ")

### `makeFromDIMACS(filename, directed=True)`

Replace the graph with a DIMACS file: "p max n m" (or "p edge",
"p sp") gives n nodes named 1 to n, "a u v capacity" and "e u v" lines
are edges (capacity becomes an edge field), "n id s" and "n id t" mark
a flow problem's source and target in the node field `terminal`;
"c" lines are comments.

**Arguments**

- `filename`: path of the DIMACS file (.dimacs, .max, .col, ...)
- `directed`: false makes the edges undirected (R's read_graph also reads them directed)

Example: makeFromDIMACS("flow.dimacs")

### `makeFromDL(filename)`

Replace the current graph with a UCINET DL file (fullmatrix, edgelist1, nodelist1).
Ties are directed, unless every tie has its reverse with the same weight
(a symmetric network): then one undirected edge per pair.

**Arguments**

- `filename`: path of the DL file to read

### `makeFromDOT(filename, id=None)`

Replace the current graph with a Graphviz DOT file (.dot, .gv): node
and edge statements, subgraphs (cluster_* members get a `cluster` field),
default attributes; pos, color/fillcolor, label, width/height, shape,
penwidth and weight map to GUESS, other attributes become fields.

**Arguments**

- `filename`: path of the .dot or .gv file to read
- `id`: the node field to name the nodes by, e.g. id="label" (default: the DOT node ids)

### `makeFromEdgeList(filename, directed=False, comments='#', delimiter=None)`

Replace the graph with an edge list, one edge per line, in the format
networkx's read_edgelist reads: a source and a target, then optionally
a weight or networkx's data dict ({} or {'weight': 2}; its keys become
edge fields). Lines with fewer than two names are skipped. Compressed
files (.gz, .bz2, .xz, .zst) are unpacked. Unlike networkx's Graph, every
line is an edge: a repeated or reciprocal line is a parallel edge
(the load says how many); simplify("last", loops=false) then merges
them as networkx does, the last line winning.

**Arguments**

- `filename`: path of the edge list (.edges, .edgelist, .txt, ...), or the edges themselves: a list of (source, target) or (source, target, weight or data dict)
- `directed`: true makes the edges directed
- `comments`: text that starts a comment, to the end of the line
- `delimiter`: text between the columns (default: spaces or tabs; commas when no line has a space or tab between names)

Example: makeFromEdgeList("openflights_usa.edges.gz")
Example: makeFromEdgeList([(0, 1), (1, 2), (2, 0)])
Example: makeFromEdgeList("email-Enron.edges.gz", directed=true)

### `makeFromEgoData(data)`

Replace the graph with ego data's ego networks, side by side (egor's
as_igraph): each ego, its alters (a node each, even when two egos
name the same person) and the ties among them. Nodes keep the egos'
and alters' fields, plus role ("ego" or "alter") and ego (the ego's
id), so egoStats(family, nodes=(role == "ego")) describes the egos'
networks: size, density, the alters' make-up and diversity.

**Arguments**

- `data`: ego data (egoData or egoSample)

Example: makeFromEgoData(e)

### `makeFromFolder(path='.', bundled=False)`

Draws a folder as a tree, replacing the current graph: a node per
file and folder, each linked from the folder that holds it. Nodes get
`kind` ("file" or "folder"), `ext` (".csv", ...) and `size` in bytes
(a folder's is the total of everything in it). Stops after 5,000
entries; symbolic links are not followed.

**Arguments**

- `path`: the folder to draw (default: the current folder, which in the browser holds the files you uploaded with File → Files…)
- `bundled`: true also shows the datasets that come with GUESS (in the browser; they are hidden otherwise)

Example: makeFromFolder()

### `makeFromGDF(filename)`

Replace the current graph with the contents of a GDF file.

**Arguments**

- `filename`: path of the .gdf file to read

### `makeFromGenealogy(table, person='person', father='father', mother='mother', spouse=None, label=None)`

Builds a P-graph (White and Jorion): a node for each couple, and an edge
for each person, from their parents' couple to their own (a single
person when no spouse is known). Cycles in a P-graph are marriages
between relatives or children of the same ancestors through two lines:
the largest bicomponent, its "kinship core", is in node field core, and
the printout gives the share of couples in it (structural endogamy).

**Arguments**

- `table`: a CSV or tab-separated file with a row per person (or per person and spouse), or a list of dicts, such as the rows sparql() returns
- `person`: the column naming the person (default "person")
- `father`: the column naming the father (default "father")
- `mother`: the column naming the mother (default "mother")
- `spouse`: the column naming a spouse (default: none)
- `label`: the column to use as each person's label (default: none)

Example: makeFromGenealogy("people.csv")

### `makeFromGephi(filename, id=None)`

Replace the current graph with the
graph in a Gephi project: nodes and edges, their columns as fields,
positions, colors and sizes, edge weights, edge types (the edge field
`relation`) and time intervals (as ranges, see showTime). Columns that
change over time become text ("3 [1920, 1925]; 5 [1925, 1930]").

**Arguments**

- `filename`: path of the .gephi project file to read
- `id`: the node field to name the nodes by, e.g. id="label" (default: the Gephi node ids)

Example: makeFromGephi("project.gephi")

### `makeFromGEXF(filename, id=None)`

Replace the current graph with a GEXF file (Gephi's format): attributes,
colors, positions, sizes, edge weights and thickness.

**Arguments**

- `filename`: path of the .gexf file to read
- `id`: the node field to name the nodes by, e.g. id="label" (default: the GEXF node ids)

### `makeFromGloBI(taxa, interaction='eats', limit=500, server='https://api.globalbioticinteractions.org')`

Open observed species interactions from the Global Biotic
Interactions database (GloBI). Feeding links run from food to eater, other kinds from the taxon to
its partner. Edges get `weight` (records) and `interaction`; nodes
`taxon` (the full name) and `query` (true for the taxa you asked
for). GloBI aggregates many studies with their own licenses: cite
GloBI and the sources you use.

**Arguments**

- `taxa`: a taxon name, or a list of them
- `interaction`: the kind of interaction to fetch for each taxon: "eats", "preysOn", "pollinates", "parasiteOf", "visitsFlowersOf", ...
- `limit`: the most records to fetch for each taxon
- `server`: address of the GloBI API

Example: makeFromGloBI(["Vulpes vulpes", "Lynx lynx"])

### `makeFromGML(filename, id=None)`

Replace the current graph with a GML file (Graph Modeling Language, as
written by networkx, igraph, yEd and Cytoscape: labels, graphics x/y,
fill color, size and shape, and every other attribute as a field). For
compatibility with GUESS 2006, a GraphML (XML) file works too.

**Arguments**

- `filename`: path of the .gml (or GraphML) file to read
- `id`: the node field to name the nodes by, e.g. id="label" (default: a name attribute, else labels, when every node has a different one; else the GML ids)

### `makeFromGraphDB(filename, directed=True)`

Replace the graph with a binary GraphDB file (the graph-matching
benchmark database's format): 16-bit little-endian words, the node
count, then for each node its number of out-edges and their targets.
Nodes are named 0 to n - 1.

**Arguments**

- `filename`: path of the file
- `directed`: false makes the edges undirected

Example: makeFromGraphDB("si2_b03_m200.A00")

### `makeFromGraphML(filename, id=None)`

Replace the current graph with a GraphML file.

**Arguments**

- `filename`: path of the .graphml file to read
- `id`: the node field to name the nodes by, e.g. id="label" (default: a name attribute when every node has one; else the GraphML ids)

### `makeFromGT(filename, id=None)`

Replace the current graph with a graph-tool .gt file (as Netzschleuder
offers its networks, often compressed: .gt.zst): vertex and edge
property maps become fields, a vertex "name" names the nodes and _pos
places them. Pickled Python objects aren't read (unpickling runs code).

**Arguments**

- `filename`: path of the .gt file to read
- `id`: the node field to name the nodes by, e.g. id="label" (default: the name property when every vertex has a different one; else n0, n1, ...)

Example: makeFromGT("network.gt.zst")

### `makeFromImports(target, external=False, tests=False, level=None)`

Builds the import graph of a Python package: a node per module, an edge
from each module to each module of the package it imports (importer ->
imported). Nodes get `module` (the dotted name), `package` (its parent
package), `depth`, `lines`, `functions` and `classes`; edges get
`weight` (import statements) and `toplevel` (false when every import
between the two happens inside a function: a deferred import, often used
to dodge an import cycle). The code is parsed, never run.

**Arguments**

- `target`: an installed package's name, or a folder or file of source
- `external`: true also adds the outside packages imported (node field `external` true)
- `tests`: true includes test modules (skipped by default)
- `level`: merge modules below this depth into their parent (e.g. 2 gives one node per subpackage; default: keep every module)

Example: makeFromImports("networkx")

### `makeFromLGL(filename)`

Replace the graph with a Large Graph Layout (.lgl) file: a line
"# name" starts a node, and each line under it names a neighbour,
optionally with a weight. Edges are undirected.

**Arguments**

- `filename`: path of the .lgl file

Example: makeFromLGL("graph.lgl")

### `makeFromMap(region='usa')`

Makes the network of neighboring regions on a map: an edge wherever two
share a border (touching at a single point, like the Four Corners,
doesn't count). Nodes get `abbrev`, `latitude`, `longitude` (and
`continent` for countries) and are placed on a map. Such networks are
planar (when each region is one piece of land), which is why four colors
always suffice to color a map. Data: Natural Earth 1:50m, public domain.

**Arguments**

- `region`: "usa" (default; the lower 48 states) or "world" (countries)

### `makeFromMatrix(filename, directed=None, threshold=0)`

Reads a square table of numbers (comma, tab or space separated) as
an adjacency matrix, replacing the current graph: the number in row
i, column j is the weight of the edge from node i to node j. A first
row and/or first column of names labels the nodes (otherwise n1, n2,
...); R's write.csv matrix (a blank corner, the names across and
down) works too. The diagonal is ignored. "NA" cells are no tie, and
a node whose row is all NA gets respondent = false (for imputeTies). (makeFromCSV also reads a matrix whose
top-left cell is empty and whose first row and column hold the
names.) A matrix in memory works too: a list of rows or a numpy array
(nodes 0, 1, ..., as networkx names them), or adjacencyMatrix()'s
result (which brings its node names).

**Arguments**

- `filename`: the matrix file to read, or the matrix itself
- `directed`: true makes directed edges, false undirected ones (default: undirected if the matrix is symmetric, directed if not)
- `threshold`: cells not above this number make no edge

Example: makeFromMatrix("matrix.csv")

### `makeFromMermaid(filename, layout=True)`

Replace the current graph with a Mermaid
flowchart (flowchart/graph TD, LR, ...): node shapes and labels, every link
form (-->, ---, -.->, ==>, --o, <-->, with labels), chains and & groups,
subgraphs (a `cluster` field, drawn as labeled hulls), style, classDef
and class colors.

**Arguments**

- `filename`: path of the Mermaid file (.mmd) to read
- `layout`: true lays the chart out in layers in its own direction (Mermaid has no positions); false scatters the nodes

Example: makeFromMermaid("chart.mmd")

### `makeFromPajek(filename, network=None, id=None)`

Replace the current graph with a Pajek
network; nodes are named pajek1, pajek2, ... with the file's labels.
Arcs are directed, edges undirected, line values become `weight`.
Relation numbers (*Arcs :2 "friend") go into the edge field `relation`;
a two-mode network (*Vertices 30 10) gets a node field `kind` (1 for the
first 10 vertices, 2 for the rest), ready for project(kind, 1); time
intervals like [5-10,12-*] become ranges for showTime and rcontains.
A Pajek project (.paj) loads one network and each partition (INTEGER
field), vector (DOUBLE field), permutation (INTEGER field) and cluster
(BOOLEAN field) that fits its vertices.

**Arguments**

- `filename`: path of the Pajek file (.net, or a .paj project)
- `network`: for a .paj project, which network to load: its number (1, 2, ...) or its name (default: the first)
- `id`: the node field to name the nodes by, e.g. id="label" (default: pajek1, pajek2, ...)

Example: makeFromPajek("file.net")

### `makeFromPartialCorrelations(filename, columns=None, method='glasso', gamma=None, correlation='pearson', threshold=False, refit=False, binarize=None, id=None, select=None, fdr=0.05, seed=0, penalty=None, bins=10, binning='equal')`

Builds the network psychologists draw between questionnaire items or
symptoms: one node per numeric column, one row per person, and an edge
where two variables are still related after every other variable is held
fixed (a partial correlation). Text columns and rows with a blank are left
out. Edges get `pcor` (signed weight; the correlation itself for
"correlation") and `weight` (its size); nodes get `mean`, `strength` and
`expected_influence` (negative edges subtract). Genes work the same way:
one column per gene, one row per sample.
networkStability() then tests how far to trust it. Methods:

```
"glasso"        shrinks small partial correlations to zero with the
                graphical lasso and picks the amount by the extended BIC,
                as qgraph's EBICglasso
"ggmModSelect"  refits each candidate structure without shrinking and
                then adds or drops single edges while the BIC improves:
                better than glasso with many people
"pcor"          keeps every partial correlation
"ising"         for yes/no answers (0/1 columns): each item is predicted
                from the rest by L1 logistic regression (IsingFit)
"mgm"           mixes the two: logistic for 0/1 columns, linear for the
                rest (a mixed graphical model)
"mb"            regresses each variable on the rest with the lasso and
                links it to those kept (Meinshausen and Bühlmann; huge's
                default); fine with more variables than rows
"correlation"   links pairs whose correlation is significant (Fisher z
                test, Benjamini-Hochberg q below fdr); edges get
                `pvalue` and `qvalue`
"partial1"      the same for first-order partial correlations: a pair is
                linked when no single other variable explains it away
                (the largest p-value over them is still significant)
"mi"            keeps every pair, weighted by its mutual information
                (nats; each column cut into bins, two-state data
                keeping its states): sees relations that are not
                straight lines
```

**Arguments**

- `filename`: the data table (CSV), one row per person
- `columns`: the columns to use as variables (default: every numeric column)
- `method`: one of the methods above
- `gamma`: the extended BIC's tuning: 0 keeps more edges, 1 fewer (default: 0.5 for glasso, 0 for ggmModSelect and pcor, 0.25 for ising and mgm)
- `correlation`: "pearson", "spearman" (ranks), "polychoric" (answers on short scales as cut-up normal variables) or "auto" (qgraph's cor_auto: polychoric for columns of at most 7 levels)
- `threshold`: glasso: true also drops entries below a theoretical bound (fewer false edges)
- `refit`: glasso: true refits the chosen edges without shrinking
- `binarize`: for ising: values above this number become 1, the rest 0 (default: the columns are already 0/1)
- `id`: a column naming each row, left out of the data (default: a column named id, if any)
- `select`: glasso and mb: how much to shrink. "ebic" (glasso's default, as qgraph), "stars" (the amount at which edges stay stable over subsamples; Liu, Roeder and Wasserman 2010) or "ric" (mb's default: the amount that keeps shuffled, unrelated data empty); "stars" and "ric" use huge's path, with more variables than rows allowed, and print the chosen lambda (stars: its place on the path, as huge's opt.index)
- `fdr`: correlation and partial1: the false discovery rate an edge must beat
- `seed`: random seed for stars' subsamples and ric's shuffles
- `penalty`: glasso: a fixed lasso penalty on the correlation matrix instead of choosing one (scikit-learn's GraphicalLasso alpha on standardized data)
- `bins`: mi: how many bins to cut each column into
- `binning`: mi: "equal" (equal-width bins) or "quantile" (about as many rows in each)

Example: makeFromPartialCorrelations("survey.csv")

### `makeFromRData(filename, name=None, directed=None, edges=False)`

Replace the current graph with a network saved by R (save() or
saveRDS(): .rda, .RData, .rds), without R: an igraph object (the
vertex attribute name as node names, other attributes as fields), a
statnet network object (vertex.names as node names, vertex and edge
attributes as fields, bipartite as the node field kind), networkDynamic's spells
as ranges and its time-varying attributes as timed fields (showTime,
makeSnapshots), a list of networks side by side with the node field
network naming each one's network (for ergm(..., networks=network);
names become "network:name"), or a square matrix as an adjacency
matrix (sna's; values other than 1 in weight). A data frame, or a matrix that
isn't square (RSiena's s50a), is returned as a table instead (the graph stays), unless edges=true.
Lists the file's objects.

**Arguments**

- `filename`: path of the R data file
- `name`: which object to read (default: the first network, else the first list of networks, else the first square matrix, else the first data frame)
- `directed`: for a matrix: true reads it as directed, false as undirected (a tie when either cell is nonzero, as igraph's mode="max"); default: directed unless the matrix is symmetric; for edges=true, true makes the edges directed
- `edges`: true reads a data frame (or a matrix that isn't square) as an edge list, as makeFromCSV reads one: the first two columns named from/to, V1/V2, ego/alter, ... (or columns Source and Target) hold the edges, the others become edge fields

Example: makeFromRData("flo.rda", "flomarriage")
Example: makeFromRData("Ecoli.data.rda", "regDB.adj", directed=False)

### `makeFromSentences(filename, method='textrank', threshold=0.1, by='sentence', stopwords=None)`

Builds a sentence network, as TextRank (Mihalcea and Tarau 2004) and
LexRank (Erkan and Radev 2004) do for summaries: one node per sentence,
linked when they share words (common words and stopwords left out).
Nodes get `text`, `position` (0 for the first sentence) and `words`.
The sentences with the highest pagerank are a summary;
personalizedPagerank of the sentences about a topic gives a summary
focused on it.

**Arguments**

- `filename`: the text file to read
- `method`: how the edge weight is computed:

  ```
  "textrank"  the number of shared words / (log length +
              log length), the default; long, content-rich
              sentences come out on top
  "lexrank"   the cosine of their tf-idf word vectors (0
              to 1); short sentences can score high, e.g.
              lines of dialogue
  ```
- `threshold`: pairs less similar than this are not linked (default 0.1)
- `by`: the unit for each node: "sentence" (default), "paragraph" or "line"
- `stopwords`: extra words to leave out

Example: makeFromSentences("article.txt")

### `makeFromSimilarity(filename, count=5, threshold=None, method='cosine', id=None, columns=None, features=None, values=None, mutual=False)`

Links each row of a feature table to the rows most similar to it. The
table is wide (an id column, then numeric columns; text columns become
node fields) or long, one row per (id, feature, value). Edges get
`weight` = similarity. Typical uses: co-expression networks, documents
by term profile, people by votes or answers.

**Arguments**

- `filename`: the table to read (CSV or tab-separated)
- `count`: link each row to this many most similar rows (default 5)
- `threshold`: instead of count, link every pair at least this similar
- `method`: "cosine" (default; profiles pointing the same way), "correlation" (same ups and downs), "jaccard" (shared nonzero features), "euclidean" (close values; 1/(1+distance)) or "brainerd-robinson" (archaeology's measure for assemblages: counts become proportions and similarity is 1 - half the summed differences, 0 = nothing in common, 1 = the same mix; multiply by 200 for the classic 0-200 scale)
- `id`: the id column (default: the first)
- `columns`: the numeric columns to use (default: all numeric columns)
- `features`: for a long table, the column naming the feature (e.g. "keyword")
- `values`: for a long table, the column with the value (e.g. "score"; default: every value is 1)
- `mutual`: true keeps only pairs that are in each other's top count

Example: makeFromSimilarity("profiles.csv")

### `makeFromText(filename, terms=None, by='paragraph', window=None, minCount=3, maxTerms=60, caseSensitive=False, stopwords=None)`

Builds a co-occurrence network from a text: one node per term, linked
when two terms occur in the same unit of text. Nodes get `count`
(occurrences), `units` (paragraphs etc. containing them) and `first`
(the first unit, for story order); edges get `weight`, the number of
shared units (or windows).

**Arguments**

- `filename`: the text file to read
- `terms`: a list of names, or a dict from each node's name to its aliases (default: the most frequent words, minus common words and stopwords)
- `by`: the unit two terms must share: "paragraph" (default), "sentence" or "line"
- `window`: link terms within this many words of each other (in the same unit) instead of anywhere in it
- `minCount`: without terms, the fewest times a word must occur (default 3)
- `maxTerms`: without terms, how many words to keep (default 60)
- `caseSensitive`: true makes term matching respect case (default false; only used when terms are given)
- `stopwords`: extra words to leave out when picking words

Example: makeFromText("story.txt", {"Holmes": ["Holmes", "Sherlock"],
"Adler": ["Irene Adler", "Miss Adler", "the woman"]})

### `makeFromTGF(filename)`

Reads a Trivial Graph Format file (yEd writes it), replacing the
current graph: one node per line ("id label"), a line with just #,
then one edge per line ("source target label"). Edges are directed,
as yEd reads them; the labels become node and edge labels.

**Arguments**

- `filename`: the .tgf file to read

Example: makeFromTGF("graph.tgf")

### `makeFromTimeSeries(filename, columns=None, id=None, day=None, beep=None, method='graphicalVAR', gamma=0.5, person=None, alpha=0.05)`

Builds the networks psychologists draw from experience sampling, where
people answer the same short questions several times a day. The file has
one row per measurement in time order: one numeric column per item, and
optionally a person column, a day column and a beep number within the
day. Rows follow on only within a day, and with beep only when the beep
numbers are consecutive, so nights and missed beeps (blank answers) are
never treated as one step.
It opens new graphs (use(name) switches between them; the nodes sit in
the same places in each):

```
"temporal"         directed: an edge a -> b when a at one beep
                   predicts b at the next, with every item's
                   previous value held fixed. Edges get beta (the
                   signed coefficient, in standard deviations) and
                   weight (its size); nodes get autoregression (how
                   much an item carries over to the next beep).
"contemporaneous"  undirected partial correlations of what the
                   temporal model didn't predict: items that move
                   together within the same beep. Edges get pcor
                   and weight.
"between"          (mlVAR only) partial correlations of the
                   people's average answers: who is sadder on
                   average is also more tired on average.
```

**Arguments**

- `filename`: the table to read (CSV)
- `columns`: the item columns (default: every numeric column but the id, day and beep columns)
- `id`: the column naming each person (required for "mlVAR")
- `day`: the column of days
- `beep`: the column numbering the beeps within a day
- `method`: "granger", "cgranger", "lagged", "lasso", "te", "mle" and "tap" score every ordered pair a -> b, opening one directed graph named after the method whose edges get score (how much a's last value helps predict b's next) and weight (its size); rank them rather than read them as tests. "granger": log of how much a's past shrinks the residual sd of b given b's own past (lag-1 regressions). "cgranger" (conditional Granger): the same, given every item's past, so a common driver doesn't link the items it drives. "lagged": the correlation of a with b's next value. "lasso" (L1 neighbourhood selection): each item's next value regressed on every item's value by the lasso, the penalty chosen by the error on the last 30% of each run (each day), then refitted on all of it; score is the coefficient on standardized values and only nonzero ones become edges. "te": transfer entropy in nats, the same question in information terms, each item cut into two equal-width bins. "mle" and "tap" are for +1/-1 states (spins, votes): the couplings of a kinetic Ising model, by maximum likelihood (gradient ascent) or by the Thouless-Anderson-Palmer mean-field formula (fast). "graphicalVAR" is for one person: a lag-1 vector autoregression on standardized items, with lasso penalties on the temporal coefficients and on the contemporaneous partial correlations, both chosen by the extended BIC; temporal edges also get pdc, the partial directed correlation. "mlVAR" is for many people: each person's items are centered on their own means, each item at a beep is regressed on all items at the previous beep, pooled over people, and a temporal edge is kept when its p value (standard errors clustered by person) is below alpha; edges get p. The contemporaneous network is the EBIC graphical lasso of the residuals and the between network that of the person means. This estimates the average (fixed) effects only: how much the effects vary from person to person (random effects) is not estimated, and so neither are personal networks
- `gamma`: the extended BIC's extra penalty, for the lasso choices of both methods; higher keeps fewer edges (default 0.5)
- `person`: for "graphicalVAR" with an id column: which person's rows to use
- `alpha`: for "mlVAR": the p value below which a temporal edge is kept (default 0.05)

Example: makeFromTimeSeries("diary.csv", day="day", beep="beep") or
makeFromTimeSeries("esm.csv", id="id", day="day", beep="beep",
method="mlVAR") or makeFromTimeSeries("spins.csv", method="granger") or
makeFromTimeSeries("runs.csv", day="run", beep="step", method="lasso")

### `makeFromTLP(filename, id=None)`

Replace the current graph with a Tulip TLP
file: its nodes and edges (directed, except those exportTLP marked
undirected; node names too, from exportTLP's "name" property), labels, positions, colors and sizes
(viewLabel, viewLayout, viewColor, viewSize), its other properties as
fields, and each node's subgraph (cluster) in the node field `subgraph`.

**Arguments**

- `filename`: path of the .tlp file to read
- `id`: the node field to name the nodes by, e.g. id="label" (default: n0, n1, ... from the Tulip node numbers)

Example: makeFromTLP("graph.tlp")

### `makeFromTwoMode(filename, a=None, b=None, weight=None)`

Reads a table with one row per pair (a paper and one of its authors, a
gene and one of its terms, a person and an event) as a two-mode network:
a node for every value of each column, an edge for every row, and `kind`
set to the column's name, ready for bipartiteLayout(kind) or
project(kind, "author"). Repeated rows add to the weight.

**Arguments**

- `filename`: the table to read (CSV or tab-separated)
- `a`: the column for the first kind of node (default: the first column)
- `b`: the column for the second kind (default: the second column)
- `weight`: a numeric column to use as edge weight (default: 1 per row)

Example: makeFromTwoMode("paper-authors.csv", "paper", "author")

### `makeFromVNA(filename, id=None)`

Replace the current graph with a NetDraw VNA
file: node attributes become node fields, each relation column of the
ties an edge field (ties are directed, unless every tie has its reverse
with the same values: then one undirected edge per pair; a row with every
relation 0 is no tie), and the node and tie properties (x, y, color, size, shortlabel,
active) set positions, colors, sizes, labels and what's visible.

**Arguments**

- `filename`: path of the .vna file to read
- `id`: the node field to name the nodes by, e.g. id="label" (default: the VNA node ids)

Example: makeFromVNA("net.vna")

### `makeGeoPrefAttach(n, m, radius, seed=0)`

Grows a network in space by geometric preferential attachment (Flaxman,
Frieze & Vera 2006; ported from SNAP): nodes arrive one at a time at
random places in the unit square, and each links to m of the earlier
nodes within distance radius, picked with probability proportional to
their degree + 1 (fewer if fewer are that close; a node with none nearby
stays alone). You get hubs, like preferential attachment, but only local
ones: degrees are heavy-tailed while every edge is short, as in road,
wireless or neighborhood networks. Nodes are drawn where they landed (x,
y), so the picture shows the geometry. (SNAP puts the points on a sphere
to avoid edge effects; nodes near the square's border here have fewer
neighbors.) `born` gives each node's and edge's arrival step, so
revealUpTo(step) replays the growth. Each step compares the new node with
all earlier ones: 10,000 nodes take a few seconds.

**Arguments**

- `n`: how many nodes
- `m`: how many earlier nodes each new node links to
- `radius`: how far away, in the unit square, a node may link
- `seed`: random seed

Example: makeGeoPrefAttach(500, 2, 0.1)

### `makeGraphon(n, W, seed=0, layout=True)`

Replaces the graph with a W-random graph (Crane 2018, chapter 6): each
node i gets a latent u_i drawn uniformly from (0, 1), kept in the node
field `latent_u`, and each pair i < j is joined with probability W(u_i,
u_j). Undirected, no self-loops. Graphon models give dense graphs (edges
grow like n^2). estimateGraphon() estimates W back.

**Arguments**

- `n`: number of nodes, at least 1
- `W`: the graphon: a function of two numbers (e.g. lambda x, y: x * y); a k x k matrix of probabilities, a step function on k equal blocks of (0, 1); or "ranked" (W = u v)
- `seed`: seed for the random generator (default 0)
- `layout`: true (default) lays out the new graph; false skips it

Example: makeGraphon(200, lambda x, y: x * y)

### `makeGrowingNetwork(n, m=2, gamma=1.0, a=1.0, extra=0.0, remove=0.0, seed=0, layout=True)`

Replace the graph with an undirected network grown one node at a
time (Newman, Networks, sections 13.2 and 13.4). Each new node links
to existing nodes chosen with probability proportional to (degree +
a)^gamma. Every node and edge has a `born` step; removed edges stay in
the graph, hidden, with the step they were removed in `died` (-1 for
edges still there), so revealUpTo(step) replays additions and
removals.

**Arguments**

- `n`: how many nodes
- `m`: links each new node makes
- `gamma`: the attachment exponent: 1 is linear preferential attachment (a power law), below 1 gives a stretched exponential, above 1 "condensation" where one node gets a finite share of all edges, and 0 is uniform attachment
- `a`: the head start added to every node's degree
- `extra`: edges added per step (on average) between existing nodes, both ends chosen the same way
- `remove`: random edges deleted per step (on average)
- `seed`: random seed
- `layout`: false skips laying out the new network

### `makeHierarchical(levels=3)`

Builds the Ravasz-Barabasi deterministic hierarchical network (Ravasz &
Barabasi 2003; ported from SNAP's GenBaraHierar), with 5^levels nodes:
start from a module of 5 (a hub joined to a ring of 4), make 4 copies of
it and link the outer nodes of the copies to the original hub; make 4
copies of those 25, link the nodes that are outer at every level to the
main hub; and so on. Degrees follow a power law, yet clustering stays
high, and the clustering of a node falls with its degree as C(k) ~ 1/k:
hubs join modules that aren't otherwise linked. Try plotScatter(degree,
clustering). Fields: `module` (which 5-node module, 0, 1, ...) and
`level` (0 for outer nodes, 1 for a module's hub, 2 for the hub of 25,
..., levels for the main hub nd0). Drawn as the paper's nested squares.

**Arguments**

- `levels`: how many levels, from 1 to 6 (15,625 nodes; default 3)

### `makeHollywood(edges, alpha=0.5, theta=1.0, seed=0, layout=True)`

Replaces the graph with a network grown one edge (one interaction: a
call, an email, a film) at a time by the Hollywood process (Crane &
Dempsey 2018; Crane 2018, section 9.7). Each end of a new edge, sender
then receiver, is an existing node i with probability proportional to
degree_i - alpha, or a new node with probability proportional to theta +
alpha * (nodes so far). Edges point from sender to receiver; repeated
pairs stay as parallel edges and a node may meet itself. The edge field
`arrival` (1, 2, ...) is each edge's place in the sequence, so it can be
replayed. fitHollywood() estimates alpha and theta back. (The book's
finite-population regime, alpha < 0, isn't supported.)

**Arguments**

- `edges`: how many edges (interactions) to generate, at least 1
- `alpha`: 0 <= alpha < 1 (default 0.5): sets the power-law degree tail, exponent 1 + alpha (sparse when alpha > 1/2)
- `theta`: more than -alpha (default 1): larger makes new nodes more common early on
- `seed`: seed for the random generator (default 0)
- `layout`: true (default) lays out the new graph; false skips it

Example: makeHollywood(500, alpha=0.5, theta=1)

### `makeHybridGrowth(n, m=4, randomShare=0.5, seed=0, layout=True)`

Replaces the graph with a directed network grown as in Jackson &
Rogers (2007), "Meeting strangers and friends of friends": nodes arrive
one at a time, and each newcomer meets m_r = randomShare x m existing
nodes uniformly at random and m - m_r more among the nodes those link
to (friends of friends), and links to all of them. randomShare = 1 gives
near-exponential in-degrees; towards 0, meeting through links favours
the well linked and the in-degrees approach a power law (preferential
attachment). A fractional m_r is rounded up or down at random so it
averages right; with m_r = 0 the newcomer still meets one node at random
to search from, without linking to it. Growth starts from m + 1 nodes
all linked to each other. The field `born` gives each node's and
edge's arrival step, so revealUpTo(step) replays the growth.

```
makeHybridGrowth(2000, m=4, randomShare=0.3)
fitHybridGrowth()
```

**Arguments**

- `n`: how many nodes
- `m`: links each newcomer makes
- `randomShare`: the share of those made with nodes met at random (0 to 1); the rest go to their neighbours
- `seed`: random seed
- `layout`: false skips laying out the new network

### `makeIslands(islands, size, p_in, between, seed=0, layout=True)`

Replace the graph with islands: equal groups, each a random graph
with tie probability p_in, and between every two islands exactly
`between` ties joining random members (R's sample_islands). The node
field `island` gives each node's island (0, 1, ...). makeBlockModel
is the version with a tie probability between groups instead.

**Arguments**

- `islands`: how many islands
- `size`: nodes per island
- `p_in`: the probability of a tie inside an island
- `between`: ties between each pair of islands
- `seed`: random seed
- `layout`: false skips laying out the new network

Example: makeIslands(4, 12, 0.8, 4)

### `makeKronecker(initiator, k=None, seed=0, directed=None, isolates=True, layout=True)`

Replace the graph with a stochastic Kronecker graph: the initiator's
k-th Kronecker power gives each pair of nodes its edge probability.
Edges are placed one at a time as in SNAP's KronGen: about
sum(initiator)^k of them (half that many when undirected), each found
by descending k levels, choosing a cell of the initiator in
proportion to its value; repeats and self-loops are drawn again.

**Arguments**

- `initiator`: a square matrix of probabilities, or a kronFit(...) result
- `k`: the Kronecker power: size^k nodes (default: a fit's k; needed for a matrix)
- `seed`: random seed
- `directed`: true for directed edges (default: a fit's direction; true for a matrix)
- `isolates`: false leaves out the nodes no edge reached (a fitted graph was padded with isolated nodes up to a power of the initiator's size, so this is closer to compare)
- `layout`: false skips laying out the new network

Example: makeKronecker([[0.9, 0.5], [0.5, 0.1]], 8) (2^8 nodes)

### `makeLFR(n=250, tau1=2.5, tau2=1.5, mu=0.1, degree=10, maxDegree=None, minCommunity=20, seed=0, layout=True)`

Replace the graph with a Lancichinetti-Fortunato-Radicchi benchmark
network: power-law degrees and community sizes, with a share of each
node's edges leaving its community (Newman, Networks, section
14.6.2). The node field `community` holds the planted groups (0 =
largest), to compare with what an algorithm finds:
compareClusters(louvain_class, community).

**Arguments**

- `n`: how many nodes
- `tau1`: the exponent of the power-law degrees
- `tau2`: the exponent of the power-law community sizes
- `mu`: the share of each node's edges leaving its community: near 0 gives obvious communities; past about 0.5 they stop being communities at all
- `degree`: the mean degree
- `maxDegree`: the largest degree (default: no cap set)
- `minCommunity`: the smallest community size
- `seed`: random seed. The construction fails for some seeds, so up to ten seeds from this one are tried, the same ones every time; if all fail, try larger communities or a lower mu
- `layout`: false skips laying out the new network

### `makeMAG(n, mu=None, thetas=None, seed=0, directed=None, layout=True)`

Replace the graph with a Multiplicative Attribute Graph: each node
gets binary attributes and each pair is linked with probability the
product over attributes l of thetas[l][a][b], a and b being the two
nodes' values. The attributes are kept as node fields mag0, mag1, ...
(colorize(mag0)). Sampled exactly, pattern by pattern.

**Arguments**

- `n`: how many nodes; or a magFit(...) result, which gives mu and thetas: makeMAG(fit) or makeMAG(fit, n)
- `mu`: for each attribute, the probability it is 1, a list (with a fit as the first argument, this is n; default: the fitted graph's size)
- `thetas`: for each attribute, a 2 x 2 matrix of link probabilities by the two nodes' values
- `seed`: random seed
- `directed`: true for directed edges (default: the fit's direction, else false)
- `layout`: false skips laying out the new network

Example: makeMAG(500, [0.5, 0.3], [[[0.9, 0.4], [0.4, 0.1]], [[0.8, 0.2], [0.2, 0.8]]])

### `makeNicheModel(species=30, connectance=0.15, seed=0)`

Build a food web with the niche
model (Williams and Martinez 2000), which reproduces the structure of
real food webs well: each species has a niche value (0..1) and eats
every species whose niche falls in a range below its own. Edges run
from food to eater; nodes get `niche` and `range`. Species left
without any link are dropped.

**Arguments**

- `species`: how many species to start with
- `connectance`: links / species^2, typically 0.05-0.3
- `seed`: random seed; another value gives a different web

Example: makeNicheModel(30, 0.15)

### `makePriceModel(n, c=3, a=1.0, seed=0, layout=True)`

Replace the graph with a citation network grown by Price's model
(Newman, Networks, section 13.1): papers arrive one at a time, and
each cites earlier papers chosen with probability proportional to
in-degree + a, so the much-cited get cited more (cumulative
advantage). The in-degrees end up with a power-law tail of exponent
2 + a/c. Uses Newman's fast method: with probability c/(c + a) copy a
citation made by a random earlier paper, otherwise pick a paper
uniformly. Edges point from citing to cited. The field `born` gives
each node's and edge's arrival step (paper k arrives at step k), so
revealUpTo(step) replays the growth. This is directed preferential
attachment: R's sample_pa(n, m) is makePriceModel(n, c=m, a=1).

**Arguments**

- `n`: how many papers (nodes)
- `c`: citations per paper (on average, when not a whole number)
- `a`: the head start every paper gets: higher a weakens the rich-get-richer effect
- `seed`: random seed
- `layout`: false skips laying out the new network

### `makeRandomBipartite(n1, n2, m=None, p=None, seed=0, layout=True)`

Makes a random two-mode network (SNAP's GenRndBipart): nodes a0, a1, ...
on one side and b0, b1, ... on the other. Nodes get `kind` (1 for the
a's, 2 for the b's, as makeFromPajek does for two-mode files), ready for
bipartiteLayout(kind), project(kind, 1) or nestedness(kind): a null model
for affiliation networks such as the Southern Women (makeSample("davis")).

**Arguments**

- `n1`: how many a nodes
- `n2`: how many b nodes
- `m`: how many distinct edges, each joining an a to a b chosen uniformly at random
- `p`: instead of m: join every a-b pair independently with this probability
- `seed`: random seed
- `layout`: true draws the two sides in two rows

Example: makeRandomBipartite(20, 30, 60)

### `makeRandomPlanar(n=50, seed=None, drop=0.0)`

Makes a random planar network, replacing the current graph: start
from a triangle and repeatedly put a new node inside a randomly
chosen triangle, joined to its three corners (a random Apollonian
network). Every face is a triangle, so it has 3n - 6 edges, the most
a planar network can have; degrees are very uneven (early nodes
become hubs). It is drawn with no edges crossing.

**Arguments**

- `n`: how many nodes (3 or more)
- `seed`: any number, to get the same network again (default: a different one each time)
- `drop`: fraction of edges to remove at random, between 0 and 1, always keeping the network connected (0.3 removes about 30% of them)

Example: makeRandomPlanar(50, drop=0.3)

### `makeRandomRegular(n, k, seed=0, layout=True)`

Makes a random network in which every node has exactly k neighbors (no
self-loops or repeated edges), chosen at random among all such networks
(SNAP's GenRndDegK; igraph's K_Regular). The null model with
no degree variation at all: compare clustering or path lengths against
it.

**Arguments**

- `n`: how many nodes
- `k`: how many neighbors each node has; n x k must be even
- `seed`: random seed
- `layout`: true lays the result out when it is small enough

Example: makeRandomRegular(100, 4)

### `makeRandomTree(n=50, seed=None)`

Makes a random tree, replacing the current graph, every one of the
n^(n-2) labeled trees equally likely (decoded from a random Prüfer
sequence). Such trees are long and thin: their height grows like the
square root of n. Drawn with treeLayout from nd0.

**Arguments**

- `n`: how many nodes (1 or more)
- `seed`: any number, to get the same tree again (default: a different tree each time)

Example: makeRandomTree(50)

### `makeRMat(n, m, a=0.57, b=0.19, c=0.19, d=0.05, seed=0, directed=True, layout=True)`

Makes an R-MAT graph (Chakrabarti, Zhan & Faloutsos 2004; ported from
SNAP): each edge is placed by splitting the adjacency matrix into four
quarters again and again, going into the top-left with probability a,
top-right b, bottom-left c and bottom-right d, until one cell is left.
Uneven a, b, c, d give heavy-tailed degrees, communities within
communities and a small diameter, like the web or social networks; a = b
= c = d = 0.25 is an ordinary random graph, and a larger a makes the hubs
bigger. The defaults are the paper's. a, b, c, d are rescaled to add up
to 1. As in SNAP, each level's probabilities get a little random noise
(smoothing the degree distribution). The matrix is 2^k wide for the
smallest 2^k >= n; draws outside the n nodes, self-loops and repeats are
thrown away and redrawn, so you get exactly n nodes and m distinct edges.
Up to about a million edges in a few seconds.

**Arguments**

- `n`: how many nodes
- `m`: how many edges
- `a`: the chance of the top-left quarter (default 0.57)
- `b`: the chance of the top-right quarter (default 0.19)
- `c`: the chance of the bottom-left quarter (default 0.19)
- `d`: the chance of the bottom-right quarter (default 0.05)
- `seed`: random seed
- `directed`: true makes directed edges, false undirected
- `layout`: true lays the result out when it is small enough

Example: makeRMat(1000, 5000)

### `makeSnapshots(time=None, step=None, steps=10, window=None, rule='any', start=None, end=None, prefix=None)`

Turn timestamped data into saved states, one per step of time, ready
for layoutStates, stateGallery, morph and trackCommunities. Each state
is saved under its time and shows only what is there then (the rest
hidden); the graph is left showing the last one. Returns the state
names (a later call with the same times replaces them: give it
another prefix=). With no time field it slices the ranges (addRange) read as
spells [onset, terminus), as ndtv's slice.par: the state at t shows
what is on at t, or with window= what is on in [t, t + window).

**Arguments**

- `time`: an edge field (each edge happens at its time; a node is there from its first edge) or a node field (an edge once both its ends are). Default: the nodes' and edges' ranges as spells (an edge shows when both its ends do; elements without ranges always show)
- `step`: the time between states (a number, or for dates a number of days or "12h", "2w", "3mo", "1y"). Default: even steps from the first time to the last (over ranges: each time something starts or ends, up to steps of them)
- `steps`: how many even steps, when step isn't given
- `window`: how long an edge stays after its time (same units as step): window=step gives disjoint slices; None keeps everything so far (a growing network). A node shows while it has an edge in the window (or, for a node field, its time is in it). Over ranges: how far each slice reaches after its time (ndtv's aggregate.dur); None takes the moment itself
- `rule`: over ranges with a window: "any" shows what is on at some time in the slice, "all" only what is on throughout it; timed fields (addTimed) take the earliest value in the slice, with "all" only one lasting all of it, and with "earliest" or "latest" (shown as "any") that value
- `start`: the first state's time (default: the first time; over ranges, the first onset). With a time field and a window, start=0, step=12, window=12 gives the slices (0, 12], (12, 24], ... at 12, 24, ...; the state at 0 is left out when nothing has happened by then
- `end`: the last state's time is at most this (default: the last time); over ranges: no state at or after this time (default: the last terminus)
- `prefix`: put before each state's name (prefix="w5_" saves w5_0, w5_1, ...), so the states of several calls can be kept

Example: makeSnapshots(year); makeSnapshots(step=1, window=3, rule="all")

### `makeThredgeCorr(n, covariance=0.0, degree=8, seed=0, layout=True)`

Makes a thresholded edge-correlation network, ThredgeCorr
(Cantwell, St-Onge and Young 2020): every pair of nodes gets a
standard normal weight a y + b (z_i + z_j), y fresh for the pair and
z one per node, a = sqrt(1 - 2c), b = sqrt(c), so two pairs sharing
a node have weights correlated by c; pairs above the cut giving
mean degree `degree` become edges. c = 0 is an Erdos-Renyi graph;
larger c gives more triangles and more varied degrees (and, near
1/2, a dense core with many isolated nodes).

**Arguments**

- `n`: how many nodes
- `covariance`: c, from 0 to 0.5: the correlation of two pairs' weights when they share a node
- `degree`: the mean degree the cut aims for
- `seed`: random seed
- `layout`: true lays the result out when it is small enough

Example: makeThredgeCorr(250, covariance=0.25, degree=10)

### `makeUMAN(n, mutual=0.25, asymmetric=0.5, null=0.25, exact=False, seed=0, layout=True)`

Makes a random directed network uniform given its dyad census, U|MAN
(Holland & Leinhardt 1976; sna's rguman): each pair of nodes is tied
both ways (mutual), one way (asymmetric, either way equally likely) or
not at all (null). The null model for size, density and reciprocity
together: compare with dyadCensus().

**Arguments**

- `n`: how many nodes
- `mutual`: the probability that a pair is mutual or, with exact=true, how many mutual pairs (the three counts add up to n (n - 1) / 2)
- `asymmetric`: the same for one-way pairs
- `null`: the same for untied pairs
- `exact`: true fixes the counts exactly
- `seed`: random seed
- `layout`: true lays the result out when it is small enough

Example: makeUMAN(30, 0.1, 0.2, 0.7)

### `match(pattern, without=None, limit=10000, distinct=True, **conditions)`

Finds every place a pattern occurs, as in Cypher's MATCH. Each name in
the pattern can take a condition, given as name=condition after the other
arguments: a set (dept == 'dept4', freq > 100, v1) or a function of the
element. Different names are different nodes. Returns the matches (each
a set of its nodes and edges, with the names as attributes: m[0].a); m.a
is everything bound to a, so m.a.color = red.

```
match("(a)-[r]-(b)", a=dept == 'dept4', b=dept == 'dept9', r=freq > 100)
match("(a)-(b)-(c)-(a)")                       triangles
match("(a)-(b)-(c)", without="(a)-(c)")        open triads
```

**Arguments**

- `pattern`: ASCII art: nodes in parentheses, (a) or (), joined by - (any direction), -> or <-, with a name in brackets for an edge you want to refer to: -[r]-, -[r]->. Commas join chains, "(a)-(b), (a)-(c)"; a name used twice is the same node
- `without`: a pattern over the same names that must not also occur
- `limit`: the most matches to return (default 10000)
- `distinct`: true counts the same nodes and edges matched in another order once; false keeps both

### `matchClusters(field1, field2, contingency=False)`

Pairs each community of the first result with its best match in the
second: the group sharing the most members by Jaccard (shared / either),
the share of the community it holds, and how many groups of the second
it is spread over (1 = kept whole). Low Jaccard marks communities the
two results disagree on; a community over many pieces was split. Works
with a field of known groups (dept) too.

**Arguments**

- `field1`: the first node field of groups
- `field2`: the second node field of groups
- `contingency`: true gives the cross table instead: a row per group of the first, a column per group of the second, counting nodes in both

Example: matchClusters(louvain_class, infomap_class)

### `maxBiclique(field, by='nodes')`

Finds a largest biclique: nodes from each side such that every one is
linked to every one on the other side (both sides non-empty). Returns its
nodes and edges.

**Arguments**

- `field`: node field with two values saying which side each node is on, e.g. kind
- `by`: "nodes" maximizes the number of nodes, exactly (Konig's theorem, one matching per edge); "edges" maximizes the number of links, by a heuristic over the common partners of pairs of nodes (the exact problem is NP-complete)

Example: maxBiclique(kind)

### `meanFieldEpidemic(model='SIR', beta=0.3, gamma=0.1, sigma=0.5, steps=100, population=1000, infected=1, show=True, exposed=0, stochastic=False, seed=0)`

Runs the deterministic (mean-field) compartmental model of a
well-mixed population, one step at a time: everyone meets everyone,
so each step S*I/N times beta susceptibles are infected, gamma of the
infected recover and sigma of the exposed become infectious. It
ignores the network (compare spread() on one) and has no chance in
it. Charts the compartments and returns them: {"S": [...], "I":
[...], ...}, one number per step from step 0. stochastic=true draws
whole people instead: each step the new infections are binomial(S,
beta*I/N), the recoveries binomial(I, gamma) and the onsets
binomial(E, sigma), so small outbreaks can die out (a well-mixed
population without building a complete graph for spread()).

**Arguments**

- `model`: "SI", "SIS", "SIR" or "SEIR"
- `beta`: the transmission rate per step
- `gamma`: the recovery rate per step (SIS: back to S; SIR and SEIR: to R)
- `sigma`: for "SEIR": the rate at which the exposed become infectious
- `steps`: how many steps
- `population`: N, the number of people
- `infected`: how many are infected at the start
- `show`: false skips the chart
- `exposed`: for "SEIR": how many are exposed at the start
- `stochastic`: true draws binomial numbers of people each step (see above); false gives the expected values
- `seed`: random seed for stochastic=true

Example: c = meanFieldEpidemic("SIR", beta=0.3, gamma=0.1); max(c["I"])

### `mergeNodes(*nodes, name=None)`

Merges nodes that are the same entity into the first: every edge of the others moves to it
(parallel edges are combined, adding their weights; edges between the
merged nodes disappear), empty fields of the kept node are filled
from the others, `aliases` records the other names and labels, and
`merged` counts the nodes it stands for. One undo step. Also takes a
set or a list of pairs from findDuplicates (each pair merged).

**Arguments**

- `name`: the name of the node to keep (one of those merged), instead of the first

Example: mergeNodes(a, b)

### `messageTime(t)`

Shows the messages as they are at a moment in time (paused).

**Arguments**

- `t`: the time, in seconds

### `metaLayout()`

metaLayout() places each class of a meta-network (see metaNetwork)
in its own band, ordered to reduce crossings (multipartiteLayout by
the class field, as rows).

### `metaMatrix(rows, cols, relation=None, weight=None)`

Returns (matrix, row nodes, column nodes): the ties between two classes of
a meta-network (see metaNetwork) as a numpy matrix, a row per node of the
first class and a column per node of the second, in graph order.
Undirected ties count both ways, directed ones from the row's node to the
column's.

**Arguments**

- `rows`: the class whose nodes are the rows, e.g. "agent"
- `cols`: the class whose nodes are the columns, e.g. "task"
- `relation`: count only ties with this `relation` (default: every tie except the ones composeNetworks() derived)
- `weight`: edge field whose values add up in each cell (default: each tie counts 1, so repeated ties add up)

Example: M, agents, tasks = metaMatrix("agent", "task"); M.sum(axis=1) is each agent's number of tasks

### `metaNetwork(field='nodeclass')`

Treats the graph as an ORA meta-network: a node field says each node's
class (any values; ORA's are agent, organization, knowledge, resource,
task, event, location and belief). A tie's type follows from its ends'
classes; an edge field `relation` tells apart several networks between the
same classes. Prints and returns the classes with their node counts and
each pair of classes (and relation) with its ties and density; the field
is remembered (and saved with the session) for metaMatrix,
composeNetworks, addTwoMode, metaStyle and metaLayout.

**Arguments**

- `field`: node field holding each node's class

### `metaStyle()`

metaStyle() colors and shapes the nodes by class (see metaNetwork):
ORA's classes always get the same look (agent blue circles, task
teal hexagons, knowledge green diamonds, resource red triangles, ...),
other values the next distinct colors and polygons, with a legend.

### `minCostFlow(source, target, amount, capacity='capacity', cost='weight', name='flow')`

Finds the cheapest way to send an amount from source to target.
Direction is followed for directed edges; an undirected edge can carry
flow either way. Returns the total cost (an error if the amount can't
get through).

**Arguments**

- `source`: the node the flow starts at
- `target`: the node it goes to
- `amount`: how many units to send
- `capacity`: the edge field holding how much each edge can carry (missing or empty = unlimited)
- `cost`: the edge field holding the cost per unit (missing = 1)
- `name`: the edge field to store each edge's flow in

Example: minCostFlow(source, target, 100)

### `missingData(measure='degree', kind='nodes', shares=None, trials=100, seed=0, show=True)`

Asks how much a measure can be trusted when some of the network is
missing, as archaeological networks always are (Brughmans and Peeples,
Archaeological Network Science, chapter 5; Borgatti et al. 2006): it
removes a random share of the nodes or edges, computes the measure again,
and compares the surviving nodes' values with the full network's by rank
correlation (Spearman's rho: 1 = the same order, 0 = none of it). Returns
a table (missing, mean rho and the 5th and 95th percentiles). The graph
isn't changed.

**Arguments**

- `measure`: a node field (betweenness, pagerank, coreness, ...) or "degree"
- `kind`: what goes missing: "nodes" or "edges"
- `shares`: the shares removed, a list (default 0.1, 0.2, ... 0.9)
- `trials`: how many random removals at each share (default 100)
- `seed`: random seed
- `show`: true plots the table

Example: missingData(betweenness)

### `mixingCurve(start, steps=40, lazy=True, weight=None)`

Returns how far a random walk from start is from the stationary
distribution (degree / 2m) after 0, 1, ..., steps steps: the total
variation distance, half the summed differences, from 1 down towards 0.
The lazy walk stays put half the time, so it settles even on a
bipartite graph. Visible nodes and edges; direction ignored. On a
graph in pieces the walk never leaves start's piece, so the distance
stays above 0.

**Arguments**

- `start`: the node the walk starts from
- `steps`: how many steps
- `lazy`: false: the simple walk, which can swing back and forth forever on a bipartite graph
- `weight`: an edge field: a walker takes an edge in proportion to it

Example: plotLine(mixingCurve(n0))

### `model(formula)`

A model formula kept for later: inside model(...) and the formula
arguments of ergm, tergm, ergmStats, ergmGOF and simulateERGM, names
are statnet's terms (degree is the term degree(k), not the field;
inside a term's parentheses names are fields again). Formulas add
(m + mutual) and drop terms (fit.model - mutual), as R's update();
printed, a formula reads back the same: ergm(str(m)) is ergm(m).
Outside a model call, write a term as ergm.gwesp(0.5).

**Arguments**

- `formula`: the terms joined by +, or a formula string

Example: m = model(edges + nodematch(club))

### `modularityVitality(field, weight=None, name='vitality')`

How much each node adds to the modularity of a grouping (Magelinski,
Bartulovic & Carley 2021, ORA's hub and bridge modularity vitality):
modularity with the node minus modularity without it (and its ties), the
grouping unchanged. Positive: a hub that holds its group together;
negative: a bridge whose ties cross groups (removing it makes the groups
clearer). Direction is ignored. Stored and returned, with .modularity.

```
modularityVitality(dept)
lowest(vitality, 5)        # the strongest bridges
```

**Arguments**

- `field`: the node field of groups
- `weight`: an edge field of tie weights (default: each tie 1)
- `name`: the node field to store it in (default vitality)

### `moduleRoles(modules, weight=None)`

Gives each node's role in a network of modules (Guimera and Amaral 2005),
as used to find the hubs of brain networks: module_z, how much more
connected the node is within its own module than its module-mates (a
z-score), and module_participation, how evenly its links spread over
modules (0 = all in its own). The field module_role names the role:
"provincial hub" (z >= 2.5, most links at home), "connector hub" (z >=
2.5, links spread over modules), "connector" (not a hub, but P > 0.62)
or "peripheral".

**Arguments**

- `modules`: a node field of module labels (from a clustering, e.g. louvainClusters())
- `weight`: an edge field of link strengths (default: each link counts 1)

Example: moduleRoles(community)

### `motifCensus(size=3, trials=20, seed=0, directed=None)`

Count every connected pattern of a few nodes in the network, as
induced subgraphs, and compare each count with randomized copies that
keep every node's degree (edge swaps): z = (count - random mean) /
random sd. A large positive z marks a motif, a pattern far more common
than chance (Milo et al. 2002). Counting by igraph's RAND-ESU. Motif
ids are igraph's isomorphism classes; undirected patterns are named
(open triad, triangle; for 4 nodes star, path, tailed triangle (paw), cycle,
diamond, clique). showMotifs() draws every pattern with its count.
Pointing at a count shows the nodes taking part in that pattern when
there are at most 200,000 patterns. Returns a row per pattern.

**Arguments**

- `size`: nodes per pattern: 3 or 4 (up to 6 in undirected networks)
- `trials`: how many randomized copies to compare with
- `seed`: random seed for the randomized copies
- `directed`: true or false counts directed or undirected patterns (default: follows the graph)

### `motifClusters(motif='triangle', count=2, name='motif_class')`

Split the network where it cuts the fewest
motifs rather than the fewest edges (Benson, Gleich & Leskovec,
Science 2016). Each pair of nodes is weighted by the number of motif
instances containing both; the Fiedler vector of that weighted graph's
normalized Laplacian orders the nodes, and the prefix of lowest motif
conductance (motifs cut / motifs touching the smaller side) is one
cluster. Nodes in no instance get -1; if the motifs fall into separate
pieces those are split first (conductance 0). Writes a categorical
node field (0 = the largest cluster), prints each cluster's size and
motif conductance and returns the clusters. Up to 5000 nodes in
motifs (a dense eigendecomposition).

**Arguments**

- `motif`: "edge" (ordinary spectral clustering), "triangle" (direction ignored), or the directed three-node motifs "M1".."M13" of the paper (M1 the cycle a->b->c->a, M4 the all-reciprocal triangle, M5 the feed-forward loop a->b, b->c, a->c; M8..M13 are open wedges) and "bifan" (a->c, a->d, b->c, b->d). Arrows must match exactly (an undirected edge counts as reciprocal)
- `count`: how many clusters: above 2 bisects again, each time the cluster with the most motif volume (recursive bisection, not k-means)
- `name`: name of the node field for the cluster numbers

Example: motifClusters("triangle")

### `multiEdges(style='fan', order=None, at=None, maxSpread=0.4, expand=None)`

Sets how several edges between the same two nodes are drawn; the edges
themselves don't change (groupEdges() merges them in the data).
multiEdges() goes back to the default. Styles:

```
"fan"      curves spreading out (the default), at most maxSpread of
           the edge's length to each side; self-loops nest
"lanes"    straight lines side by side, like rail tracks
"merge"    one edge per pair: as wide as its edges together, in
           their most common color; the hover tip counts them
"stripes"  one band per pair made of each edge's color and width
           (color by kind first to see the mix)
"badge"    one edge with the number of edges in a bubble
"ticks"    one edge with a tick per member, placed along it by at=
```

**Arguments**

- `style`: "fan", "lanes", "merge", "stripes", "badge" or "ticks"
- `order`: edge field: edges with the same value go in the same lane on every pair (fan, lanes, stripes) (default: none)
- `at`: for "ticks", a number or date edge field placing each tick along the edge, earliest at the source end
- `maxSpread`: for "fan", how far the curves spread to each side, as a share of the edge's length (above 0, at most 1)
- `expand`: for the merged styles, "click" opens a merged pair into a fan on click, "hover" while the pointer is on it (default: never)

### `multilevelLayout(field, mode='separate', length=50, angle=30)`

Lays out a multilevel network (people and organisations, say) as
planes one above the other, one per value of a node field, with the
ties between levels running between the planes (graphlayouts'
layout_as_multilevel, then isometricLayout). Each plane is laid out
by stress.

**Arguments**

- `field`: the node field giving each node's level
- `mode`: how the planes are laid out:

  ```
  "separate"  each level by its own ties, each plane then
              turned so ties between levels are short
  "all"       the whole graph at once, so every plane
              keeps its place in the joint layout
  "fix1"      the first level by its own ties, every
              other node at the middle of its neighbours
              on that level
  "fix2"      the same with the second level
  ```
- `length`: pixels per hop (default 50)
- `angle`: the planes' tilt in degrees (see isometricLayout)

Example: multilevelLayout(lvl, "fix1")

### `myersonValue(value='pairs', samples=None, seed=0, name='myerson')`

Shares out what the network produces fairly, by Myerson's (1977)
value: a group of nodes produces the sum of v(C) over the connected
pieces C it forms using only links among themselves, and each node gets
its Shapley value in that game: its average extra contribution over
every order in which the nodes could arrive. Nodes that hold the
network together get more. Exact (every coalition) up to 16 nodes,
estimated from random orders above that. Stores the node field and
returns {node: value}, highest first, with .exact and .total (the values
add up to it).

```
myersonValue()
myersonValue("size")
myersonValue(lambda c: len(c) ** 1.5, samples=5000)
```

**Arguments**

- `value`: what a connected piece C produces: "pairs", its connected pairs |C|(|C|-1)/2; "size", |C|^2; or a function given the list of C's nodes that returns a number
- `samples`: the random orders to average over (default 2000); given, they are used even for 16 nodes or fewer
- `seed`: random seed for the orders
- `name`: the node field for the result

### `nashEquilibria(game)`

Every pure Nash equilibrium of a game played on the network: each
node picks C or D, and no node gains by switching alone. In a 2 x 2
game played with each neighbour (as in evolveGame) a node's payoff
is the sum of what it gets from each; a graphical game gives any
payoff that depends on a node's action and its neighbours' (Kearns,
Littman and Singh 2001). Searches node by node, checking a node as
soon as it and its neighbours have picked, so sparse graphs of a few
dozen nodes are quick; the number of equilibria itself can grow
exponentially. Edge directions are ignored. Returns the equilibria,
a list of {node: "C" or "D"}.

```
nashEquilibria([[0, 1], [1, 0]])       # anti-coordination: the 2-colourings
def pay(n, a, around):                 # a graphical game: a is "C" or "D",
    return table[n][a, around]         # around is {neighbour: "C" or "D"}
```

**Arguments**

- `game`: the payoffs [[R, S], [T, P]] (as in evolveGame), or a function payoff(n, a, around) of a node, its action and {neighbour: action}

Example: makeLattice(4); nashEquilibria([[2, 0], [1, 1]])

### `ncpPlot(seeds=50, alpha=(0.1, 0.01, 0.002), maxSize=None, seed=0)`

Draw the network community profile (Leskovec, Lang,
Dasgupta & Mahoney 2009): for every group size k, the lowest
conductance (edges leaving / edges touching the group; low = well
separated) of any group of k nodes found, on log-log axes. Groups come
from personalized PageRank sweeps (as localCommunity) started at
random nodes, so it is an estimate from above. Reading it: a curve that falls with size
means ever larger, ever better communities (as in a grid or a
well-clustered network, minimum near the cluster size); a dip at small
sizes followed by a rise, typical of large social and information
networks, means there are small well-separated communities (tens to
a hundred nodes) but no large ones -- big groups are no better
separated than random ones. The minimum is marked. Only the largest
connected piece is used (Leskovec et al. do the same). Prints the best
groups at the five lowest-conductance sizes (linked) and returns rows
of size, conductance and, for those five, the nodes. Direction is
ignored.

**Arguments**

- `seeds`: how many random nodes to start sweeps from
- `alpha`: the jump-back chance for the sweeps, one value or a list (each between 0 and 1; smaller reaches further)
- `maxSize`: the largest group size to plot (default: half the nodes)
- `seed`: random seed for picking the start nodes

### `nestedness(field, rows=None, method='nodf', weight=None, nulls=0, seed=0, show=True)`

Measure how nested a two-mode network is: in a nested
plant-pollinator network, the specialists interact with subsets of the
species the generalists interact with. The methods:

```
"nodf"         NODF (Almeida-Neto et al. 2008; 0 = not at all,
               100 = perfectly). Returns (NODF, NODF of the rows,
               NODF of the columns).
"wnodf"        weighted NODF (Almeida-Neto and Ulrich 2011), with
               weight= an edge field
"temperature"  Atmar and Patterson's temperature (0 = perfectly
               nested, 100 = not at all); the matrix is packed by
               its totals, not by BINMATNEST's search, so values
               can differ a little from other software
"spectral"     the largest eigenvalue of the network (Staniczenko
               et al. 2013): higher is more nested
```

With nulls, returns {"value", "null", "z", "p"}: p is the share of
random networks at least as nested.

**Arguments**

- `field`: node field saying which side each node is on
- `rows`: the field's value for the side that makes the rows (default: the first value)
- `method`: "nodf", "wnodf", "temperature" or "spectral" (above)
- `weight`: edge field holding the weights, for "wnodf"
- `nulls`: how many random networks to compare with, each keeping every node's number of partners (curveball swaps; weights shuffled over the new links for wnodf); 0 skips the comparison
- `seed`: random seed for the random networks
- `show`: false skips the printed summary

Example: nestedness(kind, nulls=100)

### `netHOPs(probability=None, samples=100, alpha=0.5, speed=0.5, seed=0, communities=True, hulls=None, length=60, tween=0.4)`

Animates network hypothetical outcome plots (Zhang, Adar & Hullman
2021): when each edge exists only with some probability, it samples
realizations (each edge kept independently with its probability) and
shows them one after another, so you judge uncertainty by how often
things appear: an edge, a path, an isolate, a community. Stores
hops_stability (0..1: how many realizations a node stays linked to and
in a community with its most constant partner) and hops_frequency (the
share of realizations an edge is in). Follows the authors' R code and
graphlayouts' layout_as_dynamic. Returns the animation: .play(),
.pause(), .show(k), .stop() (puts the graph back), .alpha, .speed, and
.values(f) for a statistic's distribution, e.g. h.values(nx.density).

**Arguments**

- `probability`: each edge's probability: an edge field (or its name), a number, or a function of an edge (default: a field named probability, prob or p, or weight if it lies between 0 and 1)
- `samples`: how many realizations to draw (default 100)
- `alpha`: anchors the layout: each realization's stress layout is blended with a reference layout of the average distances, (1 - alpha) * own + alpha * reference (0: each on its own, 1: nodes never move; default 0.5)
- `speed`: seconds per realization (default 0.5)
- `seed`: seed for the sampling (default 0)
- `communities`: true (default) colors Louvain communities matched across realizations, so the same community keeps its color (Tableau 10)
- `hulls`: "hull", "blob" or "bubble" also draws that shape around each community (default: none)
- `length`: scale of the layout: pixels per unit of average distance (default 60)
- `tween`: the share of each realization's time spent changing to it (default 0.4): vanishing edges fade out, nodes glide, new edges fade in, so it's clearer what changed; 0 jumps, as the authors' prototype did

### `netSimulator(sizes=(100, 250, 500, 1000), reps=20, seed=0)`

Asks how many people the last makeFromPartialCorrelations network needs
(bootnet's netSimulator): it treats that network as the truth, draws data
sets of each size from it (normal data, cut at the observed thresholds
when the columns are ordinal) and re-estimates them the same way. Prints
and returns, per size, the mean sensitivity (true edges found),
specificity (absent edges left out) and correlation of estimated with true
edge weights. Gaussian methods only.

**Arguments**

- `sizes`: the numbers of people to try
- `reps`: how many data sets to draw at each size
- `seed`: random seed

### `networkDensity(events, bandwidth, kernel='quartic', method='equal', x='x', y='y', length=None, name='kde', count=10)`

Estimates how densely events (crashes, crimes, shops) lie along a
street network, measuring distance along the streets rather than as
the crow flies (network kernel density). Each event is snapped to the
nearest edge. Stores events per unit length in an edge field (its mean
along the edge) and a node field of the same name (the value arriving
at the node); returns a table of the densest edges.

**Arguments**

- `events`: a list of (x, y) points, rows with x and y columns, or a CSV file name
- `bandwidth`: how far, along the network, an event's influence reaches, in the same units as the positions
- `kernel`: "quartic", "epanechnikov", "triangle" or "uniform"
- `method`: "equal" (Okabe et al. 2009) splits the kernel evenly at every junction, so each event adds exactly one to the total (except mass lost at dead ends); "simple" (Xie and Yan 2008) uses the shortest network distance unsplit, which over-counts near junctions
- `x`: the node field holding x positions (lon for map data)
- `y`: the node field holding y positions (lat for map data)
- `length`: an edge field holding each edge's length, e.g. km (see geoDistance); default: the straight line between its ends
- `name`: the edge and node field to store the density in
- `count`: how many of the densest edges to return

Example: networkDensity("crashes.csv", 300) >> table

### `networkK(events, distances=None, simulations=99, seed=0, x='x', y='y', length=None)`

Asks whether events cluster along a network at each distance, by
Okabe and Yamada's network K-function: K(t) is the network length
times the share of event pairs within network distance t. It compares
K with sets of the same number of points spread at random along the
network, whose lowest and highest K make the envelope: K above it
means clustered at that distance, below it dispersed. Up to 3000
nodes. Returns a table of distance, K, low, high and pattern
("clustered", "random" or "dispersed").

**Arguments**

- `events`: the events, as in networkDensity
- `distances`: a list of distances, or a number of evenly spaced steps up to half the largest distance between two events (default: 10 steps)
- `simulations`: how many random sets of points make the envelope
- `seed`: random seed for the random points
- `x`: the node field holding x positions, as in networkDensity
- `y`: the node field holding y positions, as in networkDensity
- `length`: an edge field holding each edge's length, as in networkDensity

Example: networkK("crashes.csv", [100, 200, 400, 800], simulations=199) >> table

### `networkRegression(y, predictors, model='lag', weight=None, normalize=True, errors=None)`

Regress a node field on other numeric node fields while letting
nodes influence their neighbours (a network autocorrelation model).
W[i, j] is the tie from i to j: on directed graphs a node is
influenced by those it points to. Nodes missing a value are left out,
with their ties. Fitted by maximum likelihood; prints and returns
coefficients with standard errors, z and p, rho/lambda, sigma²,
log-likelihood, AIC and a likelihood-ratio test against ordinary
regression.

**Arguments**

- `y`: the numeric node field to explain
- `predictors`: a list of numeric node fields to explain it with
- `model`: "lag" (network effects): y = rho W y + X b + e, where W y is the average of a node's neighbours' y; rho > 0 means nodes resemble those they are tied to beyond what the predictors explain. "error" (network disturbances): the errors are correlated through the ties instead (lambda). "both" fits both terms, which are hard to tell apart with one W, so give the error term its own ties with errors= (the model R's sna::lnam fits with W1 and W2)
- `weight`: edge field to use as tie strengths (default: every tie 1)
- `normalize`: false keeps raw sums of neighbours instead of averages (rows of nodes with no ties stay zero)
- `errors`: the ties that carry the error term ("error" and "both" models; default: the same as the lag term): "edges", an edge field (as tie strengths), the name of another graph of the session (nodes matched by name) or a matrix (communication(...), readMatrix(...)); normalize applies to it too

Example: networkRegression(wealth, [degree], model="lag"),
networkRegression(wealth, [degree], model="both", errors="friends")

### `networkStability(boots=200, seed=0)`

Asks how far the last makeFromPartialCorrelations network can be trusted,
by redoing it on resampled people (Epskamp, Borsboom & Fried 2018). Each
edge gets `low` and `high`, the middle 95% of its pcor over the resamples
with replacement, and `kept`, the share of resamples in which it appears.
Then as many subsamples drop 5% to 75% of the people, and the
correlation-stability (CS) coefficient of strength and expected influence
is the largest share that can go while, in 95% of the subsamples at that
share, the centralities still correlate at least 0.7 with the full
network's. Read CS above 0.5 as stable and below 0.25 as not to be
interpreted. Returns {"strength": cs, "expected influence": cs};
differenceTest() then uses the resamples. It refits the network 2 x boots
times: seconds for ten variables with glasso, longer for many variables,
polychoric correlations, ising or mgm.

**Arguments**

- `boots`: how many resamples (and as many subsamples)
- `seed`: random seed

### `ninverse(seq)`

All nodes not in seq.

**Arguments**

- `seq`: a node or a set or list of nodes

### `nodeAnova(y, group, permutations=1000, seed=0)`

Ask whether a numeric node field differs between groups (one-way
analysis of variance). The F statistic's p-value comes from shuffling
y among the nodes. Returns the group means, the share of variance the
groups explain (r2, also as eta2, the name in sport and psychology
papers) and {"F", "nullMean", "range95", "p", "permutations"}.

**Arguments**

- `y`: the numeric node field to compare
- `group`: the node field whose values are the groups
- `permutations`: how many shuffles for the p-value
- `seed`: random seed, for repeatable results

Example: nodeAnova(betweenness, dept)

### `nodeConnectivity(source=None, target=None)`

The fewest nodes whose removal disconnects the graph (R's
vertex_connectivity; 0 if it is already disconnected, n - 1 for a
complete graph). Follows edge direction when there is any. With two
nodes: the most paths from source to target that share no node
but the ends (R's vertex_disjoint_paths; a direct edge counts as one
path). maxFlow counts edge-disjoint paths instead.

**Arguments**

- `source`: a node: count paths from it (give target too)
- `target`: the node the paths end at

Example: nodeConnectivity(v1, v9)

### `nodeData(*args)`

nodeData(field, ...) or nodeData(nodes, field, ...): one row per node
for an Altair chart, with `name`, the fields given (all data fields when
none are) and `_node`, the node's id, which links each mark to its node.
alt.Chart(nodeData("degree", "dept")).mark_point().encode(x="degree", y="dept")

### `nodePredictability()`

nodePredictability() asks how well each variable of the last
makeFromPartialCorrelations network is predicted by its neighbours
(Haslbeck & Fried 2017; Haslbeck & Waldorp 2018): the ceiling on how
much the network can explain about a node. Each node is predicted
from the data of the others with the model's own edge weights (for a
Gaussian network the regression weights pcor_jk * d_k / d_j, d from
the precision matrix implied with unit variances; for ising and mgm
the edge weights as logistic or linear coefficients, refitting only
the intercept). Continuous nodes get R^2, the share of their
variance explained; 0/1 nodes of ising and mgm get the accuracy,
the marginal accuracy (always guessing the commoner answer) and the
normalized accuracy nCC = (accuracy - marginal) / (1 - marginal),
the gain beyond the marginal. Stores `predictability` (R^2 or nCC),
prints the nodes and returns rows (node, kind, predictability,
accuracy, marginal) for >> table. In-sample, so somewhat
optimistic.

### `nodeRegression(y, predictors, permutations=1000, seed=0, logistic=False, family='gaussian', predict=None, smooth=0)`

Regress a numeric node field on others (ordinary least squares).
p-values come from shuffling y among the nodes, as UCINET's
node-level regression does. Nodes missing a value are left out.
Prints and returns the coefficients, standardized coefficients,
p-values and R². A predictor holding text (or a field marked
categorical) enters as 0/1 dummies, one per value but the first in
sorted order (the baseline), named field + value, as R's factors. A
list field enters as one 0/1 column per item (a paper's words, a
person's clubs), named field + item.

With logistic=true, y is a 0/1 outcome and the model is a logistic
regression fitted by maximum likelihood, reported as SAS PROC
LOGISTIC and R's glm do: coefficients with standard errors, Wald z
and p, odds ratios, log-likelihood, AIC and McFadden's R². Those
p-values come from the normal distribution, not from shuffles, so
permutations and seed are not used. When a predictor separates the
0s from the 1s perfectly the estimates have no finite value; the
result then carries a "note" and no standard errors or p-values.
family="poisson" (y a count) and family="ordinal" (y ordered
levels) are fitted by maximum likelihood in the same way.
family="multinomial" (y a few unordered levels) fits a softmax
regression with scikit-learn's default penalty, for many predictors
and few nodes (Cora's 1433 words on 140 papers); it reports the
coefficients per level and the share of the fitted nodes it gets
right, with no p-values.

**Arguments**

- `y`: the numeric node field to explain (0/1 or true/false when logistic)
- `predictors`: a list of node fields
- `permutations`: how many shuffles for the p-values (0: none, no p-values)
- `seed`: random seed, for repeatable results
- `logistic`: true fits a logistic regression for a 0/1 y (the same as family="binomial")
- `family`: the model:

  ```
  "gaussian"  least squares (the default)
  "binomial"  logistic regression
  "poisson"   counts, log link, as R's
              glm(family=poisson): rate ratios,
              deviance and null deviance, AIC
  "ordinal"   proportional odds, as R's
              MASS::polr: y's values in sorted
              order are the levels; a coefficient
              per predictor (positive: higher
              levels likelier) and a threshold
              between each two levels ("1|2")
  "multinomial"  unordered levels: softmax
              regression with an L2 penalty of
              half the squared coefficients
              (intercepts free), as
              scikit-learn's LogisticRegression()
  ```
- `predict`: a node field to store each node's prediction in: the fitted value (a probability for "binomial", the expected count for "poisson", the likeliest level for "ordinal" and "multinomial"), for every node with the predictors' values, y missing or not
- `smooth`: replace each node's predictors by the mean over it and its neighbours this many times first (D^-1 (A+I) X, a simplified graph convolution, Wu et al. 2019), over every node with the predictors' values

Example: nodeRegression(betweenness, [degree, age]),
nodeRegression(fights, [female, grade], logistic=true),
nodeRegression(friends, [age, gender], family="poisson", predict="expected"),
nodeRegression(known, [wordlist], family="multinomial", smooth=2, predict="guess")

### `nodeTTest(y, group, permutations=1000, seed=0)`

Compare the mean of a numeric node field between two groups. Nodes
in a network aren't independent, so the p-value comes from shuffling
y among the nodes (as UCINET's node-level t-test). Returns the two
means and {"difference" (first minus second), "nullMean", "range95",
"p", "permutations"}.

**Arguments**

- `y`: the numeric node field to compare
- `group`: a node field with exactly two values
- `permutations`: how many shuffles for the p-value
- `seed`: random seed, for repeatable results

Example: nodeTTest(degree, gender)

### `nonBacktrackingMatrix()`

Returns the non-backtracking (Hashimoto) matrix B and its rows'
directed edges: each linked pair u-v (visible, direction ignored)
gives two rows, (u, v) then (v, u), and B[(u, v), (v, w)] = 1 for
every w other than u: a walk that never steps straight back. On a
tree B is nilpotent; trace(B^k) counts the closed non-backtracking
walks of length k. Up to 2000 linked pairs (B is dense).

Example: B, pairs = nonBacktrackingMatrix()

### `oddCycle()`

oddCycle(): the nodes and edges of a short cycle of odd length, the
proof that the graph isn't two-mode (an empty set if it is).

### `offspring(cases=None, show=True, name='offspring_count')`

Reads a transmission tree (directed edges from infector to infected) and
counts how many each case infected (its outdegree). Returns them with R
(the mean), the dispersion k of a negative binomial fitted to them (small
k, below 1: a few superspreaders cause most transmission), the share who
infected no one, and the share of transmissions caused by the top 20% of
cases.

**Arguments**

- `cases`: only these cases, e.g. offspring(onset < 28); their infections count wherever they lead (default: all nodes)
- `show`: true prints the numbers and charts the counts
- `name`: the node field for each node's count (default offspring_count)

### `oneSidedLinks(flow='two-way', cost=0.5, steps=200, seed=0, show=True)`

Networks formed by one-sided links, as in Bala & Goyal (2000): a
directed edge i -> j means i formed the link and pays cost for it,
and each node gets one unit from every other node it gets information
from. Reports whether the network is a Nash network (no node can do
better by changing its whole set of links) and a strict one (each
node's links are its only best response), and each node's payoff in
the node field payoff. With steps, nodes take turns: each step one
random node switches to a best response, picked at random when there
are several (so play can leave a Nash network that is not strict),
until the network is a strict Nash network (a change undo() takes
back). Known results for costs
between 0 and 1: two-way flow settles in a center-sponsored star, one-
way flow in a wheel. Exact best responses try every set of links, up
to 12 nodes; above that only single additions and drops are tried.
Undirected edges count as sponsored by their first node.

```
oneSidedLinks(steps=0)
oneSidedLinks("one-way", cost=0.5, steps=500)
```

**Arguments**

- `flow`: "two-way": information flows both ways along a link, whoever paid; "one-way": only to the node that formed it (i gets j's information through a path i -> ... -> j)
- `cost`: the cost of each link to the node forming it (default 0.5)
- `steps`: how many turns to take; 0 only checks (default 200). Stops early at a strict Nash network (above 12 nodes, at a Nash network)
- `seed`: random seed for whose turn it is and for ties
- `show`: true prints the summary

### `openOrdLayout(edgeCut=0.8, seed=0, multilevel=False, iterations=None, temperature=None, attraction=None, damping=None, threads=1)`

OpenOrd's layout for large graphs (DrL's successor): five rounds of
simulated annealing over a density grid that pull clusters together and
cut long edges so clusters separate. Tens of thousands of nodes in seconds.
The graph's pieces are packed side by side afterward.

**Arguments**

- `edgeCut`: how much edge cutting, from 0 (none: one round blob) to 1 (most: clusters far apart); OpenOrd's default 0.8
- `seed`: any number repeats the layout; None varies it
- `multilevel`: true runs OpenOrd's multilevel scheme: lay out, merge clusters into nodes, lay out that smaller graph, then spread each cluster back out and polish; a number gives how many times to merge (true is 1). Slower, with cleaner clusters on big graphs
- `iterations`: a dict of stage names (liquid, expansion, cooldown, crunch, simmer) to iteration counts, overriding OpenOrd's 200, 200, 200, 50 and 100
- `temperature`: a dict of stage names to how far nodes jump at random when the stage starts (OpenOrd: 2000, 2000, 2000, 250, 250; expansion and simmer cool it as they go)
- `attraction`: a dict of stage names to how hard edges pull (OpenOrd: 10, 10, 1, 1, .5)
- `damping`: a dict of stage names to how far a node moves toward its neighbors' center each round, 0 to 1 (OpenOrd: 1, 1, .1, .25, 0)
- `threads`: how many threads move nodes (native Python only; the browser uses one); more than 1 moves nodes in batches, as OpenOrd's parallel version, which gives a slightly different layout than 1, the same for any number above 1

Pinned nodes (fixed = true) stay where they are and the others are laid
out around them; the layout then keeps your coordinates (no packing of
pieces), and multilevel is single-level.

Example: openOrdLayout(edgeCut=0.95, multilevel=true)
Example: openOrdLayout(attraction={"liquid": 20}, threads=8)

### `openProject(filename)`

Open a project: a zip of data files and Python or Gython scripts
whose __init__.gy is the main script. Every file is unpacked into a
folder named after the zip ("work/"), then __init__.gy runs with that
folder as the working folder, so it reads its files by their names in
the zip (makeFromGDF("data.gdf"), execfile("helpers.gy"), import
helpers for .py modules). Other scripts run only if __init__.gy runs
them. Opening such a zip in the page does this.

**Arguments**

- `filename`: the project's .zip file

Example: openProject("work.zip")

### `opinionInfluence(opinion, susceptibility=0.5, mode='in', weight=None, steps=None, name=None, show=True)`

Settles opinions by Friedkin & Johnsen's (1999) model, as ORA's belief
propagation: each round every node takes a mix of its neighbors' current
opinions and its own starting one, x = A W x + (1 - A) x0. W averages the
neighbors (row-normalized, by weight if given); A is the susceptibility.
Nodes with no one to listen to keep their opinion. Runs to convergence,
or exactly `steps` rounds (then .trajectory has each round's values).
Returns the settled opinions, with .rounds and .converged. With
susceptibility 1 everywhere (DeGroot) the result also has .weights,
each node's influence on the consensus (the left unit eigenvector of
W, summing to 1), and .consensus, the weighted sum of the starting
opinions everyone ends at; these need the listening graph to be
strongly connected and aperiodic, else they are None and .note says
why.

```
opinionInfluence(score, 0.8)
opinionInfluence(score, stubborn, mode="both")
opinionInfluence(score, 0.9, steps=10)     # ten rounds, plotted
```

**Arguments**

- `opinion`: the numeric node field of starting opinions
- `susceptibility`: a number from 0 (never moves: keeps x0) to 1 (only listens: plain averaging, DeGroot), or a node field of such numbers (default 0.5)
- `mode`: whom a node listens to: "in", those with ties to it (undirected ties count both ways); "out", those it points to; "both"
- `weight`: an edge field weighting the neighbors (default: equal)
- `steps`: run exactly this many rounds (default: until the opinions settle)
- `name`: the node field for the result (default: the opinion field's name + "_settled")
- `show`: with steps, true plots each round for up to 30 nodes

### `oraStats(level=None)`

Gives ORA's measures of organizational architecture (Carley 2002, as
defined in the ORA User's Guide). Ties are read as a binary matrix: an
undirected edge is a tie each way.

```
span of control   mean out-degree of the nodes with out-ties
average speed     mean over ordered pairs of 1 / distance (0 if unreachable)
network levels    the longest shortest path; minimum speed = 1 / it
reciprocal links  share of ties (i, j) whose (j, i) is also a tie
pooled links      share of ties (i, j) whose j has another incoming tie
sequential links  share of ties that are neither reciprocal nor pooled
skip links        share of ties (i, j) where j stays reachable from i
                  without that tie: the shortcuts in a chain of command
interlockers, radials   nodes with many / few triangles (fields is_interlocker, is_radial)
```

Distances follow directed edges. Returns a dict.

```
oraStats()
oraStats(dag_level)
```

**Arguments**

- `level`: a numeric node field (dagLevel() makes one) or a root node (levels = distance from it): also gives lateral links, the share of ties between two nodes on the same level (default: none)

### `outbreaks(runs=200, seeds=1, model='SIR', beta=0.3, gamma=0.1, threshold=0.5, immune=None, weight=None, steps=1000, large=0.1, seed=0, name='risk', show=True, waning=0.05, sigma=0.5, duration=None, continuous=False, curves=False, exposure='share')`

Repeats spread() many times, because one simulated outbreak is an
anecdote. Charts the final sizes (hover a bar to see where those
outbreaks started), and returns them (.mean, .median, .large = share of
runs reaching more than `large` of the nodes; with curves=true also
.curves, the median infected count over time).

**Arguments**

- `runs`: how many outbreaks to simulate (default 200)
- `seeds`: where each run starts: a number of random nodes, or the given nodes
- `model`: "SI", "SIR", "SIS", "SIRS", "SEIR", "cascade" or "threshold", as in spread
- `beta`: the chance per step of infecting a neighbor, as in spread
- `gamma`: the chance per step of recovering, as in spread
- `threshold`: for "threshold": the share of neighbors that must be active, or a node field of each node's share, as in spread
- `immune`: nodes (vaccinated, isolated) that can't be infected or start an outbreak
- `weight`: an edge field that makes long contacts riskier (see spread)
- `steps`: the most steps a run may take (default 1000)
- `large`: the share of the nodes an outbreak must pass to count as large (default 0.1)
- `seed`: random seed
- `name`: the node field for each node's share of runs it was reached in (default risk)
- `show`: true charts the final sizes
- `waning`: for "SIRS": the chance per step that immunity wears off
- `sigma`: for "SEIR": the chance per step that an exposed node becomes infectious
- `duration`: make every infection last exactly this many steps instead of recovering with chance gamma (default: use gamma)
- `continuous`: true runs in continuous time, as spread(continuous=true): beta, gamma, sigma and waning are rates and steps is the latest time
- `curves`: true charts the median number infected over time across the runs, with the 10% and 90% quantiles dashed (igraph's plot of sir), instead of the sizes; they are in .curves: time, median, low, high
- `exposure`: for "threshold": "share" (default) or "count", as in spread

Example: outbreaks(500)

### `overloadCascade(seeds=1, alpha=0.2, name='failed', show=True)`

Runs a Motter-Lai cascade (2002), the model of blackouts in power grids:
each node's load is its betweenness (how many shortest paths pass through
it) and it can carry (1 + alpha) times its starting load. The seed nodes
fail; loads are recomputed on what's left, and every node now over its
capacity fails too, until none is. Returns {"failed": count, "share": of
all nodes, "steps": , "largest": largest piece share left, "history":
[(step, failed so far, largest share)]}. The graph isn't changed.
Recomputing betweenness each step costs about n x m: up to a few thousand
nodes.

**Arguments**

- `seeds`: the nodes that fail first, or a number to fail that many of the most loaded (default 1)
- `alpha`: spare capacity, 0 or more (default 0.2)
- `name`: the node field for the step at which each node failed (0 = the seeds; default failed)
- `show`: true prints each step and the outcome

### `overviewMap(on=True)`

Show a small map of the whole graph in the bottom-right corner, with
a box around the part in view: click or drag in it to move there,
scroll over it to zoom. The browser remembers the choice (also View →
Overview map).

**Arguments**

- `on`: true shows the map, false hides it

### `pairwiseStability(model='connections', delta=0.5, cost=0.2, steps=0, seed=0, show=True, alpha=None, gamma=1.0, c0=None)`

Checks whether anyone wants to change the network, as in Jackson &
Wolinsky's (1996) strategic network formation: a network is pairwise
stable when no node gains by cutting one of its links and no two
unlinked nodes would both like a link between them (one strictly, the
other at least weakly). Also gives the network's total value, the most
valuable (efficient) network for this many nodes, and the price of
anarchy (efficient / actual value). Stores each node's payoff in the
node field utility. With steps, players act: each step makes one
improving cut or addition chosen at random (a change undo() takes back)
until the network is stable or the steps run out. "rnd" is Goyal &
Joshi's (2003) R&D network among Cournot firms: with free links the
complete network is the only stable one; with moderate costs a
dominant group forms and the rest stay isolated. Its efficient network
is found by trying every network, so only up to 6 firms (None above).

```
pairwiseStability()
pairwiseStability(delta=0.6, cost=0.1, steps=200)
pairwiseStability(model="coauthor", cost=0)
```

**Arguments**

- `model`: the payoffs: "connections", a node gets delta^d from each node d steps away and pays cost for each of its links; "coauthor", a node gets 1/n_i + 1/n_j + 1/(n_i n_j) from each coauthor j (n = number of coauthors) and pays cost per link; "rnd", firms whose links are R&D collaborations: each link cuts a firm's marginal cost by gamma, c_i = c0 - gamma deg(i); they compete in quantities (Cournot) facing price alpha - total quantity, so q_i = (alpha - n c_i + sum of the others' c_j) / (n + 1); profit is q_i^2 minus cost per link
- `delta`: for "connections": how much a link's value survives each step, between 0 and 1 (default 0.5)
- `cost`: the cost of each link to each of its ends (default 0.2)
- `steps`: the most improving changes to make (default 0: only check)
- `seed`: random seed for the changes
- `show`: true prints the summary
- `alpha`: for "rnd": the demand intercept (default c0 + gamma n^2; it must exceed c0 + gamma (n-1)(n-2) so that every firm produces in every network)
- `gamma`: for "rnd": the cost cut per collaboration (default 1)
- `c0`: for "rnd": a firm's marginal cost with no collaborations (default gamma (n-1), so costs never go below 0)

### `paramGrid(command, **params)`

List the calls for every combination of parameter values, as console
code: paramGrid(bigAngleLayout, cosine=[0, 1, 3], sine=[0, 1]) gives
["bigAngleLayout(cosine=0, sine=0)", "bigAngleLayout(cosine=0, sine=1)",
...], ready for bestLayout, bestClusters or a for loop. Each keyword
is a parameter: a list of values to try, or a single value kept fixed
(iterations=500). Join grids with +. The best* tables get a column
for each parameter that varies.

**Arguments**

- `command`: the command to call, or code with arguments already: paramGrid("forceAtlas2Layout(linLog=true)", scaling=[1, 2, 5])

Example: bestLayout(paramGrid(bigAngleLayout, cosine=[0, 1, 3], sine=[0, 1, 3]))

### `passMotifs(chain, order, length=3, show=True)`

Counts the patterns of consecutive edges inside each chain: the edges of a
chain are put in order, and every run is labeled by who appears first: A
passes to B, then for three passes B -> A -> B is ABAB, B -> A -> C ABAC,
B -> C -> A ABCA, B -> C -> B ABCB and B -> C -> D ABCD (Gyarmati, Kwak &
Rodriguez 2014). An edge whose source is not the previous edge's target
breaks the run (the ball was lost or the log has a gap), so no pattern
spans it. Returns {pattern: count}.

**Arguments**

- `chain`: edge field whose values group edges into chains, e.g. possession
- `order`: edge field that puts a chain's edges in order, e.g. seq
- `length`: how many consecutive edges make a pattern
- `show`: true prints the counts and shares

Example: passMotifs(possession, seq)

### `pathEdges(path)`

The set of edges along a path. For each step a -> b: the edges that go
that way (undirected ones, or directed a -> b; parallel edges included),
or, if there are none, any edge joining the two. A step with no edge is
skipped.

**Arguments**

- `path`: a list of nodes (or names), in order

Example: pathEdges(["a", "b", "c"]).width = 4

### `pathfinder(weight='weight', r=inf, q=None, distances=False, name='in_pathfinder')`

Finds the Pathfinder network (PFNET(r, q), Schvaneveldt 1990), the
backbone used to map co-citation and co-word networks: an edge is kept
only if no path of at most q edges joins its ends more closely. Each
edge gets a true/false field; showOnly(in_pathfinder) shows the backbone.
Returns the kept edges. The default (r = infinity, any number of steps,
undirected) is a spanning-tree pass; other settings search paths from
every edge's tail (Dijkstra, or q rounds over the edges).

**Arguments**

- `weight`: the edge field to use
- `r`: how a path's length adds up: infinity = its longest step, 1 = the sum, 2 = Euclidean
- `q`: the most steps in the paths compared (default: any number)
- `distances`: false treats weights as similarities (stronger = closer, taken as distance 1/w; 0 = no tie, never kept); true treats them as distances
- `name`: the true/false edge field marking kept edges

### `paths(source, target=None, length=None, via=None, avoid=None, direction='out', k=None, weight=None, limit=1000)`

Finds paths between nodes or sets of nodes, as Cypher's variable-length
patterns and Gremlin's repeat() do. Between two sets, the shortest are
the shortest between any pair. Returns the paths, each a set of its nodes
and edges in order with .length (edges) and .cost; so paths(v1,
v40).color = red, p.shortest(), p.where(lambda p: ...), p.length.

```
paths(v1, v40)                          all shortest paths
paths(v1, dept == 'dept9', length=(2, 4))   every simple path of 2 to 4 edges
paths(v1, length=3)                     every path of 3 edges from v1
paths(v1, v40, k=5)                     the 5 shortest (k shortest paths)
```

**Arguments**

- `source`: the node or set of nodes paths start from
- `target`: the node or set of nodes they end at (default: anywhere, which needs length)
- `length`: a number of edges, or (shortest, longest), e.g. (2, 4): every simple path of that length (default: the shortest paths)
- `via`: only use these edges: a set (freq > 50) or a function of the edge
- `avoid`: keep these nodes off the path's inside (dept == 'dept1')
- `direction`: "out" follows directed edges forward only (as networkx; undirected edges always count), "both" either way
- `k`: return the k shortest paths
- `weight`: an edge field read as each edge's length, for the shortest and k shortest (default: each edge 1)
- `limit`: the most paths to return (default 1000)

### `pauseDisplay(on=True)`

Stop sending changes to the graph view while you work on a large
graph: layouts stop animating (they run faster and send nothing until
they finish), and coloring, sizing and filtering update nothing on
screen. The console works as usual. View → Pause display toggles it.

**Arguments**

- `on`: true pauses; false (or the Resume button over the view) sends everything that changed in one go and fits the view if a layout asked to

### `pauseMessages()`

pauseMessages() stops the messages where they are.

### `permutationTest(measure, field, permutations=1000, seed=0)`

Compare a grouping measure with its values when the field's values
are shuffled among the nodes, the ties staying where they are: is the
grouping really tied to the network? Returns {"observed", "nullMean",
"range95", "p", "permutations"}.

**Arguments**

- `measure`: "eiIndex", "assortativity" or "modularity" (as the commands of those names)
- `field`: the node field the measure is taken over
- `permutations`: how many shuffles for the p-value
- `seed`: random seed, for repeatable results

Example: permutationTest("eiIndex", dept)

### `pivotMDSLayout(pivots=50)`

Places nodes by PivotMDS (Brandes and Pich 2006): classical scaling of
the hop distances to a set of well-spread pivot nodes, fast on large
graphs. Each connected component is laid out on its own and the
components are packed side by side.

**Arguments**

- `pivots`: how many pivot nodes to use (default 50, at least 2)

### `playMessages(speed=None, loop=None, at=None)`

Plays the messages, from where the clock is (from the start once
they've all arrived).

**Arguments**

- `speed`: playback speed (2 is twice as fast; default: unchanged)
- `loop`: true starts over at the end, false stops there (default: unchanged)
- `at`: a time in seconds to jump to first

### `plotBest(table, baseline=None, measures=None, title=None, inline=False)`

Draw a bestX result (bestBackbone, bestSample, bestSeeds, ...) as
a dot plot in the dock: a panel per measure, a row per method (best
score on top), a blue dot for each method and an orange diamond for
the baseline it should beat. Each panel says which way is better.

**Arguments**

- `table`: the table a bestX command returned
- `baseline`: a method in the table to compare every other with (default: each row's own baseline when it has one, as bestBackbone's same-size weight cut; else "random" or "nodes" when the table has it; else none)
- `measures`: the measures to draw (default: the command's measures in the table)
- `title`: the chart's title
- `inline`: true draws the chart in the console under the cell, not in the dock

Example: t = bestSeeds(); plotBest(t)

### `plotBox(data, column=None, by=None, observed=None, title=None, xlabel=None, ylabel=None)`

Draw box plots in the dock: for each series the median, the
middle half as a box and whiskers to the furthest value within 1.5
box lengths, values beyond as dots (as R's boxplot). For simulated
statistics: simulateEGP's runs by checkpoint, simulateERGM's draws,
a knock-out experiment's repetitions.

**Arguments**

- `data`: a list of numbers, {"name": numbers, ...} for a box each, or a table (simulateERGM, simulateEGP, ... or a list of dicts)
- `column`: for a table, the column to draw, or a list of columns (a box each, or with by= a panel each)
- `by`: for a table, a column whose values each get a box, e.g. "events" for simulateEGP's checkpoints
- `observed`: the observed value drawn as a black line: a number, or {"edges": 88, ...} per panel or box
- `title`: the chart's title
- `xlabel`: the x axis label
- `ylabel`: the y axis label

Example: t = simulateEGP(edges + triangle, coef=[-2, 0.1], events=150, checkpoints=25, runs=25, save=false); plotBox(t, ["edges", "triangle"], by="events")

### `plotDensity(data, column=None, by=None, observed=None, title=None, xlabel=None, ylabel='density')`

Draw density curves in the dock, smoothed histograms of the values
(a Gaussian kernel with R's default bandwidth, as R's
plot(density(x))), one curve per series; observed values are dashed
vertical lines. For simulated statistics against the observed one
(simulateERGM(..., count=1000)), or degree distributions.

**Arguments**

- `data`: a list of numbers, {"name": numbers, ...} for a curve each, or a table (simulateERGM, simulateEGP, ... or a list of dicts)
- `column`: for a table, the column to draw, or a list of columns (a curve each)
- `by`: for a table, a column whose values each get a curve
- `observed`: values to mark: a number, or {"name": number, ...}
- `title`: the chart's title
- `xlabel`: the x axis label
- `ylabel`: the y axis label

Example: t = simulateERGM("sum", coef=[0.3], response="nominations", count=500, monitor="transitiveweights"); plotDensity(t, "transitiveweights.min.max.min", observed=ergmStats("transitiveweights", response="nominations"))

### `plotFlow(field, states=None, count=12, title=None, side='bottom')`

Draw how the groups of a node field (communities, departments)
change across saved states, as an alluvial chart: a column per state
with a bar per group, and bands for
the nodes that go from a group in one state to a group in the next,
so splits, merges and nodes changing sides show as bands dividing and
joining. Best after trackCommunities(field), whose ids stay the same
across states. Only shown nodes count. Pointing at a bar or band
highlights its nodes.

**Arguments**

- `field`: the node field of groups; or a list of fields, e.g. [louvain_class, infomap_class, sbm_class], to compare community results instead: a column per field, in the graph as it is now, so the bands show which communities the methods agree on and which one splits or merges another's
- `states`: the saved states, in order (default: all of them; not with a list of fields)
- `count`: the most groups per column; the smallest beyond that are put together as "(other)"
- `title`: the chart's title (default: from the field)
- `side`: "bottom" opens it under the graph, below the film strip; "right" with the other charts

Example: plotFlow(community_track)

### `plotParallel(*fields, color=None, title=None)`

Draw parallel coordinates in the dock: one line per node across an
axis per numeric node field given (default: the graph's numeric
fields, up to 6), each axis scaled to its own min–max (labeled in real
values). Dragging along an axis draws a box that selects the nodes in
that range and grays the other lines; drag the box to move it, and
boxes on several axes must all hold (double-click clears one).
Pointing at a line highlights its node. Draws at most 1000 nodes (a
random sample); a brush still selects every matching node.

**Arguments**

- `color`: a node field to color the lines by (default: each node's own color)
- `title`: the chart's title

Example: plotParallel(degree, pagerank, betweenness)

### `plotScatterMatrix(*fields, title=None)`

Show a scatter plot for every pair of the numeric node fields given
(default: the graph's numeric fields, up to 4), one dot per node in
its color. Dragging a box in any cell selects the nodes in it and
grays the others in every cell (double-click clears). Draws at most
8000 dots in all (a random sample of nodes); a brush still selects
every matching node.

**Arguments**

- `title`: the chart's title

Example: plotScatterMatrix(degree, pagerank, betweenness)

### `plotSpectrum(matrix='laplacian')`

Charts the eigenvalues in order, one dot each: count the zeros of the
Laplacian to count components; a small second eigenvalue means the
network nearly splits in two.

**Arguments**

- `matrix`: "laplacian" (default), "adjacency", "normalized", "randomwalk", "lazy" or "bethe", as for spectrum()

### `plotTrajectory(nodes, measure='degree', states=None, count=12)`

Chart how nodes change across saved states: a line per node through
the states. A node not shown in a state has no point there.

**Arguments**

- `nodes`: a node, a list or a query
- `measure`: "degree" (its shown edges in each state) or any numeric node field as it was saved (pagerank, if you ran it before each saveState)
- `states`: the saved states, in order (default: all of them)
- `count`: the most nodes to chart (the first ones)

Example: plotTrajectory(v1)

### `plotTransmission()`

Draws the last temporalReach as a transmission timeline (tsna's
transmissionTimeline): each node reached at its arrival time (across)
and generation (hops from the source, up), with a line from the node
it got it from. Pointing at a line highlights its node.

Example: temporalReach(v1); plotTransmission()

### `plotUpset(*sets, max=40, title=None)`

Draw an UpSet plot in the dock: how many nodes (or edges) have each
exact combination of sets. Each set given is an item of a list field
(plotUpset(fruit): one set per fruit), a field of overlapping groups
such as cpm_classes ("0;2": one set per group), a true/false field, or
a query or set of elements (plotUpset(fruit, degree > 5)). Bars on top
count each combination (largest first); the dots below show which
sets make it up; bars beside count each set. Pointing at a bar or a
column of dots highlights its elements, clicking selects them
(shift-click adds), right-click gives the selection menu. Elements in
none of the sets aren't counted.

**Arguments**

- `max`: the most combinations to show
- `title`: the chart's title

### `polyominoLayout(spacing=None)`

Packs the connected components tightly around the largest (Freivalds et
al. 2001): each component's nodes and edges are drawn onto a grid of
cells and, biggest first, it goes to the place nearest the center where
its cells meet no others, so small components fill the gaps of larger
ones. Components keep their own layout and are only moved.

**Arguments**

- `spacing`: the least gap between components (default: the typical node size)

### `potentialErrors(similarity=0.5, agent='agent', task='task', knowledge='knowledge', relation=None)`

Lists agent pairs of a meta-network (see
metaNetwork) who would be expected to interact - they share a task,
or their knowledge overlaps enough - but
have no tie, where coordination may fail. Each row shows the shared
tasks, the knowledge similarity and the expertise each could get from
the other (share of what one lacks that the other knows), the
measures ORA's Potential Errors report uses. Returns a list of dicts.

**Arguments**

- `similarity`: the smallest Jaccard similarity of two agents' knowledge that counts as overlapping
- `agent`: the class name of agents (the value of the meta-network's class field)
- `task`: the class name of tasks
- `knowledge`: the class name of knowledge
- `relation`: only ties with this relation value count, or a dict by block, e.g. {"AA": "advice"} (A agent, T task, K knowledge, R resource: only advice ties between agents, every tie in the other blocks); default: every tie

### `powerGraph(minEdges=4, show=True, name='powernode')`

Compresses the network into power nodes (sets of nodes) and power edges
(Royer et al. 2008): a power edge between two power nodes stands for all
the links between them (a biclique, or a star when one side is a single
node), and a power node joined to itself for a clique. Candidates are each
node's neighbors and the common neighbors of pairs; the power edge
covering most links not yet covered is taken, while it covers enough.
Prints the edge reduction, numbers the power nodes (a node keeps its
first) and returns one set per power edge: its nodes and the links it
covers.

**Arguments**

- `minEdges`: fewest links a power edge must cover to be taken
- `show`: true draws the power nodes
- `name`: node field to number each node's power node in

### `pShiftCount(events)`

Counts Gibson's (2003) participation shifts: how each event
follows the one before. After A -> B the next event can be B -> A
(AB-BA, turn receiving), B -> Y (AB-BY), X -> A or X -> B (AB-XA,
AB-XB, turn usurping), X -> Y (AB-XY) or A -> Y (AB-AY, turn
continuing); a repeat of A -> B is no shift. As tsna's
pShiftCount, events from one sender at the same time (and end,
when given) are one event to the group ("0"): AB-B0, AB-X0, AB-A0
and, after one, A0-X0, A0-XA, A0-XY and A0-AY. Events are in time
order (then end; same-time events keep their order).
Returns {shift: count} in Gibson's order.

**Arguments**

- `events`: an edge field of times, a list of (sender, receiver, time) or (sender, receiver, time, end), or a CSV file of those columns, as relationalEvents takes them

Example: pShiftCount(time)

### `publicGoodsEquilibrium(method='specialized', order='degree', start=None, delta=1.0, trials=0, seed=0, name='invests')`

Who invests and who free-rides when effort benefits the neighbours, as
in Bramoulle & Kranton's (2007) local public goods: each node wants
one unit in total from its own effort plus delta times its neighbours',
so its best effort is max(0, 1 - delta x (sum of neighbours' efforts)).
"specialized" builds an equilibrium where some invest fully and the rest
free-ride: the investors are a maximal independent set (no two
neighbours, everyone else next to one), which is a Nash equilibrium
when delta is 1. "dynamics" lets each node in turn play its best
response until no one changes. Stores each node's effort and returns
the total effort, how many invest and the share free-riding.

```
publicGoodsEquilibrium()
publicGoodsEquilibrium(order="random", trials=200)
publicGoodsEquilibrium("dynamics", delta=0.5)
```

**Arguments**

- `method`: "specialized" (investors 1, others 0) or "dynamics" (best responses in turn)
- `order`: the order nodes are taken in: "degree", lowest degree first (ties by position), or "random"
- `start`: for "dynamics": a node field of starting efforts (default 0)
- `delta`: how much a neighbour's effort substitutes for one's own (default 1)
- `trials`: for "specialized": also try this many random orders and count the distinct equilibria found and their range of total effort
- `seed`: random seed for "random" orders and trials
- `name`: the node field for the efforts

### `qapCorrelation(x, y, permutations=1000, seed=0)`

The correlation between two relations over all pairs of nodes, e.g.
qapCorrelation(freq, (dept, "same")): do frequent ties join people of
the same department? The p-value comes from relabeling the nodes of y
at random (QAP, Krackhardt 1988), which keeps each relation's
structure intact. Returns {"r", "nullMean", "range95", "p",
"permutations"}.

**Arguments**

- `x`: a relation: "edges", an edge field, another graph's name, a matrix (communication(...), readMatrix(...)), or a node field made dyadic: (field, "same"), (field, "difference"), (field, "sender") or (field, "receiver")
- `y`: the other relation, in the same forms
- `permutations`: how many random relabelings for the p-value
- `seed`: random seed, for repeatable results

### `qapRegression(y, predictors, permutations=1000, seed=0, method='dsp', logistic=False)`

Regress one relation on others over all pairs of nodes (MR-QAP),
with p-values from node permutations. Prints and returns the
coefficients, standardized coefficients (odds ratios when logistic),
p-values and R² (McFadden's when logistic).

**Arguments**

- `y`: the relation to explain, given as in qapCorrelation
- `predictors`: a list of relations, given as in qapCorrelation
- `permutations`: how many node permutations for the p-values
- `seed`: random seed, for repeatable results
- `method`: "dsp" permutes each predictor's part that the others don't explain (double semi-partialling, Dekker, Krackhardt and Snijders 2007), which stays reliable when predictors are correlated; "y" permutes y (Krackhardt 1988)
- `logistic`: true fits a logistic regression, for 0/1 ties (y counts as 1 where it is above 0)

Example: qapRegression("edges", [freq, (dept, "same")])

### `randomWalk(start=None, steps=100, method='plain', seed=0)`

Walks at random from a node: at each step the walker moves to a
neighbor picked at random. Directions are ignored; a parallel edge is
one more way to go. Returns the path, a list of steps + 1 nodes
(shorter if the walker reaches a node with no neighbors), so
Counter(path) counts the visits. The plain walk visits a node in
proportion to its degree in the long run (stationaryDistribution());
the Metropolis-Hastings walk visits every node equally often.

**Arguments**

- `start`: the node to start from (default: a random node)
- `steps`: how many steps to take
- `method`: "plain", or "metropolis": the walker at a node of degree k moves to the picked neighbor (degree k') only with probability min(1, k / k'), and otherwise stays put for that step
- `seed`: random seed

Example: path = randomWalk(v1, 1000)

### `rankFromPreferences(prefs, smooth=1.0, weight=None, name='rank')`

Scores every node so that preferred nodes score higher, and nodes linked
in the network score alike (ranking on graph data, Agarwal 2006): it
minimizes the squared misses sum w (f(a) - f(b) - 1)^2 over the
preferences plus smooth x sum over edges of weight x (f(u) - f(v))^2.
Nodes without preferences get scores from their neighbors. Prints how many
preferences it keeps, and returns the field.

**Arguments**

- `prefs`: a set of directed edges (each from the preferred node; edges of another graph work by name) or a list of (better, worse) or (better, worse, weight) pairs of nodes or names
- `smooth`: how strongly linked nodes are pulled to score alike
- `weight`: edge field of network edge weights (default: none, all 1)
- `name`: node field to store the score in

### `rankIntervals(expected=True, samples=1000, seed=0, count=10)`

Gives each node the best and worst rank (1 = most central) it can have
under any centrality index that respects neighbourhood inclusion (see
dominance()): rank_best is 1 + the number of nodes that dominate it,
rank_worst is the number of nodes minus the number it dominates; tied
nodes share an interval. Prints how many nodes have a fixed rank and
returns a table of nodes by expected rank (by best rank with
expected=False).

**Arguments**

- `expected`: True also stores rank_expected, the average rank over all rankings consistent with the order (tied nodes stay side by side and get the middle of their places): counted exactly up to 16 positions, estimated above that from a random-swap Markov chain. The estimate is rough: on a few dozen nodes it is typically within half a rank, and on thousands of nodes the chain mixes slowly, so read it as a coarse ordering
- `samples`: how many draws of the Markov chain the estimate uses (default 1000)
- `seed`: random seed, for repeatable numbers
- `count`: how many nodes the returned table shows (default 10)

Example: rankIntervals(samples=2000)

### `rankNodes(name='rank', alpha=0.0, endorsements=False)`

rankNodes() places the nodes of a directed network on a ladder so that
edges mostly point the same way (Newman, Networks, section 14.7.4): the
SpringRank method (De Bacco, Larremore and Moore 2018), where each edge
i -> j is a spring pulling i one unit above j, as in dominance networks
(i beat j) or who-hires-whose-graduates (j hired from i). Returns the
field, with .agreement: the share of edges that agree with the ladder.

**Arguments**

- `name`: the node field that gets each node's rank (higher = above)
- `alpha`: above 0 pulls ranks toward 0 (useful when the network is in pieces)
- `endorsements`: true reads each edge the other way, j above i, for links, citations or votes, where pointing to someone ranks them up

### `rankProbabilities(count=10)`

The chance of each rank (1 = most central) for every node, over all
rankings consistent with neighbourhood inclusion (see dominance(),
rankIntervals()), each equally likely: netrankr's exact_rank_prob
(Schoch and Brandes 2016; De Loof, De Meyer and De Baets 2006).
Stores `rank_top`, the chance of being ranked first, and
`rank_expected`, and returns a table of the nodes by expected rank
with a column per rank. Counted exactly up to 16 distinct positions;
above that estimated from rankIntervals' Markov chain (1000 draws,
seed 0).

**Arguments**

- `count`: how many nodes the returned table shows (default 10)

Example: rankProbabilities(), then colorize(rank_top)

### `readCluster(filename, name=None)`

Read a Pajek cluster, a list of vertex numbers, as a BOOLEAN node
field (true for its vertices) and return those nodes.

**Arguments**

- `filename`: path of the .cls file to read
- `name`: name of the new field (default: the file's name)

Example: readCluster("core.cls")

### `readMatrix(filename, label=None)`

Reads a square table of numbers (comma, tab or space separated), e.g.
functional connectivity, as a matrix over the graph's nodes. Returns a
matrix like communication() does (m.row(v), m.show(), qapCorrelation(m,
...)).

**Arguments**

- `filename`: the file to read; rows and columns match the nodes by name when the first row is a header of names, else in the graph's node order
- `label`: a name for the matrix (default: the file's name without its extension)

Example: readMatrix("fc.csv")

### `readPartition(filename, name=None)`

Add a Pajek partition as an INTEGER node field, one value per vertex
in Pajek order (pajek1, pajek2, ... for a graph from makeFromPajek).

**Arguments**

- `filename`: path of the .clu file to read
- `name`: name of the new field (default: the file's name)

Example: readPartition("groups.clu")

### `readPermutation(filename, name=None)`

Add a Pajek permutation as an INTEGER node field: each vertex's place
in an order (1 to n, each once), in Pajek vertex order, e.g. for
sortBy(order) or circleLayout(order).

**Arguments**

- `filename`: path of the .per file to read
- `name`: name of the new field (default: the file's name)

Example: readPermutation("order.per")

### `readSets(filename, item=None, set=None, where=None)`

Read a table (comma- or tab-separated) with one row per (item, set)
pair, e.g. gene,term, into {set: {items}} for enrichment().

**Arguments**

- `filename`: the table to read
- `item`: the column of items (default: the first)
- `set`: the column of sets (default: the second); a row's set may list several, separated by ";" or "|"
- `where`: keep only rows matching these columns' values, e.g. {"aspect": "process"} (default: every row)

Example: readSets("go.csv")

### `readVector(filename, name=None)`

Add a Pajek vector as a DOUBLE node field, one value per vertex in
Pajek order.

**Arguments**

- `filename`: path of the .vec file to read
- `name`: name of the new field (default: the file's name)

Example: readVector("sizes.vec")

### `reconnectEdge(edge, end, node)`

Move one end of an edge to another node, keeping its direction and
fields (it is a new edge; the old one is removed). Returns the new
edge. In Edit mode, dragging an edge's end runs it.

**Arguments**

- `edge`: the edge to change
- `end`: the end to move: one of the edge's nodes (or its name)
- `node`: the node to move it to (or its name)

Example: reconnectEdge(e, bob, jane)

### `registerTerm(name, stat, change=None)`

Adds your own ERGM term (as statnet's ergm.userterms): after
registerTerm("mindegree", f), ergm(edges + mindegree(2)) fits it,
and ergmStats, ergmGOF and simulateERGM use it too. stat(A)
gives the statistic (a number, or a list of numbers for several) of
the network with adjacency matrix A (numpy, rows and columns in the
graph's node order, symmetric if undirected); the term's arguments
follow A (a field named without quotes arrives as an array of its
values, node by node; keyword parameters with defaults become
options). Without change= each tie's effect is found by working out
stat with and without it, slow on big graphs; change(A, i, j, ...)
gives it directly: the change in the statistics when the tie i -> j
(both ways if undirected) is added to A, which lacks it. stat's
docstring is the term's help. Registering a name again replaces it.

**Arguments**

- `name`: the term's name, used in formulas
- `stat`: function(A, args...): the statistic(s) of A
- `change`: function(A, i, j, args...): the change from adding the tie i -> j (optional)

Example: registerTerm("mindegree", lambda A, k: (A.sum(1) >= k).sum())

### `relationalEvents(events, stats=None, covariates=None, controls=None, seed=0, ordinal=True, fixed=None, start=None, end=None, nodes=None, method='ml')`

Fits a relational event model (Butts 2008): why the next event (an
email, call or message) went from this sender to this receiver rather
than any other pair. Every ordered pair of nodes that takes part in
some event could have been next; each term below raises or lowers a
pair's chance, counted over the events strictly before. Prints and
returns coefficients, standard errors, z, p and exp(coef), the factor
by which one unit of the term multiplies a pair's rate; AIC, AICc and
BIC; and, using all pairs, each event's deviance residual and rank
(1: the model's likeliest pair) and how often the likeliest pair had
the right sender and receiver ("matched": per event, as relevent's
predicted.match; among pairs tied as likeliest, the first in the
graph's node order, sender then receiver, counts, as relevent).

**Arguments**

- `events`: an edge field of times (numbers or dates): the edges are the events, sender -> receiver; or a list of (sender, receiver, time); or a CSV file of sender,receiver,time rows
- `stats`: a term name or a list of them, from the table below (default: the first five)
- `covariates`: node fields: a numeric field adds "sender x" and "receiver x" terms, any other adds "same x" (1 when both ends share the value)
- `controls`: compare each event with this many pairs drawn at random instead of all n(n-1) (case-control sampling: the same coefficients with wider errors); default: all pairs, or sampling chosen for you on big data; ordinal fits only
- `seed`: random seed for the sampled pairs
- `ordinal`: true (the default) uses only the order of events; false also uses the waiting times between them (add the "intercept" term for the base rate)
- `fixed`: {term: coefficient} for terms held at a value instead of fitted
- `start`: with ordinal=false, when observation began (default: 0, or the first event when times are dates)
- `end`: with ordinal=false, when observation ended (default: the last event's time, and that event only ends observation, as relevent: it is not fitted)
- `nodes`: who could send or receive: "all" for every node of the graph, as R's rem.dyad(n=), or a list of nodes; default: those in some event
- `method`: "ml" (default) maximum likelihood; "bpm" the posterior mode under relevent's default prior (its fit.method="BPM": a t with location 0, scale 100 and 4 degrees of freedom on each coefficient), which keeps estimates finite when a term separates the events perfectly

Terms (i sends to j; counts are of the events before):

```
inertia       i has sent to j, log(1 + count)
reciprocity   j has sent to i, log(1 + count)
senderOut     i has sent, log(1 + count)
receiverIn    j has received, log(1 + count)
transitivity  how many k with i -> k -> j, log(1 + count)
PSAB-BA       the last event was j -> i: an answer (participation
              shifts after A -> B, X and Y others: PSAB-BY,
              PSAB-XA, PSAB-XB, PSAB-XY, PSAB-AY)
RRecSnd       1 / j's rank among those who sent to i, latest first
RSndSnd       1 / j's rank among those i sent to, latest first
NIDSnd        events i received / all events (NIDRec: j received;
              NODSnd, NODRec: sent; NTDegSnd, NTDegRec: both / 2)
FrPSndSnd     share of i's events sent to j
FrRecSnd      share of i's received events that came from j
              (these shares are 1/(n - 1) before there are any)
OTPSnd        sum over k of the smaller of count(i -> k) and
              count(k -> j) (ITPSnd: j -> k -> i; ISPSnd: k -> i
              and k -> j)
intercept     1 for every pair (the base rate; ordinal=false)
CovSnd(x)     node field x of i (CovRec(x): of j; CovInt(x): i's
              plus j's; CovEvent(w): edge field w of an i -> j edge)
FESnd         a term per sender but the first (FERec, FEInt)
```


Example: relationalEvents(time, stats=["CovInt(icr)", "PSAB-BA", "RRecSnd"])

### `reloadExtensions()`

reloadExtensions() loads every installed extension again: in the desktop
app it reads ~/.guess/extensions anew, so edits to the files there take effect.

### `remove(seq)`

Remove nodes and/or edges (a node takes its edges). Undo with add(...).
As in the original, a removed node's name still refers to it, so
add(name) or addNode(name) puts it back.

**Arguments**

- `seq`: a node, an edge, or a set or list of them

### `removeComplete(seq)`

Remove nodes and/or edges permanently (they cannot be re-added).

**Arguments**

- `seq`: a node, an edge, or a set or list of them

### `removeDensityMap()`

removeDensityMap() takes away the density map (densityMap()).

### `removeDisconnected()`

Remove (and return) nodes with no edges other than self loops.

### `removeEdge(e, b=None)`

Remove one edge, a set of edges, or the edges joining two nodes.

**Arguments**

- `e`: the edge to remove, a set of edges (edgeBetween(a, b)), or with b a node (or name)
- `b`: the other node: removes every edge joining e and b

Example: removeEdge("Alice", "Bob")

### `removeExtension(name, confirm=False)`

Offers to uninstall an extension (a link that does it). Its commands
go away and its code is deleted from this browser or folder.

**Arguments**

- `name`: the extension's name, as extensions() lists it
- `confirm`: true uninstalls it at once, without asking

Example: removeExtension("brokerage")

### `removeLeaves()`

Repeatedly remove nodes of total degree <= 1. Returns what was
removed: the nodes and their edges together.

### `removeMap()`

removeMap() removes the map drawn by geoLayout (the positions stay).

### `removeMessage(*messages)`

removeMessage(m) removes a message sent by sendMessage; it also
takes several, or a list: removeMessage(getMessages()),
removeMessage([m for m in getMessages() if m.start > 2]).

### `removeNode(node)`

Remove one node and its edges (undo with add(g.deleted) or undo()).
Its name still refers to it, so addNode(n) puts it back.

**Arguments**

- `node`: the node to remove

### `removeSelfLoops()`

Remove (and return) all edges whose endpoints are the same node.

### `renameNode(node, name)`

Give a node another name: the variable bob becomes robert, and a
label that was the name follows it. Refused when another node or a
command already has that name. Undo puts it back. In Edit mode, the
name field in Properties runs it.

**Arguments**

- `node`: the node to rename, or its current name
- `name`: its new name

Example: renameNode(bob, "robert")

### `report(filename=None, count=5)`

Writes a one-page summary of the graph: size, density, components,
degree distribution, path lengths, clustering, assortativity, the top
nodes by degree, betweenness and PageRank, and the communities if any
have been found (louvain_class, leiden_class, infomap_class). Returns
the Markdown.

**Arguments**

- `filename`: a .html file saves it as a web page (offered as a download in the browser), any other name as Markdown; default: printed
- `count`: how many top nodes to list for each measure

Example: report("summary.html")

### `resize(field, smallest=None, largest=None, transform=None, which=None)`

Size nodes (or edge widths, for an edge field) by a field, choosing
what suits it:

```
the scale      numbers in proportion to their value, with a sqrt or
               log transform when they are skewed (degree, pagerank);
               text, true/false and group ids evenly by rank
the sizes      from the layout: nodes between about a fifth and two
               thirds of the typical spacing between them, edges
               from 0.5 to a few units wide
```

Override any of it with the arguments.

**Arguments**

- `field`: the node or edge field to size by
- `smallest`: the smallest size (default: from the layout)
- `largest`: the largest size (default: from the layout)
- `transform`: "linear", "log", "sqrt" or "rank" (evenly spaced distinct values) (default: chosen from the values)
- `which`: "width" or "height" sizes only that side of the nodes (as degree >> width); default: both

Example: resize(degree, 5, 40)
Example: resize(pagerank, transform="log")

### `resizeRandom(field, smallest, largest)`

Give each distinct value of a field a random size (or edge width,
for an edge field).

**Arguments**

- `field`: the node or edge field whose values to size by
- `smallest`: the smallest size a value can get
- `largest`: the largest size a value can get

### `resolutionSweep(resolutions=None, runs=5, seed=0, chart=True, weight=None)`

Runs Louvain at a range of resolutions to show communities at every
scale, past modularity's resolution limit: for each, the number of
communities, the modularity (at resolution 1), the stability (mean NMI
between runs with different seeds; 1 = every run agrees) and the change
from the previous resolution (1 - NMI; 0 = the same communities).
Resolutions where stability is high and the change small are robust
scales; louvainClusters(resolution=r) then keeps one.

**Arguments**

- `resolutions`: a list of resolutions to try (default: 9 from 0.25 to 4, evenly spaced on a log scale)
- `runs`: Louvain runs at each resolution (default 5)
- `seed`: seed for the first run; later runs add 1, 2, ... (default 0)
- `chart`: true (default) also plots stability and communities against resolution
- `weight`: an edge field of tie strengths (default: unweighted, every edge 1)

### `reverseEdges(seq=None)`

Turns directed edges around (Pajek's Transpose). Fields are kept;
undirected edges stay as they are. Returns the new edges; undo() turns
them back.

**Arguments**

- `seq`: the edges to turn (default: every edge)

### `ricciLayout(iterations=10, length=50)`

Lays the graph out by Ricci flow (Ni et al. 2019): each round, every
edge's length changes by its Ollivier-Ricci curvature (see the ricci
field), so bridges between groups stretch and edges inside groups shrink;
then the lengths are laid out by stress. Communities come apart, joined
by long ties. The final lengths go in the edge field ricciflow (average
1), e.g. (ricciflow > 2).color = red marks the stretched bridges.
Direction and weights are ignored; it solves one small transport problem
per edge per round, so it suits graphs up to a few thousand edges.

**Arguments**

- `iterations`: how many rounds of flow (default 10)
- `length`: pixels per unit of length (default 50)

### `richClub(normalized=True, trials=5, seed=0, show=True)`

Asks whether the well-connected nodes are densely linked to each
other: for each degree k, the rich-club coefficient is the density of
the links among nodes with degree > k. Normalized, above 1 = a rich
club (hubs prefer each other, as in airline or scientific elites),
below 1 = hubs avoid each other. Prints a table and returns
{k: value}.

**Arguments**

- `normalized`: true divides each coefficient by the same coefficient in degree-preserving random networks
- `trials`: how many random networks to average over
- `seed`: random seed for the random networks
- `show`: false skips the table

Example: richClub()

### `robustness(orders=('random', 'degree'), trials=5, seed=0, show=True, target=0.5, edges=False, measure='largest', second=False)`

Asks how the network falls apart as nodes fail: for each way of removing
nodes it gives the share of nodes still in the largest connected piece
after removing each share of them, and plots the curves. The graph isn't
changed. Returns {order: [(removed share, largest-piece share), ...]}
and prints, for each order, the robustness R (the mean largest-piece
share over all removals, Schneider et al. 2011; 0.5 at best, lower is
more fragile) and the share removed at which the largest piece drops
below `target`. Many real networks shrug off random failures but break
quickly under attack.

**Arguments**

- `orders`: a list of ways to remove nodes (or one): "random" (failures), "degree", "betweenness" or "pagerank" (attacks, ranked once at the start), "adaptive" or "adaptive degree", "adaptive betweenness", "adaptive pagerank" (ranked again as nodes go), "ci", "corehd" (as in dismantle), or a node field (highest first). With edges=true: "random", "betweenness", "adaptive betweenness" (edge betweenness) or an edge field (default "random" and "degree")
- `trials`: how many random orders "random" averages over (default 5)
- `seed`: random seed
- `show`: true prints R for each order and draws the chart
- `target`: the largest-piece share whose crossing is reported (default 0.5, half)
- `edges`: true attacks links instead of nodes, against the share of links removed
- `measure`: what is charted: "largest" (the largest piece) or "efficiency" (global efficiency, mean 1/distance over pairs, as a share of its starting value, at 40 points)
- `second`: true also charts the second-largest piece, dashed: it peaks where the network breaks apart

### `roleClusters(count=4, seed=0, name='role_class')`

Groups nodes by the part they play in the graph's structure (GraphWave
signatures, as roleEmbed, grouped by k-means): hubs with hubs, bridges
with bridges, peripheral nodes with each other, wherever they are.
Unlike communities, a role's nodes need not be connected. Returns the
roles, largest first; colorize(role_class) shows them.
similarTo(v, method="role") ranks the nodes most like one node.

**Arguments**

- `count`: how many roles (default 4; at least 2, at most the number of nodes)
- `seed`: seed for k-means (default 0)
- `name`: node field to store each node's role in, 0 = the largest (default "role_class")

### `roleEmbed(dims=8, name='role')`

Gives every node coordinates that describe its position in the graph's
structure rather than where it is: nodes playing the same part (the hubs
of different clusters, bridges, leaves on the periphery) get close
coordinates even when they are far apart. GraphWave (Donnat et al.
2018): how heat placed on a node spreads over the graph, summarized and
reduced to principal components. embed() instead puts nodes that are
near each other close together. Up to 2000 nodes; direction and weights
are ignored. Returns the fields.

**Arguments**

- `dims`: how many coordinates (principal components) to keep (default 8)
- `name`: prefix for the fields: role0, role1, ... (default "role")

### `rolxRoles(count=None, iterations=3, seed=0, name='rolx')`

Finds structural roles that explain themselves (RolX, Henderson et al.
2012, as in SNAP): every node is described by ReFeX features (degree,
edges inside and leaving its ego network, and the totals and means of its
neighbors' features, recursively, dropping near-duplicates), and those
are split by non-negative matrix factorization into roles. Each node
belongs to every role in some share: its main role is in a field (0 =
the largest role) and its shares in <name>0, <name>1, ... (0..1, summing
to 1), so pieChart([rolx0, rolx1, rolx2]) draws them. Each role is
explained by the features where its members are well above or below the
graph's average, with a tag (hub, clique member, peripheral, bridge) when
clear. Returns the roles, largest first (.explain, .memberships,
.features); colorize(rolx). Unlike roleClusters (GraphWave, hard
clusters), roles are soft and described. Direction counts only for
in/out degree.

**Arguments**

- `count`: how many roles (default: picked from 2 to 8 by minimum description length)
- `iterations`: how many rounds of recursive neighbor features (default 3)
- `seed`: random seed for the factorization
- `name`: the node field for the main role, and the prefix of the share fields (default rolx)

### `sampleGraph(n=None, method='forestfire', seed=0, name=None, seeds=None, edges=None, waves=None, targets=None, flyback=0.15, tab=True, jump=None)`

Opens a sample of the current graph in a new tab (keeping fields,
positions and look; use() goes back) and shows how it compares with the
whole: nodes, edges, mean degree, clustering and components. With
tab=false it opens nothing and returns the sample's nodes and edges in
this graph as two sets (vs, es = sampleGraph(50, "nodes", tab=false)),
which is much faster for repeated samples.
Methods (Leskovec & Faloutsos 2006):

```
"forestfire"  burn outwards from a random node, following a geometric
              number of each reached node's links (mean 2.3, ignoring
              direction), restarting elsewhere when the fire dies; the
              sample keeps the edges among the burned nodes. Best at
              keeping degree and clustering shapes
"randomwalk"  walk from a random node, flying back to it with
              probability `flyback` a step (jumping to a new start if
              stuck); edges among the visited nodes
"metropolis"  the same walk, but a step from a node of degree k to
              one of degree k' is taken only with probability
              min(1, k / k'), so hubs aren't favored
"nodes"       n nodes chosen at random and the edges among them
              (sparser than the original)
"edges"       random edges and their ends, until about n nodes, or
              exactly `edges` edges (incident sampling: keeps only
              the chosen edges; favors hubs)
"induced"     the same random edges, then every edge among their
              ends (edge sampling with induction)
```

and the schemes of survey and measurement studies (Crane 2018, ch. 3):

```
"snowball"    from `seeds` random people, ask each for their contacts,
              then ask those, wave by wave, until about n nodes (or
              for `waves` waves); the last wave isn't asked, so ties
              among its members are missing
"ego"         random egos (until about n nodes, or `seeds` of them),
              each with their contacts and the ties among those (the
              ego networks a survey collects)
"star"        the same egos and contacts, but only the egos' own ties
              (labeled star sampling)
"traceroute"  shortest paths from `seeds` random sources to random
              targets (as traceroute maps the Internet), keeping only
              the edges on the paths, until about n nodes (or to each
              of `targets` targets); it makes even a random graph's
              degrees look heavy-tailed
```

Where the chance that a node or edge is sampled is known, it is
stored in the field `inclusion` of the sample's nodes and edges, for
Horvitz-Thompson estimates (sum 1 / inclusion over the sample):
"nodes"; "edges" and "induced" with edges= (nodes only for
"induced"); "star" and "ego" with seeds= (nodes only for "ego").

**Arguments**

- `n`: about how many nodes to sample
- `method`: one of the methods above
- `seed`: random seed (the same seed gives the same sample)
- `name`: name of the new tab (default: the graph's name + " sample")
- `seeds`: number of starting points for "snowball" and "traceroute" (default: 1 and 3), or of egos for "ego" and "star"
- `edges`: for "edges" and "induced": how many edges to draw (n is then not needed)
- `waves`: for "snowball": how many waves to ask (n is then not needed)
- `targets`: for "traceroute": how many targets, each reached from every source (n is then not needed)
- `flyback`: for "randomwalk" and "metropolis": the chance per step of going back to the start
- `tab`: false returns the sample instead of opening it in a tab
- `jump`: for "randomwalk" and "metropolis": after more than this many steps in a row that reach no new node and walk no new edge, jump to a random node (as the class notebooks' walks, with 10; default: only after 100 x n such steps, when it starts afresh)

Example: sampleGraph(100)

### `saom(formula, waves=None, seed=0, start=None, phase3=1000, engine='auto', missing=None, structural=None, group=None, net=None, bipartite=None, method='mom', mult=5, prior=10, random=None, composition=1, impute=None, changing=None, maxDegree=None)`

Fits a stochastic actor-oriented model to panel network data, as
RSiena's siena07: between waves, actors get chances to change one
tie at a time and pick the change (or none) that raises their
objective function, whose effects (reciprocity, transitivity,
popularity, homophily, ...) are estimated by the method of moments
(Robbins-Monro, three phases). Names inside the formula are RSiena's
effects (outdegree, recip, transTrip, cycle3, inPop, egoX(v), simX(v),
...); outside, write saom.recip. creation(...) and maintenance(...)
make an effect count only when a tie is made or kept, fix(effect,
value) holds one, rate(egoX(v)) lets actors' rates depend on v, and
a:b or a*b add interactions. Behaviour(z, linear + quad + avSim)
adds a behaviour z (an integer node field, read from each wave) that
co-evolves with the network: actors move it one step at a time, with
its own rate and effects (linear, quad, avSim, totSim, avAlt, indeg,
outdeg, effFrom(v), avXAlt(v), totXAlt(v)); egoX(z), altX(z) and
simX(z) on the network then follow z as it changes, so selection and
influence are estimated together (Steglich, Snijders & Pearson 2010).
Inside Behaviour, creation(...) and maintenance(...) count only steps
up (down), rate(egoX(v)), rate(outRate) and rate(inRate) set its rate,
and a:b interacts two of its effects. Several Behaviour(...) terms
co-evolve, each reading the others through effFrom, avXAlt and
totXAlt of their names. Prints the rate per
period, each effect's estimate, standard error and convergence
t-ratio, the overall maximum convergence ratio (above 0.25: not
converged; run again with start=) and the covariate means the effects
are centered on (fit.means). A one-line summary prints too, all that
shows when the fit is assigned (s = saom(...)). The rate is a parameter
(unconditional estimation, RSiena's cond=FALSE). rate(outRate) and
rate(inRate) let actors' rates follow their degrees. Real panels:
an actor missing from some waves (saved states without it, or
makeFromWaves node spells) joins or leaves (Huisman & Snijders
2003): no ties before joining, its ties kept as they were after
leaving, and while absent it neither acts nor gets ties; missing=
marks ties nobody reported and structural= ties that can't change.
Missing ties and behaviour values (None) are imputed and left out
of the moment equations, as RSiena does. Several groups (say,
classrooms) are fitted together with waves=[[...], [...]] or
group=field, as RSiena's sienaGroupCreate: each group gets its own
rate per period, every other effect is shared (saomMeta combines
separate fits instead). Network(w, effects) adds a network w
co-evolving with the first (an edge field of 0/1, or a value of the
edge field relation), with its own rate and effects, and
cross-network effects crprod, crprodRecip, crprodMutual,
outActIntn, inPopIntn, fromW, to and closure on either network,
and rate effects of its own (rate(...) inside Network(...)); with
three or more networks a cross effect names the one it reads,
crprod(advice), and net= names the first. bipartite=field fits a
two-mode network (people and activities): effects outdegree,
outAct(Sqrt), inPop(Sqrt), cycle4, egoX of the people and altX of
the activities; a Behaviour of the people takes linear, quad,
outdeg, effFrom, and avXAlt/totXAlt of an activities' field, and
egoX of it on the network. With Network(...) terms too, a network
whose ties join people to activities is two-mode and one whose
ties join people one-mode among them (fromW and outActIntn of the
two-mode one on it; to and outActIntn of it on the two-mode one).
method="ml" estimates by maximum likelihood instead (RSiena's
maxlike=TRUE; Snijders, Koskinen & Schweinberger 2010): it samples
chains of ministeps that lead from each wave to the next
(Metropolis-Hastings) and solves "expected score = 0"; standard
errors come from the observed information. Slower than the method
of moments; takes one network with a behaviour, missing and
structural values, absent actors, rate(egoX(v)) and groups, not yet
several networks or behaviours, two-mode networks, a continuous
behaviour, actors joining or leaving partway through a period,
rate(outRate) / rate(inRate) or test(). method="bayes" samples the posterior instead (Koskinen &
Snijders 2007; RSiena's sienaBayes): the same chains of ministeps
and the parameters in one Markov chain, normal priors on the
effects and flat ones on the rates; prints posterior means, s.d.
and 95% intervals (fit.draws holds the draws). Same models as
"ml". With groups, random=["recip", ...] lets those effects vary
by group (Koskinen, Caimo & Lomi 2015): each group's value is
normal around a mean (the estimate printed) with a between-group
covariance, under RSiena's manual's conjugate prior; the rates
always vary. The printout adds the between-group s.d.;
fit.random holds the draws of each group's values.
Behaviour(z, avAlt + indeg, continuous=true) makes z continuous
(Niezink & Snijders 2017): between the network's ministeps it
drifts as the SDE dz = tau (feedback z + intercept + effects) dt
+ sqrt(tau) dW, with a time scale tau per period ("scale z 1",
...); feedback and intercept are always in, and the effects are
avAlt, indeg, outdeg and effFrom(v).

**Arguments**

- `formula`: the effects joined by +, e.g. outdegree + recip + transTrip + simX(smoke); include outdegree; and Behaviour(z, linear + quad + ...) for a behaviour (continuous=true inside it for a continuous one)
- `waves`: saved states in time order (directed ties; an actor not in a state is absent then); default: the graph from makeFromWaves, whose node spells [a, b) make an actor present from a to b - 1 in waves from 0 (so [0.5, 3) joins halfway between the first two waves)
- `seed`: random seed
- `start`: an earlier fit of the same model: start from its estimates and derivatives (RSiena's prevAns)
- `phase3`: simulations in phase 3 (standard errors, t-ratios)
- `engine`: the simulator: "auto" (default) the compiled one when there is one here, else Python's; "python" always Python's; "kernel" the compiled one or an error
- `missing`: per wave, the actors whose ties out are missing (they didn't answer), or an n x n matrix (true: missing); None for a complete wave. Missing ties are imputed (wave 1: none, then the last observed value). With several networks it holds for all, or give a dict by network name ({"advice": [...]}); with groups, a list with one such entry per group (or None)
- `structural`: an n x n matrix in the waves' actor order, or one per wave, with RSiena's codes: 10 a tie that can't exist, 11 one that can't end (others free). With several networks it holds for all, or a dict by network name; with groups, one entry per group
- `group`: a node field: each of its values is a group of actors (ties between groups are left out), fitted together
- `net`: with Network(w, ...): the first network's name (a 0/1 edge field or a value of relation); default: the edges in no other network (needed with three or more)
- `bipartite`: a node field whose first value marks the actors of a two-mode network (the rest are its second mode); ties go from actors to the second mode, edges may be undirected; other networks among the actors are one-mode
- `method`: "mom" (default) the method of moments; "ml" maximum likelihood; "bayes" the posterior (phase3= draws kept)
- `mult`: with method="ml": Metropolis-Hastings proposals per draw of each period's chain, as a multiple of the ties that changed (RSiena's mult); raise it when the fit's note says the scores' autocorrelation is above 0.4
- `prior`: with method="bayes": the s.d. of the effects' normal prior (mean 0), or a dict {effect: s.d. or [mean, s.d.]} (others 10); for a random effect, the mean of its mean
- `random`: with method="bayes" and groups: the effects (keys, as printed) whose value varies by group
- `composition`: how joiners' and leavers' ties count, as RSiena's sienaCompositionChange option: 1 (default) 0 before joining and a leaver's last ties carried forward, both counted in the moments; 2 as 1, but a leaver's ties after leaving are missing; 3 every absent actor's ties are missing; 4 absent actors stay in the network, their ties structural zeros at the waves they're absent from
- `impute`: {field: other field}: a covariate's missing values (None) are simulated with the other field's values instead of the mean (RSiena's imputationValues); either way they stay out of the moment equations
- `changing`: node fields whose values change: each period reads the values of the wave it starts from (RSiena's varCovar; centered over those waves); others take each actor's first wave (coCovar)
- `maxDegree`: the most ties out an actor may have in the (first) network, as RSiena's MaxDegree: at that many, an actor can only drop ties (the waves must keep to it)

Example: s = saom(outdegree + recip + transTrip + cycle3, waves=["w1", "w2", "w3"])

```
saom(outdegree + recip + simX(drink) + Behaviour(drink, linear + quad + avSim), waves=["w1", "w2", "w3"])
saom(outdegree + recip + rate(outRate), waves=["w1", "w2", "w3"], missing=[None, ["Ann"], None])
saom(outdegree + recip + transTrip, waves=[["a1", "a2"], ["b1", "b2", "b3"]])
saom(outdegree + recip + crprod + Network(advice, outdegree + recip + crprod + to), waves=["w1", "w2", "w3"])
saom(outdegree + cycle4 + egoX(z) + Behaviour(z, linear + outdeg), waves=["w1", "w2", "w3"], bipartite=kind)
saom(outdegree + recip + transTrip, waves=["w1", "w2", "w3"], method="ml")
saom(outdegree + recip + transTrip, waves=["w1", "w2", "w3"], method="bayes", phase3=2000)
saom(outdegree + recip, waves=[["a1", "a2"], ["b1", "b2"], ["c1", "c2"]], method="bayes", random=["recip"])
saom(outdegree + recip + egoX(mood) + Behaviour(mood, avAlt, continuous=true), waves=["w1", "w2", "w3"])
saom(outdegree + recip + egoX(smoke) + altX(smoke) + simX(smoke), waves=["w1", "w2", "w3"], changing=["smoke"])
```

### `saomGOF(fit, stats=None, samples=1000, seed=0, chart=False, engine='auto', network=None, group=None, join=True, twoTailed=False)`

Checks a saom(...) fit, as RSiena's sienaGOF (Lospinoso &
Snijders 2019): it simulates every period from its observed wave
at the estimates and compares the networks reached with the
observed waves on statistics the model wasn't fitted to, summed
over the periods: the cumulative indegree and outdegree
distributions (actors with degree <= 0, ..., 8), geodesic
distances (ordered pairs at distance <= 1, ..., 5, and
unreachable), the triad census, and for a Behaviour model the
behaviour's cumulative distribution. Each row gives the observed
count, the simulated mean and middle 95% and a p-value; "joint p"
compares the whole distribution at once, by the Mahalanobis
distance of the observed statistics from the simulated ones
against the simulated networks' own distances: small p marks
where the model misses. Degree and behaviour rows link to the
actors they count (last wave). Two networks: the statistics are
of one of them (network=). A two-mode network: the actors'
outdegrees and the second mode's indegrees. Several groups: as
the RSiena manual advises, each group is checked on its own (rows
name the group) and each statistic's joint p-values are combined
over the groups by Fisher's method ("combined p") and the inverse
normal method (printed). As sienaGOF, ties missing at the start or
end of a period count as 0, and behaviour values missing then as
missing, in the observed and simulated networks alike; so do the
ties and values of actors absent at either end (joiners and
leavers). Returns the table.

**Arguments**

- `fit`: the result of saom(...)
- `stats`: which statistics: "indegree", "outdegree", "distance", "triads", "behaviour", or a list (default: all; two-mode: the degrees and behaviour)
- `samples`: how many simulated panels
- `seed`: random seed
- `chart`: true also draws the simulated values as boxes and the observed ones as a black line, a panel per statistic
- `engine`: "auto", "python" or "kernel", as saom's
- `network`: with two networks, the one to check (its name); default the first
- `group`: with several groups, check only this one (g1, g2, ... or the group field's value)
- `join`: true (default): statistics summed over the periods; false: each period on its own (rows get a period)
- `twoTailed`: true: the joint p counts simulated distances as far out on either side (sienaGOF's twoTailed)

Example: saomGOF(s, chart=true)

```
saomGOF(s, "indegree", join=false)
saomGOF(s2, network=advice)
```

### `saomInfluence(fit, behaviour=None, levels=None)`

The influence table of a saom(...) fit with a Behaviour, as
RSiena's influenceTable: how much an actor's behaviour objective
function gains from each value of its own behaviour (columns),
when all its alters have one value (rows: for avAlt and avSim, the
alters' average; totSim counts one alter). It sums the linear,
quad, avAlt, avSim and totSim effects. In each row,
the column with the highest value is where influence pulls an
actor whose alters are there. Returns a table: alter, then a
column per ego value.

**Arguments**

- `fit`: a saom(...) fit with a Behaviour
- `behaviour`: which Behaviour (its field name; default the first)
- `levels`: the values to tabulate (default: from the lowest observed value to the highest, in steps of 1)

Example: saomInfluence(fit)

### `saomMeta(fits, bound=10)`

Meta-analysis of separate saom(...) fits of the same model (say,
one per classroom), as RSiena's siena08 (Snijders & Baerveldt
2003): for each effect, the mean ("estimate") and standard
deviation ("sd") of its true value across the groups (maximum
likelihood, the values taken as normal) with 95% profile-likelihood
intervals ("lower", "upper", "sd lo", "sd hi"), the mean's standard
error ("se") and t test (N - 1 df, as siena08 prints), siena08's
IWLS estimates (iterated weighted least squares: "IWLS mean", its
s.e. and p, "IWLS sd"), T^2 (is
the effect 0 in every group?), Q (is it the same in every group?)
and Fisher's combinations of one-sided p-values (is it above 0, or
below 0, in at least one group?). Fits where an effect's standard
error is above bound, or where it was held fixed, are left out of
that effect's row. An effect held at its test value with
test(...) in every fit gets Fisher's combinations of the fits'
one-sided score-type tests instead ("p score right": does it
belong in the model, positive, in at least one group?). Returns
the table.

**Arguments**

- `fits`: a list of saom(...) fits with the same effects
- `bound`: the largest standard error a fit may have for an effect to count (siena08's bound, 10)

Example: saomMeta([fa, fb, fc])

### `saomPath(fit, period=1, seed=0, network=None, group=None)`

Plays one simulated path between two waves of a saom(...) fit,
change by change: the graph goes back to the period's first wave
(its layout stays put) and each tie made or dropped, and each
behaviour step, becomes one time step. showTime(k), or the
Timeline bar (time from ranges), shows the network after k
changes; with a Behaviour, nodes are coloured by it (viridis, low
to high) and recolour as it moves. Returns a table of the changes:
who changed what, with facts about that moment (the other actor
names them back, two-paths the tie closes, the two values of the
behaviour, which way the friends' mean lies); they describe the
step, they don't say which effect caused it. One run of the
fitted model, not the observed path (which no one saw).
loadState(wave) goes back. Two networks: network= picks the one
played (the other stays as it was); a two-mode network plays the
actors' ties to the second mode; several groups: group= picks one
(default the first).

**Arguments**

- `fit`: the result of saom(...) with waves=[...] (saved states)
- `period`: which period: 1 runs from the first wave to the second
- `seed`: random seed
- `network`: with two networks, the one to play (its name); default the first
- `group`: with several groups, the one to play (g1, g2, ... or the group field's value)

Example: saomPath(s, period=2) >> table

### `saomTest(fit, effects=None, time=False)`

Tests effects of a saom(...) fit. With effects, a Wald test
that they are 0, as RSiena's Wald.RSiena and Multipar.RSiena: a
row per effect (estimate / standard error, squared) and, for
several, a joint row (chi-squared with as many degrees of freedom,
from the fit's covariance of the estimates). Without, the
score-type tests of the effects written test(...) in the model,
which were held at 0 rather than estimated (Schweinberger 2012):
a small p says the model needs that effect, and "one-step" is a
rough guess at its value if it were freed (one Newton step from the
fit, as RSiena's one-step estimates; the fit's printout lists them
for every effect). With time=true, the
score-type test of time heterogeneity (Lospinoso et al. 2011,
RSiena's sienaTimeTest): whether each estimated effect differs in
the later periods from the first (a dummy per effect and period,
held at 0), from the fit's phase 3 without refitting; a small p
says the effect changed over time. Returns the table.

**Arguments**

- `fit`: the result of saom(...)
- `effects`: the effects to test: names as in the fit's table (transTrip + cycle3, or ["transTrip", "drink: avSim"]); default: the fit's test(...) effects
- `time`: true: the time heterogeneity test (needs 3 or more waves)

Example: saomTest(s, transTrip + cycle3)

```
saomTest(s, time=true)
```

### `saveRuns(runs, filename, bom=False)`

Writes simulation runs as a time-series table, one row per step
of each run: columns run, step and one per node (its name), the
table makeFromTimeSeries(filename, day="run", beep="step") reads to
guess the network back from the dynamics. Numbers are written as
they are, true/false as 1/0, spread's infected nodes as 1 (others
0) and other states (voter's "A", "B", ...) as their place in
sorted order, which it prints.

**Arguments**

- `runs`: a history (from voter, ising, degroot, simulateStates, schelling) or a spread result, or a list of them
- `filename`: the CSV file to write
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

Example: saveRuns([ising(0.3, seed=s, show=false) for s in range(10)], "spins.csv")

### `sbmClusters(count=None, degreeCorrected=True, restarts=5, seed=0, name='sbm_class')`

Divide the nodes into groups by fitting a stochastic block model by
maximum likelihood (Newman, Networks, section 14.4; Karrer and Newman
2011): the groups that make the observed edges most probable. Uses
Kernighan-Lin passes of single-node moves from random starts and
keeps the best. Returns the groups, with the fit's log-likelihood in
.loglik, each group's share of the nodes in .sizes and the density
of ties within and between groups in .pi (largest group first, as
makeBlockModel takes them). For the plain model (degreeCorrected=
false, the Bernoulli block model of R's blockmodels) the search ends
with variational EM (Daudin, Picard and Robin 2008), which also gives
each node's probability of belonging to each group in .memberships
({node: [p0, p1, ...]}), the largest of them in the node field
<name>_p, and the integrated classification likelihood in .icl
(higher is better when comparing counts). Edge direction and
self-loops are ignored (a pair tied both ways is one tie). Meant for
networks of up to a few hundred
nodes.

**Arguments**

- `count`: how many groups; None (the default) chooses the number too, by minimum description length (Peixoto 2017, the microcanonical model, in nats as graph-tool's state.entropy()): the fit plus the cost of describing the model, so more groups must earn their place. Peixoto's merge search (2014): from every node alone, merge groups and move nodes, halving the count while that helps, then home in; it prints the description length of each count tried (lower is better; plain and degree-corrected compare, and the result's .dl holds it)
- `degreeCorrected`: true allows hubs and small nodes in the same group; the plain model (false) tends to put hubs in one group and everyone else in another, as on the karate club
- `restarts`: how many random starts (with count=None, how many merge searches)
- `seed`: random seed
- `name`: the node field that gets each node's group (0 = largest)

### `sbmScore(field, degreeCorrected=True)`

Scores a given partition of the nodes as a stochastic block model,
without fitting one: compare the groups of a node field (a known
attribute, or a clustering) with each other or with sbmClusters' fit.
Returns {"groups", "dl", "loglik", "marginal"}: the number of groups;
Peixoto's description length in nats (graph-tool's
BlockState(g, b=...).entropy(); lower is better); the profile
log-likelihood (degree-corrected: Karrer and Newman's; plain: the
Bernoulli block model's, with each block density at its estimate
m_rs/n_rs), which always rises with more groups; and the plain
model's log marginal likelihood with a uniform prior on each block
density (the sum over group pairs of ln B(m_rs + 1, n_rs - m_rs + 1)),
which, like the description length, charges for extra groups. Edge
direction and self-loops are ignored (a pair tied both ways is one
tie), as in sbmClusters.

**Arguments**

- `field`: the node field holding each node's group
- `degreeCorrected`: as in sbmClusters: the model of dl and loglik

Example: sbmScore(dept, degreeCorrected=false)

### `scaleUp(filename=None, known=None, hidden=None, N=None, method='ratio', visibility=1.0, samples=1000, seed=None, id=None, name='netsize')`

Estimate hidden population sizes by the network scale-up method,
from answers to "how many X do you know?". Each row of the table is a
respondent and becomes a node with its answers as fields. Each
respondent gets their estimated number of acquaintances:
N * (their known answers) / (sum of known sizes). Returns a table:
one row per group, with 95% intervals from resampling respondents;
known groups are estimated from the others as a check, and
`overdispersion` near 1 means answers vary as much as chance allows,
well above 1 that the group is clustered.

**Arguments**

- `filename`: the survey table to read (default: use the current graph's nodes and fields)
- `known`: a dict from answer columns to the true size of those groups
- `hidden`: the answer column for a group of unknown size, or a list of them
- `N`: the size of the whole population
- `method`: "ratio" (Killworth's estimate: N * (its answers) / (all netsizes)) or "mean" (the average of each respondent's own ratio)
- `visibility`: share of a hidden group's members whose membership respondents know of, e.g. 0.7 (a number, or a dict per hidden group)
- `samples`: how many times to resample respondents for the intervals
- `seed`: random seed, for repeatable intervals
- `id`: the column holding respondents' names (default: the first column)
- `name`: node field for each respondent's estimated number of acquaintances

Example: scaleUp("cookbooks/data/scaleup-SIMULATED.csv", known={"michael": 4800, "nurses": 9500, "postal_workers": 2200}, hidden="injects_drugs", N=1000000, seed=1)

### `schelling(groups=2, empty=0.2, tolerance=0.5, steps=50, ignoreEmpty=False, seed=0, name='group', show=True)`

Schelling's segregation model on the network (cells are nodes,
neighbors are linked nodes; makeLattice([50, 50]) gives the classic
grid). Each node is empty (0) or holds an agent of a group (1, 2,
...). An agent is unhappy when the share of its neighbors in its own
group is below `tolerance`. At each step every unhappy agent, in a
random order, moves to a random empty node, as long as empty nodes
last. It stops when everyone is happy. Edge directions are ignored.
Stores the groups in a node field, charts the share of nodes in each
group at each step, prints the mean share of an agent's neighbors in
its own group and returns the history: h[t] is {node: group} after
t steps.

**Arguments**

- `groups`: how many groups to deal out at random, in equal numbers, or a node field or {node: group} of the starting groups (0 = empty)
- `empty`: the share of nodes left empty when groups is a number
- `tolerance`: the least share of like neighbors an agent accepts
- `steps`: the most steps to run
- `ignoreEmpty`: true counts only occupied neighbors in that share (an agent with none is happy); false counts empty ones too
- `seed`: random seed
- `name`: the node field for the groups
- `show`: false skips the summary line and the chart

Example: makeLattice([30, 30]); h = schelling(2, tolerance=0.5)

### `secondOrderCentrality(weight='weight', name='second_order')`

Rate nodes by how regularly a random walker
comes back to them (Kermarrec, Le Merrer, Sericola and Tredan 2011): each
node gets self-loops weighing (largest degree - its degree) so the walk
visits every node equally often in the long run, and the score is the
standard deviation of the time between visits. LOWER means MORE central:
a walker returns to a central node at steady intervals, to a peripheral
one in bursts. Computed exactly from the walk's fundamental matrix,
separately for each connected part (scores compare only within a part;
a lone node gets 0), up to MAX_DENSE nodes per part. Directions are
ignored. Returns the field.

**Arguments**

- `weight`: name of the edge field holding edge weights
- `name`: name of the node field to write

### `segregationIndex(field, name='ssi')`

Measures how far ties stay inside groups, three ways:

```
Freeman (1978)   one number for the network: 1 - (share of ties
                 across groups) / (the share expected if ties
                 ignored groups, given their sizes). 0: no
                 segregation, 1: no tie crosses, below 0: more
                 crossing than chance
Coleman (1958)   per group: how much more of its members' ties stay
                 inside than its size alone would give (the share
                 of other nodes in the group), scaled to -1..1
spectral         per node (Echenique and Fryer 2007): within each
                 group, a node is segregated when most of its ties
                 go to group members who are themselves
                 segregated; the leading eigenvalue of the
                 within-group tie matrix, rows divided by each
                 node's degree, shared over the component as its
                 eigenvector. Stored in a node field; 0 for
                 nodes without ties inside their group
```

Directed ties count from their sender; nodes without a value are left
out. Prints Freeman's index and returns a table per group: nodes,
within (share of ties inside), expected, coleman and ssi (the group's
mean spectral index).

**Arguments**

- `field`: the node field giving each node's group
- `name`: the node field for each node's spectral index

### `sendMessage(*path, at=0, duration=1, color=None, size=None)`

Sends a message (a small dot) from one node to another along the edge
between them, or along a shortest path if they aren't neighbors. The
page plays the messages, with a bar to pause, scrub, change speed or
loop; see also playMessages, pauseMessages, messageTime and
clearMessages. Returns the message (.start, .duration, .color, .size;
.end is when it arrives).

The route is given as plain arguments: two nodes (sendMessage(a, b)), an
edge (node1 to node2), several nodes or edges in order, or a path
(sendMessage(shortestPath(v1, v9))).

**Arguments**

- `at`: when it leaves, in seconds (default 0)
- `duration`: seconds per edge (default 1)
- `color`: the dot's color (default: from the theme)
- `size`: the dot's size (default: from the nodes)

Example: a broadcast, one hop a second:

```
for n in v1.getNeighbors(): sendMessage(v1, n)
```

### `setApiKey(key=None, provider=None, remember=False)`

Set the key for the language model GUESS uses to help write code.
The key stays in this page and is blanked out wherever the code is
shown or kept. On the dev server, a key in .env (ANTHROPIC_API_KEY,
OPENAI_API_KEY) is used without setting one.

**Arguments**

- `key`: the API key (default: open Edit → Settings to type it there instead)
- `provider`: switch provider too: "anthropic", "openai", "ollama", "lmstudio" or "custom"
- `remember`: true keeps the key in this browser, not just this page

Example: setApiKey("…")

### `setDirected(seq, directed=True)`

Makes edges directed, from their first node to their second, or
undirected. Fields are kept. Returns the new edges; undo() turns them
back. (toDirected and toUndirected change every edge, merging pairs.)

**Arguments**

- `seq`: the edges to change
- `directed`: true makes them directed; false undirected

### `setTimeLimit(seconds=0)`

Stop any console run that takes longer than a time limit, as if you
had pressed Stop. Layouts stop where they are and keep their
positions. Calls into compiled code (igraph, numpy, Graphviz) only
notice the stop when they return. For one command, use
`with timeLimit(10):` instead. This session only.

**Arguments**

- `seconds`: the limit in seconds; 0 removes it

Example: setTimeLimit(30)

### `settings()`

settings() opens Edit → Settings (the language model and other preferences).

### `sharedItemGroups(field=None, members=None, items=None, minMembers=3, minItems=2, name='shared_group')`

Find groups of member nodes that ALL link to the same items:
complete bipartite cores, such as three people sharing the same two
phones, or (on the web) pages that all link to the same few sites.
Only maximal groups are kept: adding a member or an item breaks them.
Returns a table, biggest first; pointing at a cell shows the group.
Apriori search (as SNAP's trawling): stops past 200,000 candidate
item sets, so very large cores need higher minimums.

**Arguments**

- `field`: a node field splitting nodes into kinds (default: a directed graph's sources are members of the nodes they point to, Kumar et al.'s trawling, and an undirected graph's nodes are members of their neighbors)
- `members`: the field value of the member nodes (default: the first value when there are two)
- `items`: the field value(s) of the item nodes (default: every other value)
- `minMembers`: the fewest members a group may have
- `minItems`: the fewest items they must all share
- `name`: the node field that gets each node's group (0 = the biggest, -1 = none; a node in several keeps the biggest); name_role gets "member" or "item"

Example: sharedItemGroups(kind, "person", ["phone", "address"])

### `shortcutNodes()`

Repeatedly replace degree-2 nodes by an edge between their neighbors.
If the neighbors are already joined the node just goes, which can
leave new leaves. Returns [removed, added]; removed holds the nodes
and their edges.

### `showChart(chart, title=None, inline=False)`

Show an Altair chart in the dock (a cell whose value is a chart does
this by itself). Hovering a mark highlights its nodes, clicking
selects them, right-click opens the element menu; interval selections
(brushes) select what they cover.

**Arguments**

- `chart`: an Altair chart
- `title`: the panel's title (default: the chart's own title, or one made from its fields)
- `inline`: true draws it in the console under the cell instead (as chart >> inline)

### `showGroupsAs(kind='node', groups=None, **options)`

Changes how collapsed groups are drawn. Other keyword arguments are
the representation's own options, e.g. by=dept for "pie".
groupRepresentations() lists the ways; groupRepresentation() adds your
own.

**Arguments**

- `kind`: "pie" (a pie of the members' values of a field, by=), "thumbnail" (a small drawing of the members and their links), "hull" (the shape around the members, where they were), "matrix" (an adjacency matrix, as matrixGroup), "node" (a plain node again), or any name added with groupRepresentation()
- `groups`: the collapsed group nodes to change (default: all of them, but matrices keep their matrix unless kind is "matrix")

Example: showGroupsAs("pie", by=dept)

### `showMotifs(size=3, trials=0, seed=0, directed=None, name=None, panel=False, side='right')`

Draw every connected pattern of a few nodes as a small graph in a
grid, in a new tab, each labeled with how often it occurs in the
network as an induced subgraph (igraph's RAND-ESU), and its name when
it has one. With trials, the patterns are colored by z-score: red far
more common than chance, blue far rarer. Patterns are in igraph's
isomorphism-class order, so grids of different networks line up. The
nodes of each pattern carry `motif` (its id), `count` and `z`. use()
goes back. Returns the rows, as motifCensus does, each with the
drawn pattern in "pattern": showMotifs(4) >> table lists them, and
pointing at a row highlights its pattern (clicking shows it).

**Arguments**

- `size`: nodes per pattern: 3 to 6 undirected, 3 or 4 directed
- `trials`: how many degree-keeping rewirings to compute z-scores against (as motifCensus does); 0 skips them
- `seed`: random seed for the rewirings
- `directed`: true or false draws directed or undirected patterns (default: follows the graph)
- `name`: name of the new tab (default: "<size>-node motifs of <graph>")
- `panel`: true shows the patterns in a gallery panel beside the network, which stays as it is, instead of a new tab
- `side`: for the panel: "right" or "bottom" (in a row under the network)

Example: showMotifs(4, trials=20)

### `showSource(obj, show=True)`

Show the Python code of a GUESS command, or the code that computes a
computed field, with the file and line it comes from, in a window with
a Copy button (to start your own version). A short wrapper is followed
into the helpers it calls. Many measures hand the work to igraph or
networkx when they can: the code shows where, and a note says which
library ran.

**Arguments**

- `obj`: a command, a computed field (pagerank, betweenness), or either's name
- `show`: false prints the code in the console instead of a window

Example: showSource(pagerank)

### `signedClusters(count=2, sign='sign', alpha=0.5, restarts=50, seed=0, name='signed_class')`

Divides a signed network into groups as balanced as possible (Doreian
and Mrvar 1996): it minimizes alpha x (negative ties inside groups) +
(1 - alpha) x (positive ties between groups), weighted by |sign|, by
moving nodes between groups from several random starts (single moves,
then Kernighan-Lin passes). 0 error: a perfectly balanced
(count-clusterable) network; each tie counts once (R's blockmodeling and
signnet report twice the error). structuralBalance() is
the two-camp test. Stores each node's group and returns the groups; the
error is printed and kept as .error.

**Arguments**

- `count`: how many groups
- `sign`: the edge field holding each tie's sign: positive for friendly ties, negative for hostile ones
- `alpha`: 0..1: the weight of negative ties inside groups against positive ties between them
- `restarts`: how many random starts to try (default 50)
- `seed`: random seed, for repeatable results
- `name`: the node field for each node's group

### `signedTriads(sign='sign', trials=0, seed=0, test='auto')`

Count the triangles of a signed network by their signs and say which
are more or less common than chance (Leskovec, Huttenlocher &
Kleinberg 2010). Pointing at a count shows the edges.

**Arguments**

- `sign`: the edge field of signs: +1/-1 or "+"/"-"
- `trials`: for test="balance", shuffle the signs this many times instead of using the formula (0: the formula)
- `seed`: random seed for the shuffles
- `test`: "balance", "status" or "auto" (status for directed graphs, balance otherwise); see below

test="balance" counts +++, ++-, +-- and --- triangles and compares
each with the count expected if the same share of positive edges were
placed at random: surprise is that difference in standard deviations
(above 2 or below -2 is unlikely by chance). Balance theory ("the
enemy of my enemy is my friend") predicts +++ and +-- above chance,
++- and --- below.
test="status" looks at each link A -> B in the context of every X
linked to both (16 kinds of context: direction and sign of A-X and
X-B). Status theory reads A +> X as "X is above A" and A -> X
negative as "X is below A"; it predicts the sign of A -> B against
A's usual share of positive links (generative surprise) and B's usual
share of positive links received (receptive surprise). Each row says
whether balance and status got that context right.

### `significanceClusters(runs=3, initial=None, seed=0, name='significance_class')`

Finds communities that maximize significance (Traag, Krings & Van Dooren
2013): for each community, how unlikely its density is in a random graph
as dense as the whole one, summed. Unlike modularity it has no resolution
limit, so small dense groups are kept apart in big networks, and it tends
to find more, smaller communities. Edge weights are ignored. It refines
modularity's answer and some runs from single nodes, and keeps the best.

**Arguments**

- `runs`: how many runs from single nodes
- `initial`: node field holding a partition to refine too, e.g. leiden_class (default: none)
- `seed`: random seed
- `name`: node field to store each node's community in

Example: significanceClusters(initial=louvain_class)

### `simRank(node=None, count=10, decay=0.8, iterations=10, name='simrank')`

Scores how alike nodes are by SimRank (Jeh and Widom 2002): two nodes
are alike when their neighbours are alike, so two papers cited by
similar papers match even if no paper cites both. A node is 1 alike with
itself. Directed edges use in-neighbours (who points at the node, e.g.
who cites a paper); undirected edges use all neighbours. Up to 5000
nodes (it keeps every pair's score).

**Arguments**

- `node`: the node to compare every other node with; stores each node's score against it (0 for the node itself) and returns the most alike nodes. Default: return the most alike pairs instead
- `count`: how many rows the table shows (default 10)
- `decay`: how much each step away multiplies the score by (default 0.8)
- `iterations`: how many times to repeat the update (default 10: the scores are then within decay^11, about 0.09 at 0.8, of their limit, and the order settles sooner)
- `name`: node field for the scores, when node is given (default "simrank")

### `simulateAutologistic(fit, runs=1, sweeps=None, seed=0)`

Draw 0/1 node values from a fitted autologistic model by Gibbs
sampling, in which each sweep redraws every node given its
neighbours. When eta >= 0 (alike neighbours) each draw is exact, by
coupling from the past (Propp and Wilson 1996), as R's
ngspatial::rautologistic draws; when eta < 0 each run starts from
independent draws and keeps the state after 1000 sweeps. Uses the graph's current ties and the fit's
predictor fields, over the nodes the fit used. Returns a list with one {node: 0 or 1} per run; put
one in a field with setField(draw, "sim").

**Arguments**

- `fit`: the result of autologistic
- `runs`: how many draws
- `sweeps`: Gibbs sweeps per draw instead of exact draws (the default for eta < 0 is 1000)
- `seed`: random seed

Example: sims = simulateAutologistic(autologistic(ICSC), runs=100)

### `simulateEGP(formula, coef=None, time=None, events=None, process=None, rate=1, duration=None, checkpoints=1, logSpaced=False, runs=1, monitor=None, save=True, ranges=False, seed=0, bipartite=None)`

Runs an ERGM generating process from the graph (Butts 2023, as
ergmgp's simEGP and simEGPTraj): in continuous time, one tie forms
or dissolves at a time, each pair of nodes at a rate set by the
model, and in the long run the networks are the model's ERGM. Each
checkpoint is saved as a state (sim1, sim2, ...); the graph stays as
it is. Returns a table with a row per checkpoint (and the start):
the time, the toggles so far, the model's statistics and the
monitor terms. Stop by time= for equilibrium draws: stopping after a
number of events biases the last network.

**Arguments**

- `formula`: the model's terms, or an ergm(...) fit; Form(...) + Persist(...) (or Diss(...)) makes a continuum STERGM (CSTERGM): ties form at rate exp(the Form potential gained) and end at rate exp(minus the Persist potential lost); Diss(edges) alone is a constant dissolution rate (CDCSTERGM), Form(edges) alone a constant formation rate (CFCSTERGM)
- `coef`: the coefficients, one per statistic (a list, or {"edges": -2, ...}); a fit has its own
- `time`: how long to run (the process's time units)
- `events`: or how many toggles to run
- `process`: how a toggle's rate follows the potential q (coefficients x statistics) it gains, d:

  ```
  "LERGM"   1 / (1 + exp(-d)) (default)
  "CRSAOM"  exp(q after the toggle)
  "CI"      min(1, exp(d))
  "DS"      exp(-q before) / the number of dyads
  "CTERGM"  exp(d); its equilibrium is the ERGM
            with twice the coefficients
  ```
- `rate`: multiplies every rate (the time scale)
- `duration`: the mean time a tie lasts: ties end at rate 1 / duration and form at that rate times exp(d), so the equilibrium is the formula's ERGM (a CDCSTERGM from an ERGM)
- `checkpoints`: how many checkpoints, evenly spaced up to time= (or events=); the last is the end
- `logSpaced`: true spaces the checkpoints in log time: the k-th of K at (T + 1)^(k / K) - 1
- `runs`: how many independent runs from the graph, each a block of rows (column run); save and ranges keep the first
- `monitor`: more terms to count at each checkpoint, e.g. triangle + kstar(2)
- `save`: true saves checkpoint k as state simk; a name saves it as that name and k; false saves none
- `ranges`: true writes the first run's history on the graph as ranges (spells [onset, terminus), real-valued times; the start network's ties begin at 0); it replaces the graph's ranges, so spellDurations, makeSnapshots, temporalReach, plotSpells and showTime read the history
- `seed`: random seed
- `bipartite`: for a two-mode network, the node field saying which side each node is on (as in ergm): only ties between the sides form, and two-mode terms (b1star, gwb1degree, ...) can be used

Example: simulateEGP(edges + esp(0), coef=[-2, 0.5], time=100, checkpoints=10, ranges=true)

### `simulateERGM(fit, seed=0, coef=None, count=1, save=None, popsize=None, response=None, reference=None, monitor=None, constraints=None, engine='auto')`

Replaces the graph's edges with a network drawn from the fitted
model, keeping the nodes and their positions, so you can see what the
model thinks networks like this look like; undo() brings the real
edges back. The fit's constraints hold (fixed degrees stay fixed). For a tergm(...) fit it draws the next step from the
current graph: ties form and persist by the fitted models. For a
valued fit (response=) the simulated values go in that edge field;
dyads drawn as 0 have no edge. With count= above 1 (or save=) it
draws several networks instead, leaves the graph as it is and returns
a table of each one's model statistics.

**Arguments**

- `fit`: the result of ergm(...) or tergm(...), or a model formula with coef=
- `seed`: random seed for the simulation
- `coef`: the coefficients of a formula given as fit, one per statistic (a list, or {"edges": -2, ...})
- `count`: how many networks to draw (ergm fits): above 1, a table of their statistics instead of replacing the graph
- `save`: true saves draw k as state simk (a name instead of sim: that name and k)
- `popsize`: for an ergmEgo fit, the size of the population to draw (default its pseudo-population's); such a fit always returns the table of statistics
- `response`: with a formula and coef=, an edge field of counts: a valued model, as ergm(..., response=); the draws' values go in that field
- `reference`: with response=, the reference measure, as in ergm ("Poisson" by default, "Binomial(3)", ...)
- `monitor`: more terms to count on each draw, columns after the model's (valued terms for a valued model, e.g. transitiveweights); gives the table as count= does
- `constraints`: more constraints on the draws, as in ergm(..., constraints=), on top of the fit's: "edges" keeps the graph's tie count, "degrees" every degree (binary ergm fits)
- `engine`: the MCMC sampler, as in ergm: "auto", "python" or "kernel"

Example: simulateERGM(edges + triangle, coef=[-2, 0.3])
Example: simulateERGM("sum + nonzero", coef=[0.3, -1], response="nominations", count=1000, monitor="transitiveweights")

### `simulateEvents(model, events=None, coef=None, prefix=None, nodes=None, until=None, seed=None)`

Simulates a relational event sequence from a relationalEvents fit,
or from terms with coefficients you choose (a model without data).
Each step draws the next pair with chance proportional to exp(b . x),
the statistics counted over every event so far, after a waiting time
with rate the sum of exp(b . x) (after an ordinal fit only the order
means much). Node and edge covariates are read from the graph's
fields now, so change a field to simulate an intervention. Returns
the events as (sender, receiver, time), prefix included.

**Arguments**

- `model`: a relationalEvents result, or a term or list of terms as relationalEvents' stats= takes them
- `events`: how many new events to draw (default: as many as the fitted data had)
- `coef`: coefficients: {term: value} replacing some of the fit's (unnamed terms of a list are 0), or a list in the terms' order
- `prefix`: observed events (as relationalEvents takes them) to continue: kept as they are, new events follow
- `nodes`: the nodes taking part (nodes or names); default: the fit's, else every node in the graph
- `until`: stop at this time instead of after `events` events
- `seed`: random seed

Example: simulateEvents(fit, coef={"PSAB-BA": 0}, seed=1)

### `simulateSAOM(fit, seed=0, save=None, engine='auto')`

Simulates the changes between waves from a saom(...) fit: each
period starts from its observed wave and runs the fitted ministeps,
and the network it reaches is saved as a state (save + the wave's
number: sim2, sim3, ...) for loadState, morph or ergmStats. The
graph stays as it is; a Behaviour's field gets its simulated values
in the saved states too. Prints, per period, how many ties (and
behaviour steps) changed in the data and in the simulation. Two
networks: both are saved (each tie marked as its network's, by its
edge field or relation); a two-mode network: ties from the actors to
the second mode. Groups from group=field share the saved states;
groups given as lists of waves get their own (save_g1_2, ...).

**Arguments**

- `fit`: the result of saom(...)
- `seed`: random seed
- `save`: the start of the saved states' names (default "sim")
- `engine`: "auto", "python" or "kernel", as saom's

Example: simulateSAOM(s, save="sim")

### `simulateStates(start, rule, stop=None, steps=100, sync=True, seed=0, name='state', show=True)`

Runs any discrete-state dynamics on the network, as the course's
Simulation class: every node holds a state (in the node field
`name`), and at each step `rule` gives a node's next state from its
own and its neighbors'. Returns the history (h[t] is {node: state}
after t steps, h.steps, h.stopped, h.counts(t)) and charts the share
of nodes in each state at each step.

```
def rule(n, around):                     # SIS
    if n.state == "I":
        return "S" if random.random() < 0.1 else None
    if any(s == "I" and random.random() < 0.1 for s in around):
        return "I"
Node.start = "S"; v1.start = "I"
h = simulateStates(start, rule, steps=50)
```

**Arguments**

- `start`: the starting states: a node field or {node: state}; every node needs one
- `rule`: a function of a node, rule(n), or of a node and the list of its neighbors' states, rule(n, around), that returns the node's next state (None keeps it). It reads states from the field `name` (n.state); edge directions are ignored. It may use random, which seed= seeds
- `stop`: a function of {node: state} that returns true to stop early, checked before each step, e.g. lambda s: len(set(s.values())) == 1
- `steps`: the most steps to run
- `sync`: true computes every node's next state from the last step before changing any; false updates them one at a time in a random order, each seeing the changes made before it
- `seed`: seeds Python's random (None leaves it alone)
- `name`: the node field that holds the states
- `show`: false skips the summary line and the chart

Example: simulateStates(start, rule, stop=lambda s: len(set(s.values())) == 1)

### `simulateTERGM(fit, steps=10, coef=None, monitor=None, save=True, seed=0, ranges=False)`

Runs a temporal ERGM forward from the graph, one step at a time:
each step draws the next network from the one before by the model's
operators (Form, Persist, Diss, Cross, Change; see tergm). Each step
is saved as a state (sim1, sim2, ...) for loadState, morph and
stateGallery; the graph itself stays as it is. Returns a table with a
row per step: the model's statistics for that step's transition, then
the monitor terms counted on the step's network.

**Arguments**

- `fit`: the result of tergm(...), or a tergm formula with coef=, e.g. Form(edges + mutual) + Persist(edges)
- `steps`: how many steps to simulate
- `coef`: the coefficients of a formula given as fit, one per statistic (a list, or {"Form~edges": -3, ...})
- `monitor`: terms to count on each step's network, e.g. edges + mutual (an operator counts across the step: Form(edges))
- `save`: true saves step k as state simk; a name saves it as that name and k; false saves none
- `seed`: random seed for the simulation
- `ranges`: true also writes the history on the graph as ranges (spells, as tergm's networkDynamic output): the start network is time 0 and step k the spell [k, k + 1); each tie gets an edge (new ties a new one) whose range says when it was on, edges never on get an empty range, and every node the range 0 to steps + 1. It replaces the graph's ranges; then spellDurations, makeSnapshots, temporalReach and plotSpells read the history

Example: simulateTERGM(Form(edges) + Persist(edges), coef=[-2.5, 0.7], steps=100, monitor=edges)

### `situationAwareness(interaction=None, proximity=None, similarity=None, alpha=1.0, beta=1.0, delta=1.0, gamma=1.0, mu=1.0, agent='agent', name='awareness')`

ORA's shared situation awareness (Graham 2005): for each pair of agents

```
SSA(i,j) = alpha e(i)e(j) + beta P(i,j) + delta S(i,j)/(gamma d(i,j)) + mu [i and j both ways linked]
```

e eigenvector centrality and d distance in the interaction network, P
and S the proximity and similarity ties. Each agent's row sum / the
largest goes into a node field; returns {"network": mean awareness,
"dyad": matrix, "agents": nodes}. ORA does not publish default
weights: they are 1.

**Arguments**

- `interaction`: the relation value of the agent ties that make the interaction network (default: every agent tie)
- `proximity`: the relation value of proximity ties (default: none)
- `similarity`: the relation value of similarity ties (default: none)
- `alpha`: weight of the eigenvector term
- `beta`: weight of the proximity term
- `delta`: weight of the similarity term
- `gamma`: divisor on distance in the similarity term
- `mu`: weight of the mutual-tie term
- `agent`: the class name of agents (the value of the meta-network's class field)
- `name`: the node field for each agent's awareness

### `skitter(field)`

Place nodes around a circle ordered by a field; nodes with more
outgoing edges sit nearer the middle.

**Arguments**

- `field`: the node field to order by (a field or its name)

### `smallWorld(trials=10, seed=0)`

Compares the network with random ones of the same degrees
(degree-preserving rewiring): its clustering C and characteristic path
length L against theirs, and the small-world index sigma = (C/C_random)
/ (L/L_random) (Humphries and Gurney 2008); above 1, and clearly so,
means clustered like a lattice yet as short as a random graph.
Unweighted; L is measured within the largest connected piece. Returns
{"C", "L", "C_random", "L_random", "sigma"}.

**Arguments**

- `trials`: how many random networks to average over (default 10)
- `seed`: random seed

### `snapGroups(by=None, k=10, name='snap_class', show=True)`

Groups nodes by a field and then by how they connect (k-SNAP, Tian et
al. 2008): it starts from the groups of `by` and repeatedly splits the
group whose members disagree most about linking to some other group,
into those with a tie there and those without, until there are k
groups or every member of a group links to the same groups. Returns
the field; collapseBy(snap_class) then draws the summary. Direction
is ignored.

**Arguments**

- `by`: a node field or a list of them to start from (default: one group of every node)
- `k`: the most groups to end with (at least as many as `by` gives)
- `name`: the node field that gets each node's group number
- `show`: false skips printing each group with its values and the groups it links to

Example: snapGroups(dept, 10)

### `socialRelations(weight=None, edges=None, covariates=None)`

Fits Kenny's social relations model: every directed value y_ij = mean +
sender effect of i + receiver effect of j + a relationship part. It says
how much of the variation comes from who is sending (some people name many
others), who is receiving (some are named by many) and the particular
pair. Sender and receiver effects are stored in srm_sender and
srm_receiver. Prints the variance of each part and its share of the total,
the generalized reciprocity correlation (do people who send much also
receive much?) and the dyadic reciprocity correlation (beyond that, is a
pair's i->j value matched by j->i?).

An absent edge always counts as 0, never as missing. An undirected edge
counts in both directions. Estimates are the ANOVA ones of Warner, Kenny
and Stoto (1979) for a single group; a variance estimate can come out
negative, which means "about zero".

**Arguments**

- `weight`: edge field whose value is used, parallel edges adding up (default: 1 if there is an edge i->j, 0 if not)
- `edges`: use only these edges, e.g. (relation == "advice"); every node still takes part (default: all edges)
- `covariates`: node fields, e.g. [age, dept], to regress the values on first, decomposing what is left: a number gives a sender term, a receiver term and the absolute difference; text gives "same value" (default: none)

Example: r = socialRelations(edges=(relation == "advice"))

### `sortBy(*d, descending=False)`

Sort elements by a field, smallest first: sortBy(field) sorts all
nodes (or edges, for an edge field); sortBy(seq, field) sorts seq.

**Arguments**

- `descending`: true sorts largest first

Example: sortBy(degree, descending=true)

### `spectralBisection(weight=None, name='fiedler')`

Splits the graph in two by the signs of the Fiedler vector (the
eigenvector of the Laplacian's second smallest eigenvalue; Fiedler
1973): stores each node's entry in a node field and returns the two
sides, negative first. Visible nodes only; direction ignored. On a
graph in several pieces the split follows the pieces.

**Arguments**

- `weight`: an edge field used as the Laplacian's weights; default: 1 per linked pair
- `name`: the node field for the Fiedler vector

Example: spectralBisection(weight) then colorize(fiedler)

### `spectralClusters(count, weight=None, seed=0, name='spectral_class')`

Splits the graph into count clusters by spectral clustering (Ng,
Jordan and Weiss 2002): the eigenvectors of the count smallest
eigenvalues of the normalized Laplacian place each node, each node's
row is scaled to length 1, and k-means groups the rows (best of 10
starts). Visible nodes only; direction ignored. Returns the clusters.

**Arguments**

- `count`: how many clusters
- `weight`: an edge field used as the weights; default: unweighted
- `seed`: seed for k-means
- `name`: node field for the cluster, 0 = largest

Example: spectralClusters(3)

### `spectralLayout()`

spectralLayout() places the nodes by the eigenvectors of the
normalized Laplacian with the smallest non-zero eigenvalues (Hall 1970;
Pajek's Layout/EigenValues): connected nodes land close and clusters
separate, with no randomness. Each component is laid out on its own,
then they are packed (binPackLayout). Components up to 1,500 nodes get
exact eigenvectors; bigger ones Koren's power iteration (2003), which
works from the edges alone.

### `spectrum(matrix='laplacian', weight=None, vectors=False, k=None)`

Returns the eigenvalues of a matrix of the graph (visible nodes and
edges). Direction is ignored (edges count once each way).
The Laplacian has as many zero eigenvalues as the network has
components; the second smallest is the algebraic connectivity.

**Arguments**

- `matrix`: "laplacian" (default; L = D - A, smallest first), "adjacency" (A, largest first), "normalized" (the normalized Laplacian I - D^-1/2 A D^-1/2, smallest first), "randomwalk" (P = D^-1 A, largest first; an isolated node's row is 0), "lazy" ((I + P)/2, largest first: 1 minus its second value is the spectral gap that sets how fast a walk mixes) or "bethe" (the Bethe Hessian (r^2 - 1)I - rA + D, r = sqrt(<d^2>/<d> - 1), smallest first: its negative values count the communities, Saade et al. 2014)
- `weight`: an edge field used as the entries of A (R's laplacian_matrix of a weighted graph); default: 1 per linked pair. With negative weights (a sign field) D sums their absolute values: the signed Laplacian, whose smallest eigenvalue is 0 exactly when the network is balanced
- `vectors`: true returns (values, vectors): vectors[i] is the eigenvector of values[i] as {node: value}
- `k`: only the first k values (smallest, or largest for "adjacency", "randomwalk" and "lazy"); past 500 nodes a Lanczos solver finds them without the full matrix, so large graphs take seconds instead of minutes

Example: vals, vecs = spectrum(weight=weight, vectors=true)

### `spread(seeds, model='SIR', beta=0.3, gamma=0.1, threshold=0.5, steps=100, seed=0, show=True, immune=None, weight=None, waning=0.05, sigma=0.5, duration=None, continuous=False, exposure='share', ranges=False)`

Simulates something spreading from the seed nodes, one step at a
time. Directed edges are followed in their direction, except by
"threshold": there a -> b means a names b, so b exposes a (as
netdiffuseR). Stores
`infected_at` (the step a node was reached; -1 = never), `state`
(S, E, I, R or V at the end), `infected_steps` (steps spent
infected, e.g. for SIS prevalence by degree) and `infected_by` (the
name of the node that first passed it on; "" for seeds and the
threshold model), plots how many are in each state at each step, and
returns those counts; in steps (not continuous=true) their .infected
lists the set of infected (active) nodes at each step, which
saveRuns writes as a time-series table. outbreaks() repeats it
many times.

**Arguments**

- `seeds`: the node or nodes it starts from
- `model`: "SI", "SIR", "SIS", "SIRS", "SEIR", "cascade" or "threshold" (see the table below)
- `beta`: the chance per step that an infected node infects each susceptible neighbor (per unit of weight with weight=)
- `gamma`: the chance per step that an infected node recovers (SIR, SIS, SIRS, SEIR)
- `threshold`: for "threshold": the fraction of a node's neighbors that must be active before it becomes active, or a node field holding each node's own fraction
- `steps`: the most steps to run (it stops early once nothing more can change)
- `seed`: random seed: the same seed gives the same outbreak; use another number (or None) for a different one
- `show`: false skips the summary line and the chart
- `immune`: nodes that can't be infected (vaccinated, say: state V)
- `weight`: an edge field that makes long contacts riskier: an edge of weight w transmits with chance 1 - (1 - beta)**w per step (default: every edge has chance beta)
- `waning`: for "SIRS": the chance per step that a recovered node becomes susceptible again
- `sigma`: for "SEIR": the chance per step that an exposed node becomes infectious
- `duration`: every infection lasts exactly this many steps instead of recovering with chance gamma; SIR is then exactly bond percolation with transmissibility T = 1 - (1 - beta)**k for duration k (default: recover with chance gamma)
- `continuous`: true runs in continuous time (Gillespie's method, as igraph's sir): beta, gamma, sigma and waning are rates per unit of time, steps is the latest time, and infected_at and infected_steps hold times. For SI, SIR, SIS, SIRS and SEIR, without duration=
- `exposure`: for "threshold": "share" (default: threshold is a fraction of neighbors) or "count" (threshold is a number of active neighbors, as netdiffuseR's exposure(normalized=FALSE))
- `ranges`: true: the edges' ranges (spells [onset, terminus), as simulateTERGM(ranges=true) or makeFromSpells write them) say when each contact happens: step t passes it only along edges on at time t, an epidemic on a changing network (EpiModel's netsim; an act rate a per step is beta = 1 - (1 - p)**a for a chance p per act). Edges without ranges are always on. Not for "threshold" or continuous=true

Models:

```
"SI"         each step, every infected node infects each susceptible
             neighbor with probability beta
"SIR"        the same, and each infected node recovers (and can't be
             infected again) with probability gamma
"SIS"        the same, but recovered nodes can be infected again (no
             immunity): the infection can settle at an endemic level
"SIRS"       SIR, but immunity wanes: each recovered node becomes
             susceptible again with probability `waning` per step
"SEIR"       SIR with a latent stage: newly infected nodes are Exposed
             and become infectious with probability `sigma` per step
"cascade"    independent cascade: a newly active node gets one chance
             (probability beta) to activate each neighbor
"threshold"  a node becomes active when at least `threshold` of its
             neighbors are (complex contagion: ideas, adoption);
             on directed edges, of the nodes it points to
```


Replay it with showTime(t, infected_at), or watch it pass from node to
node:

```
for n in infected_by != "":
    sendMessage(g.getNodeByName(n.infected_by), n, at=n.infected_at - 1)
```


Example: spread([v1, v2], model="SIR")

### `stableMatching(field, prefer='weight', preferBack=None, proposers=None, highest=True)`

Pairs the two sides so that no two nodes would both rather be with each
other than with their partners (Gale and Shapley 1962; the stable marriage
problem). Each node ranks its partners in the network by an edge field.
The result is the best stable matching for the proposing side. Returns the
matched edges.

**Arguments**

- `field`: node field with two values saying which side each node is on, e.g. kind
- `prefer`: edge field each node ranks its partners by
- `preferBack`: edge field the other side ranks by (default: prefer)
- `proposers`: the value of field whose side proposes (default: the field's first value)
- `highest`: true: higher values are preferred; false: lower first (for ranks)

Example: stableMatching(kind)

### `State(**values)`

State(t=0, timer=None): values that functions (button handlers, timer
steps) share and change, read and set as attributes: sim.t += 1. Any
attribute can be added later (sim.best = v1).

### `stateGallery(states=None, captions=None, title='Saved states', side='bottom', columns=None, images=False, pictures=False, changes=True)`

Show the saved states as a film strip: a small drawing of each, as
saved (positions, colors), in one long row under the graph. Pointing at
a node in a frame picks out the same node in every frame and in the
graph, so you can follow it through time; clicking a frame morphs to
that state.

**Arguments**

- `states`: the names of the states to show (default: all saved states, in the order saved)
- `captions`: a line under each frame: a list, or {state: text}
- `title`: the gallery's title
- `side`: "bottom" (one long row under the graph) or "right" (a grid down the right)
- `columns`: frames per row in the grid (columns=1: one per row; default: fitted to the space)
- `images`: true draws the frames as pictures (lighter for big graphs, but nodes in them can't be pointed at)
- `pictures`: true opens the older gallery of full-size pictures drawn by the display itself (what bestLayout(gallery=true) shows)
- `changes`: true marks in each frame what is new since the frame before (ringed in green) and leaves faint red ghosts where nodes left; the caption counts them (+5 −2 nodes)

### `stationaryDistribution(name='stationary')`

The share of its time a long random walk spends at each node: its
degree over twice the number of edges (k / 2M), the same from any
start on a connected graph. Directions are ignored, so on a directed
graph pagerank is the walk that follows them; self-loops are left
out. Returns the field.

**Arguments**

- `name`: node field the shares are stored in

Example: stationaryDistribution()

### `statsOverTime(time=None, steps=10, measures=('nodes', 'edges', 'density', 'giant', 'diameter', 'clustering'), states=None, show=True)`

Measure the graph as it grows: at several times from the first to
the last, take everything up to then and measure it. Plots the
measures and, when nodes and edges are both measured, prints the
densification exponent a in edges ~ nodes^a (Leskovec et al. 2005:
a > 1, average degree grows as graphs grow, and the effective
diameter often shrinks). Direction is ignored. Returns the rows.

**Arguments**

- `time`: a numeric or date field: an edge field (an edge counts from its time, a node from its first edge) or a node field (a node counts from its time, an edge once both ends are there). Default: existence ranges (addRange; a range's start is when an element appears), or else the saved states
- `steps`: how many times to measure at
- `measures`: the measures, a list or one name: "nodes", "edges", "density" (as density(): ordered pairs on directed graphs), "giant" (share of nodes in the largest connected piece), "diameter" (effective diameter: hops within which 90% of connected pairs lie; from 200 sampled nodes on snapshots over 400 nodes) and "clustering" (average local clustering). Also any command or function of no arguments giving a number or {name: number} (transitivity, lambda: triadCensus(show=false)), run on what each step shows (shownOnly; blank where it fails), and model formulas ("edges + mutual"), counted by ergmStats (tsna's tSnaStats, tErgmStats)
- `states`: measure saved states instead: true for every saved state, or a list of names such as [1999, 2000]
- `show`: false prints and plots nothing (just returns the rows)

Example: statsOverTime(year)

### `strahler(root=None, name='strahler_number')`

Give each node its Strahler number, how branched the part of
the graph hanging below it is (Horton 1945, Strahler 1952): a leaf is 1, a
node takes its largest child's number, plus one when two children share
that largest number. Big numbers mark the trunk, small ones twigs, so it
is a good size or color for exploring big trees (Auber 2002). On a
directed acyclic graph the children are a node's successors. Any other
graph is read as a tree: a breadth-first spanning tree of each connected
part; edges outside that tree are ignored. Returns the field.

**Arguments**

- `root`: the node to root the spanning tree at (default: the middle of each part's longest shortest path, the center for a tree); not used on a directed acyclic graph
- `name`: name of the node field to write

### `straightenEdges()`

straightenEdges() makes every edge straight again: no arcs (arc = 0,
from lombardiEdges), no bends (from edge routing or bundleEdges) and no
curves (curvedEdges(true)). Parallel edges between the same two nodes
still curve apart, so each stays visible.

### `strengthClusters(name='strength_class')`

Find groups by cutting weak edges (Auber, Chiricota,
Jourdan and Melancon 2003): edges are ranked by edgeStrength, every edge
weaker than a threshold is dropped, and the connected parts that remain
are the clusters. The threshold is the one giving the highest
modularity (the paper uses the MQ measure; modularity is the usual
score elsewhere in GUESS). Stores the cluster number (0 = largest) and
returns the clusters.

**Arguments**

- `name`: name of the node field to write

### `structuralBalance(sign='sign', name='camp')`

Test a signed network for structural balance: every cycle has an
even number of negative edges, so no triangle has exactly one or
three. Harary's theorem says a balanced network splits into (at most)
two camps with positive edges inside and negative edges between.
Returns {"balanced": ..., "unbalanced": [(a, b, c), ...] (triangles
with an odd number of negative edges), "frustrated": [edges that
disagree with the camps]}. Direction is ignored.

**Arguments**

- `sign`: the edge field of signs: +1/-1, or "+"/"-"
- `name`: the node field that gets each node's camp (0 or 1): the balanced split, or for an unbalanced network one that follows a spanning tree

### `structures(k=10, method='greedy', panel=False, collapse=False, side='right', name='structure', show=True)`

Summarizes the network as a short list of familiar
shapes (VoG, Koutra et al. 2014): cliques and near cliques, stars,
chains, and bipartite cores (full or near). Candidates come from
repeatedly removing the biggest hubs (SlashBurn): each hub's
neighborhood, and the pieces that break off. Each is labeled with the
shape that describes it in the fewest bits, and a shape is kept only
if it makes the description of the whole network (shapes plus their
missing and extra edges) shorter: minimum description length.
Returns the shapes as rows (type, nodes, size, bits saved, and the
parts: hub and spokes, left and right sides of a core, or a chain's
order), largest saving first. Direction is ignored.

**Arguments**

- `k`: how many shapes to return (0: all of them)
- `method`: "greedy" keeps a shape if the description gets shorter; "top" keeps the k best by their own saving instead
- `panel`: true draws the shapes in a gallery (click one to select it)
- `collapse`: true folds each shape into one node
- `side`: where the gallery goes: "right", or "bottom" (a row under the graph)
- `name`: the node field that gets each node's first shape number (-1 for none)
- `show`: false skips the printed summary and table

Example: structures(k=5, panel=true)

### `superFriends(min=1, weight=None, name='superfriends')`

Counts each node's super friends (ORA): others it has strong ties with in
both directions. An undirected edge counts both ways. Stored and
returned.

```
superFriends()                 # reciprocated ties
superFriends(5, weight=freq)   # at least 5 messages each way
```

**Arguments**

- `min`: how much each way must weigh (default 1)
- `weight`: an edge field of tie strengths (default: the number of edges)
- `name`: the node field to store the count in (default superfriends)

### `supergraph(lossless=True, name='supernode', collapse=False, seed=0, show=True)`

Compresses the network into supernodes (groups of nodes), superedges
(every pair across two supernodes, or inside one, is linked) and
corrections (edges to add or remove), merging nodes two steps apart
while the total shrinks (minimum description length; Navlakha et al.
2008). With the corrections it rebuilds the network exactly. Returns a
dict: supernodes (sets of two or more nodes), superedges (pairs of
supernode numbers), add and remove (pairs of nodes). Direction is
ignored.

**Arguments**

- `lossless`: false drops the corrections and reports how many pairs the summary gets wrong
- `name`: the node field that gets each node's supernode number
- `collapse`: true folds supernodes of two or more nodes into meta-nodes (as collapseBy(supernode, smallest=2))
- `seed`: random seed for the order nodes are merged in
- `show`: false skips printing the sizes

Example: supergraph()

### `surpriseClusters(runs=3, initial=None, seed=0, name='surprise_class')`

Finds communities that maximize asymptotical surprise (Traag, Aldecoa &
Delvenne 2015): how much larger the share of edges inside communities is
than the share of node pairs inside them. It also prints the exact
surprise of the result (Aldecoa & Marin 2011: -log10 of the chance that
random edges put at least as many inside). Like significance it has no
resolution limit. Edge weights are ignored.

**Arguments**

- `runs`: how many runs from single nodes (it also refines modularity's answer and keeps the best)
- `initial`: node field holding a partition to refine too, e.g. leiden_class (default: none)
- `seed`: random seed
- `name`: node field to store each node's community in

Example: surpriseClusters(runs=10)

### `taskCompletion(agent='agent', task='task', knowledge='knowledge', resource='resource', relation=None)`

Asks whether the agents on each task of a
meta-network (see metaNetwork) have what it needs. Returns and prints:

```
knowledge (resource) task completion   share of tasks whose agents
    have all the knowledge (resources) they need
overall task completion   the mean of those two
knowledge (resource) negotiation   share of tasks that must borrow
    some (1 - completion)
knowledge (resource) under supply   missing items per task
```

A version is left out when its networks have no ties.

**Arguments**

- `agent`: the class name of agents (the value of the meta-network's class field)
- `task`: the class name of tasks
- `knowledge`: the class name of knowledge
- `resource`: the class name of resources
- `relation`: only ties with this relation value count, or a dict by block, e.g. {"AA": "advice"} (A agent, T task, K knowledge, R resource: only advice ties between agents, every tie in the other blocks); default: every tie

### `temporalCentrality(time=None, start=None, end=None, direction=None, kind='foremost', maxWait=None, stepTime=0)`

Measures every node by time-respecting journeys, stored in three
fields. Prints the mean temporal and static reach. A node met late in
the data has little time left, so its numbers are low: compare nodes
that were active over the same period, or set start. With no time
field it reads the edges' ranges as spells (see temporalReach;
temporal_reach + 1 is tsna's tReach).

**Arguments**

- `time`: the edge field of times (numbers or dates): each edge is an event at its time. Default: the edges' ranges as spells [onset, terminus) (addRange)
- `start`: when to start, a time like the edges' (default: the first event)
- `end`: when to stop, a time like the edges', or for dates also a length after the start such as "1d" (default: the last event)
- `direction`: "out" passes things along each edge from its first node to its second, "in" the other way, "both" either way; default: directed edges one way, undirected both
- `kind`: which journeys count: "foremost" (earliest arrival); "fastest" (closeness becomes 1 - (arrival - departure) / (end - start)); "shortest" (fewest contacts; closeness becomes the mean of 1 / hops)
- `maxWait`: the longest anything can wait at a node in between before it moves on (for dates a number of days or a length such as "12h"; otherwise in the times' own units); default: no limit
- `stepTime`: over spells: how long each step takes (tsna's graph.step.time)

Fields:

```
temporal_reach        how many nodes it can reach in time order
temporal_closeness    how soon, on average over the other nodes:
                      1 - (arrival - start) / (end - start)
                      for those reached, 0 for the rest; 1 would
                      mean reaching everyone at once
temporal_betweenness  how many (source, target) earliest-arrival
                      journeys pass through it (one journey per
                      pair; ties go to the earlier edge)
```


Example: temporalCentrality(time, end="1d", kind="fastest")

### `temporalMotifs(time, delta, show=True)`

Count the 36 kinds of three-event motifs in a temporal network
(Paranjape, Benson, Leskovec 2017): three edges, in time order, on two
or three nodes, all within delta of the first. Each edge is one
timestamped event, so use parallel edges for repeated contacts.

**Arguments**

- `time`: a numeric or date edge field
- `delta`: the longest time from the first event to the third (for dates in days, or "12h", "30min", "2w")
- `show`: false prints nothing (just returns the grid)

Prints the paper's 6 x 6 grid: M5,1 M5,2 M6,1 M6,2 are two-node motifs (e.g. M5,1 = a->b,
b->a, a->b ping-pong), M1,3 M1,4 M2,3 M2,4 M3,5 M3,6 M4,5 M4,6 are
triangles, the other 24 are stars. Undirected edges count as node1 ->
node2; self-loops and edges without a time are skipped; events at the
same time are taken in edge order. Returns the grid as 6 lists of 6
counts (grid[i-1][j-1] is M i,j). SNAP's fast counting algorithms:
time grows roughly with the number of edges, plus triangles.

### `temporalPath(source, target, time=None, start=None, end=None, direction=None, kind='foremost', maxWait=None, stepTime=0)`

A journey from source to target through contacts in time order (see
temporalReach): its edges, in order, or an empty list when the target
can't be reached. Each edge's time is later than the one before. The
list's label gives when the journey leaves and arrives, how long it
takes and its hops. With no time field it reads the edges' ranges as
spells (see temporalReach).

**Arguments**

- `source`: the node it starts from
- `target`: the node it ends at
- `time`: the edge field of times (numbers or dates): each edge is an event at its time. Default: the edges' ranges as spells [onset, terminus) (addRange)
- `start`: when to start, a time like the edges' (default: the first event)
- `end`: when to stop, a time like the edges', or for dates also a length after the start such as "1d" (default: the last event)
- `direction`: "out" passes things along each edge from its first node to its second, "in" the other way, "both" either way; default: directed edges one way, undirected both
- `kind`: "foremost" arrives earliest; "fastest" takes the least time from its first contact to its last, even if it leaves later; "shortest" uses the fewest contacts
- `maxWait`: the longest anything can wait at a node in between before it moves on (for dates a number of days or a length such as "12h"; otherwise in the times' own units); default: no limit
- `stepTime`: over spells: how long each step takes (tsna's graph.step.time)

Example: temporalPath(v1, v5, time, kind="fastest", maxWait=2)

### `temporalReach(source, time=None, start=None, end=None, direction=None, maxWait=None, stepTime=0, backward=False)`

Asks whom a node could reach through contacts that happen in time
order: v1 meets b, then b meets c later, and so on. Stores, for every
node reached, `arrival` (the earliest time it could have it) and
`reached_by` (the node it got it from; blank for the source and the
unreached), prints how many it reaches against how many a static path
reaches, and returns the nodes reached, earliest first. maxWait models
a rumour that goes stale or an infection that clears; the source
itself may wait as long as it likes. direction="in" suits reply edges
author -> parent, which pass news from the parent. With no time field
it reads the edges' ranges as spells (tsna's tPath): an edge passes
things on at any time while it is on; backward=true stores instead
`departure` (the latest time each node could set out and still reach
the source by end) and `passes_to` (the next node on the way).

**Arguments**

- `source`: the node it starts from
- `time`: the edge field of times (numbers or dates): each edge is an event at its time. Default: the edges' ranges as spells [onset, terminus) (addRange)
- `start`: when to start, a time like the edges' (default: the first event)
- `end`: when to stop, a time like the edges', or for dates also a length after the start such as "1d" (default: the last event; over spells, forward: no end)
- `direction`: "out" passes things along each edge from its first node to its second, "in" the other way, "both" either way; default: directed edges one way, undirected both
- `maxWait`: the longest anything can wait at a node in between before it moves on (for dates a number of days or a length such as "12h"; otherwise in the times' own units); default: no limit
- `stepTime`: over spells: how long each step takes (tsna's graph.step.time); the edge must stay on that long
- `backward`: over spells: true finds who could reach the source by end, latest departure first (tsna's bkwd paths)

Example: temporalReach(v1, time, end="1d", maxWait="2h"); temporalReach(v1, stepTime=1)

### `tergm(formation, persistence=None, states=None, estimate=None, samples=500, interval=None, burnin=None, seed=0, offsetCoef=None, targets=None, target=None)`

Fits a temporal ERGM to a network saved at several moments
(saveState), one transition at a time (Krivitsky & Handcock 2014,
with tergm 4's operators). The model joins operators, each with its
own terms: Form(...) counts them on the ties of either wave (how ties
form), Persist(...) on the ties of both waves (how ties last),
Diss(...) is minus Persist (how ties dissolve), Cross(...) counts them
on the later wave and Change(...) on the dyads that changed. Form,
Persist and Diss fit apart (formation on the dyads that were not
tied, persistence on those that were); Cross and Change make one joint
fit. Each transition counts; node fields are read at the start of
each. Returns the fit (fit.model is its formula); simulateTERGM(fit)
runs it forward and ergmGOF(fit) compares each wave with simulations.

**Arguments**

- `formation`: the model: operators joined by +, e.g. Form(edges + mutual) + Persist(edges); or the formation terms alone, with persistence's next
- `persistence`: the persistence terms, when formation holds the formation terms alone: tergm(f, p) is tergm(Form(f) + Persist(p))
- `states`: the saved states' names in time order, at least two (default: all, in the order saved)
- `estimate`: "MPLE" or "MLE", as in ergm; "EGMME" fits the model to one network (the graph) instead: the coefficients whose simulated long run matches the targets= statistics (Krivitsky & Handcock 2014), with Form, Persist and Diss operators
- `samples`: how many simulated networks each MCMC step uses
- `interval`: how many tie toggles between simulated networks (default: from the number of node pairs)
- `burnin`: how many toggles before the first simulated network (default: from the number of node pairs)
- `seed`: random seed for the MCMC
- `offsetCoef`: the coefficients of offset(...) terms in the formula's order, e.g. Persist(offset(edges)) with offsetCoef=[2]
- `targets`: for EGMME, the statistics to match: terms counted on the network (edges + gwesp(0.5)) or, with target=, across a step (Persist(edges): the ties that last a step); at least as many as the coefficients not fixed by offset()
- `target`: for EGMME, the targets' values (default: the graph's statistics), e.g. [40, 36] for edges + Persist(edges) when ties last 10 steps on average

Example: tergm(Form(edges + nodematch(dept)) + Persist(edges), states=["s1", "s2", "s3"])

### `timeLimit(seconds)`

Used with `with`, run a block for at most a given time, then carry
on after it: a layout keeps the positions it reached, a simulation or
an ERGM fit stops where it is. Works in scripts too. Long-running
commands notice the limit when they report progress, so a single call
into compiled code (igraph, numpy, Graphviz) runs to its end first.
setTimeLimit(s) limits every console run instead.

**Arguments**

- `seconds`: the most time the block may take, in seconds (more than 0)

Example: with timeLimit(10): forceLayout()

### `toDirected()`

toDirected() replaces every undirected edge by two directed edges,
one each way, with the same fields (Pajek's Edges to Arcs). undo()
goes back.

### `toUndirected(combine='sum', weight='weight', pairs=False)`

Makes every directed edge undirected, merging a -> b and b -> a (and
parallel edges) into one edge (Pajek's Arcs to Edges). Other fields
come from the first edge. undo() goes back.

**Arguments**

- `combine`: the merged edge's weight from theirs: "sum", "max", "min" or "mean"
- `weight`: the edge field to combine
- `pairs`: true merges each a -> b with one b -> a only (the one whose fields agree most) and keeps every other edge on its own, so two parallel streets stay two (osmnx's to_undirected); edges already undirected stay as they are

Example: toUndirected(pairs=true)

### `tourReset()`

tourReset() puts the tour's sample graph back as each tour step expects:
removed people and ties come back, and colors, sizes, labels and legends go
back to how they were when the tour started, and the whole graph is in view.
Positions stay.

### `trackCommunities(field, states=None, threshold=0.3, name='community_track', show=True)`

Follow the groups of a node field (communities, clusters) through
saved states. Groups of consecutive states are matched when their
Jaccard similarity (shared nodes / all their nodes) is at least
threshold (Greene et al. 2010). Each matched group gets an
event: continue, growth or shrink (one to one), merge (several
groups become one), split (one becomes several); unmatched groups
are a birth or, in the earlier state, a death. Each community keeps a
stable id across states: the closest match inherits it, the rest get
new ones. colorize(community_track) colors a community the same in
every state. Prints the events (pointing at a community shows its
nodes), plots community sizes across states and returns the events.

**Arguments**

- `field`: the node field of groups, e.g. louvain_class
- `states`: the saved states to follow, in order (default: all of them)
- `threshold`: the least Jaccard similarity (0 to 1) for two groups to match
- `name`: the node field that gets the stable ids, in every state (community_track[2000]; loadState/morph show them) and, for the latest state, on the graph now
- `show`: false prints and plots nothing (just returns the events)

Example: trackCommunities(louvain_class)

### `travelingSalesman(stops=None, weight='weight', cycle=True)`

Finds a short route that visits every stop, traveling along the
graph's edges; a stop can be passed through more than once. It's an approximation (Christofides' algorithm on undirected graphs,
a greedy method otherwise), fine for planning, not a proof of
optimality. Returns the route's nodes and edges in order, starting at
the first stop; .length holds its total length.

**Arguments**

- `stops`: the nodes to visit (default: all)
- `weight`: the edge field used as length (missing = 1)
- `cycle`: true returns to the start; false gives an open path

Example: travelingSalesman(stops)

### `treemapLayout(size=None, root=None)`

Draw the graph as a squarified treemap (Bruls et al. 2000) of its
breadth-first spanning tree: every node becomes a rectangle, each leaf
a cell and each inner node a header bar across the top of the box
holding its subtree. Node widths, heights and shapes are changed;
edges are left as they are (hide them for a plain treemap).

**Arguments**

- `size`: a numeric node field setting each leaf's area (default: 1 each)
- `root`: the node (or a list, one per component) the tree grows from (default: the best-connected node of each component)

### `trophicLevels(name='trophic')`

Compute each species' prey-averaged trophic level (1 for species
that eat nothing in the web, otherwise 1 + the mean level of what it
eats), `omnivory` (the
spread of its food's levels: 0 = eats on one level) and `role`
(basal: eats nothing here; top: nothing eats it; else intermediate).
Prints a summary and returns the trophic field.

**Arguments**

- `name`: name of the node field for the trophic level

### `tutteLayout(outer=None)`

Draws each connected component as a Tutte barycentric embedding: an
outer cycle is pinned evenly on a circle and every other node sits at
the average of its neighbors (planar, 3-connected graphs come out with
no crossings). Components without a cycle (trees) keep their layout.

**Arguments**

- `outer`: nodes to pin on the circle, in that order (at least 3). Default: the largest face of a planar embedding when the component is planar, else a long cycle found by depth-first search from the best-connected node

### `twoColor(name='side')`

Splits a two-mode network into its two sides: each node gets 1 or 2, so
every edge joins a 1 to a 2. Each connected piece is split on its own, its
larger side getting 1. For bipartiteLayout(side), project(side, 1),
twoModeStats(side) and the rest. Fails, showing an odd cycle, if the graph
isn't two-mode (see bipartize()).

**Arguments**

- `name`: node field to store each node's side in

### `twoModeCentrality(field, measure='degree', mode='dot', name=None)`

Stores a centrality normalized for a two-mode network, where a node can
only reach the other side directly (Borgatti and Everett 1997), and
returns the field.

**Arguments**

- `field`: node field with two values saying which side each node is on, e.g. kind
- `measure`: "degree" (partners / size of the other side), "closeness", "betweenness", "clustering" (Latapy et al. 2008: how much a node's partners are shared with nodes like it), or "opsahl" (Opsahl 2013, tnet's clustering_local_tm: the share of the node's 4-paths, through two different partners to two nodes like it, whose ends share a third partner; empty when there are none)
- `mode`: for "clustering", how two nodes' overlap is measured: "dot", "min" or "max"
- `name`: node field to store it in (default: bi_<measure>)

Example: twoModeCentrality(kind, "closeness")

### `twoModeClusters(field, method='lpawb', weight=None, seed=0, name='twomode_class')`

Finds communities in a two-mode network by Barber's bipartite modularity
Q_B (2007), which only expects links across the two sides. Each module
holds nodes of both sides. Prints Q_B and returns the modules.

**Arguments**

- `field`: node field with two values saying which side each node is on, e.g. kind
- `method`: "lpawb" (LPAwb+, Beckett 2016: label propagation, then merging modules while Q_B rises) or "brim" (Barber's BRIM from random starts)
- `weight`: edge field of link weights (default: none, all 1)
- `seed`: random seed for "brim"
- `name`: node field to store each node's module in

Example: twoModeClusters(kind)

### `twoModeCore(field, k1, k2, name='twomode_core')`

Finds the (k1, k2)-core of a two-mode network (Ahmed, Batagelj et al.
2007): the largest part in which every node of the first kind has at
least k1 neighbors and every node of the second at least k2. Ties
within a kind are ignored. Marks members with a true/false field and
returns them; showOnly(twomode_core) shows the core.

**Arguments**

- `field`: the node field giving each node's kind; the first kind is its first value in sorted order
- `k1`: the fewest neighbors for a node of the first kind
- `k2`: the fewest neighbors for a node of the second kind
- `name`: the true/false node field marking members

### `twoModeStats(field, rows=None, weight=None)`

Prints and returns the standard measures of a two-mode network (Dormann et
al. 2009):

```
connectance          links / (|U| |V|)
linkDensity          links / (|U| + |V|)
generality           links / |U| (mean partners of a U node)
vulnerability        links / |V|
webAsymmetry         (|V| - |U|) / (|U| + |V|)
clusteringLatapy     mean Latapy et al. clustering (shared partners)
clusteringRA         Robins-Alexander: 4 x 4-cycles / 3-paths
clusteringOpsahlU/V  Opsahl (2013): the share of 4-paths through
                     three U (V) nodes that close into 6-cycles
nodf                 nestedness (see nestedness())
spectralRadius       largest eigenvalue, also a nestedness measure
nicheOverlapU/V      mean Horn overlap of partners within a side
```

and, with weight, interactionDiversity (Shannon H of the links),
interactionEvenness (H / ln(|U| |V|)) and H2' (specialization, 0..1).

**Arguments**

- `field`: node field with two values saying which side each node is on, e.g. kind
- `rows`: the value of field whose side is counted as U (default: the field's first value)
- `weight`: edge field for the weighted measures (default: none)

Example: twoModeStats(kind)

### `typedMotifs(field, trials=20, seed=0, panel=False, side='right', show=True)`

Counts triangles and open paths (two links sharing a node, the third pair
unlinked) by the values of a node field on their nodes (typed motifs,
Rossi et al. 2019): how many triangles have all three nodes in one
department, how many paths run A-B-A (B in the middle) or A-A-B, and so
on. Nodes without a value are left out. The table lists the 40 most
unusual (all are returned), the panel 30. Direction is ignored. Returns a
row per pattern: {"motif", "types", "count", "random", "sd", "z"}, most
unusual first.

**Arguments**

- `field`: the node field of types
- `trials`: how many times to compare each count with the field's values shuffled among the nodes, keeping the network as it is: z = (count - shuffled mean) / shuffled sd (sd taken as at least 1, so a mix shuffling almost never makes needs more than a few cases to stand out), so a large z marks a mix of types far commoner than the types alone would give (homophily at the level of triangles and paths); 0 just counts (default 20)
- `seed`: random seed for the shuffles
- `panel`: true draws the patterns in a gallery beside the network, nodes colored by type; clicking one selects the nodes in that pattern
- `side`: where the gallery goes: "right", or "bottom" for a row under the network
- `show`: true prints the table

Example: typedMotifs(dept)

### `useModel(provider, model=None, url=None)`

Pick the language model GUESS uses to help write code.

**Arguments**

- `provider`: "anthropic", "openai", "ollama", "lmstudio" or "custom" (any OpenAI-compatible server)
- `model`: the model's name (default: the provider's first one, if it has one we can name)
- `url`: the server's address, for "custom", e.g. "http://localhost:8080/v1"

Example: useModel("ollama", "llama3.2")

### `voter(opinions=4, sync=True, steps=100, unfriend=False, noise=0, seed=0, name='opinion', show=True)`

The voter model: at each step every node copies the opinion of a
neighbor picked at random, until everyone agrees (consensus) or
`steps` steps have run. Edge directions are ignored; nodes with no
neighbors keep their opinion. Stores the final opinions in a node
field, charts the share of nodes holding each opinion at each step
and returns the history: h[t] is {node: opinion} after t steps,
h.steps how many ran, h.stopped whether they reached consensus.
With unfriend=true (the adaptive voter model) a node, after copying,
looks at another random neighbor and cuts its ties to it if they
disagree; this removes edges from the graph (saveState first, or
undo). With noise (the noisy voter model) a node sometimes ignores
its neighbors and picks one of the starting opinions at random;
consensus then never lasts, so all `steps` steps run.

**Arguments**

- `opinions`: how many opinions to hand out at random ("A", "B", ...), or a node field or {node: opinion} of starting opinions
- `sync`: true updates every node at once from the last step's opinions; false updates them one at a time in a random order, each seeing the changes made before it; "random" makes a step N updates of a node picked at random (one listener at a time, so some nodes get two turns and some none)
- `steps`: the most steps to run
- `unfriend`: true cuts ties between disagreeing neighbors (needs sync=false or "random")
- `noise`: the chance per update that a node picks a random opinion instead of copying a neighbor
- `seed`: random seed
- `name`: the node field for the opinions
- `show`: false skips the summary line and the chart

Example: h = voter(4); h.steps

### `voterLikelihood(filename, noise=0.05)`

How probable a voter-model time series is if the current graph is the
network it ran on: the log-likelihood log P(data | graph). Each step every
node copies the state a random neighbour had at the step before, or with
probability noise picks +1 or -1 at random, so a node goes to +1 with
probability (1 - noise) f + noise / 2, f the share of its neighbours at
+1. Compare candidate networks on the same data: the higher (closer to 0)
is the more likely. Columns are matched to node names or labels; one row
per step, values +1 and -1.

**Arguments**

- `filename`: the time series (CSV), one row per step, one column per node
- `noise`: the chance a node ignores its neighbours

Example: voterLikelihood("voter.csv", noise=0.05)

### `walkDistance(source, method='commute', weight='weight', name=None)`

Measures how far every node is from the source for a random
walker, counting every route rather than only the shortest (the
electrical view of random walks, Doyle and Snell 1984). Two nodes
joined by many routes are close even when no single path is short,
which makes it a semantic distance in word networks. Directions are
ignored. Nodes the walker can't reach get None. Returns the field.

**Arguments**

- `source`: the node to measure from (if given a set, its first node)
- `method`: "commute" (the expected number of steps to walk from the source to the node and back) or "resistance" (the effective resistance between them, treating each edge as a resistor of 1/weight; commute time is this times twice the total weight)
- `weight`: edge field used as the edge weights; edges with weight 0 or less are left out (None: every edge counts 1)
- `name`: node field the distances are stored in (default: named after the method)

Example: walkDistance(v, "resistance")

### `wlColors(iterations=3, name='wl_class')`

Colors the nodes by Weisfeiler-Lehman refinement: every node
starts with its degree as its color, then, each round, takes a new
color for its color together with its neighbors' colors. Two nodes
get different colors when their neighborhoods up to `iterations`
steps out differ, so nodes with the same color play the same part as
far as that test can tell (networkx's
weisfeiler_lehman_subgraph_hashes, as classes). Two graphs whose
color counts differ can't be isomorphic. Direction is ignored.
Returns the field (color 0 is the most common).

**Arguments**

- `iterations`: how many rounds of refinement
- `name`: node field the colors are stored in

Example: wlColors()

### `wordCloud(field, count=80, stopwords=None, minLength=3)`

Show the most frequent words in a text field as a word cloud in the
dock (as Gephi's Word Cloud plugin), sized by how many times each
occurs. Hovering a word lights up the nodes (or edges) whose text
contains it; clicking selects them. Common English words are left
out.

**Arguments**

- `field`: a node or edge text field
- `count`: how many words to show
- `stopwords`: more words to leave out, a list
- `minLength`: the shortest word kept, in letters

### `workload(agent='agent', task='task', knowledge='knowledge', resource='resource', relation=None, count=10)`

Gives each agent of a meta-network (see metaNetwork) ORA's
load measures as node fields:

```
actual_workload, knowledge_workload, resource_workload   the knowledge and
    resources its tasks use, / all the task requirements
potential_workload, knowledge_potential, resource_potential   the same
    if it did every task
cognitive_demand   ORA's emergent-leader score: the average of up to
    ten normalized terms (contacts, tasks, co-workers, resources,
    knowledge, what its tasks need, what it must negotiate for,
    task dependencies)
personnel_cost     ties from agents + its knowledge, resources and
    tasks, / the most it could have
```

Prints the top agents by cognitive demand and returns the
cognitive_demand field.

**Arguments**

- `agent`: the class name of agents (the value of the meta-network's class field)
- `task`: the class name of tasks
- `knowledge`: the class name of knowledge
- `resource`: the class name of resources
- `relation`: only ties with this relation value count, or a dict by block, e.g. {"AA": "advice"} (A agent, T task, K knowledge, R resource: only advice ties between agents, every tie in the other blocks); default: every tie
- `count`: how many agents to print

### `zoomGroups(fields, show=None, at=None, smallest=2, transition=None, **options)`

Draws each group of nodes with the same value as one node from far away;
zooming in on a group opens it into its members (it opens once its node is
big enough on screen, so groups near where you zoom open first). Clicking
a group zooms in on it; Shift+click selects its members. Only the display
changes: queries, undo and saved states still see every node.
zoomGroups(None) turns it off.

**Arguments**

- `fields`: a node field, or a list of fields from coarse to fine to nest them, e.g. [region, country] or louvainLevels(); None turns zoom groups off
- `show`: how a group is drawn: None or "node", a plain node; "hull", a closed group as the shape around its members, with its name, and an open one as a faint shape behind them (shape="box", "roundbox", "ellipse" or "blob" instead of the convex hull); or any representation of showGroupsAs, e.g. show="pie", by=dept, drawn as a node
- `at`: zoom at which every group opens (1 is the whole graph in view) (default: each opens when its node is big enough on screen)
- `smallest`: fewest members a group needs
- `transition`: "spread" moves the members out of a group as it opens (and back as it closes); "fade" fades them in where they are, as the group fades out (default: hulls fade, other groups spread)

Example: zoomGroups([region, country])

### `zoomLimitBy(field, start=4.0, end=0.0, limit='labelzoom', transform='linear')`

Set a zoom limit for each node (or edge, for an edge field) from a
numeric field: the lowest value gets start, the highest end, the rest
in between. Zoom is relative to the whole graph in view (1).
degree >> labelzoom(4, 0) is the same as zoomLimitBy(degree, 4, 0).

**Arguments**

- `field`: the number field to set limits by
- `start`: zoom for the lowest value (with labelzoom 4: its label shows from 4x zoom in)
- `end`: zoom for the highest value (0: always shown)
- `limit`: which limit to set: "labelzoom", "minzoom" or "maxzoom"
- `transform`: "linear", "log", "sqrt" or "rank" (evenly spaced distinct values)

Example: zoomLimitBy(degree, 4, 0)

## Undo, redo, history and logging

### `history()`

history() lists every command run this session, in order.

### `log(filename='session.py')`

Start recording every successful command (save with stopLog()).

**Arguments**

- `filename`: name of the file stopLog() saves the log to

### `redo()`

redo() re-applies the last command undone with undo().

### `saveHistory(filename='history.py', bom=False)`

Download every command run this session as a script. Each cell
starts with a `# %%` line: opening the file in GUESS runs it as those
cells again (execfile runs it as one script).

**Arguments**

- `filename`: name of the script file
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

Example: saveHistory("work.py")

### `stopLog()`

Stop recording and save the log (offered as a download); replay with execfile.

### `undo()`

undo() reverses the most recent command that changed the graph, its
fields, states, hulls, legends or display settings (Ctrl/Cmd+Z outside
the code cell). Repeat to go further back (up to 50 steps); redo()
re-applies. Variables and downloaded files are not undone.

## Statistics, communities, filters and paths

### `averageClustering(directed=False)`

The mean local clustering coefficient (nodes with fewer than two
neighbors count as 0).

**Arguments**

- `directed`: true: Fagiolo's (2007) directed clustering, which counts every directed triangle a node is in (the SAND book's clust_coef_dir); default: direction ignored

### `averagePathLength(directed=False, weight=None, samples=None, seed=0, approx=False)`

Mean shortest-path length over all connected pairs (R's
mean_distance). Hidden nodes and edges count too, as in every measure: after
showTime(...), run it inside with shownOnly(): ... to measure what is
shown.

**Arguments**

- `directed`: true follows edge direction, over ordered pairs (R's mean_distance() does by default); default: ignore it
- `weight`: an edge field read as each edge's length (R's weights=); default: hops
- `samples`: estimate it from the paths out of this many random nodes (for graphs too big for every pair); default: every node, exact
- `seed`: the same seed picks the same nodes (or hash, with approx)
- `approx`: true estimates it from every node with HyperANF (Boldi, Rosa, Vigna 2011): ~1% error, seconds at 100,000 nodes; hops only

Example: averagePathLength(samples=300)

### `degreeDistribution(field='degree', cumulative=False, bins=None, linear=False)`

The share of nodes with each degree, as a list: p[k] for k = 0 up
to the largest degree (R's degree_distribution; plotFrequency draws
it). A self-loop adds 2 to the degree, as in R.

**Arguments**

- `field`: a node field of whole numbers: degree, indegree, outdegree or your own
- `cumulative`: true gives the share with at least k instead
- `bins`: a number of log-spaced bins from 1 to the largest degree + 1: returns {"bins": their edges, "mids": their midpoints (to plot against), "density": the density in each}, as numpy.histogram(k, numpy.logspace(0, log10(kmax + 1), bins + 1), density=True) gives them (degree 0 is left out)
- `linear`: true makes the bins evenly spaced from 0 to the largest degree + 1 instead (numpy.linspace; degree 0 is in)

Example: degreeDistribution(bins=15)["density"]

### `degreeHeterogeneity(field='degree')`

The degree heterogeneity <k^2>/<k>^2: 1 when every node has the same
degree, large for hubs (scale-free networks); the epidemic threshold
and the friendship paradox scale with it.

**Arguments**

- `field`: a numeric node field: degree, indegree, outdegree, strength or your own

Example: degreeHeterogeneity()

### `diameter(directed=False, weight=None)`

The longest shortest path between any two connected nodes.
Hidden nodes and edges count too, as in every measure: after
showTime(...), run it inside with shownOnly(): ... to measure what is
shown.

**Arguments**

- `directed`: true follows edge direction (R's diameter() does by default); default: ignore it
- `weight`: an edge field read as each edge's length (R's weights=); default: hops

### `distances(source=None, target=None, directed=False, weight=None, name='geodesic')`

Shortest-path lengths (R's distances(g, v=, to=)): between two
nodes, a number (None when there is no path); from one node to every
node (or from every node to one), stored in a node field and returned;
with no nodes, every pair, as a matrix (m.at(a, b), m.row(v),
m.show()). Unreachable pairs have no value. For the straight-line
distance on screen, see distance().

**Arguments**

- `source`: the node to start from (default: every node)
- `target`: the node to end at (default: every node)
- `directed`: true follows edge direction (out from source); default: ignore it, as R's distances() does
- `weight`: an edge field read as each edge's length; default: hops
- `name`: the node field for one node's distances

Example: distances(v1) >> color

### `edgeBetweenness(directed=False, weight=None, name='edge_betweenness', normalized=False)`

How many shortest paths run through each edge (R's
edge_betweenness), stored in an edge field and returned. weight= is
read as each edge's length, as R does; the edge field wbetweenness
instead reads weight as strength (length 1/weight). Repeated edges
between two nodes count as one, the shortest, and each gets its
pair's value.

**Arguments**

- `directed`: true follows edge direction; default: ignore it
- `weight`: an edge field read as each edge's length; default: hops
- `name`: the edge field to store the counts in
- `normalized`: true divides by the number of node pairs, n(n-1)/2 (n(n-1) directed), as networkx's edge_betweenness_centrality does; default: raw counts

Example: edgeBetweenness(weight=weight) >> width

### `egoNetwork(node, depth=1)`

The node and everything within a few hops of it (ignoring direction).

**Arguments**

- `node`: the center node
- `depth`: how many hops out to go

### `giantComponent()`

The nodes of the largest connected component (ignoring direction).

### `graphStats()`

Print a summary: size, density, degree, components, diameter, average
path length, clustering, transitivity, degree assortativity, reciprocity
(directed edges) and (if computed) modularity.

### `groupsOfSize(field, smallest, largest=None)`

The nodes (or edges) whose value of a field is shared by a group of
a given size, e.g. drop tiny communities with
showOnly(groupsOfSize(louvain_class, 5)).

**Arguments**

- `field`: a node or edge field whose values define the groups
- `smallest`: the fewest members a group may have
- `largest`: the most members a group may have (default: no limit)

### `hasPath(source, target, directed=False)`

Whether a path joins two nodes (networkx's has_path).

**Arguments**

- `source`: the node to start from (a node or its name)
- `target`: the node to reach
- `directed`: true follows edge direction; default: ignore it

Example: hasPath(v1, v5)

### `heatMap(node, start='#d7191c', end='#2c7bb6', middle='#8e5fbf', unreachable='#bdbdbd', spread=True, palette=None, name='hops')`

Color every node by its distance (hops, ignoring direction) from a
node: red at the node, through violet, to blue for the farthest, gray
if unreachable. The distance is stored in a node field (-1 if
unreachable), which is returned. Gephi's heat map tool. (To draw a
matrix as a chart, use the output format: x >> heatmap.)

**Arguments**

- `node`: the node to measure from
- `start`: color of the node itself
- `end`: color of the farthest nodes
- `middle`: color halfway; None blends straight from start to end
- `unreachable`: color of nodes with no path to node
- `spread`: true spaces the colors by how many nodes are at each distance, so every band is visible; false spaces them by distance alone
- `palette`: a color scale to use instead of start/middle/end, e.g. "magma_r" (see palettes)
- `name`: the node field that gets the distances

Example: heatMap(v1, palette="magma_r")

### `highlightOnly(seq, dim=0.15)`

Show everything, but draw only seq at full strength and the rest
faded, so it stands out against the whole graph (display only: no
colors or fields change). highlightOnly(None) or showAll() ends it.

**Arguments**

- `seq`: the nodes and edges to highlight, as in showOnly: a set of nodes keeps the edges among them; a set with edges keeps just those edges and their endpoints
- `dim`: the opacity, 0-1, of everything else

### `interEdges(field)`

Edges joining nodes with different values of the field.

**Arguments**

- `field`: a node field, e.g. dept or louvain_class

### `intraEdges(field)`

Edges whose two endpoints share the field's value (e.g. edges inside
each community).

**Arguments**

- `field`: a node field, e.g. dept or louvain_class

### `isPartition(groups)`

Whether groups of nodes split the graph: every node in exactly one
group (networkx's is_partition). A node field always does.

**Arguments**

- `groups`: a list of groups of nodes (nodes or names), e.g. what a *Clusters command returns

Example: isPartition([{"a", "b"}, {"c"}])

### `kCore(k)`

The nodes of the k-core: the largest subgraph in which every node
has at least k neighbors.

**Arguments**

- `k`: the least number of neighbors each node keeps

Example: showOnly(kCore(3))

### `louvainClusters(resolution=1.0, seed=0, name='louvain_class', directed=False, weight=None)`

Find communities by Louvain modularity optimization (Gephi's
Modularity statistic), store each node's community
in a field (0 = largest) and return the communities.
louvainClusters() >> color colors by them.

**Arguments**

- `resolution`: above 1 gives more, smaller communities; below 1 fewer, larger ones
- `seed`: random seed; None varies the result between runs
- `name`: the node field that gets each node's community number
- `directed`: true optimizes directed modularity (Leicht and Newman 2008, Dugue and Perez's Louvain, as networkx's louvain_communities on a directed graph): a tie from a node with many out-ties to one with many in-ties is expected, so counts less
- `weight`: an edge field of tie strengths (default: unweighted, every edge 1)

### `modularity(field, resolution=1.0, twoMode=None, weight=None, directed=False)`

The modularity Q of the partition given by a node field, e.g.
modularity(dept), modularity(louvain_class), or by a list of groups
of nodes that holds every node once.

**Arguments**

- `field`: the node field whose values define the groups, or a list of groups of nodes (nodes or names)
- `resolution`: weighs the expected edges as in louvainClusters: above 1 favors smaller communities
- `twoMode`: a node field marking the two sides of a two-mode network; gives Barber's bipartite modularity Q_B instead (only links across the sides are expected; weighted by the weight= field). Default: ordinary modularity
- `weight`: an edge field of tie strengths (default: unweighted, every edge 1)
- `directed`: true gives Leicht and Newman's directed modularity (networkx's on a directed graph): the expected ties from i to j are out-degree(i) in-degree(j) / m. Undirected edges count both ways. Default: direction ignored

Example: modularity([{"a", "b"}, {"c", "d"}])

### `mutualEdges()`

Directed edges whose reverse edge also exists.

### `neighborMean(field, name=None)`

Each node's mean of a node field over its neighbors (direction
ignored, each neighbor once, missing values skipped), stored in a
node field and returned; None for nodes with no neighbor values. The
field knn is this for degree.

**Arguments**

- `field`: a numeric node field, e.g. age
- `name`: the node field to store it in (default: neighbor_<field>)

Example: neighborMean(age) >> color

### `outEccentricity(name='out_eccentricity')`

Each node's out-eccentricity: the most hops it takes to reach a node
it can reach, following edge direction (networkx's eccentricity of a
directed graph; the eccentricity field ignores direction). Undirected
edges go both ways; unreachable nodes are left out, so take it on a
strongly connected graph to match networkx. Stored in a node field
and returned.

**Arguments**

- `name`: the node field to store it in (None: return a dict, store nothing)

Example: outEccentricity() >> color

### `paint(node, color, depth=0)`

Color a node and, optionally, everything near it (Gephi's brush).

**Arguments**

- `node`: the node to color
- `color`: the color to give it
- `depth`: also color everything within this many hops of it

### `radius(directed=False)`

The smallest eccentricity among nodes with at least one neighbor.

**Arguments**

- `directed`: true uses each node's out-eccentricity (outEccentricity, networkx's radius of a directed graph); default: ignore direction

### `recompute(*fields)`

Computed fields (betweenness, pagerank, component, ...) recalculate
themselves when read after the graph has changed, so this is rarely
needed: recompute(pagerank, ...) forces it now (e.g. for a field you
had overwritten, which then follows the graph again); recompute() redoes
every computed field that has been used so far.

### `revealUpTo(step, field='born')`

Play back a network's growth: nodes whose field value is at most
step are shown and the rest hidden, and an edge is shown once both its
ends are (and, if edges have the field too, once its own value is at
most step). Edges with a `died` field (as makeGrowingNetwork's removed
edges have) disappear again from that step on. Returns the nodes and
edges that arrive at exactly this step (to highlight them).

**Arguments**

- `step`: the step to show the network at (a number)
- `field`: the node (and optionally edge) field holding the step each element arrives at

The way to animate a growing network: build the final network first,
give every node (and edge) the step it arrives at, lay it out once,
center(g.nodes) to fit the final picture, then call revealUpTo(0),
revealUpTo(1), ... from a timer, so nodes appear where they will stay.

### `setStyle(items, **fields)`

Set fields, given as keywords, on every node and edge in items that
has them: size sets a node's width and height, width an edge's width (a
node's width is its size), and an edge skips node-only fields such as
style. The Edit bar's Brush runs it.

**Arguments**

- `items`: the nodes and edges to change

Example: setStyle(items, color=red, size=20, style="diamond", width=3)

### `shortestPath(source, target, weight=None)`

The nodes and edges of a shortest path from source to target
(following edge direction), or an empty set if there is none. Its
.hops is the number of edges on the path (None if there is none).

**Arguments**

- `source`: the start node
- `target`: the end node
- `weight`: an edge field read as each edge's length (weight="weight", weight=km); None counts hops

Example: shortestPath(v1, v9).color = red

### `showAll()`

Make every node and edge visible again, and end highlightOnly.

### `showOnly(seq, induced=False)`

Hide every node and edge not in seq. Undo with showAll(). As
subgraph does.

**Arguments**

- `seq`: the nodes and edges to keep: a set of nodes keeps the edges among them; a set with edges keeps just those edges and their endpoints, plus any nodes listed (showOnly(shortestPath(a, b)) shows the path and nothing else)
- `induced`: true keeps every edge among the shown nodes, even when seq lists edges

### `styleLike(items, source)`

Give nodes (or edges) the look of another one: color, outline, shape,
size and label style (an edge's color, width, line, arrowhead and label
style). Names, labels and other fields stay. New nodes and edges drawn
in Edit mode take the look of the last one edited.

**Arguments**

- `items`: the nodes or edges to restyle (only those of the same kind as source change)
- `source`: the node or edge to copy the look from

## Clustering and generators

### `biComponentClusters(name='bicomponent_class')`

The biconnected components (ignoring edge direction), largest first.
A cut node belongs to several; its field holds the largest one it is
in, and -1 for nodes in none (isolated nodes).

**Arguments**

- `name`: node field to store each node's component in

### `edgeBetweennessClusters(count=None, name='edgebetweenness_class', levels=False, weight=None)`

Splits the graph into communities with Girvan-Newman (removing the
edges of highest betweenness), stores each node's community in a field
(0 = largest) and returns the communities. With no count it removes
every edge once and keeps the split of highest modularity.

**Arguments**

- `count`: how many communities to split into (it stops at the first split with at least this many); default: the split of highest modularity
- `name`: node field to store each node's community in
- `levels`: true returns every split instead, from the components (or 2 communities) up to one per node (nothing is stored); modularity(split) scores one
- `weight`: an edge field of tie strengths (default: unweighted): betweenness then takes 1/weight as each edge's length, and modularity weighs edges by it

Example: edgeBetweennessClusters()

### `makeBarabasiAlbert(*args, seed=0, **kw)`

makeBarabasiAlbert(nodes, edges): the textbook Barabasi-Albert model, as A First Course in Network Science builds it: starts from a clique of edges + 1 nodes, and each new node links to `edges` different nodes chosen with probability proportional to their degree, so the graph is connected (networkx's barabasi_albert_graph starts from a star instead: `edges` * (edges - 1) / 2 fewer edges). The field `born` records the step each node and edge arrived (0 for the clique). makeBarabasiAlbertRandom is the original GUESS generator (degree + 1, from isolated seeds, as R's sample_pa with directed=FALSE). For directed preferential attachment (sample_pa's default) use makePriceModel(n, c=edges, a=1).

**Arguments**

- `seed`: picks the random graph: the same seed gives the same graph; None gives a new one each time

### `makeBarabasiAlbertRandom(*args, seed=0, **kw)`

makeBarabasiAlbertRandom(vert, edges, evolve): preferential attachment; starts from `vert` nodes and adds `evolve` nodes with `edges` edges each. The field `born` records the step each node and edge arrived (0 for the seeds), so revealUpTo(step) can replay the growth.

**Arguments**

- `seed`: picks the random graph: the same seed gives the same graph; None gives a new one each time

### `makeEppsteinRandom(*args, seed=0, **kw)`

makeEppsteinRandom(nodes, edges, r): power-law graph by r rounds of degree-biased rewiring of a uniform random graph (Eppstein & Wang).

**Arguments**

- `seed`: picks the random graph: the same seed gives the same graph; None gives a new one each time

### `makeErdosRenyiRandom(*args, seed=0, **kw)`

makeErdosRenyiRandom(nodes, p, directed=false): each edge present with probability p, G(n, p); directed=true draws each ordered pair (a -> b) on its own, as R's sample_gnp(directed=TRUE).

**Arguments**

- `seed`: picks the random graph: the same seed gives the same graph; None gives a new one each time

### `makeKleinbergRandom(*args, seed=0, **kw)`

makeKleinbergRandom(size, clust): Kleinberg small world on a size x size grid with one long-range edge per node, chosen with probability ~ distance^-clust; the fields gx and gy give each node's grid coordinates (for greedy routing by lattice distance).

**Arguments**

- `seed`: picks the random graph: the same seed gives the same graph; None gives a new one each time

### `makeLattice1DRandom(*args, seed=0, **kw)`

makeLattice1DRandom(nodes, toroidal): a path (or ring if toroidal).

**Arguments**

- `seed`: picks the random graph: the same seed gives the same graph; None gives a new one each time

### `makeLattice2DRandom(*args, seed=0, **kw)`

makeLattice2DRandom(size, toroidal): a size x size grid (torus if toroidal).

**Arguments**

- `seed`: picks the random graph: the same seed gives the same graph; None gives a new one each time

### `makeSimpleDirectedRandom(*args, seed=0, **kw)`

makeSimpleDirectedRandom(nodes, edges): uniform random directed graph.

**Arguments**

- `seed`: picks the random graph: the same seed gives the same graph; None gives a new one each time

### `makeSimpleRandom(*args, seed=0, **kw)`

makeSimpleRandom(nodes, edges): uniform random undirected graph.

**Arguments**

- `seed`: picks the random graph: the same seed gives the same graph; None gives a new one each time

### `weakComponentClusters(name='weakcomponent_class')`

The connected components (ignoring edge direction), largest first;
each node's component number is stored in a field (0 = largest).

**Arguments**

- `name`: node field to store each node's component in

## More measures: Katz, prestige, bridging, cliques, MDS, k-brace; field tools and generators

### `castField(field, type)`

Changes a field's type and converts its values: "12" becomes 12, 3.7
becomes 3, "yes" becomes true. Values that can't be converted are counted
and left empty. One undo step.

**Arguments**

- `field`: the node or edge field to change
- `type`: the new type: INTEGER, DOUBLE, BOOLEAN or VARCHAR

Example: castField(age, INTEGER)

### `cliques(smallest=3, limit=1000)`

Finds every maximal clique (a group where everyone is linked to everyone,
that no other node could join), ignoring edge direction; largest first.
largestCliques() gives just the biggest ones.

**Arguments**

- `smallest`: fewest nodes a clique needs to be listed
- `limit`: most cliques to return

### `copyColors(fromGraph, field='name')`

Gives each node the color of the matching node in another graph of this
session, so the same people look the same in both (Gephi's Node Color
Manager). Nodes with no match keep their color. One undo step.

**Arguments**

- `fromGraph`: name of the other graph to take colors from
- `field`: node field that must match between the two graphs

Example: copyColors("other")

### `copyLayout(fromGraph, field='name')`

Gives each node the position of the matching node in another graph
of this session (as sna's coord= reuse: the same people in the same
places across two relations). Nodes with no match keep their place.
One undo step.

**Arguments**

- `fromGraph`: name of the other graph to take positions from
- `field`: node field that must match between the two graphs

Example: copyLayout("contiguity")

### `evaluateLinks(method='adamic_adar', hide=0.1, seed=0, show=True, fields=None)`

Tests how well predictLinks would have done: it hides a share of the
edges, scores the unlinked pairs from what's left, and reports precision
(of the top-scored pairs, as many as were hidden, how many are hidden
edges) and AUC (how often a hidden edge outscores a pair that was never
linked; 0.5 is chance). The graph isn't changed. Returns {"precision",
"auc", "hidden"}, or one such dict per method for "all"; "hidden" is
the set of hidden edges, for scoring the split yourself (remove them,
then predictLinks(pairs=...)).

**Arguments**

- `method`: as in predictLinks: "adamic_adar", "jaccard", "common", "resource", "pa", "sbm" or "embedding" (its vectors come from the edges left after hiding, so the hidden ones never leak in); "all" compares the first four
- `hide`: share of the edges to hide, 0 to 1
- `seed`: random seed for choosing the hidden edges
- `show`: true prints the results
- `fields`: as in predictLinks: node fields whose shared values count as shared neighbors

Example: evaluateLinks(fields=[dept]) shows whether the attributes help

### `geoVectors(edges=None, lat=None, lon=None)`

Stores each edge's compass bearing (degrees from north, from node1 to
node2) in `bearing` and its great-circle length in `km`, and summarizes
the edges: their mean length and its standard deviation, and the resultant
vector (the edges added up as arrows, as east and north kilometres) with
its size and bearing. Returns the summary as a dict.

**Arguments**

- `edges`: the edges to summarize (default: all)
- `lat`: node field holding latitude (default: found as geoLayout finds it)
- `lon`: node field holding longitude (default: found as geoLayout finds it)

Example: geoVectors(lat=y, lon=x)

### `kBrace(k=2)`

The k-brace: what's left after repeatedly removing every edge whose two
ends have fewer than k neighbors in common (an edge's embeddedness),
ignoring direction. Weakly embedded ties go; the dense core stays. (It
equals the (k+2)-truss: each remaining edge lies in at least k triangles.)
Returns the edges.

**Arguments**

- `k`: neighbors in common each remaining edge's ends need

Example: showOnly(kBrace(2))

### `makeBarabasiAlbertAging(n, m, aging=1.0, seed=0)`

Grows a preferential-attachment network in which old nodes lose their
appeal: each new node links to existing ones chosen with probability
proportional to degree x age^-aging (age in steps since the node arrived;
Dorogovtsev and Mendes' model). The field `born` records the step each
node and edge arrived (0 for the starting clique), for revealUpTo.

**Arguments**

- `n`: how many nodes
- `m`: how many edges each new node brings
- `aging`: how fast appeal fades: 0 is plain Barabasi-Albert; larger values favor recent nodes
- `seed`: random seed (the same seed gives the same graph)

### `makeComplete(n)`

Replaces the graph with a complete graph: n nodes, each linked to
every other (R's make_full_graph). Nodes are drawn on a ring.

**Arguments**

- `n`: how many nodes

### `makeDuplicationDivergence(n, p, seed=0)`

Grows a network by duplication and divergence (Ispolatov et al.
2005; networkx's duplication_divergence_graph), a model of gene
duplication in protein networks: from two linked nodes, a random node
is copied and the copy keeps each of its links with chance p; a copy
that keeps none is dropped. Low p gives hubs and many small degrees.

**Arguments**

- `n`: how many nodes
- `p`: the chance a copy keeps each link, above 0 and at most 1
- `seed`: random seed (the same seed gives the same graph)

Example: makeDuplicationDivergence(500, 0.4)

### `makeGeometricRandom(n, radius, seed=0)`

Scatters nodes in the unit square and links every two closer than a radius
(a random geometric graph: sensor and contact networks). Nodes are drawn
where they fell.

**Arguments**

- `n`: how many nodes
- `radius`: link distance, as a share of the square's side
- `seed`: random seed (the same seed gives the same graph)

### `makeLattice(dims, circular=False, neighbors=None)`

Replaces the graph with a lattice of any number of dimensions (R's
make_lattice): makeLattice([5, 5, 5]) is a 5 x 5 x 5 cube of 125
nodes, each linked to its neighbors along each axis. One or two
dimensions are drawn as a line or grid; more are laid out. Each node
keeps its place in the fields grid_row and grid_col (grid_col alone
for a line) or grid_dim0, grid_dim1, ... (three or more dimensions).

**Arguments**

- `dims`: the size along each dimension, a list (or one number for a path)
- `circular`: true joins each row's ends (a ring, torus, ...)
- `neighbors`: how many neighbors a node inside the lattice has: 2 x dimensions (along the axes, the default) or 3^dimensions - 1 (diagonals too: 8 on a grid, the Moore neighborhood, king's moves)

Example: makeLattice([5, 5, 5])

### `makePowerlawCluster(n, m, p, seed=0)`

Grows a scale-free network with clustering (Holme and Kim): preferential
attachment, with triangle-closing edges mixed in.

**Arguments**

- `n`: how many nodes
- `m`: how many edges each new node brings
- `p`: chance each preferential edge is followed by a triangle-closing one
- `seed`: random seed (the same seed gives the same graph)

### `makeStar(n)`

Replaces the graph with a star: node nd0 in the middle, linked to
the n - 1 others around it (R's make_star(n, mode="undirected")).

**Arguments**

- `n`: how many nodes, the center included

### `makeWattsStrogatz(n, k, p, seed=0, endpoints=False)`

Replaces the graph with a Watts-Strogatz small world: nodes on a ring, each
linked to its nearest neighbors, then each edge rewired at random. Nodes
are drawn on the ring.

**Arguments**

- `n`: how many nodes
- `k`: how many nearest neighbors each node is linked to
- `p`: chance each edge is rewired (0 keeps the ring lattice; 1 is close to random)
- `seed`: random seed (the same seed gives the same graph)
- `endpoints`: true: p is the chance for each end of an edge, as in igraph's sample_smallworld (R), which moves about 1-(1-p)^2 of the edges; k must then be even (k/2 is R's nei)

Example: makeWattsStrogatz(100, 10, 0.05, endpoints=true)

### `mds(dims=2, weight=None, name='mds', matrix=None)`

Places the nodes by classical multidimensional scaling of their
shortest-path distances (or of a matrix= of distances), storing the
coordinates in fields mds1, mds2, ...
and returning them as a list. Unreachable pairs count as one more than the
longest distance. scatterLayout(mds1, mds2) draws them. (mdsLayout() is
different: it scales edge weights, with every other pair at distance 1.)

**Arguments**

- `dims`: how many dimensions (coordinates per node)
- `weight`: edge field read as a distance (default: none, distances in hops)
- `name`: prefix for the coordinate fields: name1, name2, ...
- `matrix`: distances to scale instead (R's cmdscale): a node matrix such as structuralDistance(), or a square matrix in the order of g.nodes

### `pca(data, dims=2, center=True, scale=False, name='pc')`

Principal components (a singular value decomposition) of a numeric
table. With node fields as the columns, stores each node's scores in
fields pc1, pc2, ...; with your own rows (a list of lists or dicts, or
a dict of them by row name, such as a triadCensus of many networks)
returns the scores. Prints the share of variance (with
center=false, of the sum of squares) each component holds. Returns a
dict: d (singular values), explained (shares), loadings ({column:
[weights per component]}) and scores (per row; by row name when data
is a dict). Signs are set so each component's largest loading is
positive.

**Arguments**

- `data`: a list of node fields (e.g. [degree, betweenness]), or rows of numbers
- `dims`: how many components to keep
- `center`: true subtracts each column's mean first (PCA); false decomposes the table as it is (R's svd())
- `scale`: true divides each column by its standard deviation too (a PCA of correlations)
- `name`: prefix of the node fields: name1, name2, ...

Example: pca([degree, betweenness, closeness])

### `readNames(filename, field='name')`

The nodes whose name (or other field) appears in a text file: one per
line, or separated by commas, semicolons, tabs or spaces. Says how many
listed names matched no node. showOnly(readNames("keep.txt")) keeps just
them (Gephi's FilterFromFile).

**Arguments**

- `filename`: the text file of names
- `field`: node field to match the names against

### `weightedBridging(weight='weight', name='wbridging')`

Bridging centrality for weighted networks: a strong tie (big weight) counts
as a short one (distance 1/weight), so shortest paths prefer strong ties.
Stores weighted betweenness (raw, direction ignored) x bridging_coef.
Edges with weight 0 or less are left out. The weighted betweenness on its
own is the computed field `wbetweenness` (normalized, following
direction).

**Arguments**

- `weight`: edge field holding the tie strengths
- `name`: node field to store the result in

## More clustering: Chinese Whispers, MCL, DBSCAN, MCODE, overlapping communities

### `chineseWhispersClusters(iterations=20, weight=None, seed=0, name='cw_class')`

Finds communities by Chinese Whispers (Biemann 2006): every node starts
in its own class and repeatedly takes the class with the most (weighted)
ties among its neighbors. Fast and parameter-free; the number of
communities isn't chosen in advance. Returns the communities.

**Arguments**

- `iterations`: how many rounds of updates (default 20)
- `weight`: an edge field of tie strengths (default: unweighted, every tie counts 1)
- `seed`: seed for the update order (default 0; None varies the result)
- `name`: node field to store the community in, 0 = largest (default "cw_class")

### `cliquePercolationClusters(k=3)`

Finds overlapping communities by clique percolation (Palla et al. 2005):
a community is a chain of k-cliques that share k-1 nodes, so a node can
be in several (and many nodes are in none). Stores cpm_classes (e.g.
"0;2"; "" for none) and cpm_count; returns the communities, largest
first. showOverlaps(...) draws them.

**Arguments**

- `k`: clique size, 2 or more (default 3)

### `dbscanClusters(fields=('x', 'y'), eps=None, minPts=4, name='dbscan_class')`

Groups nodes that lie close together on screen with DBSCAN (Ester et
al. 1996): a cluster is a dense region (at least minPts nodes within eps
of each other), and nodes in sparse areas are noise (class -1). Returns
the clusters.

**Arguments**

- `fields`: numeric node fields to measure distance in (default: the positions, x and y). Fields aren't rescaled, so give them comparable ranges
- `eps`: the neighborhood radius (default: picked from the knee of the sorted k-distance curve, and printed)
- `minPts`: how many nodes make a dense region (default 4)
- `name`: node field to store the cluster in (default "dbscan_class")

Example: dbscanClusters((degree, pagerank))

### `egoSplitClusters(resolution=1.0, smallest=2, seed=0, weight=None)`

Finds overlapping communities by ego-splitting (Epasto, Lattanzi and
Paes Leme, KDD 2017): each node is split into one copy per group of its
neighbors that know each other (family, work, school), each edge joins
the right copies, Louvain clusters the copies, and a node belongs to
every community one of its copies lands in. Unlike clique percolation,
every connected node gets at least one community. Stores ego_classes
("0;2") and ego_count; returns the communities, largest first.
showOverlaps(ego_classes) draws them. Direction is ignored.

**Arguments**

- `resolution`: Louvain's resolution, as for louvainClusters (default 1; higher gives smaller communities)
- `smallest`: communities of fewer nodes than this are dropped (default 2)
- `seed`: seed for Louvain (default 0)
- `weight`: an edge field of tie strengths for Louvain (default: unweighted, every edge 1)

### `kCentersClusters(k, restarts=5, weight=None, seed=0, name='kcenter_class')`

Splits the network into k clusters around k central nodes
(scikit-network's KCenters): the centers are spread out, each node
joins the center whose personalized PageRank ranks it highest, and
each cluster's center moves to the member its own PageRank ranks
highest, until the centers settle. Of several random starts, the one
with the highest modularity is kept. Directions are ignored. Nodes
that can't reach a center get -1. Prints the centers and returns the
clusters.

**Arguments**

- `k`: how many clusters
- `restarts`: how many random starts to try
- `weight`: an edge field of tie strengths (default: unweighted, every tie counts 1)
- `seed`: random seed for the starting centers
- `name`: node field to store the cluster in, 0 = largest

Example: kCentersClusters(3)

### `kmeansClusters(fields, count, seed=0, name='kmeans_class')`

Splits the nodes into count groups by k-means on numeric node
fields (Lloyd's algorithm from k-means++ starts, the best of 10): each
node joins the group whose mean is nearest, so groups are compact
balls. Fields aren't rescaled, so give them comparable ranges. Nodes
without a number in every field get -1. clusterQuality helps choose
count. Returns the groups.

**Arguments**

- `fields`: numeric node fields (coordinates, embed() vectors, triadPositions() counts, ...)
- `count`: how many groups
- `seed`: random seed for the starts
- `name`: node field to store the group in (default "kmeans_class")

Example: kmeansClusters([x, y], 5)

### `linkCommunities(threshold=None, smallest=2)`

Finds overlapping communities by clustering edges (Ahn, Bagrow &
Lehmann 2010): two edges sharing a node are similar when their other
ends have similar neighborhoods; edges are merged by single linkage and
the dendrogram is cut. Each edge gets link_class; a node belongs to the
communities of its edges (link_classes "0;3", link_count). Returns node
communities, largest first.

**Arguments**

- `threshold`: the similarity (0-1) to cut the dendrogram at (default: where partition density is highest)
- `smallest`: communities of fewer edges than this are dropped (link_class -1; default 2)

### `mclClusters(inflation=2.0, expansion=2, loops=True, iterations=100, name='mcl_class', weight=None)`

Finds clusters by the Markov Cluster algorithm (MCL, van Dongen 2000):
random walks are expanded and then "inflated" until flow stays inside
clusters. Works on connected pieces of up to 3000
nodes. Returns the clusters.

**Arguments**

- `inflation`: the granularity, more than 1 (1.2 to 5, default 2): higher gives more, smaller clusters
- `expansion`: how many steps each random walk is expanded by, 2 or more (default 2)
- `loops`: true (default; recommended) adds self loops
- `iterations`: the most rounds to run before stopping (default 100)
- `name`: node field to store the cluster in (default "mcl_class")
- `weight`: an edge field of tie strengths (default: unweighted, every edge 1)

### `mcodeClusters(degreeCutoff=2, scoreCutoff=0.2, haircut=True, fluff=False, fluffDensity=0.1, kCore=2, maxDepth=100, name='mcode_class')`

Finds densely connected regions with MCODE (Bader & Hogue 2003), made
for protein complexes in interaction networks. Each node is weighted by
the density of the highest k-core of its neighborhood; complexes grow
from the heaviest seeds. Defaults are the paper's. Also stores
mcode_score (the node weight); returns the complexes, best first, and
prints their scores (density x size).

**Arguments**

- `degreeCutoff`: nodes with fewer neighbors than this are not scored (default 2)
- `scoreCutoff`: complexes grow through neighbors weighing at least (1 - scoreCutoff) of the seed's (default 0.2)
- `haircut`: true (default) trims each complex to its kCore-core
- `fluff`: true adds dense neighbors to each complex (default false)
- `fluffDensity`: how dense a neighbor's neighborhood must be for fluff (default 0.1)
- `kCore`: complexes without a k-core of at least this k are dropped (default 2)
- `maxDepth`: how many steps from the seed a complex may grow (default 100)
- `name`: node field for the complex, 0 = best scoring, -1 = in none (default "mcode_class")

### `nonBacktrackingClusters(count=None, seed=0, name='nb_class')`

Finds communities by spectral clustering with the non-backtracking
matrix (Krzakala et al. 2013): unlike the adjacency or Laplacian, it
keeps working in sparse networks right down to the limit where
communities can be detected at all, and the number of its real
eigenvalues outside the bulk says how many groups there are. Direction
and weights are ignored. Up to 2000 nodes. Returns the communities.

**Arguments**

- `count`: how many communities (default: as many as the spectrum shows)
- `seed`: seed for the clustering (default 0)
- `name`: node field to store the community in, 0 = largest (default "nb_class")

### `showOverlaps(communities, hulls=False, unassigned='lightgray', palette=None)`

Shows overlapping communities: each gets its own color, a node in one
takes that color, a node in several is drawn as a pie with a slice per
community. removePies() goes back to plain nodes.

**Arguments**

- `communities`: the result of cliquePercolationClusters() or linkCommunities(), any set of sets, or a field listing them (cpm_classes, link_classes, or a class field)
- `hulls`: true also shades each community
- `unassigned`: color for nodes in no community (default "lightgray")
- `palette`: a color scale or a list of colors for the communities (default: distinct colors)

### `slpaClusters(iterations=20, threshold=0.1, seed=0, name='slpa')`

Finds overlapping communities by SLPA, speaker-listener label
propagation (Xie, Szymanski & Liu 2011): label propagation in which
every node remembers every label it has heard, so a node between groups
keeps several. Stores <name>_classes ("0;2"), <name>_count and
<name>_class (each node's main community, for comparing with
partitions). showOverlaps(slpa_classes) draws them. Direction and
weights are ignored. Returns the communities.

**Arguments**

- `iterations`: how many rounds of label propagation (default 20)
- `threshold`: the share of a node's memory a label needs for the node to belong to it (0-0.5, default 0.1); higher gives fewer overlaps (0.5 or more: none)
- `seed`: seed for the propagation (default 0; None varies the result)
- `name`: prefix for the fields (default "slpa")

## Comparing layers (multiplex), edge curvature, how sure a centrality ranking is

### `centralityRange(measure='betweenness', trials=50, drop=0.1, top=10, seed=0, show=True)`

Asks how much a centrality ranking depends on the exact edges: it
recomputes the measure many times, each time on a copy with a random
share of the edges removed (as if they had been missed when the data was
collected). Node fields <measure>_low and <measure>_high get the 5th and
95th percentiles, <measure>_top the share of trials in which the node was
in the top `top`. A hub whose top share is near 1 is a safe call, one
near 0.5 could easily be another. The graph isn't changed. Returns
{name: (low, high)}.

**Arguments**

- `measure`: a computed node field (betweenness, pagerank, closeness, eigenvector, coreness, katz, ...)
- `trials`: how many times to recompute it (default 50)
- `drop`: the share of edges removed each time (default 0.1)
- `top`: how many top nodes count as "the top" (default 10)
- `seed`: random seed
- `show`: true prints the current top nodes with their ranges

Example: centralityRange(betweenness)

### `layerStats(kind, order=None, show=True)`

Compares the layers of a multiplex network: one set of nodes, several
kinds of edge told apart by an edge field (direction ignored). It
prints, per layer, the nodes with an edge in it, its edges, mean degree
and density; for each pair of layers the edge overlap (the share of pairs
linked in either that are linked in both, Jaccard) and the degree
correlation (do hubs in one layer have many edges in the other?). It
adds node fields `participation` (0 = all of a node's edges in one
layer, 1 = spread evenly over all of them) and `layercount` (layers it
has an edge in), and the edge field `multiplexity` (in how many layers
that pair is linked), so colorize(participation) or g.edges.width =
multiplexity show them. Returns {"layers": {layer: {...}}, "overlap":
{(l1, l2): share}, "correlation": {(l1, l2): r}}.

**Arguments**

- `kind`: the edge field whose values name the layers
- `order`: a list of layer values, setting their order (and leaving out the others; default: sorted)
- `show`: true prints the comparison

Example: layerStats(kind)

## Structure: bridges, cut nodes, backbones, directed graphs, mixing, comparing partitions

### `ancestors(node)`

Every node with a directed path to a node (upstream: what it depends
on or cites, transitively). Undirected edges count both ways.

**Arguments**

- `node`: the node to start from

### `assortativity(field=None, categorical=None, error=False)`

Degree assortativity of the graph (positive when hubs link to hubs,
negative when hubs link to small nodes), or homophily by a node field
(near 1 = ties stay within the same value, 0 = random mixing, negative =
ties cross values). Numeric fields use the correlation of values across
edges.

**Arguments**

- `field`: a node field (e.g. dept); default: measure by degree
- `categorical`: true treats a numeric field (a grade, a class number) as categories; false treats a text field's values as numbers (default: decided by the field's type)
- `error`: true returns (value, standard error), the error by a jackknife over edges, as graph-tool's assortativity gives it

Example: assortativity(dept, error=true)

### `blockModelClusters(count=4, show=True, name='blockmodel_class')`

Groups the nodes into positions of structurally equivalent nodes: nodes tied to the same others (in the same
directions), whether or not they're tied to each other, which is a
role (teacher, broker, follower), not a community. Profiles are
compared by correlation and merged by average-linkage clustering.
Stores each node's position in a node field (0 = largest) and returns
the positions, with the image matrix (the density of ties from each
position to each other; a dense diagonal means cohesive positions,
dense off-diagonals mean roles that serve each other) in .image. Try
colorize(blockmodel_class), then collapseBy(blockmodel_class) for the
reduced graph. Fine up to a couple of thousand nodes.

**Arguments**

- `count`: how many positions
- `show`: true prints the image matrix
- `name`: the node field for each node's position

### `bridges()`

bridges(): the edges whose removal would split a connected part of the
graph in two (direction ignored; a pair joined by parallel edges is never
a bridge). bridges().color = red shows the weak ties.

### `compareClusters(field1, field2=None, method='nmi', map=True)`

Says how well two partitions of the nodes agree, over the nodes that
have both values, or compares every pair in a list of them, as a table.
Two fields work for edge fields too.

**Arguments**

- `field1`: a field (e.g. louvain_class), or a list of fields to compare every pair of
- `field2`: the field to compare field1 with (leave out when field1 is a list)
- `method`: how to score agreement:

  ```
  "nmi"    normalized mutual information (0..1); rises with
           the number of groups even by chance
  "ami"    adjusted mutual information: NMI corrected for
           chance (0 = chance, 1 = identical; Vinh et al.
           2009), better when groups are small or many
  "ari"    adjusted Rand (0 = chance, 1 = identical);
           "rand" unadjusted
  "vi"     variation of information (0 = identical; a true
           distance, Meila 2007); "nvi" divided by log(n),
           so 0..1
  "zrand"  z-Rand (Traud et al. 2011): standard deviations
           above chance of the pairs grouped together in
           both; best for a partition against node
           attributes, or very different partitions
  "overlap"  the share of nodes in the same group once
           the groups are paired up to agree the most
           (graph-tool's partition_overlap; 0..1)
  ```

  and for overlapping communities (bigclam_classes, cpm_classes, ...; a partition field works too): "onmi" (overlapping NMI, McDaid et al. 2011) or "omega" (the omega index, an adjusted Rand for overlaps)
- `map`: with a list of 3 or more, true plots a map where results that agree sit close together (classical MDS of the distances; not with "zrand")

Example: compareClusters(louvain_class, dept)

### `cutNodes()`

cutNodes(): the nodes whose removal would split a connected part of the
graph (articulation points; direction ignored).

### `descendants(node)`

Every node reachable from a node along directed edges (downstream:
what depends on it, or what it leads to).

**Arguments**

- `node`: the node to start from

### `dyadCensus(by=None)`

Counts the pairs of nodes tied both ways (mutual), one way
(asymmetric) and not at all (null), as sna's dyad.census; an
undirected edge counts as a mutual pair. Returns {"mutual",
"asymmetric", "null"}.

**Arguments**

- `by`: a node field (e.g. dept): counts per pair of its values instead, as netUtils' dyad_census_attr: a table with a row per pair from <= to, holding asym_ab (one-way ties from -> to), asym_ba (to -> from; empty within a group), sym (mutual pairs) and null

Example: dyadCensus(by=dept)

### `feedbackEdges()`

feedbackEdges(): directed edges that close cycles (back edges of a
depth-first search, plus self-loops); removing or reversing them leaves
the directed part acyclic. A small set, not necessarily the smallest.

### `mainPath(name=None, weights='spc', method='local', routes=1)`

Finds the main path of a citation (or other flow) network: the chain
of directed edges that the most source-to-sink paths run through
(Hummon and Doreian's main path analysis; Batagelj 2003). Each directed
edge gets its traversal weight in an edge field. Edges closing cycles
(feedbackEdges()) are ignored. Returns the path's nodes and edges. In a
citation network with edges citing -> cited, it runs from recent work
back to the field's foundations.

**Arguments**

- `name`: the edge field for the traversal weights (default: named after weights)
- `weights`: how edges are weighted (splc and spnp are scaled so the largest is 1):

  ```
  "spc"   search path count: source-to-sink paths through
          the edge, as a share of all of them (0..1)
  "splc"  search path link count: paths from any node to
          a sink
  "spnp"  search path node pair: paths from any node to
          any node
  ```
- `method`: "local" starts at the strongest edge and extends both ways along the strongest edge, to a source and a sink (the key-route path); "global" finds the source-to-sink path with the largest total weight
- `routes`: with method="local", start from this many strongest edges and join their paths

### `mixingMatrix(field, show=True, normalized=False)`

Counts the edges between each pair of values of a node field
(dept1-dept1, dept1-dept2, ...), returned as {value: {value: count}}. A
directed edge counts once, in its source's row and its target's column
(advice up vs. down). An undirected edge counts both ways, so one
inside a value counts twice on the diagonal and the counts add up to
twice the edges: the block edge counts e_rs of a block model, as
networkx's attribute_mixing_matrix and graph-tool count them.

**Arguments**

- `field`: the node field (e.g. dept)
- `show`: true prints the counts as a table (with many values, only the 20 most common)
- `normalized`: true divides by the total, giving Newman's e_rs, the share of edge ends from value r to value s: modularity is the sum over r of e_rr - (sum over s of e_rs)^2

Example: mixingMatrix(dept, normalized=true)

### `percolation(order='random', bond=False, trials=10, seed=0, show=True, alpha=None, theory=False, core=None)`

Gives the size of the largest connected piece for every share of
nodes present, in one pass (the Newman-Ziff algorithm, Newman,
Networks, section 15.5): nodes are added back one at a time, in an
order, and the pieces they join are merged with union-find. Returns
[(phi, S)]: phi the share of nodes present (occupation probability),
S the largest piece as a share of all nodes. The graph isn't changed.
Direction is ignored.

**Arguments**

- `order`: "random" (failures; averaged over trials random orders), "degree" (the hubs are the last to come back, i.e. the first removed by an attack), a node field (highest removed first), or with bond=true "product": explosive percolation, where of two random candidate edges the one joining the smaller pieces goes in first (Achlioptas et al. 2009), so the giant piece appears late and suddenly
- `bond`: true occupies edges instead of nodes: phi is then the share of edges present
- `trials`: how many random orders to average over
- `seed`: random seed for the orders
- `show`: true charts the curve
- `alpha`: with bond=true, makes edges between hubs fail first: an edge joining nodes of degrees k and q stays with a chance proportional to (k q)^-alpha (Hooyberghs et al. 2010, studied on two-mode networks); default: no preference
- `theory`: true (random order only) adds the curve message passing predicts (Karrer, Newman and Zdeborova 2014), dashed, and prints the critical point two ways: Molloy-Reed <k>/(<k^2>-<k>) and 1/lambda of the non-backtracking matrix (better on real networks)
- `core`: k measures the k-core instead of the largest piece (k-core percolation, a sudden collapse for k >= 3; not with bond=true); default: the largest piece

### `reciprocity(method='arc', by=None, name='reciprocated')`

The share of directed edges whose reverse edge also exists (1 = every
tie returned). Undirected edges are left out.

**Arguments**

- `method`: "arc" counts edges; "dyad" counts pairs instead: mutual pairs / pairs with any tie (a -> b, b -> a is one mutual pair, where by edges it is two returned edges); "node" stores each node's share of its partners with whom ties go both ways in a node field; or sna's grecip measures (undirected edges count as mutual pairs): "dyadic" (pairs tied both ways or not at all / all pairs, sna's default), "dyadic.nonnull" (as "dyad"), "edgewise" (as "arc"), "edgewise.lrr" (log of edgewise / density), "correlation" (of i -> j with j -> i over ordered pairs)
- `by`: a node field (e.g. dept): returns a dict of the reciprocity inside each group (method "arc" or "dyad")
- `name`: the node field method="node" writes

### `spanningTree(maximum=False, weight='weight')`

Returns the edges of a minimum spanning tree (a forest if the graph is
in pieces) by edge weight: the cheapest backbone that keeps everything
connected.

**Arguments**

- `maximum`: true keeps the strongest ties instead, a good backbone when weight means strength
- `weight`: the edge field to use (e.g. km); None counts every edge the same

Example: showOnly(spanningTree(maximum=True))

### `transitiveReduction(name='redundant')`

In a directed acyclic graph, finds the edges implied by longer paths
(a -> c when a -> b -> c exists, and repeated edges), marks them in an
edge field and returns them, so transitiveReduction().visible = false
shows the backbone of a citation or dependency graph. Only directed
edges count; cycles are an error (see feedbackEdges).

**Arguments**

- `name`: the true/false edge field that marks redundant edges

### `transitivity(directed=False, measure=None, error=False)`

The share of connected triples that close into triangles (global
clustering coefficient; direction ignored).

**Arguments**

- `directed`: true gives the share of two-step paths i -> j -> k (i and k different) with a direct i -> k as well; undirected edges count both ways (cyclicity() is the share closed by k -> i)
- `measure`: one of sna's gtrans measures over ordered triples (undirected edges both ways): "weak" (as directed=true), "weakcensus" (the count of closed two-step paths), "strong" / "strongcensus" (share / count of triples where i -> j -> k holds exactly when i -> k does), "rank" (two- step paths whose i -> k weight is at least the smaller of the two), "correlation" (Dekker's: of the weights W with W squared, off the diagonal)
- `error`: true returns (value, standard error), the error by a jackknife over nodes, as graph-tool's global_clustering gives it (direction ignored)

Example: transitivity(error=true)

### `triadCensus(show=True, method='batagelj', panel=False, side='right', trials=0, null='degree', seed=0, by=None)`

Counts the 16 kinds of directed triads (Holland and Leinhardt): how
often three nodes form a cycle, a transitive triple, a star and so on.
Undirected edges count as mutual. Returns {type: count}, or with trials
{type: {"count", "random", "sd", "z"}}. In a graph with no directed
edges only 003, 102 (one edge), 201 (open triad) and 300 (triangle) can
occur: just those are shown and returned, edges are drawn without
arrows, and null="degree" swaps undirected edges.

**Arguments**

- `show`: true prints the types that occur
- `method`: "batagelj" is Batagelj and Mrvar's algorithm (2001) in numpy: fast on large sparse graphs, slower only when some nodes have very many neighbors; "networkx" counts with networkx's version of the same algorithm (a check)
- `panel`: true also draws the 16 types in a gallery panel beside the network, each with its count; clicking one selects the nodes in triads of that type (003, 012 and 102 have none to select)
- `side`: where the panel goes: "right", or "bottom" (in a row under the network)
- `trials`: 0, or how many random graphs to compare each count with (at least 2): z = (count - random mean) / random sd, red in the panel when far commoner than chance, blue when far rarer
- `null`: the random graphs: "degree" keeps every node's in- and out-degree (arc swaps, as motifCensus), so hubs alone don't make out- and in-stars stand out, but it breaks mutual pairs, so in a graph with many of them every type with one looks common; "man" keeps the numbers of mutual, one-way and empty pairs instead (U|MAN), but not degrees (in an undirected graph: the edge count, G(n, m)); "gnp" ties each pair (each ordered pair if directed) with the density as its chance, G(n, p), so the edge count varies and the spread is wider than U|MAN's
- `seed`: random seed for the random graphs
- `by`: a node field (e.g. dept): splits each type by the values of its three nodes, as netUtils' triad_census_attr: returns {"T021D-112": count, ...} with every possible class, the values listed by the nodes' places in the triad (for 021D the sender, then the two receivers); show prints the classes that occur. Not with panel or trials. Time grows with the sum of squared degrees

### `triadPositions(name='triadpos')`

Burt's (1990) triad position census: for every node, how many of the
triads it belongs to put it in each of the 36 positions of the 16
directed triad types (the sender of an out-star, the middle of a
transitive triple, the node left out of a one-edge triad, ...). Nodes
with alike counts play alike roles: give the fields to
hierarchicalClusters, kmeansClusters or concor(fields=). Undirected
edges count as mutual.
Stores <name>1 .. <name>36 and returns a table of the positions:
number, triad type, the node's ties out and in within the triad, the
total. Each node's counts add up to (n - 1)(n - 2) / 2.

**Arguments**

- `name`: the start of the 36 field names (default triadpos)

### `triadTest(weights=None, show=True)`

Compares the triad census with its exact expectation under U|MAN
(Holland and Leinhardt 1975): random graphs with the same numbers of
mutual, one-way and empty pairs. No simulation: the mean and the
covariance of the 16 counts come from formulas, so the z-scores are
exact where triadCensus(trials=, null="man") estimates them. With
weights, Wasserman and Faust's tau tests a model of which triads should
be common: tau = (w'T - w'E) / sqrt(w' C w) for counts T, expectation E
and covariance C; a large positive tau (above 1.65 or so) supports the
model. Undirected edges count as mutual pairs. Returns {"count",
"expected", "sd", "z"} (each {type: value}), "covariance" (16 x 16 as
{type: {type: value}}) and, with weights, "tau".

```
triadTest()
triadTest({"030T": 1, "120U": 1, "120D": 1, "300": 1, "021C": -1, "030C": -1})
```

**Arguments**

- `weights`: {type: weight} (other types weigh 0) or 16 numbers in TRIAD_TYPES order (003, 012, 102, 021D, ...)
- `show`: true prints the table (and tau)

## Cohesive subgroups, Krackhardt hierarchy, CONCOR/REGE positions, line graphs, sliding windows

### `clusterQuality(field, data)`

How well a partition separates the nodes in some data, to choose
the number of groups: the mean silhouette (for each node, how much
nearer it is to its own group than to the next nearest, -1 to 1;
Rousseeuw 1987; a node alone in its group scores 0) and the
Calinski-Harabasz index (spread between groups over spread within,
each per degree of freedom; higher is better). Both read the distances
between nodes, so they suit Euclidean data. Nodes with no group (-1)
are left out. Returns {"silhouette", "calinskiHarabasz", "groups"}.

```
for k in range(2, 7):
    hierarchicalClusters([ca1, ca2], "ward", k)
    print(k, clusterQuality(hclust_class, [ca1, ca2]))
```

**Arguments**

- `field`: the node field holding each node's group
- `data`: numeric node fields (Euclidean distances between their values) or a node matrix of distances (structuralDistance())

### `concor(splits=1, iterations=50, name='concor_class', fields=None)`

Split the nodes into positions by CONCOR (Breiger, Boorman and
Arabie 1975): correlate the nodes' tie profiles (whom each sends to
and receives from), then correlate the correlations again and again
until every entry is +1 or -1, which splits the nodes in two. Returns
the positions; showMatrix(order=concor_class) shows the blocks. Nodes
with identical profiles always end up together.

**Arguments**

- `splits`: how many times to split: 1 gives 2 positions, 2 splits each half again (4 positions), and so on
- `iterations`: the most rounds of correlating per split
- `name`: the node field that gets each node's position (0 = largest)
- `fields`: node fields to correlate instead of the tie profiles (a node-by-feature table, such as triadPositions()'s counts); nodes without a number in each are left out

### `crowds(seed=0, name='crowd')`

Find dense peer groups the way Moody's CROWDS does (Moody 2001,
"Peer influence groups: identifying dense clusters in large
networks"), without being told how many. First every node gets random
positions that are averaged with its neighbours' a few times
(recursive neighbourhood means), so tightly tied nodes end up close
together, and nearby nodes form starting groups. Then nodes move to a
neighbouring group, and groups merge, whenever that raises the
modularity, until nothing does. Directions and weights are ignored.
Prints the number of groups and the modularity. Returns the groups.

**Arguments**

- `seed`: random seed, for repeatable results
- `name`: the node field that gets each node's group (0 = largest)

### `cyclicity()`

cyclicity(): the share of two-step paths i -> j -> k (i and k
different) that lead back, k -> i: high when ties go round in cycles,
0 in a pure hierarchy. Undirected edges count both ways. Compare
transitivity(directed=true), the share closed forwards by i -> k.

### `factions(count=4, restarts=10, seed=0, name='faction')`

Split the nodes into a given number of groups that are as close as
possible to the ideal of factions, every group fully tied inside and
no ties between groups, as UCINET's FACTIONS does. The fit is the
correlation between the ties and that ideal pattern over all pairs of
nodes (1 = perfect factions); a tabu search moves one node at a time
to the group that raises it most, and the best of several random
starts is kept. Prints the fit and the errors (missing ties inside
groups plus ties between them). Ties count as present or absent;
on a directed graph each direction is its own pair. Returns the
groups; showMatrix(order=faction) shows the blocks.

**Arguments**

- `count`: how many groups
- `restarts`: how many random starts (the best is kept)
- `seed`: random seed, for repeatable results
- `name`: the node field that gets each node's group (0 = largest)

### `hierarchicalClusters(similarity='structural', linkage='average', count=4, name='hclust_class', weight=None)`

Group nodes by agglomerative clustering: start with each node alone
and keep merging the two most similar groups. Returns the groups;
showDendrogram() then draws the tree and showMatrix(order="dendrogram")
the matrix in its leaf order.

**Arguments**

- `similarity`: "structural" (correlation of tie profiles), "rege" (regular equivalence, as rege()), "hops" (fewer steps apart is more similar), any square matrix of similarities in the order of g.nodes (for distances, pass their negatives), a node matrix of distances (structuralDistance(), distances()), or a list of numeric node fields: Euclidean distances between the nodes' values (nodes without a number in each are left out, in group -1)
- `linkage`: "average" (mean similarity between the groups), "single" (most similar pair: long chains), "complete" (least similar pair: tight groups) or "ward" (the merge that adds least to the spread within groups; for Euclidean distances, R's ward.D2)
- `count`: how many groups to cut the tree into
- `name`: the node field that gets each node's group (0 = largest)
- `weight`: for "structural": an edge field of tie values, so profiles compare values, not just ties

Example: hierarchicalClusters("rege", "complete", 3)

### `kPlexes(k=2, smallest=None, limit=1000)`

Find the k-plexes (Seidman and Foster 1978): the largest groups in
which every member is tied to all but at most k-1 of the others, so
one or two missing ties don't break a group up. Returned largest
first. Direction is ignored. The search grows quickly with k and with
dense graphs: raise smallest if it says it stopped early.

**Arguments**

- `k`: each member may miss ties to at most k-1 others (k=1: cliques)
- `smallest`: the least group size kept (default: 2k-1 and at least 3, so every pair in a group is at most two steps apart)
- `limit`: the most groups to return

Example: kPlexes(2, smallest=4)

### `krackhardt()`

krackhardt() scores how close the directed graph is to a pure
hierarchy (an out-tree, edges pointing from boss to subordinate) on
Krackhardt's (1994) four dimensions, each 1 for an out-tree:

```
connectedness  share of pairs joined at all (direction ignored)
hierarchy      1 - share of pairs reaching each other both ways
               among pairs where one reaches the other
efficiency     1 - ties beyond the n - 1 needed to stay
               connected, out of the most there could be
lubness        share of pairs with a least upper bound: a common
               boss that every other common boss reaches
```

Undirected edges count both ways. Returns a dict (None where a score
has nothing to measure). Up to 2000 nodes.

### `lambdaSets(k=2, name='lambda_class')`

Find the lambda sets (Borgatti, Everett and Shirey 1990): groups of
nodes that no cut of fewer than k edges (anywhere in the graph) can
separate, so ties between members are hard to break even if the group
has few ties inside. Returns the sets, largest first. Direction is
ignored and parallel edges count once. Uses networkx's
k_edge_components.

**Arguments**

- `k`: the level: the fewest edges a cut needs to separate members
- `name`: the node field that gets each node's set (-1 for none)

### `lineGraph(name=None)`

Open the line graph in a new tab: a node for each edge, linked when
the two edges share an end (in a directed graph, when one edge ends
where the other starts). Edge fields become node fields and each node
sits midway along its edge, so betweenness() there ranks the edges.
Parallel edges merge. use() goes back. Uses networkx's line_graph.

**Arguments**

- `name`: the new tab's name (default: "line graph")

### `localBridges(k=3, name='bridge_span')`

Return the local bridges (Granovetter 1973): ties whose two ends
have no other path between them shorter than k steps, the weak ties
that carry news between circles (bridges(), which have no other path
at all, are among them). Direction is ignored.

**Arguments**

- `k`: the least span a tie needs to count as a local bridge
- `name`: the edge field that gets every edge's span: the length of the shortest other path between its ends (2 when the ends share a neighbor, 1 for a parallel edge, -1 when there is none)

### `nClans(n=2, smallest=3, limit=1000)`

Find the n-clans (Mokken 1979): n-cliques whose members are still
within n steps of each other using only paths inside the group, so the
group doesn't lean on outsiders to be close. Returned largest first.
Direction is ignored.

**Arguments**

- `n`: the most steps apart members may be
- `smallest`: leave out groups with fewer members than this
- `limit`: the most groups to return

### `nCliques(n=2, smallest=3, limit=1000)`

Find the n-cliques (Alba 1973): the largest groups whose members are
all within n steps of each other, counting paths through nodes outside
the group too. Returned largest first. A path a-b-c-d has the
2-cliques {a,b,c} and {b,c,d}. Direction is ignored. nClans(n) keeps
only those that are close on their own.

**Arguments**

- `n`: the most steps apart members may be (1 gives ordinary cliques)
- `smallest`: leave out groups with fewer members than this
- `limit`: the most groups to return

### `rege(node=None, iterations=3, name='rege_score')`

Score how regularly equivalent each pair of nodes is (REGE, White
and Reitz 1983): two nodes are alike when they have ties of the same
kinds (in, out, of the same value) to nodes that are themselves
alike, e.g. two managers with different staff. Parallel edges add to
a tie's value, undirected edges count both ways.
hierarchicalClusters("rege") groups the nodes by it. Up to 300 nodes.

**Arguments**

- `node`: a node to compare with: rege(v1) stores each node's score with v1 in a field and returns the nodes most like v1. Default: return the matrix of scores (0..1) in the order of g.nodes
- `iterations`: rounds of refinement from all pairs alike (3 is usual)
- `name`: the node field that gets the scores when node is given (default rege_score)

### `simmelianTies(name='simmelian')`

Mark the Simmelian ties (Krackhardt 1999): ties that are returned
both ways and whose two ends also share a third person with whom both
have returned ties, i.e. ties inside a reciprocated triangle, which
are held to be the strongest and most stable. Undirected edges count
as returned. Returns those edges.

**Arguments**

- `name`: the edge field set true on Simmelian ties

Example: simmelianTies().color = red

### `slidingWindow(time=None, width=1, start=None, step=None, name=None)`

Look at the ties in a window of time. With start, open a new graph
(all the nodes, same places) of the ties in the window: slidingWindow(year,
5, start=1990) keeps ties with 1990 <= year < 1995, and parallel ties
merge into one edge whose weight is the sum of theirs (their number,
unweighted). With no start, slide the window from the first time to
the last and return each window's edges as a set.

**Arguments**

- `time`: an edge field of times (numbers or dates). Default: the existence ranges (addRange): a tie is in a window it overlaps
- `width`: the window's length: a number, or for dates days or a duration such as "2w", "3mo", "1y"
- `start`: where the one window starts (default: slide over all times)
- `step`: how far apart the sliding windows start (default: width)
- `name`: the new graph's name when start is given (default: "window <start>")

Example:

```
w = slidingWindow(year, 5)
showOnly(w[2])
```

### `structuralDistance(relation=None, weight=None)`

How differently two nodes are tied to everyone else, over one or
several relations (structural equivalence as a distance, sna's
sedist): each relation's tie matrix is standardized (minus its mean,
over its standard deviation, across all cells), the nodes' rows (ties
sent) and, for a relation with directed edges, columns (ties received)
are laid side by side, and the distance is Euclidean. 0 means the same
ties to the same people. Returns a node matrix: give it to
hierarchicalClusters, mds(matrix=) or clusterQuality.

```
D = structuralDistance(relation=kind, weight=weight)
hierarchicalClusters(D, "complete", 4)
```

**Arguments**

- `relation`: an edge field whose values are the relations (friend, task, ...); default: all edges are one relation
- `weight`: an edge field of tie values; default: each tie 1

### `tieChange(before, after, time=None, width=None)`

Compare the ties at two moments and return {"formed": ...,
"dissolved": ..., "kept": ...}, each a set of edges (a tie is a pair
of nodes, ordered for directed edges). Dissolved edges may be from a
saved state and no longer in the graph.

**Arguments**

- `before`: the first moment: a saved state's name (when both moments are states and time is not given) or a time
- `after`: the second moment, as before
- `time`: an edge field of times: takes the ties up to each time. Default: what exists at each time (ranges, addRange)
- `width`: take only ties in [t, t + width) at each moment (a number, or a duration such as "1y" for dates)

Example:

```
ch = tieChange(1999, 2000)
ch["formed"].color = green
```

### `transitiveClosure(name=None)`

Open a copy of the graph in a new tab with an edge added from every
node to every node it can reach (in an undirected graph, between every
pair in the same piece), marked implied = true; the original edges
stay. use(name) goes back (the message names the original). Uses
networkx's transitive_closure.

**Arguments**

- `name`: the new tab's name (default: "closure")

## Centralization, reach, power and group centrality; ego-network composition (UCINET)

### `approxBetweenness(samples=500, seed=0, cutoff=None, edges=False, name='approx_betweenness', normalized=False)`

Betweenness estimated from shortest paths out of a random sample of
source nodes (Brandes & Pich 2007), scaled up so that on average it equals
the exact value (same scale as betweenness, not normalised). Seconds where
the exact betweenness field takes minutes on 100k nodes; the top nodes come
out the same, small values are noisier. The betweenness field itself stays
exact. Stored (in a field of its own) and returned.

```
approxBetweenness(500)
approxBetweenness(500, cutoff=3)
approxBetweenness(edges=true)
approxBetweenness(None, normalized=true)
```

**Arguments**

- `samples`: how many source nodes (more: closer to exact; none or the number of nodes: exact)
- `seed`: the same seed picks the same sources
- `cutoff`: count only paths of at most this many steps (needs igraph)
- `edges`: true: edge betweenness, in an edge field
- `name`: field to store it in
- `normalized`: true divides by the number of pairs, as networkx's betweenness_centrality does: (n-1)(n-2)/2 for nodes, n(n-1)/2 for edges (not halved when edges are directed); with samples=None it is networkx's exact value. Default: raw counts, like the betweenness field

### `centralization(field='degree', normalize='freeman')`

Freeman's (1979) centralization of the whole graph: how far the most
central node stands above all the others, sum(max - value) over the nodes,
divided by the largest that sum can be on any graph of this size (reached
by a star). 1: a star, everything through one node; 0: every node equally
central (a cycle).

```
centralization(degree)
centralization(betweenness)
centralization(closeness)
centralization(eigenvector)
```

indegree and outdegree use the directed maximum (n-1)^2, degree on a
directed graph (in + out) 2(n-1)(n-2). Weighted degree is
measured against the same total weight T on a star: instrength and
outstrength against (n-1) x T (one node receives, or sends, everything;
(n-2) x T as for strength when no edge is directed), strength against
(n-2) x T. For any other numeric field there is no known maximum, so it
divides by (n - 1) x (max - min), the observed range (says so when it
does).

**Arguments**

- `field`: the numeric node field to measure, e.g. degree, betweenness, closeness, eigenvector, indegree, strength
- `normalize`: which maximum degree and eigenvector are divided by (betweenness and closeness are the same in all three):

  ```
  "freeman"  the default: the largest value a graph of
             this size can reach (degree as sna and
             igraph's centr_degree(loops=FALSE);
             eigenvector of unit length against a star)
  "igraph"   igraph's defaults: degree counts a self
             loop on every node (centr_degree, n(n-1));
             eigenvector scaled to max 1, against n-2
             (n-1 directed) (centr_eigen)
  "sna"      sna's centralization(): degree as
             "freeman"; eigenvector of unit length
             against (n-2)/sqrt(2) (n-1 directed)
  ```

Example:  centralization(eigenvector, normalize="igraph")

### `egoStats(field=None, nodes=None, mode='both', write=False, name='ego')`

Describes every node's ego network (the node, its alters = neighbors, and
the ties among them), one row per ego, as UCINET's Ego Networks does (Burt
1984; Marsden 1987):

```
size        number of alters
ties        pairs of alters tied to each other (either direction)
pairs       pairs of alters, size (size - 1) / 2
density     ties / pairs
broker      pairs of alters not tied (holes ego bridges); nbroker = broker / pairs
reach2      share of the other nodes within two steps of ego
reach_eff   nodes within two steps / size (new contacts per direct one)
```

With a field, the alters' composition: a count per value (n:value) and
share (p:value), heterogeneity (Blau 1 - sum p^2), iqv (Blau scaled to
0..1 by the field's number of values), diversity (Shannon's -sum p ln p,
as egor's alts_diversity_entropy), same (share of alters with ego's
value) and ei (E-I for ego: (different - same) / size). For a numeric
field instead: alter_mean and absdiff (mean |ego - alter|). Returns the
table.

```
egoStats()
egoStats(dept, nodes=[v1, v2])
egoStats(dept, write=true)        # also store the numbers in ego_size, ego_density, ...
```

**Arguments**

- `field`: node field whose values among the alters to describe (default: none, structure only)
- `nodes`: the egos to describe (default: all nodes)
- `mode`: for directed graphs: "both", "out" (whom ego names) or "in" (who names ego)
- `write`: true also stores each column as a node field
- `name`: prefix for those fields: name + "_" + column

### `groupCentrality(nodes)`

How central a set of nodes is as a group (Everett & Borgatti 1999), e.g. a
team or the nodes keyPlayers picks:

```
degree       share of the nodes outside the group tied to a member
closeness    nodes outside / total distance from the group (nearest member)
betweenness  share of pairs outside the group whose shortest paths go
             through a member (counted fractionally)
```

Direction and weights are ignored. Degree and closeness from networkx's
group_* functions; betweenness from the compiled path kernel when it is
there (on disconnected graphs networkx's value depends on the group's order).
Returns {"degree": ..., "closeness": ..., "betweenness": ...}.

```
groupCentrality([v1, v2, v3])
groupCentrality(dept == "Sales")
```

**Arguments**

- `nodes`: the group: a list or set of nodes (it must leave some nodes outside)

### `kBetweenness(k=2, name='kbetweenness')`

Betweenness counting only shortest paths of at most k steps (Borgatti &
Everett 2006: brokerage that matters locally, since long chains rarely
carry anything). Like betweenness it counts each pair once in an
undirected graph; directed edges are followed forwards. With k as large as
the diameter it equals betweenness. Written as Brandes' algorithm with the
search cut off at k steps. Stored and returned.

```
kBetweenness(2)
sortBy(kbetweenness)[-5:]
```

**Arguments**

- `k`: longest path, in steps, that counts (1 or more)
- `name`: node field to store it in

### `powerCentrality(beta, name='power')`

Bonacich's (1987) power centrality, c = alpha (I - beta A)^-1 A 1, scaled
(alpha) so the squares of the values add up to the number of nodes.
Directed edges count for the sender. Stored and returned, with .beta and
.limit.

```
powerCentrality(0.1)
powerCentrality(-0.2)
```

**Arguments**

- `beta`: above 0: being tied to well-connected nodes makes you central (like eigenvector centrality as beta nears 1/lambda); below 0: being tied to nodes with few other options gives you power (exchange networks); 0: degree. |beta| must be below 1/lambda, the adjacency matrix's largest eigenvalue (returned as .limit)
- `name`: node field to store it in

### `reachCentrality(k=2, mode='out', name='reach')`

Stores each node's share of the other nodes it reaches within k steps
(Borgatti 2006: who spreads something furthest in a few steps), and in
"dw" + name the distance-weighted reach, the mean over the other nodes of
1/distance (0 for unreachable), so a node 1 step away counts 1, 2 steps
1/2, ... Returns the reach field.

```
reachCentrality(2)
highest(reach, 5)
```

**Arguments**

- `k`: most steps away a node can be and still count (1 or more)
- `mode`: "out" follows directed edges forwards (spreading), "in" backwards, "both" either way
- `name`: node field for the reach (the distance-weighted reach goes in "dw" + name)

## Signed networks: balance scores, signed degree and centralities, signed blockmodels (signnet)

### `balanceScore(method='triangles', sign='sign', rounds=1000, seed=0, trials=0, null='shuffle')`

How balanced a signed network is, from 0 to 1 (1: perfectly
balanced), as signnet's balance_score. Direction is ignored.

```
triangles    the share s of triangles with an even number of
             negative ties (+++ and +--); .index holds 2s - 1,
             tr(A^3) / tr(|A|^3), which runs from -1 to 1
walk         sum exp(eigenvalues of the signed adjacency matrix) /
             the same for the unsigned one: closed walks of every
             length, balanced ones counting +1 and unbalanced ones -1,
             shorter walks weighing more (Estrada & Benzi 2014)
frustration  1 - 2 L / m, where L, the frustration index, is the
             fewest ties whose removal leaves two camps with
             positive ties inside and negative ties between (Aref &
             Wilson 2018), and m the number of linked pairs
```

The frustration index is NP-hard: GUESS searches for it (local moves
from many starts), so it is an upper bound, as signnet's; the count is
printed. With trials, the score is compared with random copies of the
network: null="shuffle" shuffles the signs over the same ties,
"rewire" rewires the positive and the negative ties separately,
keeping each node's positive and negative degree. The copies' mean
and sd, z and the share p of copies at least as balanced (counting
the network itself) are printed and kept as .null (the scores), .z
and .p. signedTriads() lists the triangles; structuralBalance() the
camps of a spanning tree.

**Arguments**

- `method`: "triangles", "walk" or "frustration"
- `sign`: the edge field of signs: +1/-1, or "+"/"-"
- `rounds`: for frustration: how many starts and perturbations to try
- `seed`: random seed for frustration's search and the null copies
- `trials`: how many random copies to compare with (0: none)
- `null`: "shuffle" (signs permuted over the same ties) or "rewire" (ties swapped within each sign, keeping each node's positive and negative degree; one chain, 1 swap per tie between copies after 10 to start)

Example: balanceScore(trials=100, null="rewire")

### `correlationClusters(sign='sign', restarts=50, seed=0, name='cc_class')`

Correlation clustering: groups chosen for the fewest disagreements
(negative ties inside a group plus positive ties between groups),
with no count given: as many groups as fit. Each start is a pivot
pass (Ailon, Charikar & Newman 2008: a random node and its positive
neighbors form a group, and so on), followed by moving single nodes
to the group, or a new one, that cuts their disagreements. Keeps
the best start. signedClusters(count) fixes the count. Stores each
node's group (0 = the biggest) and returns the groups; the
disagreements are printed and kept as .error. Direction is ignored.

**Arguments**

- `sign`: the edge field of signs: +1/-1, or "+"/"-"
- `restarts`: how many starts to try
- `seed`: random seed, for repeatable results
- `name`: the node field for each node's group

Example: correlationClusters() >> color

### `makeSignedIslands(islands, size, p, between, seed=0)`

Replace the graph with random islands joined by negative ties
(signnet's sample_islands_signed): each island is a random graph whose
pairs are tied (positively) with probability p, and each two islands
are joined by `between` negative ties between random pairs. The edge
field sign holds +1/-1, the node field island each node's island.

**Arguments**

- `islands`: how many islands
- `size`: nodes per island
- `p`: the chance of a (positive) tie inside an island
- `between`: negative ties between each two islands
- `seed`: random seed (the same seed gives the same graph)

Example: makeSignedIslands(2, 10, 0.8, 5)

### `pnIndex(sign='sign', mode='all', name='pn')`

The PN index (Everett & Borgatti 2014; signnet's pn_index): a
centrality for signed networks where positive ties add and negative
ones subtract twice as much, over walks of every length damped by
1 / (2n - 2): PN = (I - A / (2n - 2))^-1 1 with A = P - 2N. Scores
above 1 are net positive. Returns the field.

**Arguments**

- `sign`: the edge field of signs: +1/-1, or "+"/"-"
- `mode`: for directed graphs: "out" (ties a node sends), "in" (ties it receives) or "all" (direction ignored)
- `name`: the node field to store the scores in

Example: pnIndex() >> size

### `predictSigns(sign='sign', folds=10, seed=0, name='sign_prob')`

Predict the sign of each tie from the ties around it (Leskovec,
Huttenlocher & Kleinberg 2010): a logistic regression on how the
two ends link to each common neighbor (directed: 16 kinds, by the
direction and sign of both ties; undirected: ++, +- and --) and on
their positive and negative degrees, leaving the tie itself out.
Ties whose sign is empty or 0 are predicted from a fit to the rest;
the others are scored by cross-validation (each fold fitted without
it), so their held-out accuracy and AUC are printed against always
guessing the commoner sign. The edge field `name` gets each tie's
chance of being positive; returns the coefficients of the full fit
(on features scaled to sd 1).

**Arguments**

- `sign`: the edge field of signs: +1/-1, or "+"/"-"
- `folds`: how many cross-validation folds
- `seed`: random seed for the folds
- `name`: the edge field for each tie's chance of being positive

Example: predictSigns() >> color

### `signedBlockmodel(blocks, sign='sign', alpha=0.5, restarts=100, seed=0, name='signed_block')`

Fits a signed network to a pattern of positive and negative blocks
(the generalized blockmodel of Doreian & Mrvar 2009; signnet's
signed_blockmodel_general): blocks[a][b] = 1 says ties between groups
a and b should be positive, -1 negative. It minimizes alpha x
(negative ties in positive blocks) + (1 - alpha) x (positive ties in
negative blocks) by moving nodes between groups from several random
starts and from shaken copies of the best split. Each linked pair counts once (signnet counts both directions
of an undirected tie, so its criterion is twice GUESS's error).
signedClusters(count) is the case of positive groups that are all
hostile to each other. Stores each node's group (its row of blocks,
from 0) and returns the groups; the error is printed and kept as
.error. Direction is ignored.

**Arguments**

- `blocks`: a square, symmetric list of lists of 1 and -1
- `sign`: the edge field of signs: +1/-1, or "+"/"-"
- `alpha`: 0..1: the weight of negative ties in positive blocks against positive ties in negative blocks
- `restarts`: how many starts to try
- `seed`: random seed, for repeatable results
- `name`: the node field for each node's group

Example: signedBlockmodel([[1, -1, -1], [-1, 1, 1], [-1, 1, -1]])

### `signedClustering(sign='sign', name='signed_clustering')`

The signed clustering coefficient of each node (Kunegis et al.
2009; per node as Costantini & Perugini 2014): over every pair of
its neighbors, +1 if the pair is linked and the triangle balanced
(an even number of negative ties), -1 if linked and unbalanced, 0 if
not linked, divided by the number of pairs. It runs from -1 to 1;
its size is the ordinary clustering coefficient. Nodes with fewer
than two neighbors get none. Direction is ignored. Returns the
field.

**Arguments**

- `sign`: the edge field of signs: +1/-1, or "+"/"-"
- `name`: the node field to store the scores in

Example: signedClustering() >> color

### `signedDegree(sign='sign', mode='all', write=False, name='signed')`

Each node's positive and negative ties, as signnet's degree_signed:
pos, neg, ratio (pos / (pos + neg)) and net (pos - neg). Returns a
table, a row per node.

**Arguments**

- `sign`: the edge field of signs: +1/-1, or "+"/"-"
- `mode`: "all" (every tie), "out" (ties a node sends) or "in" (ties it receives); undirected ties count for both
- `write`: true also stores the columns as node fields
- `name`: prefix for those fields: name + "_pos", ...

Example: signedDegree(write=true)

### `signedEigenvector(sign='sign', name='signed_eigenvector')`

Eigenvector centrality with negative ties (Bonacich & Lloyd 2004;
signnet's eigen_centrality_signed): the eigenvector of the signed
adjacency matrix for its eigenvalue largest in size, scaled so the
largest score in size is 1 or -1. Nodes on the negative side are
disliked by those the positive side holds central. An eigenvector's
sign is arbitrary: GUESS turns it so the scores sum to zero or more.
If two eigenvalues tie in size there is no dominant one and it stops.
Direction is ignored. Returns the field.

**Arguments**

- `sign`: the edge field of signs: +1/-1, or "+"/"-"
- `name`: the node field to store the scores in

Example: signedEigenvector() >> color

### `spongeClusters(count=2, sign='sign', tau=1.0, seed=0, name='sponge_class')`

Spectral clustering of a signed network by SPONGE (Cucuringu et al.
2019): groups with few positive ties leaving them and few negative
ties inside, from the generalized eigenproblem (L+ + tau D-) x =
lambda (L- + tau D+) x, where L+ and L- are the Laplacians of the
positive and negative ties and D+ and D- their degrees. The k - 1
eigenvectors of smallest lambda, each divided by its lambda (as the
authors' SigNet), place the nodes; k-means groups them.
Fast, but no search: signedClusters(count) minimizes the errors
directly. Stores each node's group and returns the groups. Direction
is ignored.

**Arguments**

- `count`: how many groups (k)
- `sign`: the edge field of signs: +1/-1, or "+"/"-"
- `tau`: regularization: how much the degrees count against the Laplacians (the paper's tau+ = tau- = 1)
- `seed`: random seed for k-means
- `name`: the node field for each node's group

Example: spongeClusters(3) >> color

### `statusConsistency(sign='sign', method='degree', name='status')`

How well a directed signed network fits status theory (Leskovec,
Huttenlocher & Kleinberg 2010): A -> B positive says B is above A,
negative that B is below. Each negative tie is reversed, so every
tie points up; each node gets a status score, and the share of ties
that point from lower to higher score is returned (1: a perfect
ranking; ties between equal scores count half).

```
degree    status = ties in - ties out, after reversing
pagerank  status = PageRank (damping 0.85) of the reversed network
```

signedTriads(test="status") tests the theory triangle by triangle.

**Arguments**

- `sign`: the edge field of signs: +1/-1, or "+"/"-"
- `method`: "degree" or "pagerank": how each node's status is scored
- `name`: the node field to store the scores in

Example: statusConsistency(method="pagerank")

## Bayesian block models: nested SBM, posterior sampling of partitions (Peixoto)

### `sbmHierarchy(degreeCorrected=True, restarts=1, seed=0, name='sbm_level')`

Fits Peixoto's nested stochastic block model (2014): groups of
nodes, groups of those groups, and so on up to a single group, each
level a block model of the one below. Its description length (in
nats, as graph-tool's NestedBlockState.entropy()) is lower than a
flat fit's when the network has structure at several scales, and the
hierarchy lets it find more, smaller groups at the bottom than a flat
fit can afford. Level 0 is chosen by the whole hierarchy's
description length; each level above is fitted on the one below.
Each node's group at level l goes in the node field <name><l>
(sbm_level0 is the finest; 0 = largest group). Returns the level-0
groups, with the number of groups per level in .levels, each level's
share of the description length in .dls and the total in .dl. Edge
direction and self-loops are ignored.

**Arguments**

- `degreeCorrected`: as in sbmClusters: true lets hubs and small nodes share a group
- `restarts`: how many fits to try, keeping the shortest
- `seed`: random seed
- `name`: the start of the node fields' names

Example: sbmHierarchy()  then  colorize(sbm_level1)

### `sbmPosterior(sweeps=1000, every=10, burnin=500, degreeCorrected=True, seed=0, name='sbm_class')`

Samples partitions from a stochastic block model's posterior,
P(b | network) proportional to exp(-description length), instead of
keeping only the best one: how sure the model is of each node's
group, and how many groups the network supports. Starts from
sbmClusters(count=None)'s fit and runs Metropolis-Hastings moves of
one node at a time (Peixoto 2014), which may open or close groups.
Each sample's labels are matched to the samples before it, so node
marginals mean something. Stores the consensus partition (each
node's most frequent group) in the node field <name> and that
group's share of the samples in <name>_p. Returns the consensus
groups, with each node's marginals in .marginals ({node: [p0, p1,
...]}), the share of samples with each number of groups in .B, the
sampled description lengths in .dls and the mean-field entropy of the
marginals (sum over nodes of -sum p ln p, in nats) in .entropy.

**Arguments**

- `sweeps`: how many sweeps (one proposed move per node) to record over
- `every`: keep one sample every this many sweeps
- `burnin`: sweeps run first and not recorded
- `degreeCorrected`: as in sbmClusters
- `seed`: random seed
- `name`: the node field for the consensus groups

Example: r = sbmPosterior()  then  r.B

## Entropy analysis of multivariate network data: dyad and triad variables, divergence tests (netropy)

### `associationGraph(fields=None, data=None, cutoff=0)`

Draws the variables as a graph in a new tab (Frank & Shafie 2016;
netropy's assoc_graph): a node per variable (its entropy in the node
field entropy) and an edge between two variables whose joint entropy
J (mutual information) is above cutoff, with J as its weight and
width. An isolated variable is independent of the others; a path
through a variable suggests the ends depend on each other through it.
entropies(measure="joint") lists the values to pick a cutoff from.

**Arguments**

- `fields`: the variables: node fields, or columns of data (default: all of data's columns)
- `data`: a table from dyadVariables or triadVariables (default: the nodes)
- `cutoff`: the smallest J that gets an edge

Example: associationGraph([status, gender, office, years, age], cutoff=0.15)

### `divergenceTest(x, y=None, given=None, data=None, alpha=0.05)`

Divergence tests for categorical variables (Frank & Shafie 2016;
netropy's div_gof). With x alone: is x uniform, D = log2 r - H(X)
(r: its observed outcomes, df = r - 1). With y: are x and y
independent, D = J(X, Y), df = (r_X - 1)(r_Y - 1). With given (one
variable or a list): are they independent given those, D = H(X, Z) +
H(Y, Z) - H(Z) - H(X, Y, Z), df = (r_X - 1)(r_Y - 1) times each
conditioning variable's r. The
statistic 2 n D ln 2 is about chi-squared; as netropy, it rejects
above df + sqrt(8 df) (the critical value at alpha = 0.05) and also
gives the chi-squared p-value. Returns a table row.

**Arguments**

- `x`: a variable: a node field, or a column of data
- `y`: a second variable (default: test x for uniformity)
- `given`: variables to condition on
- `data`: a table from dyadVariables or triadVariables (default: the nodes)
- `alpha`: the level the p-value is judged against

Example: divergenceTest("friend", "cowork", given="advice", data=d)

### `dyadVariables(fields=None, ties=None)`

Turns node attributes and ties into dyad variables, one row per
pair of nodes u, v (in node order), for entropy analysis (Frank &
Shafie 2016; netropy's get_dyad_var). An attribute gives the pair of
values "x_u,x_v"; a directed relation gives 0 (no tie), 1 (v -> u
only), 2 (u -> v only) or 3 (both); an undirected one 0 or 1. Feed
the table to entropies, predictionPower, divergenceTest or
associationGraph with data=.

**Arguments**

- `fields`: node fields (attributes with few values)
- `ties`: an edge field naming each edge's relation (a variable per relation), or true: all edges as one variable, "tie"

Example: d = dyadVariables([status, gender, office], ties=relation)

### `entropies(fields=None, data=None, measure='bivariate')`

Entropies of categorical variables, in bits (Frank & Shafie 2016;
netropy's entropy_bivar, joint_entropy and entropy_trivar). The
variables are node fields (one observation per node) or the columns
of a table from dyadVariables or triadVariables.

```
bivariate   H(X, Y) for each pair, H(X) on the diagonal. Prints the
            redundant pairs: H(X, Y) = H(X) (to 3 decimals), so Y
            is a function of X and one of them can go
joint       the joint entropy J(X, Y) = H(X) + H(Y) - H(X, Y), the
            mutual information: 0 for independent variables
trivariate  H(X, Y, Z) for each three, a row each
```

Returns a table.

**Arguments**

- `fields`: the variables: node fields, or columns of data (default: all of data's columns)
- `data`: a table from dyadVariables or triadVariables (default: the nodes)
- `measure`: "bivariate", "joint" or "trivariate"

Example: entropies([status, gender, office], measure="joint")

### `predictionPower(target, fields=None, data=None)`

How well pairs of variables predict a third (Frank & Shafie 2016;
netropy's prediction_power): the expected conditional entropy
EH(Z | X, Y) = H(X, Y, Z) - H(X, Y), in bits, for each pair of the
other variables; the diagonal holds EH(Z | X) = H(X, Z) - H(X). Lower
is a better prediction (0: Z is a function of X and Y). Returns a
table.

**Arguments**

- `target`: the variable to predict (a node field or data's column)
- `fields`: the variables: node fields, or columns of data (default: all of data's columns)
- `data`: a table from dyadVariables or triadVariables (default: the nodes)

Example: predictionPower(status, [gender, office, years, age])

### `triadVariables(fields=None, ties=None)`

Turns node attributes and ties into triad variables, one row per
three nodes u, v, w (in node order), for entropy analysis (Frank &
Shafie 2016; netropy's get_triad_var). An attribute gives the three
values "x_u,x_v,x_w"; a directed relation gives its six possible
ties u->v, v->u, u->w, w->u, v->w, w->v read as a binary number
(0..63); an undirected one its three, u-v, u-w, v-w (0..7). The
number of rows grows as n^3 / 6: up to a few hundred nodes.

**Arguments**

- `fields`: node fields (attributes with few values)
- `ties`: an edge field naming each edge's relation (a variable per relation), or true: all edges as one variable, "tie"

Example: t = triadVariables([gender], ties=true)

## Adjacency matrix and walk counts, complement graph, distances between graphs, Euler paths

### `adjacencyMatrix(order=None, weight=None, power=1)`

The adjacency matrix (networkx's to_numpy_array): row a, column b
counts the edges from a to b (undirected edges both ways, a self-loop
once, parallel edges added up). .values is the numpy array, .nodes
the order of its rows; .at(a, b), .row(v) and .show() as for
distances(). power=k gives A^k, whose entries count the walks of k
steps (the diagonal of A^3 is twice each node's triangles).
makeFromMatrix turns a matrix back into a graph.

**Arguments**

- `order`: the nodes, in the order of the rows (default: every node, in the graph's order); a subset gives that part only
- `weight`: an edge field to add up instead of counting edges
- `power`: multiply the matrix by itself this many times

Example: adjacencyMatrix(power=3).at(v1, v1)

### `complementGraph(name=None)`

Opens the complement in a new tab: the same nodes, linked exactly
where this graph has no edge (networkx's complement; no self-loops).
Directed if any edge is. use() goes back.

**Arguments**

- `name`: the new tab's name (default: "complement")

Example: complementGraph()

### `eulerize()`

Adds copies of edges until every node has an even degree, so that an
Euler circuit exists (networkx's eulerize, the Chinese postman): the
odd nodes are paired up so the copies run along as few edges as
possible. Copies keep the fields of the edge they copy (a street's
length). Returns the copies; undo() takes them away. Undirected,
connected graphs.

Example: eulerize(); eulerPath(circuit=true)

### `eulerPath(source=None, circuit=False)`

An Euler path: a walk that uses every edge exactly once
(networkx's eulerian_path), as the edges in walking order, or None
(with the reason) when there is none. It exists when the edges are
connected and zero or two nodes have an odd degree (a self-loop
counts 2); in a directed graph, when every node has as many edges in
as out, but for the start and the end. eulerize() adds the edges
that make one exist. Isolated nodes are ignored.

**Arguments**

- `source`: the node to start from (default: any that works)
- `circuit`: true asks for a circuit, which ends where it starts (every degree even)

Example: len(eulerPath(circuit=true))

### `graphDistance(other, method='jaccard')`

How different this graph is from another graph of the session (a
tab; see graphNames()), as netrd's distances do. Direction is
ignored and parallel edges count once.

**Arguments**

- `other`: the name of the other graph
- `method`: "jaccard"  1 - shared edges / edges in either, nodes

  ```
  matched by name (0: the same edges, 1: none
  shared)
  ```

  "degree"   the Jensen-Shannon divergence (bits) of the

  ```
  two degree distributions
  ```

  "dmeasure" the D-measure (Schieber et al. 2017): node

  ```
  distance distributions, their dispersion and
  alpha centralities of the graphs and their
  complements (0..1; connected graphs)
  ```

  "netsimile" NetSimile (Berlingerio et al. 2012): the

  ```
  Canberra distance of 5 moments of 7 node
  features (degree, clustering, ego network)
  ```

  "portrait" the portrait divergence (Bagrow and Bollt

  ```
  2019): Jensen-Shannon (bits, 0..1) of how many
  nodes each node has at each distance
  ```

  "him"      Hamming-Ipsen-Mikhailov (Jurman et al. 2015),

  ```
  xi=1: edge differences and Laplacian spectra
  (0..1; nodes matched by name)
  ```

  "deltacon" DeltaCon (Koutra et al. 2013), exact, the root

  ```
  euclidean distance of the node affinities
  (nodes matched by name)
  ```

  The last four ignore self-loops.

Example: graphDistance("rewired", "dmeasure")

## sna: Gil-Schmidt, prestige, flow and load betweenness, structure statistics, informant consensus, bbnam

### `bbnam(by, model='actor', observers=None, nprior=0.5, em=0.25, ep=0.25, emprior=(1, 11), epprior=(1, 11), draws=1500, burnin=500, chains=5, seed=0, threshold=0.5, name='bbnam', rounds=None)`

Butts' (2003) Bayesian network accuracy model (sna's bbnam): several
observers report the same network, each missing true ties (false
negatives, rate em) and inventing others (false positives, rate ep);
the true network is unknown, with prior tie probability nprior. Gives
each tie's posterior probability and each observer's error rates.
Each edge is one report, its observer named in the edge field by.
Opens a tab with the ties whose probability is at least threshold
(edge field probability); use() goes back. Returns {"em": {observer:
posterior mean}, "ep": {...}} (None for the fixed model).

**Arguments**

- `by`: edge field naming the observer of each edge
- `model`: "actor" (error rates per observer), "pooled" (one pair for all) or "fixed" (em and ep known: exact posterior)
- `observers`: the list of observers (default: by's values)
- `nprior`: prior probability of each tie
- `em`: the fixed model's false-negative rate: a number, or one per observer
- `ep`: its false-positive rate, the same way
- `emprior`: (a, b) of the Beta prior of the false-negative rates; the default (1, 11) makes worse-than-chance observers very unlikely
- `epprior`: the same for the false-positive rates
- `draws`: posterior draws over all chains
- `burnin`: draws dropped at the start of each chain
- `chains`: independent Gibbs chains
- `seed`: random seed
- `threshold`: the smallest probability drawn as a tie
- `name`: the new tab's name
- `rounds`: count data: by holds each edge's number of reports out of rounds anonymous rounds (a pair never reported needs no edge); for model "pooled" or "fixed"

Warns when the chains settle on different error rates (flat
priors let them find mirror-image modes, which the means then
average).

### `consensus(by, method='central.graph', observers=None, name='consensus')`

One network from several informants' reports of the same network
(cognitive social structures, Krackhardt 1987; sna's consensus). Each
edge is one report, its observer named in the edge field by. Opens the
result in a new tab, its edges carrying the value in the field
agreement; use() goes back. Returns the observers' weights for the
reweighting methods (else None).

**Arguments**

- `by`: edge field naming the observer of each edge
- `method`: "central.graph" (ties at least half report), "single.reweight" (reports weighted by each observer's mean correlation with all), "PCA.reweight" (weighted by the first principal component of those correlations), and, when the observers are the nodes (by holds node names), "LAS.intersection" / "LAS.union" (i -> j when both / either i and j report it), "OR.row" / "OR.col" (i -> j as i / j reports it)
- `observers`: the list of observers (default: by's values); name those who reported nothing
- `name`: the new tab's name

### `flowBetweenness(measure='raw', name='flowbet')`

Flow betweenness (Freeman, Borgatti and White 1991; sna's flowbet): for
each pair of other nodes, how much of the most that can flow between
them (each edge carrying 1) is lost when the node is taken out. In a
directed graph every ordered pair counts, in an undirected one each
pair once. Checks every pair with and without each node, so up to 100
nodes. Stored and returned.

**Arguments**

- `measure`: "raw" (the sum), "norm" (over the total flow between the other pairs) or "frac" (each pair's lost share, summed)
- `name`: node field to store it in

### `gilSchmidt(normalize=True, name='gilschmidt', mode='out')`

Gil and Schmidt's (1996) power index (sna's gilschmidt): the mean of 1 /
distance from a node to each node it can reach, so 1 when it points at
all of them directly and near 0 when they are all far away; 0 for a node
that reaches no one. A closeness that copes with unreachable nodes.
Directed edges are followed forwards; mode="in" measures the distances
from the others to the node instead. normalize=false is the harmonic
closeness (out or in). Stored and returned.

**Arguments**

- `normalize`: false gives the sum of 1 / distance instead of the mean
- `name`: node field to store it in
- `mode`: "out" (distances from the node) or "in" (to it)

### `loadCentrality(name='load')`

Load (Goh, Kahng and Kim 2001, as Brandes 2008 puts it; sna's loadcent):
every node sends one unit to each node it can reach, and at each step
the flow splits evenly among the neighbors one step nearer the target.
A node's load is all the flow that starts, passes or ends there (its
own unit to itself included, as sna). Close to betweenness, but split
by neighbor rather than by path. Directed edges are followed forwards.
Stored and returned.

**Arguments**

- `name`: node field to store it in

### `prestige(measure='indegree', name=None)`

Prestige: how much a node is chosen by others (sna's prestige). Directed
edges count for the receiver; undirected ones both ways. Stored and
returned.

**Arguments**

- `measure`: "indegree" (edges in), "indegree.rownorm" (each sender's out-edges count 1 / its out-degree), "eigenvector" (being chosen by those who are chosen; unit length), "eigenvector.rownorm", "eigenvector.colnorm" (the same on the row- or column-normalized matrix), "domain" (how many nodes can reach it), "domain.proximity" (Lin's: the share of others that reach it over their mean distance to it)
- `name`: node field (default "prestige_" + measure, dots as _)

### `structureStatistics()`

sna's structure statistics (Fararo 1981): a list whose i-th entry is the
share of ordered pairs of nodes (a node with itself included) within i
steps, i = 0 .. n - 1, i.e. how much of the graph a random node reaches
in i steps on average. Directed edges are followed forwards.

## networkx bridge and sample graphs

### `fromNetworkX(G, name=None)`

Replace the graph with a networkx graph: its node and edge attributes
become fields (types from the values), `pos` or x/y give positions
(otherwise a spring layout), and direction is kept. String keys become
node names; other keys become n0, n1, ... with the original in `nxkey`.

**Arguments**

- `G`: the networkx graph
- `name`: open it in a new tab with this name instead and switch to it (use("main") goes back)

Example: fromNetworkX(G)

### `makeSample(name=None)`

Load a classic network. They come with their attributes (karate's
`club`, lesmis' `weight`, davis' `bipartite`) and a spring layout.

**Arguments**

- `name`: karate, lesmis, florentine, davis, petersen, kite, tutte, dodecahedron, caveman or org (default: list them)

Example: makeSample("karate")

### `setField(values, name, kind=None)`

Store a result as a field. The type is taken from the values.
Returns the field.

**Arguments**

- `values`: a dict from nodes (or node names) to values, as networkx centralities return; a dict from node pairs (a, b) or edges to values gives an edge field; a list of node sets (as community algorithms return) gives each node its set's index, largest first
- `name`: the field's name
- `kind`: "edge" makes an edge field from pair keys (default: an edge field when every key is a pair or an edge, else a node field)

Examples:

```
setField(nx.core_number(toNetworkX()), "core")
setField(nx.community.greedy_modularity_communities(toNetworkX()), "greedy")
```

### `toNetworkX(directed=None, visibleOnly=False)`

Return the graph as a networkx graph, to use any networkx algorithm:
node keys are node names, and every field (dept, color, x, y, pagerank
once used, ...) is an attribute; positions are also `pos`.

**Arguments**

- `directed`: true or false forces the type (a mixed graph becomes directed, with undirected edges both ways); default: from the edges
- `visibleOnly`: true leaves out hidden elements

Bring results back with setField:

```
import networkx as nx
setField(nx.katz_centrality(toNetworkX()), "katz")
```

## igraph: communities, large-graph layouts, similarity, patterns, cuts and flows

### `bipartiteLayout(field, hgap=1, vgap=1)`

Draws a two-mode network in two rows, ordering each row to reduce edge
crossings. Without igraph (still loading, or turned off) the rows are
ordered by the barycenter heuristic instead.

**Arguments**

- `field`: a node field with exactly two values, saying which row each node goes in (e.g. bipartite in makeSample("davis"))
- `hgap`: least horizontal gap between nodes in a row, passed to igraph (the drawing is then stretched to fit, so it rarely shows)
- `vgap`: gap between the rows, passed to igraph (the rows are then placed at fixed heights, so it has no visible effect)

Example: bipartiteLayout(bipartite)

### `cohesiveBlocks(name='cohesion')`

Finds nested groups that stay connected after removing any k-1 nodes
(Moody and White's cohesive blocking): a structural view that k-cores
miss. Returns the blocks, most cohesive last. Slow beyond a few thousand
nodes (refuses above 5,000).

**Arguments**

- `name`: node field that gets each node's highest cohesion (the k of the most cohesive block it is in)

### `cutDendrogram(count=None, maxSize=None)`

Re-cuts the hierarchy of the last walktrapClusters,
fastGreedyClusters, parisClusters or louvainHierarchy into a different
number of communities, in the same field, e.g. driven by a Slider to
explore coarser and finer groupings.

**Arguments**

- `count`: how many communities (a graph in pieces gets at least one per piece; default: where modularity is highest)
- `maxSize`: instead of count, a balanced cut: replay the merges, skipping any that would make a community larger than this (communities of similar size)

Example: cutDendrogram(5)

### `dendrogramScore(measure='dasgupta')`

How well the last hierarchy (parisClusters(), walktrapClusters(),
hierarchicalClusters()...) fits the graph's edges, as scikit-network
scores it.

**Arguments**

- `measure`: "dasgupta": Dasgupta's score, 1 - cost / node count, 0 to 1, higher is better; "cost": Dasgupta's cost (2016), the average size of the smallest group holding both ends of an edge (lower is better); "tsd": tree sampling divergence (Charpentier & Bonald 2019), how much more often edges than random node pairs meet low in the tree, 0 to 1, higher is better

Example: dendrogramScore("tsd")

### `dhLayout(seed=0, warm=False)`

The Davidson-Harel layout: simulated annealing that spreads nodes evenly
and avoids edge crossings and nodes on edges. Slow but tidy: for figures
of up to a few hundred nodes (refuses above 2,000).

**Arguments**

- `seed`: any number repeats the layout; None varies it
- `warm`: true skips the annealing and only fine-tunes the current positions: about 3x faster, a polish for a force layout (e.g. forceAtlasGLayout(), then dhLayout(warm=true))

### `dominatorTree(root, name='idom')`

Follows directed edges from a root and finds, for every node it reaches,
its immediate dominator: the last node every path from the root must pass
through (who controls access to whom). Returns the nodes the root reaches.

**Arguments**

- `root`: the node to start from
- `name`: node field each node's immediate dominator (a node name) is stored in; None for the root and nodes it can't reach

Example: dominatorTree(v1)

### `drlLayout(preset='default', seed=0)`

A force-directed layout for large graphs (DrL / OpenOrd): tens of
thousands of nodes in seconds, with clusters pulled well apart.

**Arguments**

- `preset`: "default", "coarsen" (more separated clusters), "coarsest", "refine" (polish the current layout) or "final"
- `seed`: any number repeats the layout; None varies it

DrL can't keep pinned nodes (fixed = true) in place, so with any pinned
openOrdLayout() (DrL's successor) lays the graph out around them.

Example: drlLayout("coarsen")

### `eigenvectorClusters(count=None, name='eigen_class', weight=None)`

Splits the graph repeatedly by the leading eigenvector of the
modularity matrix (Newman). Returns the communities.

**Arguments**

- `count`: the most communities to make (default: split until modularity stops improving)
- `name`: node field the communities are stored in
- `weight`: an edge field of tie strengths (default: unweighted, every edge 1)

### `fastGreedyClusters(count=None, name='fastgreedy_class', weight=None)`

Merges communities greedily by modularity (Clauset-Newman-Moore),
building a hierarchy, and cuts it into communities; cutDendrogram(count)
re-cuts it. Returns the communities.

**Arguments**

- `count`: how many communities to cut the hierarchy into (default: where modularity is highest); a graph in pieces gets at least one per piece
- `name`: node field the communities are stored in
- `weight`: an edge field of tie strengths (default: unweighted, every edge 1)

### `findPattern(pattern, induced=False, limit=100)`

Finds every place where a small pattern occurs in the graph (subgraph
isomorphism, LAD algorithm). Returns the matches, each a set of nodes; the
same nodes matched in another order count once.

**Arguments**

- `pattern`: a list of pairs, e.g. [("a","b"), ("b","c"), ("c","a")] for triangles, or a networkx graph (after import networkx as nx: nx.cycle_graph(4), nx.star_graph(3))
- `induced`: true requires no extra edges among the matched nodes
- `limit`: the most matches to return

Example: findPattern([("a","b"), ("b","c"), ("c","a")])

### `fluidClusters(count, seed=0, name='fluid_class')`

Splits a connected graph into an exact number of communities (fluid
communities); edge weights are ignored. On a graph in pieces run it on one
part, e.g. in subgraph(giantComponent()). Returns the communities.

**Arguments**

- `count`: how many communities
- `seed`: any number repeats the result; None varies it
- `name`: node field the communities are stored in

Example: fluidClusters(4)

### `infomapClusters(trials=10, seed=0, name='infomap_class', weight=None)`

Finds communities by Infomap (how a random walker's flow stays inside
groups), following edge direction (and weights, with weight=); a good choice for directed
networks such as citations or web links. Returns the communities.

**Arguments**

- `trials`: how many times to run it, keeping the best result
- `seed`: any number repeats the result; None varies it
- `name`: node field the communities are stored in
- `weight`: an edge field of tie strengths (default: unweighted, every edge 1)

### `labelPropagationClusters(field=None, seed=0, name='lpa_class', weight=None)`

Finds communities very fast (linear time) by letting each node adopt its
neighbors' most common label; good for very large graphs, rougher than
Leiden. Returns the communities.

**Arguments**

- `field`: a node field to start from: nodes with a value keep it and the rest are filled in (semi-supervised) (default: every node starts with its own label)
- `seed`: any number repeats the result; None varies it
- `name`: node field the communities are stored in
- `weight`: an edge field of tie strengths (default: unweighted, every edge 1)

### `largestCliques()`

largestCliques() returns the largest cliques (groups where everyone is
linked to everyone), each a set of nodes. Exponential in the worst
case, fast on sparse graphs.

### `leidenClusters(resolution=1.0, objective='modularity', iterations=-1, seed=0, name='leiden_class', initial=None, weight=None)`

Finds communities with the Leiden algorithm (better than Louvain: every
community is internally connected) and stores them in a node field
(0 = largest community); returns the communities.

**Arguments**

- `resolution`: above 1 gives more, smaller communities; with "CPM" it is a density, typically 0.001-0.1
- `objective`: "modularity" or "CPM" (constant Potts model, which avoids modularity's resolution limit: it can find small communities in a big graph)
- `iterations`: how many passes to make; -1 runs until nothing changes
- `seed`: any number repeats the result; None varies it
- `name`: node field the communities are stored in
- `initial`: a node field to start from (e.g. an earlier clustering), so a small change to the graph gives a similar result (clusterStates does this through a sequence of states); nodes with no value start alone (default: start from scratch)
- `weight`: an edge field of tie strengths (default: unweighted, every edge 1)

Example: leidenClusters(objective="CPM", resolution=0.01)

### `lglLayout(root=None, seed=0, binpack=True)`

The Large Graph Layout: grows the drawing outward from a root node,
suited to big, tree-like networks.

**Arguments**

- `root`: the node to grow from (default: a random one; in a graph in pieces, each other piece grows from a random node of its own)
- `seed`: any number repeats the layout; None varies it
- `binpack`: true lays out each piece separately and packs the pieces side by side (default); false runs LGL once on the whole graph, which lays out only the root's piece and leaves the rest where they were

Example: lglLayout(v1), lglLayout(binpack=false)

### `louvainHierarchy(depth=2, resolution=1.0, seed=0, name='louvain_tree_class', weight=None)`

Runs Louvain again inside each community it finds, down to depth
levels, giving a hierarchy of communities within communities. Stores
the finest communities; cutDendrogram(count) cuts coarser and
showDendrogram() draws the tree (height = level; nodes within a finest
community join at 0). Returns the communities.

**Arguments**

- `depth`: how many levels of Louvain (1 = louvainClusters)
- `resolution`: above 1 gives more, smaller communities at each level
- `seed`: any number repeats the result; None varies it
- `name`: node field the finest communities are stored in
- `weight`: an edge field of tie strengths (default: unweighted, every edge 1)

Example: louvainHierarchy(3)

### `maxFlow(source, target, capacity=None, name='flow')`

Computes the maximum flow from source to target, following edge
direction when the graph has directed edges. Each edge's flow is stored in
an edge field; returns the total.

**Arguments**

- `source`: the node the flow starts at
- `target`: the node the flow ends at
- `capacity`: an edge field giving each edge's capacity (default: every edge carries 1, so the flow counts edge-disjoint routes)
- `name`: edge field each edge's flow is stored in

Example: maxFlow(v1, v9, capacity=weight)

### `maxMatching(field=None)`

Returns a largest set of edges with no node in two of them (pairs
everyone it can).

**Arguments**

- `field`: in a two-mode network, a node field with two values: matches only across them, using edge weights (default: any pairs, ignoring weights)

### `minCut(source, target, capacity=None)`

Returns the fewest edges whose removal separates two nodes (direction
ignored). Prints the cut's size.

**Arguments**

- `source`: the node on one side
- `target`: the node on the other side (a different node)
- `capacity`: an edge field: find the cut of least total capacity instead (default: every edge counts 1)

Example: minCut(v1, v9, capacity=weight)

### `optimalClusters(name='optimal_class', weight=None)`

Finds the partition with the highest possible modularity (exact, by
integer programming): only for small graphs (up to about 150 nodes), as a
baseline for the other methods. Returns the communities.

**Arguments**

- `name`: node field the communities are stored in
- `weight`: an edge field of tie strengths (default: unweighted, every edge 1)

### `parisClusters(count=None, name='paris_class', weight=None)`

Builds a hierarchy with the Paris algorithm (Bonald et al. 2018):
it keeps merging the two groups with the most edges between them
relative to their degrees (distance p(a)p(b)/p(a,b)), with edge
weights if weight= names them, and cuts it into communities; cutDendrogram(count) re-cuts it
and showDendrogram() draws it, at the merge distances. Fast on large
graphs. Returns the communities.

**Arguments**

- `count`: how many communities to cut the hierarchy into (default: where modularity is highest); a graph in pieces gets at least one per piece
- `name`: node field the communities are stored in
- `weight`: an edge field of tie strengths (default: unweighted, every edge 1)

Example: parisClusters(4)

### `personalizedPagerank(seq, damping=0.85, name='ppr')`

Ranks every node by how easily a random walk restarting at the given
nodes reaches it: relevance to a chosen set. Returns the field.

**Arguments**

- `seq`: the node or nodes the walk restarts at (e.g. sel or v1)
- `damping`: chance the walk takes another step rather than restarting
- `name`: node field the scores are stored in

Example: personalizedPagerank(sel)

### `predictLinks(count=20, method='adamic_adar', show=True, add=False, name='predicted', twoMode=None, fields=None, threshold=None, pairs=None)`

Lists likely missing edges: pairs of nodes that aren't linked but share
neighbors. Returns the pairs as (node, node, score), best first. A node's
neighbors never include itself, so self-loops are ignored (networkx and
igraph count a loop as 2 in degree, and differ unless loops are dropped).
Scores are on each method's own scale (jaccard 0-1, the others grow with
shared neighbours), so a threshold suits one method. Edges added by an
earlier add=true count as real ties: remove(predicted != None) first for a
fresh prediction (it warns when there are some). evaluateLinks() tests how
well a method would have predicted.

**Arguments**

- `count`: how many pairs to return (None: all that pass threshold)
- `method`: "adamic_adar" (shared neighbors, rare ones counting more), "jaccard", "common" (count of shared neighbors), "resource" (resource allocation), "pa" (preferential attachment: degree times degree, for every pair; up to 3000 nodes), "sbm" (every unlinked pair, scored by how little adding the edge would lengthen a degree-corrected stochastic block model's description, averaged over partitions sampled from its posterior: Peixoto's link prediction; scores are log probability ratios) or "embedding" (node2vec vectors, pair features Hadamard, cosine and L2 distance, and a logistic regression trained on the edges against as many random non-edges, as Neo4j's link prediction pipeline; scores are probabilities 0-1); with twoMode, "l3" (paths of length 3, each counted 1/sqrt(degrees of its middle nodes); Kovacs et al. 2019; used when method is left at its default) or "sinh" (the odd part of the exponential of the normalized network, Kunegis et al. 2010)
- `show`: true prints the pairs
- `add`: true also adds them as edges with their score in an edge field, so remove(predicted < 0.5) drops weak ones, showOnly(predicted != None) shows them all, colorize(predicted) draws their strength, and undo() takes them away
- `name`: edge field the scores of added edges go in
- `twoMode`: in a two-mode network, the node field that says which side each node is on: only pairs across the sides are scored (the two ends of a missing link share no neighbors there)
- `fields`: node field or list of fields whose shared values count as shared items, as in Adamic & Adar's original Friends and Neighbors (2003): with adamic_adar each shared value adds 1/log(how many nodes have it), so a rare value counts more; pairs then need a shared neighbor or a shared value. Can't be given with twoMode
- `threshold`: keep only pairs scoring at least this (default: no limit)
- `pairs`: score these pairs instead, linked or not, in the order given (0 for a pair with nothing shared): a list of (node, node) or a set of edges; count and threshold don't apply

Example: predictLinks(threshold=0.5, count=None, add=true),
predictLinks(pairs=[(v1, v2), (v3, v9)], method="pa")

### `rewire(times=None, name=None, seed=0, keep=None, degrees=True)`

Makes a randomized copy of the graph in a new tab keeping every node's
degree (repeated swaps of edge ends): the null model for "is this
structure more than chance?". Compare e.g. transitivity() or modularity
here and there. Edge weights travel with the swapped ends (as in R's
rewire), and weight-aware commands such as fastGreedyClusters use
them; for an unweighted null like R's sample_degseq, set every
e.weight = 1 first. With degrees=false degrees change instead: each
step moves one end of a random edge to a random node it isn't linked
to, so a heavy-tailed graph drifts towards a random one. The new tab
becomes the current graph, so rewire() again (in a loop) rewires the
last copy in place: a chain of swaps, as a Markov chain sampler draws
them. For draws that each start from the original, go back to it with
use(its name) before each call; each call then replaces the tab of
the same name, so a loop leaves one copy.

**Arguments**

- `times`: how many swaps or moves (default: 10 x the number of edges)
- `name`: name of the new tab (default: "rewired"); a tab of that name is replaced, or rewired again if it is the current one
- `seed`: any number repeats the result; None varies it
- `keep`: a node field: only swap ends that share its value, so the edges between each pair of values stay the same in number (default: any swap)
- `degrees`: false moves edge ends at random instead of swapping them, so degrees change (keep= then doesn't apply)

Example: rewire(keep=kind) keeps a two-mode network two-mode (plants still
only link to pollinators)

### `similarTo(node, method='jaccard', count=10, alpha=0.9, name='similarity')`

Scores every node by how similar it is to a given node, stores the
score in a node field and returns the most similar nodes. Direction is
ignored.

**Arguments**

- `node`: the node to compare against
- `method`: "jaccard" (shared neighbors / all neighbors of either), "dice" (2 x shared / sum of degrees), "adamic_adar" (shared neighbors, rare ones counting more), "regular" (regular equivalence, Leicht, Holme and Newman: nodes are similar if their neighbors are similar, so nodes with the same role score high even with no neighbors in common) or "role" (GraphWave signatures, as roleEmbed, so nodes in the same kind of position match wherever they are, scored 1 / (1 + distance); up to 2000 nodes)
- `count`: how many of the most similar nodes to return
- `alpha`: for "regular": how much longer paths count (below 1)
- `name`: node field the scores are stored in

Example: similarTo(v1, "regular")

### `simplify(combine='sum', loops=True)`

Merges parallel edges between the same two nodes (and the same
direction) into one, whose weight combines theirs. One undo step.

**Arguments**

- `combine`: how the weights combine: "sum", "max", "min", "mean" or "first"; "last" keeps the last of them, all its fields (as networkx's Graph keeps the last line of an edge list)
- `loops`: true also removes self-loops

Example: simplify("max")

### `spinglassClusters(spins=25, gamma=1.0, seed=0, name='spinglass_class', weight=None)`

Finds communities by simulated annealing of a spin model
(Reichardt-Bornholdt); handles negative edge weights (signed networks,
with weight=).
Slow: for graphs up to about 2,000 nodes (refuses above 5,000). Needs a
connected graph. Returns the communities.

**Arguments**

- `spins`: the most communities allowed
- `gamma`: above 1 favors smaller communities
- `seed`: any number repeats the result; None varies it
- `name`: node field the communities are stored in
- `weight`: an edge field of tie strengths (default: unweighted, every edge 1)

### `umapLayout(minDist=0.01, epochs=500, seed=0)`

Places nodes by UMAP on the graph's connections: tight, well-separated
islands for clusters. Edge weights count as similarity.

**Arguments**

- `minDist`: how tightly points may pack, from 0 to 1
- `epochs`: how many rounds of optimization (more is more polished)
- `seed`: any number repeats the layout; None varies it

### `useIgraph(on=True)`

Switches the statistics between igraph and networkx / numpy (to compare
results or work around a problem). Prints which engine is active.

**Arguments**

- `on`: true uses igraph, false uses networkx / numpy instead

Example: useIgraph(false)

### `voronoiClusters(name='voronoi_class', weight=None)`

Picks central "generator" nodes automatically and gives every other
node to its nearest one (in hops, or with weight= at length 1/weight). Returns the communities,
with the generator nodes in their .seeds.

**Arguments**

- `name`: node field the communities are stored in
- `weight`: an edge field of tie strengths (default: unweighted, every edge 1)

### `walktrapClusters(count=None, steps=4, name='walktrap_class', weight=None)`

Groups nodes that short random walks tend to stay among, building a
hierarchy, and cuts it into communities; cutDendrogram(count) re-cuts it.
Returns the communities.

**Arguments**

- `count`: how many communities to cut the hierarchy into (default: where modularity is highest); a graph in pieces gets at least one per piece
- `steps`: how long the random walks are
- `name`: node field the communities are stored in
- `weight`: an edge field of tie strengths (default: unweighted, every edge 1)

Example: walktrapClusters(8)

## Graphviz layouts: dot, neato, sfdp, fdp, circo, twopi, osage; overlap removal

### `circoLayout(mindist=0.5, leafRows=1, root=None, oneBlock=False)`

Puts the biconnected parts of the graph on circles, chained together:
shows rings and cycles (pathways, loops). Each circle is ordered to cut
edge crossings. GUESS's own version of Graphviz's circo: it runs without
Graphviz and on thousands of nodes; graphvizLayout("circo") runs
Graphviz's.

**Arguments**

- `mindist`: space between neighbors on a circle, in inches (0.5: edges about as long as frLayout's; Graphviz's own default, 1, spreads the drawing about twice as wide)
- `leafRows`: rows for a node's leaves (neighbours tied to nothing else): 1 puts them all on one arc, as circo does; 2 or 3 stagger big fans of leaves over that many rows, for tighter fans
- `root`: a node: the circle holding it goes in the middle (default: the biggest circle)
- `oneBlock`: true puts every node on one circle, ordered to cut crossings, instead of one circle per biconnected part

Example: circoLayout(leafRows=2)

### `dotLayout(rankdir='TB', clusters=None, nodesep=0.25, ranksep=0.5, route=True)`

Draws the graph in layers with Graphviz's dot: edges point one way,
crossings are minimized and long edges are routed around nodes as smooth
bends. Best for hierarchies, dependency and citation graphs.

**Arguments**

- `rankdir`: which way edges point: "TB" (down), "LR" (left to right), "BT" or "RL"
- `clusters`: node field whose values' nodes are kept together in a box, e.g. dept (default: none)
- `nodesep`: space between nodes in a layer, in inches
- `ranksep`: space between layers, in inches
- `route`: true routes long edges as smooth bends; false draws them straight

### `fdpLayout(clusters=None, overlap='prism')`

A force layout that can keep clusters together.

**Arguments**

- `clusters`: node field whose values each get their own box, e.g. louvain_class (default: none)
- `overlap`: a Graphviz overlap setting: "prism" removes node overlaps

  ```
  afterwards, "true" leaves them (also "false", "scale",
  "voronoi", "compress")
  ```

Example: fdpLayout(clusters=louvain_class)

### `graphvizLayout(engine='dot', **attrs)`

Lays the graph out with any Graphviz engine. Other keyword arguments
become Graphviz graph attributes. Pinned (fixed) nodes stay put in neato
and fdp.

**Arguments**

- `engine`: "dot", "neato", "fdp", "sfdp", "circo", "twopi", "osage" or "patchwork"

Example: graphvizLayout("neato", mode="sgd", overlap="prism") or graphvizLayout("dot", rankdir="LR", ranksep=1)

### `neatoLayout(mode='major', model='shortpath', field=None, overlap='prism')`

Places nodes so their distances on screen follow their distances in the
graph (stress majorization: the best-quality layout up to a few thousand
nodes).

**Arguments**

- `mode`: "major" (stress majorization), "sgd" (faster) or "KK" (Kamada-Kawai)
- `model`: how graph distance is measured: "shortpath", or "circuit" for resistance distance
- `field`: an edge field giving each edge's preferred length, e.g. weight (default: all the same)
- `overlap`: a Graphviz overlap setting: "prism" removes node overlaps

  ```
  afterwards, "true" leaves them (also "false", "scale",
  "voronoi", "compress")
  ```

Over 1000 nodes, mode "major" with model "shortpath" runs GUESS's sparse
stress (pivots plus sampled pairs: seconds where Graphviz takes minutes)
unless a node is pinned.

### `osageLayout(clusters)`

Packs each value's nodes into a rectangle and packs the rectangles
together: a compact overview of the groups.

**Arguments**

- `clusters`: node field whose values define the groups, e.g. dept

Example: osageLayout(dept)

### `prismLayout(method='prism', sep=4)`

Moves nodes apart until none overlap, keeping the shape of the current
layout. Works after any layout. "prism" is GUESS's own version of
Graphviz's PRISM (no Graphviz needed; seconds on 10,000 nodes); the
other methods run Graphviz's.

**Arguments**

- `method`: "prism", "voronoi", "scale" (spread evenly), "scalexy", "compress", "vpsc" or "ortho"
- `sep`: extra margin around nodes, in points

### `routeEdges(method='curved', padding=4, edges=None, live=None, force=False)`

Reroutes edges around the nodes in their way, leaving the nodes where they
are. Every node is still in the way, and nodes must not overlap
(prismLayout() moves them apart). A layout, bundleEdges or straightenEdges
stops live rerouting; straightenEdges() makes the edges straight again.
g.edges >> routeEdges("ortho") and (dept == 'dept1') >> routeEdges do the
same as passing edges=.

**Arguments**

- `method`: "curved" (smooth curves), "ortho" (horizontal and vertical pieces with right-angle turns, as in circuit and architecture diagrams) or "polyline" (straight pieces)
- `padding`: how far edges keep from nodes (0 or more)
- `edges`: route only some: edges, or nodes (the edges among them) (default: all edges)
- `live`: true routes the edges again when you drag a node (default: true under 300 edges)
- `force`: true routes even very many edges (over 1000, or 3000 for "ortho"), which may take a while

### `sfdpLayout(overlap='prism', K=None)`

Graphviz's multilevel force layout: fast on large graphs (thousands to
tens of thousands of nodes) with good global structure.

**Arguments**

- `overlap`: a Graphviz overlap setting: "prism" removes node overlaps

  ```
  afterwards, "true" leaves them (also "false", "scale",
  "voronoi", "compress")
  ```
- `K`: ideal edge length in inches (default: Graphviz's)

### `twopiLayout(root=None, ranksep=1)`

Places nodes on rings by their distance from a root, each node's
subtree in its own wedge. Like Graphviz's twopi, but GUESS's own (no
Graphviz needed): each ring is only as big as its nodes need, so the
rings stay circles without nodes overlapping; graphvizLayout("twopi")
runs Graphviz's.

Edges whose weight is 0 are left out of the rings (as in twopi); a
piece of the graph they split off is drawn on its own.

**Arguments**

- `root`: the center node, a node or its name, or a list with one node for each separate piece of the graph (default: the middle of a longest path)
- `ranksep`: least gap between rings, in inches (default 1); a list gives the gap ring by ring, e.g. [1, 2, 0.5], the last one repeating outward

Example: twopiLayout(v1)

## ELK layouts (Eclipse Layout Kernel): layered, trees, radial, stress, force, packing

### `elkLayout(algorithm='layered', direction=None, spacing=None, route=True, options=None)`

Runs an ELK (Eclipse Layout Kernel) layout. Pinned nodes keep their
positions where the algorithm supports it.

**Arguments**

- `algorithm`: "layered" (a Sugiyama-style layered drawing with its edges routed around the nodes), "mrtree", "radial", "stress", "force", "disco", "box", "rectpacking" or "random"
- `direction`: "DOWN", "RIGHT", "LEFT" or "UP" (default: "DOWN" for layered, the algorithm's own choice otherwise)
- `spacing`: the space between nodes (default: ELK's)
- `route`: false keeps edges straight (only layered routes them)
- `options`: a dict of any other ELK options, e.g. {"layered.spacing.nodeNodeBetweenLayers": 80} (the "elk." prefix is added)

Over 300 nodes, "stress", "force" and "radial" run GUESS's own sparse
stress (as neatoLayout), forceAtlasGLayout and twopiLayout instead:
ELK's take minutes there.
Pinned nodes, or options=, keep ELK's own.

Example: elkLayout("layered", direction="RIGHT")

## Cola layout (WebCola): constrained stress layout, no overlaps, flow

### `colaLayout(edgeLength=None, nodeSpacing=10, avoidOverlap=True, flow=None, flowSeparation=50, alignment=None, gapInequalities=None, handleDisconnected=True, unconstrIter=0, userConstIter=0, allConstIter=0, iterations=1000, maxSimulationTime=4000, convergenceThreshold=0.01, edgeSymDiffLength=None, edgeJaccardLength=None, randomize=False, seed=0)`

Runs Cola (WebCola, the constraint-based layout of Tim Dwyer and
colleagues: Dwyer, Koren & Marriott, "IPSep-CoLa", InfoVis 2006; Dwyer,
Marriott & Stuckey, "Fast node overlap removal", GD 2005), ported from
WebCola with the defaults of cytoscape.js-cola. It minimizes stress (each
pair of nodes as far apart as their graph distance) by gradient descent,
and after every step projects the positions onto separation constraints
solved with VPSC, so nodes never overlap and user constraints hold.
It starts from the current positions and animates; Stop ends it early.
Pinned (fixed) nodes stay where they are. Every pair of nodes is
compared, so it suits graphs up to a few thousand nodes.

**Arguments**

- `edgeLength`: ideal edge length, a number or an edge field giving one per edge (default: 100)
- `nodeSpacing`: extra space around every node
- `avoidOverlap`: true keeps node boxes apart
- `flow`: "y": every edge points down; "x": left to right; None: no direction. Edges inside cycles are left free
- `flowSeparation`: how far each edge must point in the flow direction
- `alignment`: {"vertical": [[a, b, ...], ...], "horizontal": [[...]]}: each list shares an x (vertical) or y (horizontal) coordinate; an entry may be (node, offset)
- `gapInequalities`: [{"axis": "y", "left": a, "right": b, "gap": 25}, ...]: b at least gap below (or right of) a; "equality": true makes it exact
- `handleDisconnected`: true packs connected components side by side (skipped when any node is pinned, so pinned nodes stay put)
- `unconstrIter`: Cola's initial iterations without constraints
- `userConstIter`: initial iterations with user constraints only
- `allConstIter`: initial iterations with all constraints
- `iterations`: most iterations of the main loop
- `maxSimulationTime`: stop the main loop after this many ms (None for no limit, needed for exactly repeatable results on big graphs)
- `convergenceThreshold`: stop when a step moves nodes less than this
- `edgeSymDiffLength`: used when edgeLength is not given: a base length scaled up by how different the two end nodes' neighborhoods are, base * (1 + sqrt(size of the symmetric difference))
- `edgeJaccardLength`: the same with the Jaccard overlap of the two neighborhoods, base * (1 + overlap); used when neither edgeLength nor edgeSymDiffLength is given
- `randomize`: true starts from random positions instead of the current ones
- `seed`: random seed for randomize

## CiSE: clusters drawn as circles

### `ciseLayout(clusters, nodeSeparation=12.5, idealInterClusterEdgeLengthCoefficient=1.4, allowNodesInsideCircle=False, maxRatioOfNodesInsideCircle=0.1, springCoeff=0.45, nodeRepulsion=4500, gravity=0.25, gravityRange=3.8, seed=0)`

Draw each cluster's nodes on a circle and lay the circles out with a
spring embedder (CiSE, Dogrusoz, Belviranli & Dilek, IEEE TVCG 2013;
ported from the i-Vis group's (Bilkent) cytoscape.js-cise).

**Arguments**

- `clusters`: a node field or its name (one circle per value; nodes with no value (None) are placed freely), e.g. louvain_class or "dept", or a list of node groups such as groupBy(dept)
- `nodeSeparation`: the gap between nodes on a circle
- `idealInterClusterEdgeLengthCoefficient`: scales the 50 px ideal length of inter-cluster edges
- `allowNodesInsideCircle`: true lets nodes that only link to their circle neighbors move inside the circle
- `maxRatioOfNodesInsideCircle`: the largest share of a circle's nodes that may move inside it
- `springCoeff`: spring strength in the spring embedder
- `nodeRepulsion`: how hard nodes push apart in the spring embedder
- `gravity`: pull toward the center in the spring embedder
- `gravityRange`: how far out gravity starts to act
- `seed`: random seed for the circles' starting placement

Steps: AVSDF orders each circle to cut crossings; a CoSE spring embedder
places the circles (as big nodes) and the free nodes; then springs on
inter-cluster edges move and turn the circles, circles are reversed
when that aligns them better with their neighbors, and neighboring
nodes on a circle swap when that does not add crossings.


Pinned (fixed) nodes stay put: CiSE itself has no pinning, so a pinned
node is taken out of its cluster and treated as an immovable free node.

## Layouts

### `binPackLayout(rescale=True)`

Packs the connected components next to each other.

**Arguments**

- `rescale`: true (default) first rescales the components to similar densities; false packs them as they are

### `centerAfterLayout(state)`

Whether the view re-centers after each layout (on by default). Turn it
off to control the view yourself.

**Arguments**

- `state`: true re-centers the view after every layout, false leaves it alone

### `chordLayout(field, bundle=True)`

Draws the network as a chord diagram: every node on one ring, each group
of a node field in its own arc (largest group first, best-connected
nodes first), with the edges bundled as chord diagrams draw them
(hierarchical edge bundling: through a point inside each group's arc),
so the links between two groups merge into one arc. The ring's size
follows the node sizes. plotChord(field) is the same picture as a chart,
one arc per group.

**Arguments**

- `field`: the node field whose values make the arcs
- `bundle`: true (default) bundles edges with strength 0.85; a number from 0 to 1 sets how strongly (0.5 bundles less); false keeps edges straight

### `circleLayout(field=None, node=None, x=None, y=None)`

Places nodes on circles. With no arguments, all nodes go evenly on one
circle (radius 450 around 500,500).

With only `field`, it makes one circle per value of that node field
(bigger groups get bigger circles, the biggest first), packed in rows.

circleLayout(field, node) puts node at (500, 500) (or at x, y) and its
neighbors on a circle around it, ordered by `field`, at a radius
proportional to `field`. Other nodes are left alone.

**Arguments**

- `field`: a node field: one circle per value; or, with node, the field (of the neighbors, or of the connecting edges) that orders and spaces the neighbors
- `node`: the node to put at the center, with its neighbors around it
- `x`: x position of the center node (give with y; default 500)
- `y`: y position of the center node (default 500)

### `dagLayout()`

dagLayout() lays out a directed acyclic graph with a spring layout,
keeping each node on a horizontal line for its level (sources at the
top), for 500 iterations (fewer on graphs over 1000 nodes). Cycles are
broken first.

### `fcoseLayout(quality='default', seed=0, idealEdgeLength=50, nodeRepulsion=4500, edgeElasticity=0.45, gravity=0.25, gravityRange=3.8, nodeSeparation=75, sampleSize=25, iterations=2500)`

Runs fCoSE (Balci & Dogrusoz 2022, as in Cytoscape.js): a fast spectral
draft, then the CoSE spring embedder to tidy it. Good all-round quality
up to a few thousand nodes; for larger graphs use forceAtlasGLayout(). Pinned (fixed) nodes stay where they are.
Components are packed side by side.

**Arguments**

- `quality`: "default"; "draft" stops after the spectral step; "proof" cools more slowly for a tidier result
- `seed`: seed for the random generator (default 0)
- `idealEdgeLength`: the length springs pull edges toward (default 50)
- `nodeRepulsion`: how strongly nodes push each other apart (default 4500)
- `edgeElasticity`: spring stiffness (default 0.45)
- `gravity`: pull toward the center (default 0.25)
- `gravityRange`: how far gravity reaches (default 3.8)
- `nodeSeparation`: spacing in the spectral step (default 75)
- `sampleSize`: nodes sampled in the spectral step (default 25)
- `iterations`: most spring steps to run (default 2500)

### `forceAtlas2Layout(iterations=None, scaling=None, gravity=1.0, strongGravity=False, linLog=False, dissuadeHubs=False, preventOverlap=False, edgeWeightInfluence=1.0, gravitySources=None, continuous=False)`

Runs Gephi's ForceAtlas2 from the current positions (animated; Stop ends
it early).

**Arguments**

- `iterations`: steps to run (default 500, fewer on big graphs)
- `scaling`: repulsion strength (default 2, or 10 under 100 nodes)
- `gravity`: pull toward the center (default 1)
- `strongGravity`: true makes gravity grow with distance (keeps components close)
- `linLog`: true uses LinLog mode: tighter, more separated clusters
- `dissuadeHubs`: true pushes hubs to the periphery (authorities central)
- `preventOverlap`: true keeps node discs apart (best run after a first pass)
- `edgeWeightInfluence`: 0 ignores weights, 1 (default) uses them, more than 1 exaggerates them
- `gravitySources`: nodes that act as extra centers of gravity: every node is pulled toward the nearest of them (in hops) instead of the center, so the graph forms a cluster around each (MultiGravity ForceAtlas2)
- `continuous`: true keeps it running between cells (stopLayout() or Esc ends it): drag nodes or change the graph and it carries on from there

Example: forceAtlas2Layout(linLog=true, preventOverlap=true)

### `frLayout(width=None, height=None, continuous=False)`

Runs Fruchterman-Rheingold (as in Pajek) starting from the current
positions and fits the result into a square grid with cells the size of
the largest node.

**Arguments**

- `width`: width of the area (give with height; default: a square with side about 8 x node size x sqrt(nodes))
- `height`: height of the area (give with width)
- `continuous`: true keeps it running between cells (stopLayout() or Esc ends it): drag nodes or change the graph and it carries on from there

### `gemLayout(seed=0)`

Runs the GEM force-directed layout (Frick et al.).

**Arguments**

- `seed`: seed for the random generator (default 0); change it for a different result

### `hiveLayout(axis=None, position=None, transform='rank', axes=None, inner=60, length=440, curved=True)`

Draws a hive plot (Krzywinski et al.): nodes on radial axes, placed
along them by a number, with edges drawn as curves between axes. The
axes are drawn with their labels; any later layout removes them.

**Arguments**

- `axis`: node field: one axis per value (the most common values, the rest merged into "other"). Default: for directed graphs the classic source / hub / sink axes (only outgoing, both, only incoming edges), otherwise leaves / connectors / hubs by degree
- `position`: numeric node field that places each node along its axis (default: totaldegree)
- `transform`: how positions are spread: "rank" (default; evenly spaced), "linear" or "log"
- `axes`: the most axes to draw (default 6)
- `inner`: distance from the center to where the axes start (default 60)
- `length`: length of each axis (default 440)
- `curved`: true (default) draws edges as curves; false leaves them straight

Example: hiveLayout(dept, pagerank) or hiveLayout(louvain_class, axes=5)

### `isomLayout(iterations=None)`

Runs the JUNG ISOM (self-organizing map) layout.

**Arguments**

- `iterations`: number of epochs (default 2000)

### `jfrLayout()`

jfrLayout() runs the JUNG Fruchterman-Rheingold layout (random start in
a 1000 x 1000 area, up to 700 cooling iterations).

### `jkkLayout()`

jkkLayout() runs the JUNG Kamada-Kawai layout: unweighted graph
distances, random start, 2000 iterations each moving the worst-placed
node. (kkLayout is GUESS's own Kamada-Kawai: a circle start, each
component separately, fitted to a box.)

### `jSpringLayout(iterations=None)`

Runs the JUNG spring layout from random positions.

**Arguments**

- `iterations`: run exactly this many steps (default: until it settles, or 500 steps, fewer on graphs over 1000 nodes)

### `kkLayout(width=None, height=None)`

Runs Kamada-Kawai on each connected component, starting from a circle,
then fits the result into a box.

**Arguments**

- `width`: width of the box (give with height; default: a square with side about 8 x node size x sqrt(nodes))
- `height`: height of the box (give with width)

### `labelAdjustLayout(margin=2)`

Moves nodes just enough that nodes and their visible labels stop
overlapping (Gephi's Label Adjust).

**Arguments**

- `margin`: extra space kept around each node and label (default 2)

### `layoutOnly(nodes, layout=None, *args, **options)`

Lays out just some nodes, leaving every other node where it is. With
forceAtlas2Layout (the default) they settle against their neighbors.
With another layout the nodes are laid out by themselves, then sized so
their edges are as long as the graph's usual edge, but never larger than
the box they took up, and centered in it. Nodes pinned (n.fixed = true)
stay pinned. Then they are nudged apart from each other (tidy=false
skips it). Any further arguments go to the layout. Returns the nodes.

**Arguments**

- `nodes`: the nodes to lay out (at least two)
- `layout`: the layout to use, as a function or its name (default: forceAtlas2Layout)

Example: layoutOnly(sel, circleLayout)

### `mdsLayout()`

mdsLayout() places nodes by classical multidimensional scaling of the
edge weights (an edge's weight is the distance between its endpoints,
every other pair is at distance 1). Nodes without edges are not moved.

### `mirrorLayout(horizontal=True)`

Flips the layout.

**Arguments**

- `horizontal`: true (default) flips it left-right; false flips it upside down

### `moveLayout(x, y)`

Moves the layout so its top-left corner is at (x, y).

**Arguments**

- `x`: new left edge
- `y`: new top edge

### `noverlapLayout(margin=5, ratio=1.2)`

Nudges nodes apart until none overlap (Gephi's Noverlap).

**Arguments**

- `margin`: extra space kept around each node (default 5)
- `ratio`: each node counts as a disc this many times its size (default 1.2)

### `physicsLayout(iterations=None, continuous=False)`

Runs the graphopt physics layout (charged nodes, springs) from the
current positions.

**Arguments**

- `iterations`: number of steps (default 500, fewer on graphs over 1000 nodes)
- `continuous`: true keeps it running between cells (stopLayout() or Esc ends it): drag nodes or change the graph and it carries on from there

### `pullComponents(state=True)`

Whether force-directed layouts (frLayout, forceAtlas2Layout,
springLayout, kkLayout, …) pull small components back toward the
largest one when they finish. When on (the default), each drifts
straight back toward its center until it nearly touches something, so
no big empty space is left.

**Arguments**

- `state`: true (the default) pulls components in; false leaves them where the layout put them

### `radialLayout(node, edges=None, direction='out')`

Lays the graph out as a radial tree around a node (placed at 0,0),
following a breadth-first spanning tree (Eades' radial drawing). Nodes
not reachable from it stay put.

**Arguments**

- `node`: the node at the center
- `edges`: only build the tree from these edges (default: all edges)
- `direction`: for directed edges: "out" (default) follows them outwards, "in" follows them backwards (everything that leads to node), "both" ignores direction

### `randomLayout(width=None, height=None, smooth=0)`

Places nodes at random. With no size given the area is a square sized
for the graph (side about 8 x node size x sqrt(nodes): 10 nodes of size
10, 253).

**Arguments**

- `width`: width of the area (give with height; default: sized for the graph)
- `height`: height of the area (give with width)
- `smooth`: how many rounds of moving each node halfway to its neighbors' average (default 0). smooth=3 is still quick on huge graphs (about 50 ms more for 50,000 nodes) and makes edges about 6 times shorter; more rounds shorten them further but pile leaves onto hubs

### `rescaleLayout(*d)`

rescaleLayout(percent) scales the layout by percent (0.5 = half size)
about its top-left corner; rescaleLayout(xpercent, ypercent) scales each
axis separately; rescaleLayout(width, height) with integers fits the
layout into a width x height box at the origin. rescaleLayout(nodes,
percent) or rescaleLayout(nodes, xpercent, ypercent) spreads out (or
draws together) just those nodes about their center, leaving the rest
where they are (Gephi's Scale layout).

### `ringMove(node, index)`

Moves a node to a new place around the circle made by circleLayout()
and re-spaces the ring (what dragging a node around the circle does).

**Arguments**

- `node`: the node to move
- `index`: its new position around the ring (0 is first)

### `rotateLayout(degrees=90)`

Turns the layout clockwise about its center.

**Arguments**

- `degrees`: how far to turn, in degrees (default 90)

### `scatterLayout(x, y, width=1000, height=1000)`

Places nodes by two numeric fields, as a scatter plot. Dragging a node
then edits those two values.

**Arguments**

- `x`: numeric field for the horizontal position (grows to the right)
- `y`: numeric field for the vertical position (grows upwards)
- `width`: width of the area (default 1000)
- `height`: height of the area (default 1000)

### `sgdLayout(iterations=30, weight=None, seed=0, eps=0.01, length=40)`

Draws the graph by minimizing stress with stochastic gradient descent
(Zheng, Pawar & Goodman 2019, the s_gd2 method): every pair of nodes
moves toward being as far apart as their graph distance. It starts from
random positions and is fast and reliable, often better than
Kamada-Kawai. Each connected component is laid out on its own, then
packed; components of more than 3,000 nodes are refused (use
pivotMDSLayout or drlLayout).

**Arguments**

- `iterations`: number of passes (default 30)
- `weight`: an edge field used as edge lengths (default: every edge counts as one hop)
- `seed`: seed for the random start (default 0)
- `eps`: how small the last steps get (default 0.01)
- `length`: pixels per hop of graph distance (default 40)

### `springLayout(iterations=None, continuous=False)`

Runs the GUESS spring layout from the current positions. Stop it early
with the Stop button.

**Arguments**

- `iterations`: run exactly this many steps (default: until it settles, or 1000 steps; on graphs over 1000 nodes 1000 * 1000 / nodes, at least 100)
- `continuous`: true keeps it running between cells (stopLayout() or Esc ends it): drag nodes or change the graph and it carries on from there

### `stopLayout()`

stopLayout() stops a layout started with continuous=true.

### `sugiyamaLayout(bends=False)`

Draws the graph in layers (Sugiyama): edges are made acyclic, nodes put
on levels so every edge points down, crossings reduced by barycentres,
on a 250 x 150 grid.

**Arguments**

- `bends`: true also routes long edges through dummy positions (default false: straight edges)

### `sugiyamaLayout2()`

sugiyamaLayout2() is a simpler layered layout: levels 200 apart, each
node given horizontal room in proportion to its children.

### `translateLayout(dx, dy)`

Moves every node by the same amount.

**Arguments**

- `dx`: distance to move right (negative moves left)
- `dy`: distance to move down (negative moves up)

### `treeLayout(root=None, horizontal=False, spacing=None)`

Draws each connected component as a tidy tree (a breadth-first spanning
tree), parents centered over their children.

**Arguments**

- `root`: the root node, or a list of roots (default: each component's best-connected node)
- `horizontal`: true grows the tree left to right (default: top to bottom)
- `spacing`: distance between neighboring leaves (default: set from the node sizes)

### `weightedKKLayout()`

weightedKKLayout() runs the JUNG Kamada-Kawai layout using shortest
paths where each edge's `weight` is its length.

### `weightedSpringLayout(minLength, maxLength, iterations=None, continuous=False)`

springLayout with each edge's natural length set by its `weight`,
mapped linearly from the lowest weight to the highest.

**Arguments**

- `minLength`: natural length of the lowest-weight edges
- `maxLength`: natural length of the highest-weight edges
- `iterations`: how many steps to run (default: scaled to the graph's size, as for springLayout)
- `continuous`: true keeps it running between cells (stopLayout() or Esc ends it): drag nodes or change the graph and it carries on from there

Example: weightedSpringLayout(10, 100)

## Spatial networks: proximity graphs (Gabriel, Delaunay, nearest neighbors) and interaction models (gravity, Rihll-Wilson, radiation)

### `interactionModel(model='retail', size=None, alpha=1.05, beta=0.1, gamma=None, edges='largest', lat=None, lon=None, x=None, y=None, iterations=10000)`

Estimates how much flows between places from where they are (and, for
some models, how big they are), as in Brughmans and Peeples,
Archaeological Network Science, chapter 8. Distances d come from the
nodes' locations, as in proximityGraph (km from latitude/longitude, or x=
and y= fields). Stores each node's total inflow in `inflow` (and, for
retail, its final attractiveness in `W` and `terminal` true or false),
and replaces the edges with flows (field `flow`). Returns the flows as a
matrix (m.row(v), m.show()).

**Arguments**

- `model`: "gravity": T_ij = v_i v_j f(d_ij), with v the size and deterrence f(d) = exp(-beta d), or 1 / (1 + beta d)^gamma when gamma is given; "retail": Rihll and Wilson (1987), every place sends out the same flow, shared among destinations by attractiveness W^alpha exp(-beta d); W then grows where more arrives (dW = 0.01 (inflow - W)) until it settles. Places that take in more than their own largest outflow are "terminals", the centers the model finds without being told any sizes; "radiation": Simini et al. (2012), T_ij = m_i n_j / ((m_i + s_ij) (m_i + n_j + s_ij)), s_ij the size of everything nearer to i than j is
- `size`: a node field of sizes (populations), for "gravity" and "radiation" (default: every node 1)
- `alpha`: for "retail": returns to scale (above 1, big places pull more than their share; default 1.05)
- `beta`: how fast flow falls off with distance (per km for latitude/longitude; default 0.1)
- `gamma`: for "gravity": use the power deterrence with this exponent (default: the exponential one)
- `edges`: which flows become edges: "largest" draws each place's largest flow to another place; a number such as 0.1 keeps that share of the strongest flows
- `lat`: the latitude field (default: found as geoLayout does)
- `lon`: the longitude field (default: found as geoLayout does)
- `x`: a field of projected x coordinates
- `y`: a field of projected y coordinates
- `iterations`: for "retail": the most rounds of growing W (default 10000; it stops sooner once W settles)

Example: interactionModel("retail")

### `proximityGraph(method='gabriel', k=3, distance=None, beta=1.5, lat=None, lon=None, x=None, y=None, name='length')`

Replaces the edges with a proximity graph of the nodes' locations: who
is near whom, the usual null model for spatial interaction (Brughmans and
Peeples, Archaeological Network Science, section 7.6). Locations come
from latitude/longitude fields (as geoLayout finds them; distances in
km), or x= and y= fields of projected coordinates (UTM eastings and
northings, in their units), or the drawing. Hidden nodes are left out.
Undo brings the old edges back. Returns the number of edges.

**Arguments**

- `method`: from sparsest to densest: "mst": minimum spanning tree, the shortest edges that connect everything; "relative": relative neighborhood graph, i and j are linked unless some k is nearer to both of them than they are to each other (Toussaint 1980); "beta": beta skeleton, an empty region between i and j, the bigger beta the sparser (Kirkpatrick and Radke 1985); "gabriel": i and j are linked when the circle with them at the ends of its diameter holds no other node (Gabriel and Sokal 1969); "delaunay": the Delaunay triangulation, neighbors across the edges of their Voronoi (Thiessen) cells; "knn": each node to its k nearest, a link either way; "distance": every pair within `distance` of each other
- `k`: for "knn": how many nearest neighbors (default 3)
- `distance`: for "distance": the largest distance linked, in km for latitude/longitude, else in the coordinates' units
- `beta`: for "beta": 1 or more (1 is the Gabriel graph, 2 the relative neighborhood graph; default 1.5)
- `lat`: the latitude field (default: found as geoLayout does)
- `lon`: the longitude field (default: found as geoLayout does)
- `x`: a field of projected x coordinates (eastings)
- `y`: a field of projected y coordinates (northings)
- `name`: the edge field for each edge's length (default length)

Example: proximityGraph("gabriel")

### `tomogravity(loads, routing, lam=0.01)`

Estimate how much traffic goes between each pair of places from the
traffic counted on the links between them (network tomography), by
Zhang, Roughan, Duffield and Greenberg's tomogravity (2003): start
from the gravity model, where i sends to j in proportion to all i
sends times all j receives, then move as little as possible (each
pair relative to its gravity guess) to fit the link counts, keeping
every flow at 0 or above. The links must include those where traffic
enters and leaves the network, so that each place's totals are
known. A place's traffic to itself that no link counts (its column
all zeros, when the leave and arrive links count only traffic
between different places) is left out: its estimate is 0. Returns the estimated flows: one list over the n x n
origin-destination pairs (1 to 1, 1 to 2, ..., n to n) per row of
loads, as R's networkTomography::tomogravity(...)$Xhat.

**Arguments**

- `loads`: the link loads: a list with one number per link, or a list of such lists (one per time)
- `routing`: the routing matrix: one row per link and one 0/1 column per origin-destination pair, 1 when the pair's traffic crosses the link
- `lam`: how much the gravity guess counts against the link counts (default 0.01; near 0 fits the counts exactly)

Example: tomogravity([[60, 40, 70, 30]], [[1, 1, 0, 0], [0, 0, 1, 1], [1, 0, 1, 0], [0, 1, 0, 1]])

## Structure-aware layout (motifLayout, after LUMINA)

### `motifLayout(spacing=None, minStar=3, minCycle=3, maxCycle=40, minChain=2, minParallel=2, leavesAround=True, gap=2.0, iterations=300, outline=False, seed=0)`

A structure-aware layout (a port of LUMINA, the IntAct team's layout for
protein networks). It finds four shapes and gives each its own
arrangement: cycles become circles, chains (paths ending in a leaf) hang
off their anchor as small rings, a node with leaves becomes a star with
the leaves in rings around it, and nodes sharing exactly the same
neighbors (parallel) line up in a grid between them. Each shape is
treated as one big node while the whole is laid out by stress
majorization, so the drawing keeps graph distances; components are
turned to fit and packed. Each node's shape is stored in the field
`motif` ("star 3", "cycle 1", ...), so colorize(motif) or groupBy(motif)
work. Fixed nodes keep their positions.

**Arguments**

- `spacing`: the distance between neighboring nodes in a shape (default: from node sizes)
- `minStar`: the leaves a node needs to be a star (default 3)
- `minCycle`: the fewest nodes in a ring (at least 3)
- `maxCycle`: the most nodes in a ring (default 40)
- `minChain`: the fewest nodes in a chain (at least 2)
- `minParallel`: the fewest neighbors a node needs to join a parallel group (default 2)
- `leavesAround`: true puts smaller groups of leaves in rings around their node too; false leaves them to the layout
- `gap`: the room between shapes, in spacings (default 2)
- `iterations`: stress majorization steps (default 300)
- `outline`: true draws an ellipse or box around each shape (removeConvexHulls() clears them)
- `seed`: random seed

## More layouts: multipartite, concentric, ordered, circle packing, isometric layers

### `circlePackLayout(*fields, padding=4, outlines=True)`

Pack the nodes as circles inside one circle per value of a field;
circlePackLayout(field1, field2, ...) nests them (each value of field2
a circle inside its field1 circle, and so on). Each node keeps its
size, so nothing overlaps. Without a field all nodes are packed into
one circle. Any later layout removes the group circles. (Bostock's d3
circle packing.)

**Arguments**

- `padding`: the gap between circles
- `outlines`: false leaves out the drawn, labeled group circles

Example: circlePackLayout(dept)

### `concentricLayout(field, rings=None)`

Put the nodes on rings by their value of a field, the highest value
in the center. Each ring is ordered so neighbors of the ring inside sit
near them, and spaced to fit the nodes' sizes. Compare
twopiLayout(root), rings by distance from one node.

**Arguments**

- `field`: the node field to ring by (degree, a score, a level); a text field gets one ring per value
- `rings`: how many equal ranges to cut a numeric field with many values into (default: 8)

Example: concentricLayout(degree)

### `dualCircleLayout(count=None, field='degree')`

Put the nodes with the highest value of a field on an inner circle
and everyone else on an outer circle, each outer node near the inner
nodes it links to (Gephi's Dual Circle Layout).

**Arguments**

- `count`: how many nodes go on the inner circle (default: the square root of the number of nodes)
- `field`: the node field that picks the inner nodes

### `groupInABoxLayout(field, *finer, inner='stress', padding=10, outlines=True)`

Give each value of a field (a community, a department) its own box
and lay its nodes out inside it (Group-in-a-Box, Rodrigues et al.
2011). The boxes form a squarified treemap, each with an area
proportional to its group's size, ordered so that groups sharing many
edges sit next to each other. Nodes without a value get a box of their
own. More fields nest: groupInABoxLayout(louvain_level1, louvain_level2)
splits each coarse group's box into boxes for its finer groups (the
levels of louvainLevels(), or of a hierarchical clustering cut at a few
counts). Any later layout removes the drawn, labeled boxes.

**Arguments**

- `field`: the node field whose values are the groups, e.g. louvain_class
- `inner`: how each innermost group is laid out: "stress" (its own edges), "circle", or "keep" (the current layout's shape, fitted to the box)
- `padding`: the gap between boxes, and between a box and its nodes
- `outlines`: false leaves out the drawn, labeled boxes

Example: groupInABoxLayout(louvain_class)

### `hairballLayout(neighbors=True, logX=False, logY=False, width=1000, height=1000)`

Draw a Hairball Buster plot (node-neighbor
centrality, Matties et al., JHU/APL): nodes sorted by degree, the
busiest on the left, each at x = its rank and y = its degree (upwards),
with a short tick, level with each node, under the rank of every one of
its neighbors, so each row of ticks shows who a node is tied to. Hubs
tied mostly to hubs, to leaves, or to a clique stand out at a glance,
and two graphs can be compared plot to plot. Edges are left as they are:
g.edges.visible = false shows the plot alone. Any later layout
removes the axes and ticks.

**Arguments**

- `neighbors`: false leaves out the ticks (drawn for up to 5000 edges)
- `logX`: true puts rank on a log scale
- `logY`: true puts degree on a log scale
- `width`: the plot's width
- `height`: the plot's height

### `isometricLayout(field, layers=None, angle=30, gap=None)`

Stack the graph in layers by a node field and
show them at an angle, as planes one above the other: each layer keeps
the current layout's shape, squashed into a diamond, the lowest value at
the bottom (Gephi's Isometric Layout and Network Splitter 3D). Edges
between layers run between the planes. The layer number goes in the
zlayer field, and the planes are outlined; run it again to change the
field or angle without compounding. Any other layout removes the
outlines.

**Arguments**

- `field`: the node field to layer by; a text field gives one layer per value
- `layers`: how many equal ranges to cut a numeric field with many values into (default: 5)
- `angle`: the planes' tilt in degrees (30 = isometric; smaller is flatter)
- `gap`: the distance between layers (default: from the layout's size)

Example: isometricLayout(kind)

### `multipartiteLayout(field, gap=None, vertical=False)`

Put the nodes in one column per value of a node field (in value
order), ordering each column to reduce edge crossings. The
multipartite version of bipartiteLayout.

**Arguments**

- `field`: the node field whose values make the columns (kind, year, level, ...)
- `gap`: the distance between columns (default: they fill 1000 units)
- `vertical`: true makes rows instead of columns

Example: multipartiteLayout(kind)

### `orderedLayout(field, axis='x', iterations=None, inverted=False, length=1000, gravity=1.0)`

Fix each node's position on one axis by a numeric field and run a
ForceAtlas2 force on the other axis only, so connected nodes come
together without breaking the order (Gephi's Ordered Layout and
EventGraphLayout). Nodes without a value go in the middle.

**Arguments**

- `field`: the numeric node field to order by (a year, a step, an order)
- `axis`: "x" orders from left to right, "y" from top to bottom
- `iterations`: how many ForceAtlas2 steps to run (default: scaled to the graph's size)
- `inverted`: true reverses the order
- `length`: the span of the ordered axis
- `gravity`: ForceAtlas2's pull toward the middle on the free axis

Example: orderedLayout(year)

## Display: hulls, legends, background, edges, labels, selection, export

### `autoPlaceLabels(on=True)`

When labels are shown on a graph with up to 300 of them, places them to
avoid overlaps automatically: a short optimizeLabels() search when they
appear, after a layout and after a node drag. Labels at the default
labelpos "right" may move; the field is not changed. Off while
hideOverlappingLabels() is on. On by default.

**Arguments**

- `on`: true places them automatically, false leaves them where labelpos says

### `clearDrawings()`

Remove every drawing made with drawLine, drawText, drawRect and drawCircle.

### `constantLabelSize(on=True, size=None)`

Keeps labels the same size on screen as you zoom (they grow with the
graph otherwise); each label appears once there is room for it and stays
as you zoom further in, so zooming in reveals more labels. Labels inside
nodes keep fitting their nodes.

**Arguments**

- `on`: true keeps them constant, false turns it off
- `size`: the size in pixels (default 10; a node's labelsize still scales its own label)

### `curvedEdges(on=True)`

Draws every edge as a circular arc. Directed edges run clockwise from
source to target, as in Gephi's preview, so a->b and b->a separate and
direction reads without arrows. Undirected edges have no direction to
show: up to 150 edges, each bows to whichever side crosses fewer edges
and nodes; on bigger graphs they all bow the same way on screen (drawn
left to right), so a hub's edges mirror rather than spin.

**Arguments**

- `on`: true for arcs, false for straight lines, or the curvature k from 0 to 2: the arc radius is edge length / k (default 1.2, as in Gephi; 2 gives semicircles)

### `directedEdges(style='taper')`

Sets how directed edges show which way they go. Holten and van Wijk's
user study (CHI 2009) found tapered edges were read fastest and most
accurately, dark-to-light next, and standard arrows among the worst, and
that adding a second cue did not help, so the default uses the taper
alone. An edge's own arrowhead or linestyle still applies: dashed, dotted
and similar styles keep an arrowhead, since they cannot show direction.

**Arguments**

- `style`: "taper" (the default): wide at the source, narrowing to a point at the target, with no arrowhead; "fade": dark at the source, light at the target; "arrow": a line with an arrowhead at the target

### `drawCircle(x, y, r, color=None, fill=None, lineWidth=1.5, style='solid', on=None)`

Draws a circle (graph coordinates), under the graph. Returns the
drawing.

**Arguments**

- `x`: the center's x
- `y`: the center's y
- `r`: the radius
- `color`: the outline color (default: the theme's text color)
- `fill`: a color to fill it (default: not filled)
- `lineWidth`: the outline's width; 0 leaves it out (default 1.5)
- `style`: "solid", "dashed" or "dotted"
- `on`: a node (or a shape) to measure the points from its middle; the drawing then moves with it

### `drawLine(x1, y1, x2, y2, color=None, width=1.5, style='solid', arrow=False, on=None)`

Draws a line on the display, under the graph, in graph coordinates (the
same as node x and y; a node's center is n.x + n.width/2, n.y +
n.height/2). Returns the drawing (.remove(), .move(dx, dy), .color =
...).

**Arguments**

- `x1`: where the line starts: x
- `y1`: where the line starts: y
- `x2`: where it ends (the arrowhead's end): x
- `y2`: where it ends: y
- `color`: the line's color (default: the theme's text color)
- `width`: its width (default 1.5)
- `style`: "solid", "dashed" or "dotted"
- `arrow`: true puts an arrowhead at (x2, y2)
- `on`: a node (or a shape) to measure the points from its middle; the drawing then moves with it

Example: drawLine(0, 0, 100, 50, arrow=true)

### `drawRect(x, y, w, h, color=None, fill=None, lineWidth=1.5, style='solid', on=None)`

Draws a box with its top-left corner at (x, y) (graph coordinates),
under the graph. Returns the drawing.

**Arguments**

- `x`: the top-left corner's x
- `y`: the top-left corner's y
- `w`: the width
- `h`: the height
- `color`: the outline color (default: the theme's text color)
- `fill`: a color to fill it, e.g. "255,200,0,60" for a translucent one (default: not filled)
- `lineWidth`: the outline's width; 0 leaves it out (default 1.5)
- `style`: "solid", "dashed" or "dotted"
- `on`: a node (or a shape) to measure the points from its middle; the drawing then moves with it

### `drawText(x, y=None, text=None, color=None, size=14, anchor='middle', on=None)`

Writes text on the display in graph coordinates, above the graph. Given
a node (or an edge, or a shape from encircle) instead of x and y, it pins
a note just above the node (the middle of the edge) that moves with it.

**Arguments**

- `x`: the text's x, or the node, edge or shape to pin it to
- `y`: the text's y (graph coordinates), or the text when x is a node
- `text`: the text
- `color`: its color (default: the theme's text color)
- `size`: its size in graph units: it zooms with the graph (default 14)
- `anchor`: which part of the text sits at x: "start", "middle" or "end"
- `on`: a node (or a shape) to measure (x, y) from its middle; the text then moves with it

Example: drawText(0, -40, "Before"), drawText(v1, "hub")

### `edgeLabelsAlong(on=True)`

Turns edge labels to run along their edges (kept upright, so they read
left to right).

**Arguments**

- `on`: true runs them along their edges, false keeps them horizontal (the default)

### `encircle(seq, shape=None, color=None, **look)`

Draws a shaded shape around a group of nodes (edges contribute their
endpoints). Also as a set's method: (dept == 'dept3').encircle("blob").
Settings, given as name=value after the color: rotate=false keeps a box
or ellipse upright; padding= is the room left around the nodes;
connect=true keeps a blob in one piece (bridged along the shortest links
between members); strokecolor= (default a darker fill) and strokewidth=
(0: none) style the outline; visible=false hides it. label="Core" names
it, shown just outside the shape in an empty spot (toward the outer edge
of the graph, clear of other shapes); labelpos=, labelsize=,
labelcolor=, labelshape= ("pill", "box") and labeloutline= style the
label as for node labels. Encircling the same nodes (or the same query)
again changes that shape instead of adding another: only the settings
given change. Returns the shape: .color, .strokecolor, .strokewidth,
.shape, .rotate, .padding, .connect and .visible change it;
removeConvexHull(hull) removes it and removeConvexHulls() removes them
all.

**Arguments**

- `seq`: the nodes (or edges), or a query as a string, encircle("dept == 'dept3'", "blob"), for a live shape: its nodes are whatever the query matches as the graph changes
- `shape`: "ellipse" (the default), turned to fit; "box"; "roundbox", a box with rounded corners; "hull", the convex hull; "blob", a soft outline hugging the nodes (metaballs); "bubble", a Bubble Set (Collins et al. 2009): one outline that winds around the nodes not in the group, so it doesn't take them in; "map", a country on a map (GMap, Gansner et al. 2010): the part of the plane nearer its nodes than any other node, out to about the layout's spacing (plus padding), so neighbouring groups share borders; "line", a LineSet (Alper et al. 2011): a smooth band threaded through the nodes in a short route, padding wide on each side (groups may overlap)
- `color`: the fill color (default: each group gets its own light color)

### `encircleBy(field, shape='ellipse', smallest=2, **look)`

Draws one shape around each group of nodes that share a value of a node
field, each in its own color: encircleBy(louvain_class), encircleBy(dept,
"box"), encircleBy(dept, "blob", connect=true). Settings, given as
name=value: label=true names each shape after its group's value
(label="Group {}" puts the value in a text); the others (rotate,
padding, connect, strokecolor, strokewidth, visible, labelpos,
labelsize, labelshape, ...) are as in encircle. The shapes are live:
when the field changes (say after clustering again) they follow, a new
value gets a shape and a value that has gone loses its one. Returns the
shapes (set a setting on all of them at once: shapes.labelsize = 1.5);
removeConvexHulls() removes them.

**Arguments**

- `field`: the node field whose values make the groups
- `shape`: as in encircle (default "ellipse")
- `smallest`: the fewest members a group needs to get a shape (default 2)

### `excentricLens(on=True, radius=None, autoSize=None, maxLabels=None)`

Turns on the lens tool (the toolbar's Lens): a circle that follows the
pointer and lists the labels of the nodes under it beside it, each joined
to its node by a line (excentric labeling). The wheel resizes it,
Shift+wheel scrolls long lists; a click pins it, and then clicking a
label selects its node (Shift: add or remove), "Select" takes everything
under the lens, and the color bars filter the list. Settings not given
keep their values.

**Arguments**

- `on`: true turns it on, false off
- `radius`: the lens radius, in pixels
- `autoSize`: true sizes the lens to the density under it
- `maxLabels`: the most labels listed on each side

### `exportEPS(filename='guess.eps', legends=None)`

Saves the display as EPS (downloaded by the browser): an image of the current view inside the file. For vector output use exportSVG or exportPDF.

**Arguments**

- `filename`: the file to save (default guess.eps)
- `legends`: where the legends go: "right", "left", "top" or "bottom" puts them beside the graph so they never cover it, "inside" over its top-right corner, as on screen (default: left out)

Example: exportEPS("fig.eps", legends="right")

### `exportGIF(filename='guess.gif', legends=None)`

Saves the display as GIF (downloaded by the browser): an image of the current view inside the file. For vector output use exportSVG or exportPDF.

**Arguments**

- `filename`: the file to save (default guess.gif)
- `legends`: where the legends go: "right", "left", "top" or "bottom" puts them beside the graph so they never cover it, "inside" over its top-right corner, as on screen (default: left out)

Example: exportGIF("fig.gif", legends="right")

### `exportJPG(filename='guess.jpg', legends=None)`

Saves the display as JPG (downloaded by the browser, or added to the zip after startImages()).

**Arguments**

- `filename`: the file to save (default guess.jpg)
- `legends`: where the legends go: "right", "left", "top" or "bottom" puts them beside the graph so they never cover it, "inside" over its top-right corner, as on screen (default: left out)

Example: exportJPG("fig.jpg", legends="right")

### `exportPDF(filename='guess.pdf', legends=None)`

Saves the display as PDF (downloaded by the browser, or added to the zip after startImages()). Vector: the whole graph, not just the visible area.

**Arguments**

- `filename`: the file to save (default guess.pdf)
- `legends`: where the legends go: "right", "left", "top" or "bottom" puts them beside the graph so they never cover it, "inside" over its top-right corner, as on screen (default: left out)

Example: exportPDF("fig.pdf", legends="right")

### `exportPNG(filename='guess.png', legends=None)`

Saves the display as PNG (downloaded by the browser, or added to the zip after startImages()).

**Arguments**

- `filename`: the file to save (default guess.png)
- `legends`: where the legends go: "right", "left", "top" or "bottom" puts them beside the graph so they never cover it, "inside" over its top-right corner, as on screen (default: left out)

Example: exportPNG("fig.png", legends="right")

### `exportPS(filename='guess.ps', legends=None)`

Saves the display as PS (downloaded by the browser): an image of the current view inside the file. For vector output use exportSVG or exportPDF.

**Arguments**

- `filename`: the file to save (default guess.ps)
- `legends`: where the legends go: "right", "left", "top" or "bottom" puts them beside the graph so they never cover it, "inside" over its top-right corner, as on screen (default: left out)

Example: exportPS("fig.ps", legends="right")

### `exportSVG(filename='guess.svg', legends=None)`

Saves the display as SVG (downloaded by the browser, or added to the zip after startImages()). Vector: the whole graph, not just the visible area. A script run outside the app (python, Jupyter) writes a plain SVG itself, without legends, hulls or drawings.

**Arguments**

- `filename`: the file to save (default guess.svg)
- `legends`: where the legends go: "right", "left", "top" or "bottom" puts them beside the graph so they never cover it, "inside" over its top-right corner, as on screen (default: left out)

Example: exportSVG("fig.svg", legends="right")

### `figure(filename='figure.pdf', width=None, height=None, units='in', dpi=300, legends=None, fontsize=None, background=None)`

Saves the whole graph as a figure for a paper: PDF or SVG (vector) or PNG
or JPEG, by the file's ending. Labels and legends take colors that suit
the background. File → Export → Figure… sets all of this in a dialog.

```
figure("fig1.pdf", width=8.5, units="cm", legends="right")
figure("fig1.png", width=3.5, dpi=600, legends="bottom", background="white")
```

**Arguments**

- `filename`: the file to save; its ending (.pdf, .svg, .png, .jpg) sets the format
- `width`: the printed width, in units; with height too, the figure fits inside both, keeping its shape (default: one point per unit of the graph)
- `height`: the printed height, in units
- `units`: "in", "cm", "mm", "pt" or "px"
- `dpi`: dots per inch for PNG and JPEG (default 300)
- `legends`: "right", "left", "top" or "bottom" puts the legends beside the graph, "inside" over its top-right corner (default: left out)
- `fontsize`: the legends' text size in points (default 8 when a size is given)
- `background`: "white", "black" (any color), or "none" for transparent PNG and SVG (default: the display's)

### `fisheyeLens(on=True, distortion=None, radius=None, mode=None, sizes=None, focus=None)`

Turns on a graphical fisheye (Sarkar & Brown 1992, as in Pajek's
FishEye): nodes near the pointer spread apart, those farther away crowd
together, edges and labels following them. Each node's distance from the
focus, normalized by the radius, becomes (d+1)x/(dx+1) for distortion d.
Display only: x and y, layouts and the selection don't change (a node
dragged under the lens lands where it is dropped).

**Arguments**

- `on`: true turns it on, false off
- `distortion`: d, 0 or more (default 3)
- `radius`: in pixels (default 250); 0 distorts the whole view
- `mode`: "polar" (the default) distorts radially, "cartesian" along x and y separately
- `sizes`: true grows nodes by the local magnification
- `focus`: a node or (x, y) to fix the focus there (default: it follows the pointer)

### `getConvexHull(number)`

The shape with this number, to change it: getConvexHull(7).label =
"Core".

**Arguments**

- `number`: the shape's number, as printed: <ellipse 7 ...>

### `getConvexHulls()`

getConvexHulls(): every shape drawn by encircle and encircleBy that
is currently shown. Set a setting on all of them at once:
getConvexHulls().labelsize = 10.

### `getDisplayBackground()`

The display background color, or None when it follows the light/dark theme.

### `getDrawing(number)`

The drawing with this number, to change it: getDrawing(7).text = "hub".

**Arguments**

- `number`: the drawing's number, as printed: <drawing 7: ...>

### `getDrawings()`

The drawings on the display.

### `GradientLegend(start=None, end=None, lo=0, hi=1, ticks=None, palette=None)`

A color ramp legend. GradientLegend(start, end, lo, hi) shows the ramp
from color start at value lo to color end at value hi;
GradientLegend(palette="viridis", lo=0, hi=10) shows a palette (see
palettes; GradientLegend("viridis", 0, 10) is the same).
GradientLegend(field, title) shows a numeric field's current colors from
its lowest to its highest value (after colorBy), and follows them.

**Arguments**

- `start`: the color at lo, or a numeric field, or a palette's name
- `end`: the color at hi (with a field: the title)
- `lo`: the value at the start (default 0)
- `hi`: the value at the end (default 1)
- `ticks`: a tick mark every this many units (default: none)
- `palette`: a palette's name, instead of start and end

### `hideOverlappingLabels(on=True, by=None, padding=0)`

Hides labels that would overlap another label, rechecked as you zoom.

**Arguments**

- `on`: true hides them, false shows all
- `by`: a node field: the nodes with the highest values keep their labels, e.g. by=pagerank (the values when you run it; default: bigger nodes win)
- `padding`: pixels kept free around each label (default 0)

### `hoverFields(*fields, nodes=None, edges=None)`

Sets the fields the tooltip shows as soon as the pointer is on a node or
edge; by default it shows only the label. Waiting a moment shows every
field. hoverFields() goes back to labels only. View → Labels and
tooltips → Hover fields… picks them from a list.

**Arguments**

- `nodes`: a list of node fields for nodes' tooltips (for a field both kinds have, such as color)
- `edges`: a list of edge fields for edges' tooltips

Fields named first, as in hoverFields(dept, degree), go to nodes'
tooltips if they are node fields and to edges' if edge fields; a kind
you don't mention keeps its fields.

### `hoverStyle(color=None, width=None, dim=None, neighbors=None)`

Sets how the highlight shows when you point at a node or edge (in the
graph, or in the console, a table or a chart). Settings not given keep
their values; hoverStyle() with none goes back to the default. Display
only. vf.defaultNodeHighlights(false) turns the graph's hover highlight
off.

**Arguments**

- `color`: the outline color of what you point at
- `width`: the outline width, in pixels
- `dim`: the opacity, 0-1, of everything else while something is highlighted (true: 0.15)
- `neighbors`: false fades a node's own edges and neighbors too (they stay bright by default)

### `labelFont(family=None, weight=None)`

Draws labels (and drawText) in another font. labelFont() goes back to the
default (Helvetica).

**Arguments**

- `family`: a font installed on this computer or loaded by the page, with fallbacks after commas ("Avenir, Helvetica, sans-serif"); generic names serif, sans-serif and monospace always work
- `weight`: "normal", "bold" or a number from 100 to 900

Example: labelFont("Georgia")

### `labelOutlines(on=True)`

Draws a halo in the background color around labels so they stay readable
over edges.

**Arguments**

- `on`: true draws the halo, false turns it off

### `labelPlacement(method='candidates')`

Chooses how labels with labelpos "outside" (and edge labels, which slide
along their edge) find room. Both methods avoid other labels, nodes and
edges.

**Arguments**

- `method`: "candidates" (the default) tries 16 positions around each node, biggest nodes first, then re-places labels that still collide; "particles" also searches further out, ring by ring, and draws a leader line to labels it places away from their node

### `Legend(field=None, title=None, encoding='auto', order='auto', reverse=False)`

A legend box on the display: l = Legend(); l.add(bob, "managers").
Entries snapshot the look of the node, edge or hull at the time they are
added. Given a field, it explains it exactly as legendFor does.

**Arguments**

- `field`: a field to explain (default: an empty legend to fill with .add)
- `title`: the legend's title (default: the field's name)
- `encoding`: with a field: "color", "size", "width" or "shape" (default: chosen from the field)
- `order`: with a field: the order of its entries, as in legendFor
- `reverse`: with a field: true reverses that order

Example: Legend(dept, encoding="shape", order="value")

### `listFonts(*names)`

listFonts() lists the fonts on this computer that labelFont can use,
from a list of common ones (system, web-safe and popular free fonts):
a browser can't list every installed font, so each is checked by
measuring sample text against the generic fallbacks. listFonts("Fira
Code", "Lato") checks just these. The generic names serif,
sans-serif and monospace always work and are not listed.

### `onSelect(fn=None)`

Runs a function each time the selection changes. Whatever it changes
(colors, sizes, labels, visibility...) is put back before the next run
and when the selection is cleared, so it reads as a highlight:

```
def look(sel, rest):
    sel.color = red
    rest.labelvisible = false
onSelect(look)
```

A value something else changed meanwhile is left alone. The changes
aren't undo steps, but a session saved while something is selected keeps
them. For outline colors and fading, selectionStyle() is faster.

**Arguments**

- `fn`: called as fn(sel, rest): sel the selected nodes, rest the others; None (or nothing) stops it and puts things back

### `optimizeLabels(seconds=2)`

Moves node labels off edges, nodes and other labels where there is room
nearby (right of the node is still preferred), by simulated annealing;
edge labels slide along their edge. Labels at the default labelpos
"right" become "outside" so they can move; other positions (left,
above...) stay put. The result stays until the graph is replaced,
labelPlacement changes or you run it again. Good before exporting a
figure.

**Arguments**

- `seconds`: how long to search (default 2)

### `overrideArrowLength(length)`

Fixes the arrowhead length for all directed edges.

**Arguments**

- `length`: the length in graph units, or None to go back to the default

### `overrideArrowWidth(width)`

Fixes the arrowhead width for all directed edges.

**Arguments**

- `width`: the width in graph units, or None to go back to the default

### `printFigure(legends='inside', background=None)`

Prints the whole graph (File → Print…, ⌘P); the system's print
dialog picks the printer and paper, and the graph is scaled to fit the
page.

**Arguments**

- `legends`: "inside" where they are on screen, "right", "left", "top" or "bottom" beside the graph, or None to leave them out
- `background`: a color for the paper, e.g. "white" to save ink on a dark display (setDisplayBackground(white) also switches label colors to suit; default: the display's)

### `raiseChanged(on=True)`

Draws a node or edge on top of the others once its appearance changes
(color, size, shape, label, visibility), so what you just changed isn't
hidden under its neighbors; edges stay under nodes. On by default.

**Arguments**

- `on`: true raises changed elements, false keeps the drawing order fixed

### `removeBackgroundImage()`

Remove the background image set with setBackgroundImage.

### `removeConvexHull(hull)`

Removes one shape drawn by encircle.

**Arguments**

- `hull`: the shape, or its number (as printed: <ellipse 7 ...>)

### `removeConvexHulls(seq=None)`

Removes shapes drawn by encircle and encircleBy.

**Arguments**

- `seq`: the shapes to remove (default: all of them)

### `removeDrawing(d)`

Removes one drawing (from drawLine, drawText, drawRect or drawCircle).

**Arguments**

- `d`: the drawing, or its number

### `select(seq=None, edges=False)`

Selects nodes on the display and binds them to `sel`, as a box, lasso or
shift-click does; select() clears the selection. On the display:
shift-drag draws a box, alt-drag a lasso, shift-click adds or removes one
node.

**Arguments**

- `seq`: the nodes to select (edges select their endpoints; default: none, clearing the selection)
- `edges`: true keeps edges selected as edges, as Edit mode does

### `selectionStyle(color=None, width=None, dim=None, hideLabels=None)`

Sets how the selection shows (display only: no node or edge changes).
Settings not given keep their values; selectionStyle() with none goes
back to the default (a blue outline, nothing faded). For anything else,
onSelect() runs your own code.

**Arguments**

- `color`: the outline color round selected nodes
- `width`: the outline width, in pixels
- `dim`: the opacity, 0-1, of everything not selected while something is (true: 0.15); edges stay bright when both ends are selected
- `hideLabels`: true hides the labels of nodes not selected

### `setBackgroundImage(source, x=0, y=0)`

Shows an image behind the graph.

**Arguments**

- `source`: a file you opened, or a URL
- `x`: where its left edge goes, in graph coordinates (default 0)
- `y`: where its top edge goes, in graph coordinates (default 0)

### `setDisplayBackground(color)`

Sets the display's background color. Only the graph changes: labels and
default colors switch to suit a light or dark background, while the
console and toolbar keep the app's theme.

**Arguments**

- `color`: the color, or None to go back to the theme's (white, or dark in dark mode)

### `setEdgeColorMode(mode='original')`

Sets which color each edge is drawn in, as in Gephi's preview.

**Arguments**

- `mode`: "original" (the default): the edge's own color field; "mixed": the blend of its endpoints' colors; "source" or "target": that endpoint's color

Example: setEdgeColorMode("mixed")

### `startImages(filename='images.zip')`

Collects the images that exportPNG() and the other exports save into one
zip file, downloaded by stopImages(), instead of downloading each:

```
startImages('frames.zip')
for t in range(1990, 2001):
    showTime(t, 'year', 1)
    exportPNG('year_%d.png' % t)
stopImages()
```

Each export shows the display as it is at that point in the script.
Repeated names get -2, -3, ... added.

**Arguments**

- `filename`: the zip file's name (default images.zip)

### `startMovie(fps=30, filename='guess.webm')`

Records the display (graph canvas) as a video until stopMovie():
WebM, MP4 (where the browser can record it; else WebM) or an
animated GIF (at most 25 frames a second, 800 pixels wide).
Everything shown (layouts, morphs, edits, panning) is captured.

**Arguments**

- `fps`: frames per second (default 30)
- `filename`: the video's name, ending in .webm, .mp4 or .gif (default guess.webm)

### `stopImages()`

Stop collecting images (see startImages) and download the zip.

### `stopMovie()`

Stop recording and download the video.

## Styles and visual mappings

### `applyStyle(name)`

Runs a style's commands (one undo step).

**Arguments**

- `name`: the saved style's name

### `arrowheadBy(field)`

Gives each value of an edge field its own arrowhead (triangle, swept,
open, diamond, circle, tee, then repeating), the most common value
first; heads show on directed edges. One edge: e.arrowhead = "swept";
"none" leaves the head off.

**Arguments**

- `field`: the edge field

### `defineStyle(name, commands)`

Saves a named style: Gython lines that set colors, sizes, labels,
legends or display settings. Styles are saved with the session; the
style panel builds them for you.

**Arguments**

- `name`: the style's name
- `commands`: a list of Gython lines (or one line as a string)

### `edgeMarkBy(field, marks=None)`

Puts a mark on each edge saying its value of an edge field: shapes (dot,
square, diamond, triangle, circle, box, cross, then repeating), the most
common value first; numbers and bins get tick, ticks2 and ticks3, low to
high. One edge: e.edgemark = "dot", with markat (0 at the source to 1 at
the target), marksize and markcolor. kind >> edgemark runs this.

**Arguments**

- `field`: the edge field
- `marks`: a list of marks to use in that order (e.g. ["dot", "tick"]), or a dict that sets the listed values only (e.g. {"bond": "slash2"}); default: the order above

### `getStyles()`

The saved styles: {name: [commands]}.

### `labelBy(field, show=True)`

Sets each node's (or edge's) label to its value of a field.

**Arguments**

- `field`: the node or edge field whose values become the labels
- `show`: true (default) also shows the labels; false sets them without showing

### `legendFor(field, title=None, encoding='auto', order='auto', reverse=False)`

Adds a legend explaining what the field shows on the graph, as the last
command that used it set it up: the colors after colorize or colorBy
(one entry per value, or a gradient for numbers), the node sizes (edge
widths) after resize, with each row its node at that size, or the
shapes after shapeBy. The legend follows the graph: run colorize, resize
or the like again and it updates (until you add or remove entries
yourself).

**Arguments**

- `field`: the node or edge field
- `title`: the legend's title (default: the field's name)
- `encoding`: "auto" (default: whatever last used the field), or "color", "size", "width" or "shape" (a field nothing has used gets colors)
- `order`: "auto" (default: sizes and color scales by value, one-color-per-category legends by count), "value" (text in natural order: dept2 before dept10) or "count" (largest group first)
- `reverse`: true turns the order around

### `lineStyleBy(field)`

Gives each value of an edge field its own line style (solid, dashed,
dotted, double, wave, taper, fuzzy, then repeating), the most common
value first. One edge: e.linestyle = "dashed"; the styles are solid,
dashed, dotted, taper (narrows toward the target), wave, double, fuzzy,
gradient (source color to target color) and flow (dashes moving toward
the target).

**Arguments**

- `field`: the edge field

### `polygon(sides)`

The node style for a regular polygon, a corner at the top.
polygonBy(field) sets one per node from a field.

**Arguments**

- `sides`: number of sides, 3 to 64

Example: (dept == 'dept1').style = polygon(5)

### `polygonBy(field, smallest=3, largest=12)`

Draws each node as a regular polygon whose number of sides comes from a
node field (as Gephi's Polygon Shaped Nodes): a whole-number field gives
the sides directly; any other field gives each value its own polygon,
3, 4, 5, … sides, the most common value first.

**Arguments**

- `field`: the node field
- `smallest`: fewest sides (default 3, at least 3)
- `largest`: most sides (default 12, at most 64)

### `removeLegend(legend)`

Removes one legend (the × on a legend runs this).

**Arguments**

- `legend`: the legend, or its number (the one shown as <legend 2: …>)

### `removeLegends()`

removeLegends() removes every legend.

### `removeStyle(name)`

Deletes a saved style.

**Arguments**

- `name`: the saved style's name

### `shapeBy(field, levels=None, transform='linear', ordered=None, order=None)`

Gives node shapes by a field. Categories (text, or a field of group
numbers such as louvain_class) get the most distinct shapes first:
circle, triangle, square, diamond, hexagon, rounded square, octagon,
then repeating; past five, shapes get hard to tell apart, so color is
the better choice. Numbers get polygons with more sides for higher
values: triangle, square, pentagon, and so on. legendFor(field,
encoding="shape") explains them, in the same order with legendFor(...,
order="value"). polygonBy(field) instead reads a whole-number field as
the number of sides itself.

**Arguments**

- `field`: the node field
- `levels`: for numbers, how many shape steps, 2 to 10 (default: one per value, at most 6, i.e. up to an octagon)
- `transform`: for numbers, how values are binned: "linear" (default), "log", "sqrt" or "rank" (equal counts)
- `ordered`: true treats the values as numbers, false as categories (default: guessed from the field; e.g. ordered=false for 1/2 codes)
- `order`: for categories, which value gets the first shape: the field's own order (dept.order = ...; when it has none, "count": the most common first), "count", "value" (dept2 before dept10), "text" (dept10 before dept2) or a list of values (unlisted values follow, by count)

Example: shapeBy(dept, order=['dept3', 'dept1'])

### `table(seq=None, *more, sort=None, descending=None, docked=None, columns=None, digits=None)`

Opens the data table, or, after >>, prints a table in the console.
table() opens the data table of all nodes; table(sel), table(freq > 10)
or table(g.edges) shows just those. After >> it is an output format:
x >> table prints x as a table in the console, x >> table(degree, dept,
sort=degree) with those columns; x >> table(docked=true) opens the data
table with x instead. columns= names the columns and digits= rounds
them: highest(degree, 5) >> table(city, degree, columns=["airport",
"city", "routes"], digits=2).

**Arguments**

- `seq`: the nodes or edges to show (default: all nodes); after >>, the first column (a field)
- `sort`: a field to order the rows by (largest first)
- `descending`: false sorts smallest first
- `docked`: true (after >>) opens the data table instead of printing
- `columns`: the column headers: for rows of tuples, or for a table of fields (every column, or the fields after the first); with docked=true, the fields to show
- `digits`: decimals for the numbers: one for every column, or {field: decimals}, e.g. digits={"betweenness": 0}

Example: highest(betweenness, 5) >> table(degree, betweenness, columns=["person", "ties", "betweenness"], digits=1)

## Pie nodes, borders and edge bundling

### `borderBy(field, width=2.5)`

Give node borders a distinct color per value of a field (as colorize
does for fills) and widen them. Nodes with no value keep their border.

**Arguments**

- `field`: the node field to color borders by
- `width`: the border width (one width for the whole display)

### `bundleEdges(field=None, strength=0.85, method=None, neighbors=10, angleStrength=1.2, stiffness=0.1, compatibility=0.6, cycles=6, distortion=2.0)`

Bundle edges that run alike, so the main flows stand out of a
hairball. Layouts and removeBundles() straighten them again. Four
methods:

```
bundleEdges()                 MINGLE (multilevel, saves "ink"): fast,
                              tree-like bundles; good for large graphs
bundleEdges(method="fdeb")    force-directed edge bundling: smooth,
                              organic curves; up to a few thousand edges
bundleEdges(method="path")    edge-path bundling (Wallinger et al.
                              2022): an edge follows a path of other
                              edges between its ends, so a bundle
                              never suggests a tie that isn't there
bundleEdges(louvain_class)    through the centers of the groups of a
                              node field
```

**Arguments**

- `field`: a node field: bundle edges through the centers of its groups (default: a geometric method)
- `strength`: 0 to 1: how far to pull toward the bundles (0 = straight lines)
- `method`: "mingle", "fdeb" or "path" (default: "mingle" when no field is given)
- `neighbors`: MINGLE: how many edges each is compared with
- `angleStrength`: MINGLE: higher allows sharper turns
- `stiffness`: FDEB: the stiffness of each edge
- `compatibility`: FDEB: 0 to 1, how alike edges must be to attract
- `cycles`: FDEB: how many rounds of refinement
- `distortion`: path: how much longer than the edge its path may be (2: twice as long)

### `pieChart(fields, palette=None, labels=None)`

Draw each node as a pie whose slices are its values of some fields.

**Arguments**

- `fields`: a list of numeric fields, one slice each; or one text field holding each node's own list of values: v1.f = [12, 21, 12] gives v1 three slices (slice k has the same color on every node)
- `palette`: the slice colors: a list of colors, or a color scale's name such as "Set2" (see palettes). Default: distinct colors
- `labels`: names for the slices in the legend (default: the field names)

Example: pieChart([f1, f2, f3])

### `pieNeighbors(field)`

Draw each node as a pie of its neighbors' values of a categorical
field (the most common values; the rest as "other").

**Arguments**

- `field`: the categorical node field, e.g. dept

### `removeBundles()`

Draw edges straight again after bundleEdges.

### `removePies()`

Draw nodes normally again (after pieChart / pieNeighbors).

## Grouping: collapse and expand

### `collapse(seq, name=None, show=None, **options)`

Replaces some nodes with one meta-node (see module help) and returns it.
Also a pipe: (dept == 'dept4') >> collapse is collapse(dept == 'dept4'),
and a field, dept >> collapse(show="pie", by=degree), is collapseBy(dept,
...).

**Arguments**

- `seq`: the nodes to collapse (a field instead collapses each of its values, as collapseBy)
- `name`: the meta-node's name (default: group1, group2, ...)
- `show`: how to draw it: None or "node", a plain node; "nodetrix", an adjacency matrix (as matrixGroup); or any of groupRepresentations(), e.g. "pie" with by=dept (a pie of the members' depts), "thumbnail" (a small drawing of them), "hull". Extra keywords such as by= go to that representation

### `collapseBy(field=None, smallest=3, show=None, **options)`

Collapses each group of nodes sharing a value of a field into a meta-node
named after the value, then nudges nodes apart. expandAll() goes back.

**Arguments**

- `field`: node field whose values define the groups (default: finds communities first with louvainClusters())
- `smallest`: fewest members a group needs to be collapsed
- `show`: how to draw the groups, as in collapse; extra keywords such as by= go to that representation

Example: collapseBy(louvain_class, show="pie", by=dept) shows what each community is made of

### `expand(node)`

Brings back the nodes a meta-node stands for (also: double-click it).
Returns them.

**Arguments**

- `node`: the meta-node, or a list of them to expand each (louvainClusters() >> collapse >> expand)

### `expandAll()`

Expand every collapsed group (repeatedly, for nested groups).

### `groupLinks(mode=None, width=None)`

Chooses how links to and between collapsed groups (meta-nodes and NodeTrix
matrices) are drawn, now and for groups made later. The modes:

```
"each"       every underlying link (a matrix's from its member's row
             or column)
"merged"     the same, drawn thick (width 6 unless given), so links
             leaving neighboring rows blend into bands
"bundled"    every link; between two matrices those leaving the same
             sides gather into one band (Henry, Fekete and McGuffin
             2007); for meta-nodes, as "each"
"aggregate"  one link per pair, as wide as the number of links it
             stands for, labeled with that number
```

**Arguments**

- `mode`: "each", "merged", "bundled" or "aggregate"; None goes back to the defaults (one link per neighbor for a meta-node, every link for a matrix)
- `width`: the links' width, in any mode (default: the mode's own)

### `isGroup(node)`

True if node is a collapsed group (meta-node).

**Arguments**

- `node`: the node to check

### `matrixGroup(seq, name=None)`

Collapses some nodes into one node drawn as their adjacency matrix
(NodeTrix, Henry, Fekete and McGuffin 2007): a row and a column per member,
ordered so that dense blocks show, a filled cell for each edge between two
members. Edges to the rest of the graph stay one per member, attached at
that member's row (left or right side) or column (top or bottom),
whichever faces the other end; between two matrices an edge runs from a
row of one to a column of the other. expand(it) or a double-click brings
the nodes back. nodeTrix() does this for every community. Returns the
matrix node.

**Arguments**

- `seq`: the nodes to collapse
- `name`: the matrix node's name (default: group1, group2, ...)

### `nodeTrix(field=None, smallest=3)`

Draws each group of nodes sharing a value of a field as an adjacency
matrix, keeping the node-link drawing between them (matrixGroup). Dense
communities read better as matrices; the sparse links between them read
better as lines. Nodes are then nudged apart (noverlapLayout) to leave room
for the members' names. expandAll() goes back. Returns the matrix nodes.
The same as collapseBy(field, show="nodetrix").

**Arguments**

- `field`: node field whose values define the groups (default: finds communities first with louvainClusters())
- `smallest`: fewest members a group needs to become a matrix

### `nodeTrixLinks(mode='each', width=None)`

The same as groupLinks(mode): how links between NodeTrix matrices (and to
other nodes) are drawn, with the options of Henry, Fekete and McGuffin
2007.

**Arguments**

- `mode`: "each", "merged", "bundled" or "aggregate" (see groupLinks)
- `width`: the links' width (default: the mode's own)

### `ungroup(node)`

Expands a group and every group nested inside it, back to the nodes it was
made of (expand opens one level). Returns them.

**Arguments**

- `node`: the group (meta-node) to take apart

## Several graphs: subgraphs and tabs

### `bibliographicCoupling(method='count', name=None)`

Turns a citation network (citing paper -> cited paper) into a new graph
where two papers are linked when they cite the same earlier work
(Kessler 1963): `shared` counts their references in common. Unlike
co-citation it is fixed once the papers are published, so it suits new
papers that nobody cites yet. Opens as a new graph like cocitation().

**Arguments**

- `method`: "count" (default): weight is the number of shared references; "salton" divides that by the square root of the product of their numbers of references
- `name`: the new graph's name (default: "coupling")

### `closeGraph(name)`

Discards a graph that isn't the current one.

**Arguments**

- `name`: the graph's name

### `cocitation(method='count', name=None)`

Turns a citation network (citing paper -> cited paper) into a new graph
where two papers are linked when later papers cite them together (Small
1973): `shared` counts those papers. Papers often cited together are
usually about the same thing. It opens as a new graph with the same
nodes, fields and positions (use(name) goes back).

**Arguments**

- `method`: "count" (default): weight is the number of papers citing both; "salton" divides that by the square root of the product of the two papers' citation counts, so two famous papers aren't linked just for being famous
- `name`: the new graph's name (default: "co-citation")

### `graphNames()`

The graphs in this session; the current one first.

### `newGraph(name='untitled')`

Starts an empty graph and switches to it.

**Arguments**

- `name`: the new graph's name (default "untitled"; a number is added if it is taken)

### `project(field, keep, method='count', name=None, backbone=None, alpha=0.05, samples=200, seed=0)`

Turns a two-mode network (people and the events, groups or papers they
belong to) into a one-mode network of just the nodes of one kind: two
are linked when they share a neighbor of the other kind. It opens as a
new graph (the two-mode one stays; use(name) goes back), keeping fields
and positions. Each edge gets `shared` (how many neighbors in common)
and `weight` (set by method); each kept node gets `affiliations`, its
number of other-kind neighbors.

**Arguments**

- `field`: the node field that says which kind each node is
- `keep`: the value of field for the nodes to keep
- `method`: how `weight` is computed:

  ```
  "count"    the number shared (default)
  "jaccard"  shared / neighbors of either (0..1; removes
             the size effect of very active nodes)
  "newman"   each shared neighbor adds 1/(its degree - 1),
             so a small event counts more than a crowded
             one (fractional counting, as for co-authorship)
  "sri"      the simple ratio index of animal behaviour:
             groups seen together / groups either was seen
             in (= "jaccard")
  "hwi"      the half-weight index: together / the mean of
             the two animals' numbers of groups (2x / (a +
             b)), which allows for animals missed when
             present (Cairns and Schwager 1987)
  ```
- `name`: the new graph's name (default: keep + " projection")
- `backbone`: keep only the links whose number of shared neighbors is higher than chance (one-sided p < alpha, no correction for testing many pairs), storing p in each edge's field p:

  ```
  "hypergeometric"  given the two nodes' numbers of
                    neighbors (Tumminello et al. 2011)
  "fdsm"            against `samples` random networks
                    keeping every node's number of
                    neighbors exactly (curveball swaps;
                    Zweig and Kaufmann 2011)
  "sdsm"            against the bipartite configuration
                    model, which keeps them on average
                    (Neal 2014)
  ```

  Default: keep every link
- `alpha`: the p-value cut-off for backbone (default 0.05)
- `samples`: how many random networks backbone="fdsm" draws (default 200)
- `seed`: seed for backbone="fdsm" (default 0)

For sightings of animals in groups, backbone="fdsm" is the data-stream
permutation test of preferred associations (Bejder et al. 1998): who is
seen together more than their numbers of sightings explain.

Example: project(kind, "woman"); project(kind, "event") gives the event
network

### `renameGraph(name)`

Renames the current graph.

**Arguments**

- `name`: the new name (must not be taken)

### `subgraph(seq=None, name=None, induced=False)`

Makes a new graph of exactly what a set selects, keeping fields,
positions and look, and switches to it: a set of nodes gives those nodes
and the edges among them (subgraph(dept == "dept3")); a set with edges
gives just those edges and their endpoints, plus any nodes listed
(subgraph(freq > 100) is the heavy-tie network;
subgraph(shortestPath(a, b)) is the path). use(name) goes back. As
showOnly does for the display.

**Arguments**

- `seq`: the nodes and/or edges to keep (default: the current selection)
- `name`: the new graph's name (default: the current graph's name plus "part")
- `induced`: true keeps every edge among the selected nodes, even when seq lists edges

### `use(name)`

Switches to another graph of this session (see graphNames()).

**Arguments**

- `name`: the graph's name

## Time: ranges, years and the timeline

### `showTime(t, field=None, window=None)`

Show only what exists at a time. Edges are shown only when both ends
are; with an edge field (when each reply was posted), the nodes shown
are those with an edge shown.

**Arguments**

- `t`: the time: a number, or for a date field a date such as "2021-03-04" or "2021-03-04 18:00"
- `field`: a numeric or date field (or its name): show the elements whose value is <= t. Default: the elements whose ranges contain t (elements without ranges stay visible), with timed fields (addTimed) set to their values at t
- `window`: with a field, show only values within the last window before t (for dates in days, or "12h", "30min", "2w", "3mo", "1y"; default: everything up to t)

Example: showTime("2021-03-04", date, window=7) shows the week up to
4 March

## Presentations (slides)

### `addSlide(note='', camera=None, at=None)`

Save the current graph (as a state) and view as a slide. Returns the
slide's index.

**Arguments**

- `note`: the slide's note
- `camera`: the view as [x, y, zoom] (filled in by the page)
- `at`: insert the slide at this index (default: at the end)

### `moveSlide(index, to)`

Move a slide to another position.

**Arguments**

- `index`: the slide's index, from 0
- `to`: its new index

### `noteSlide(index, note)`

Change a slide's note.

**Arguments**

- `index`: the slide's index, from 0
- `note`: the new note

### `removeSlide(index)`

Delete a slide.

**Arguments**

- `index`: the slide's index, from 0

### `showSlide(index, duration=1200)`

Morph the graph to a slide's state and move the camera to its view.

**Arguments**

- `index`: the slide's index, from 0
- `duration`: how long the morph takes, in milliseconds

### `slides()`

The slides' notes, in order.

## Data from the web: URLs, SPARQL, NDEx, Neo4j, packages

### `download(url, filename=None)`

Saves a text file (CSV, a matrix, a node table, ...) from the web into the
working folder and returns its name, so any command that reads files can
use it. In the browser the server must allow cross-origin requests
(GitHub's raw.githubusercontent.com does).

**Arguments**

- `url`: web address of the file
- `filename`: name to save it as (default: the last part of the URL)

Example: makeFromCSV(download(edges_url), download(nodes_url))

### `graphql(query, endpoint, token=None, headers=None, variables=None)`

Runs a GraphQL query and returns its data as Python dicts and lists.

**Arguments**

- `query`: the GraphQL query text
- `endpoint`: URL of the GraphQL service
- `token`: sent as a Bearer token (default: none)
- `headers`: a dict of extra HTTP headers
- `variables`: a dict of values for the query's variables

### `installPackage(name)`

Installs a Python package into this session (pure-Python wheels from PyPI,
or Pyodide's own packages such as scipy), in the background; a note
appears when it's ready to import.

**Arguments**

- `name`: the package's name, e.g. scipy

### `loadStatnetData(name, package=None, refresh=False)`

Loads one of the statnet packages' (or RSiena's) example datasets, as R's
data(faux.mesa.high) does: downloads it from the package's GitHub
repository the first time (a fixed version, checked before it is
read) and keeps it for later (in the browser with your uploads,
elsewhere in ~/.guess/statnet), then reads it with makeFromRData. A
list of networks (Goeyvaerts, newcomb) loads side by side with the
node field network; a data frame (cohab_PopWts) or a table-shaped
matrix (RSiena's s50a) comes back as a table.
The data belong to their packages (GPL) and original studies: cite them.

**Arguments**

- `name`: the dataset, R's name for it: faux.mesa.high, flomarriage, samplike, windsurfers, Goeyvaerts, RSiena's s501, ...
- `package`: the statnet package to take it from, when two have it (newcomb: networkDynamic's, or ergm.rank's valued one)
- `refresh`: download it again even if it is kept

Example: loadStatnetData("faux.mesa.high")

### `makeFromCypher(query, url='http://localhost:7474', user=None, password=None, database='neo4j', key=None, merge=False)`

Runs a Cypher query on a Neo4j server and builds the graph from the
nodes, relationships and paths it returns (properties become fields;
kind holds the labels, neo4j_id the id writeToNeo4j matches by). A query
that returns only values, such as RETURN n.name AS name, n.score AS
score, adds them as fields to the nodes of the current graph instead,
matched by key. Uses Neo4j 5's Query API (/db/<db>/query/v2, as on Aura)
and falls back to the older transactional API (tx/commit).

**Arguments**

- `query`: the Cypher query text
- `url`: address of the Neo4j server
- `user`: user name (default: the one neo4jLogin gave, else no login)
- `password`: password for user (default: neo4jLogin's; it is blanked out wherever the code is shown or kept)
- `database`: name of the database to query
- `key`: for a query returning values: the column that names the node, matched to the node field of that name (default: the first column)
- `merge`: true adds the nodes and relationships to the current graph instead of replacing it

Example: makeFromCypher("MATCH p=()-->() RETURN p LIMIT 200")

### `makeFromFile(filename, member=None, directed=None)`

Opens a graph file in any format GUESS reads, choosing the reader from the
file's extension or, when the extension doesn't say (.xml, .txt, .json,
...), from its content: GraphML, XGMML, SBML, PSI-MI, KGML or GPML in .xml;
PSI-MI TAB, SIF or CSV in .txt; Cytoscape.js JSON or CX in .json. A Pajek
.clu, .vec, .per or .cls adds a field to the current graph instead
(readPartition, ...). Compressed files (.gz, .bz2, .xz, .zst, .zip) are unpacked
first. A SAS transport file (.xpt) is read by makeFromCSV. A zip with an
__init__.gy is a project: openProject runs it.
Opening a file in the page (File -> Open, or dropping it) does this.

**Arguments**

- `filename`: the file to open
- `member`: for a zip holding several graph files, the one to open (default: the only one)
- `directed`: true makes the edges of an edge list or table directed (passed to makeFromCSV and the other readers that take it); files that say their direction keep it

Example: makeFromFile("data.zip", "edges.csv")
Example: makeFromFile("email-Enron.edges.gz", directed=true)

### `makeFromGraphQL(query, endpoint, token=None, headers=None, variables=None)`

Builds a graph from a GraphQL answer: every object with an id is a node,
its plain values are fields, and an object or list inside it is an edge
(field: the GraphQL field's name). Ask for id (and __typename, which
becomes kind) on everything you want as a node. An object without an id
adds its values to the node above it, unless it wraps one object with an
id (edges { role node }): then its values go on that edge.

**Arguments**

- `query`: the GraphQL query text
- `endpoint`: URL of the GraphQL service
- `token`: sent as a Bearer token (default: none)
- `headers`: a dict of extra HTTP headers
- `variables`: a dict of values for the query's variables

### `makeFromGraphQLSchema(endpoint, token=None, headers=None)`

Maps a GraphQL service: each object, interface, union, enum or input type
is a node, and each field whose type is another of them is an edge (field:
the field's name; many: whether it holds many). A guide to what
makeFromGraphQL can ask for.

**Arguments**

- `endpoint`: URL of the GraphQL service
- `token`: sent as a Bearer token (default: none)
- `headers`: a dict of extra HTTP headers

### `makeFromMathGenealogy(ids, advisors=True, descendants=False)`

Opens an academic family tree from the Mathematics Genealogy Project
(mathgenealogy.org), fetched through Geneagrapher's server: an edge runs
from each advisor to each student. Nodes are named by MGP id (label:
the person's name) and carry mgp_id, institution, year (of the degree;
empty when unknown) and start (true for the ids you asked for). In the
browser the answer arrives after the cell ends (it can take a minute
for large trees), so run it in a cell of its own. The graph replaces
the current one and is laid out in layers, oldest at the top.

**Arguments**

- `ids`: an MGP id (the number in a mathgenealogy.org URL), a list of them, or a JSON file saved by geneagrapher -f json (loads without the network)
- `advisors`: true follows advisors back from the ids
- `descendants`: true follows students forward from the ids (can be thousands of people)

Example: makeFromMathGenealogy(18231)

### `makeFromNDEx(uuid, server='https://www.ndexbio.org')`

Opens a public network from the NDEx repository (Cytoscape's network
commons), with its attributes and layout.

**Arguments**

- `uuid`: the network's NDEx id
- `server`: URL of the NDEx server

### `makeFromOpenAlex(search, limit=200, mode='citations')`

Searches OpenAlex (the open catalog of scholarly works, CC0) for works
with some words in the title, takes the most cited, and opens their
citation network (citing -> cited) with `title`, `year`, `cites`
(citations from anywhere), `venue` and `firstauthor`. Ready for
mainPath(), leidenClusters() and the Text cookbook's recipes.

**Arguments**

- `search`: words to look for in titles
- `limit`: how many works to take, most cited first (1 to 1000)
- `mode`: "citations": the citation network; "authors": a two-mode paper-author network instead (kind = paper or author), ready for project(kind, "author")

Example: makeFromOpenAlex("graph drawing")

### `makeFromSPARQL(query, endpoint='https://query.wikidata.org/sparql', directed=True)`

Builds a graph from a SPARQL query whose rows bind ?source and ?target
(optionally ?sourceLabel / ?targetLabel, used as labels; any other
variables become edge fields). E.g. a Wikidata query for "influenced by"
links.

**Arguments**

- `query`: the SPARQL query text
- `endpoint`: URL of the SPARQL service (default: Wikidata's)
- `directed`: true: edges run from ?source to ?target; false: undirected

### `makeFromSTRING(genes, species=9606, score=0.7, add=0, server='https://string-db.org')`

Opens the protein interactions among some genes from the STRING database
(string-db.org). Nodes get `description`, `stringId` and `query` (true for
the genes you asked for); edges get `score` (also `weight`) and the
evidence behind it: `experiments`, `databases`, `textmining`,
`coexpression`, `neighborhood`, `fusion`, `cooccurrence` (each 0..1).
STRING data are CC BY 4.0: cite it.

**Arguments**

- `genes`: gene names, a list or one string separated by spaces or commas
- `species`: NCBI taxon id (9606 human, 10090 mouse, 4932 yeast, 7227 fly, 6239 worm, 3702 Arabidopsis, 511145 E. coli)
- `score`: minimum combined confidence, 0 to 1 (0.4 medium, 0.7 high, 0.9 highest)
- `add`: also bring in this many proteins that interact most with the query
- `server`: URL of the STRING server

Example: makeFromSTRING(["TP53", "MDM2", "ATM"])

### `makeFromURL(url, format=None)`

Downloads a graph (GDF, GEXF, GraphML, GML, DOT, Pajek, DL, CSV, RDF
(Turtle, N-Triples, RDF/XML), Cytoscape's SIF, NNF, Cytoscape.js JSON,
CX/CX2 and XGMML, PSI-MI TAB or XML, SBML, BioPAX, KEGG KGML, WikiPathways
GPML, a .guess session or a .py script) and opens it.

**Arguments**

- `url`: web address of the file
- `format`: the file's extension, e.g. ".gexf", when the URL doesn't end in it (default: from the URL; the biological formats are also recognized by their content)

### `makeFromWikipedia(title, limit=150, lang='en')`

Opens a page's link network: the page, the articles it links to, and every
link among them (directed: linking page -> linked page). Node `hop` is 0
for the start page and 1 for the others; `indegree` then shows which
linked articles the neighborhood itself points to most (identifier pages
such as "Doi (identifier)", linked by citation templates, are left out).
Wikipedia text is CC BY-SA; the link structure is what's loaded here.

**Arguments**

- `title`: title of the start page
- `limit`: most linked articles to include
- `lang`: language edition, e.g. "en", "de", "fr"

Example: makeFromWikipedia("Graph drawing")

### `neo4jLogin(url='http://localhost:7474', user='neo4j')`

Asks for the password of a Neo4j server once, so makeFromCypher and
writeToNeo4j there need no user or password in the script. The password
stays in this window's memory: it is never shown, kept in history,
autosaved or saved with the session. Run it in a cell of its own, before
the commands that use it.

**Arguments**

- `url`: address of the Neo4j server
- `user`: user name

Example: neo4jLogin("http://localhost:7474", "neo4j")

### `sparql(query, endpoint='https://query.wikidata.org/sparql')`

Runs a SPARQL query and returns the rows as a list of {variable: value}
dicts.

**Arguments**

- `query`: the SPARQL query text
- `endpoint`: URL of the SPARQL service (default: Wikidata's)

### `writeToNeo4j(fields, url='http://localhost:7474', database='neo4j', key='neo4j_id', user=None, password=None)`

Writes node fields back to Neo4j as properties of the same nodes (as
GDS's write mode does). Nodes are matched by the Neo4j id makeFromCypher
kept, or by a property; only those properties of those nodes change.
Nodes without a match, and empty values, are skipped. Returns how many
Neo4j nodes were written.

**Arguments**

- `fields`: a node field or a list of them, e.g. [pagerank, louvain]
- `url`: address of the Neo4j server
- `database`: name of the database
- `key`: neo4j_id (the default) matches the nodes makeFromCypher loaded; another node field matches the Neo4j property of the same name (name_ matches name)
- `user`: user name (default: neo4jLogin's)
- `password`: password for user (default: neo4jLogin's; blanked out wherever the code is shown or kept)

Example: writeToNeo4j([pagerank, louvain])

## Standalone web pages (exportHTML)

### `exportEmbed(filename='graph.json', title=None, hidden=False, fields=True, states=None, sliders=None, script=True, bom=False)`

Writes the graph for embedding in your own web page: the data as JSON
and, next to it, guess-view.js. The element does everything
exportHTML's page does, and several can share a page.

**Arguments**

- `filename`: the JSON file's name
- `title`: a title shown above the graph (default: none)
- `hidden`: true includes hidden nodes and edges
- `fields`: false leaves the data fields out (a smaller, more private page)
- `states`: a list of states saved with saveState, e.g. [1999, 2000], or true for every saved state: adds a player that animates between them (positions, sizes, colors and which elements are visible)
- `sliders`: a list of number fields, e.g. ["degree", "weight"]: adds a slider per field that hides nodes or edges below it
- `script`: false skips writing guess-view.js, when you already have it
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

In the page:

```
<script src="guess-view.js"></script>
<guess-graph src="graph.json" style="height:500px"></guess-graph>
```

From the page's own script: el.select("bob"), el.highlight(["bob",
"alice"]) (null clears), el.zoomTo(["bob", "alice"]) (center and zoom on
them), el.fit(), el.camera / el.setCamera({x, y, zoom}), el.showState(2);
the element fires "nodeselect" and "nodehover" events (event.detail has
the node's name, label and fields, or is null).

Example: exportEmbed("graph.json")

### `exportHTML(filename='graph.html', title=None, hidden=False, fields=True, states=None, sliders=None, bom=False)`

Writes the graph as one self-contained web page: open it in any browser, from disk or a web server, with nothing
else to install. It shows the graph as drawn here (colors, sizes,
shapes, labels, legends, images) and lets the reader pan and zoom,
search by name, hover for a node's fields, click to see its neighbors
and click a legend entry to hide or show that color.

**Arguments**

- `filename`: the page's file name
- `title`: the page's title (default: the graph's name, else "Graph")
- `hidden`: true includes hidden nodes and edges
- `fields`: false leaves the data fields out (a smaller, more private page)
- `states`: a list of states saved with saveState, e.g. [1999, 2000], or true for every saved state: adds a player that animates between them (positions, sizes, colors and which elements are visible)
- `sliders`: a list of number fields, e.g. ["degree", "weight"]: adds a slider per field that hides nodes or edges below it
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

Example: exportHTML("graph.html", sliders=["degree"])

## Live graph streams (Gephi streaming protocol)

### `stopStream()`

stopStream() stops every stream started with streamFrom.

### `streamFrom(url)`

Follows a live graph stream in the Gephi streaming format (Gephi's Graph
Streaming plugin). Nodes and edges are added, changed and removed as
events arrive (between commands, so a long command delays them); new
nodes appear next to a neighbor. Streamed changes are not undo steps.
stopStream() stops it. The server must allow cross-origin requests
(CORS) from this page.

**Arguments**

- `url`: an http:// or https:// URL that sends one JSON event per line, such as Gephi's own "http://localhost:8080/workspace1?operation=getGraph", or a ws:// or wss:// WebSocket sending one event per message

## AI assistants (MCP bridge)

### `connectAssistant(port=7777)`

Connect this page to an AI assistant through the
GUESS MCP bridge (mcp/guess-mcp.mjs, which the assistant starts; see
the manual). The assistant can then run Gython here, read a summary
of the graph and the command help, and see the view. Everything it
runs appears in the console marked "assistant" and can be undone.
disconnectAssistant() ends it.

**Arguments**

- `port`: the bridge's port; must match GUESS_MCP_PORT

### `disconnectAssistant()`

disconnectAssistant() disconnects the AI assistant (see connectAssistant).

## Cytoscape formats: SIF, NNF, Cytoscape.js JSON, CX/CX2, XGMML, .cys sessions

### `exportCYJS(filename='graph.cyjs', bom=False)`

Write the graph as Cytoscape.js JSON, which Cytoscape (File → Import
→ Network from File) and Cytoscape.js read: every field as data,
positions, and each node's color, size and shape as data (color,
width, height, shape) for a style to map.

**Arguments**

- `filename`: the file to write
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

### `makeFromCX(filename, directed=True, id=None)`

Replace the graph with a network in CX2 or CX (version 1), the
formats of NDEx and Cytoscape's exchange format: attributes (typed as
declared), node positions, and the default and per-node colors, sizes
and shapes. Nodes are named by their `name` (a name two nodes share
gets the id added).

**Arguments**

- `filename`: the .cx2 or .cx file to read
- `directed`: true loads edges directed (CX edges have a direction, as in Cytoscape); false loads them undirected
- `id`: the node field to name the nodes by, e.g. id="label" (default: the CX node ids)

Example: makeFromCX("network.cx2")

### `makeFromCYJS(filename, id=None)`

Replace the graph with Cytoscape.js JSON, as Cytoscape exports for
the web (File → Export → Network to File → Cytoscape.js JSON) and as
Cytoscape.js uses: each node's and edge's data become fields,
positions are kept, and compound (group) nodes become the field
`parent` of their members. Nodes are named by their `name` (or label);
a name two nodes share gets the node's id added. exportCYJS writes the
format.

**Arguments**

- `filename`: the .cyjs (JSON) file to read
- `id`: the node field to name the nodes by, e.g. id="label" (default: the Cytoscape node ids)

Example: makeFromCYJS("network.cyjs")

### `makeFromCYS(filename, network=None)`

Open a network from a Cytoscape session file: its attributes, and
positions, colors, sizes and shapes from its view. Styles (Cytoscape's
visual mappings) aren't read.

**Arguments**

- `filename`: the .cys file to read
- `network`: which network to open, since a session can hold several: its name, its number in the listing (from 0), or "all" to open each as a graph of its own (tabs above the graph; use(name) switches). Default: the first, with the others listed

Example: makeFromCYS("session.cys")

### `makeFromNNF(filename)`

Replace the graph with a Cytoscape nested network file: lines
`network node` (a node in a network) and `network source type target`
(an edge), # comments. Every network's nodes and edges are loaded
together: `network` says which network(s) each node and edge is in,
and a node named after a network (one that stands for it, nested
inside another) has that name in `nested`. So showOnly(network ==
'M1') shows one network, and collapse(network == 'M1') folds a nested
network into a node.

**Arguments**

- `filename`: the .nnf file to read

Example: makeFromNNF("nested.nnf")

### `makeFromSIF(filename, directed=False)`

Replace the graph with a Cytoscape SIF file (simple interaction
format): each line is `source type target [target …]`, or a lone node
name. If the file has tabs, fields are tab-separated and names may
contain spaces; otherwise names are separated by spaces. The type goes
in the edge field `interaction` (colorize(interaction) shows it).

**Arguments**

- `filename`: the .sif file to read
- `directed`: true makes every edge run from source to target; false loads them undirected

Example: makeFromSIF("network.sif")

### `makeFromXGMML(filename, id=None)`

Replace the graph with an XGMML file, Cytoscape's XML format: node
and edge attributes (typed: string, integer, real, boolean; lists
joined with '; '), and each node's graphics: position, size, fill and
outline color and shape. Files with bare '&' characters (a common
fault) are repaired as they are read.

**Arguments**

- `filename`: the .xgmml file to read
- `id`: the node field to name the nodes by, e.g. id="label" (default: the XGMML node ids)

Example: makeFromXGMML("network.xgmml")

## Biology formats: PSI-MI (MITAB, XML), SBML, BioPAX, KEGG KGML, WikiPathways GPML

### `makeFromBioPAX(filename, mode='sif')`

Opens a BioPAX level 3 pathway, as Reactome, Pathway Commons and
WikiPathways export them.

**Arguments**

- `filename`: the BioPAX (.owl) file to read
- `mode`: "sif": a simple network of molecules, after Pathway Commons' SIF rules: a reaction links what it uses to what it produces ("used-to-produce"); the controller of a reaction (a catalysis or other control) links to what it changes ("controls-state-change-of", or "controls-production-of" for small molecules) with the `sign` (activation, inhibition); the regulator of a gene's expression links to its product ("controls-expression-of"); molecular interactions link their participants ("interacts-with"); and each complex is a node linked to its components ("in-complex-with"). Forms of the same protein (states, places) are one node. "reactions": keeps the reactions as small nodes instead, with left, right, controller and participant edges

Example: makeFromBioPAX("pathway.owl")

### `makeFromGPML(filename)`

Opens a WikiPathways pathway (GPML 2013a or 2021), drawn as on
WikiPathways: data nodes at their positions, with their colors, shapes
and database references (`xref_db`, `xref_id`). Interactions become edges
with their `arrow` (mim-conversion, mim-catalysis, mim-inhibition, Arrow,
TBar, ...). An interaction that ends on another one (a catalysis on a
conversion) meets it at a small anchor node; groups that interactions
point at become nodes, and members have the group in `group`.

**Arguments**

- `filename`: the GPML file to read

Example: makeFromGPML("WP707.gpml")

### `makeFromKGML(filename)`

Opens a KEGG pathway map (KGML), drawn as on KEGG: genes, compounds and
linked maps at their positions, in their colors and shapes, labeled with
the first name. Relations become directed edges with `kind` (PPrel,
GErel, ECrel, PCrel) and `subtype` (activation, inhibition,
phosphorylation, ...); reactions become edges from substrates to products
with the `enzyme`. Entries in a group (a complex) have the group in
`group`.

**Arguments**

- `filename`: the KGML file to read

Example: makeFromKGML("hsa04115.xml")

### `makeFromMITAB(filename, merge=True)`

Opens molecular interactions in PSI-MI TAB (MITAB 2.5, 2.6 or 2.7), as
IntAct, BioGRID, MINT and the IMEx databases export them. Each interactor
becomes a node named by its gene name when the file gives one (else its
short label or identifier), with `ident`, `taxid`, `species`, `kind` and
`aliases`. Each pair becomes an edge with the detection `method`, `kind`
(interaction type), `pubmed`, `author`, `sourcedb`, `interaction` ids and
IntAct's `miscore`. An interactor paired with itself is a self-loop.

**Arguments**

- `filename`: the MITAB file to read
- `merge`: true merges repeated evidence for a pair into one edge with an `evidence` count; false keeps one edge per line

Example: makeFromMITAB("interactions.txt")

### `makeFromPDB(source, cutoff=8.0, chain=None)`

Turns a protein structure into a residue contact network: one node per
amino acid (named like LYS48, with `residue`, `aa` (one letter), `seq`,
`chain`, `structure` = helix, strand or coil from the file's HELIX/SHEET
records, and its alpha-carbon's 3D position `x3`, `y3`, `z3`). Edges join
residues next to each other along the chain (kind "chain") and residues
whose alpha carbons are close (kind "contact", with `angstroms`). Nodes
are placed by the structure's two main directions, so the picture looks
like the folded protein seen from its widest side.

**Arguments**

- `source`: a four-character PDB id, downloaded from RCSB (files.rcsb.org), or a .pdb or .cif (mmCIF) file
- `cutoff`: the largest alpha-carbon distance, in angstroms, that counts as a contact (default 8)
- `chain`: keep only this chain, e.g. "A" (default: all chains)

Example: makeFromPDB("1ubq") or makeFromPDB("protein.pdb")

### `makeFromPSIMI(filename, merge=True)`

Opens molecular interactions in PSI-MI XML (2.5 or 3.0), with the same
nodes and fields as makeFromMITAB. An interaction with more than two
participants is expanded into pairs: from the bait to each prey when a
bait is named (spoke expansion), otherwise between every pair (matrix
expansion); the edge field `expansion` says which.

**Arguments**

- `filename`: the PSI-MI XML file to read
- `merge`: true merges repeated evidence for a pair into one edge with an `evidence` count; false keeps one edge per interaction

Example: makeFromPSIMI("interactions.xml")

### `makeFromSBML(filename, reactions='nodes')`

Opens a systems biology model (SBML level 2 or 3). Species become nodes
(`compartment`, `initial` amount or concentration, `sbo`). A species name
used in two compartments gets the compartment added, as "ATP [cytosol]".
Positions from the SBML layout package are kept.

**Arguments**

- `filename`: the SBML file to read
- `reactions`: "nodes": each reaction becomes a small gray node, with directed edges from its reactants and modifiers and to its products (`role`, `stoichiometry`); "edges": each reaction becomes edges from reactants (and modifiers) to products

Example: makeFromSBML("model.xml")

## Import and export: Excel, RDF, Bluesky, JSON, KML, shapefiles, standalone HTML

### `exportJSON(filename='graph.json', format='graphology', bom=False)`

Write the graph for sigma.js and graphology (graph.import(data)):
nodes with label, x, y, size, color and every data field, edges with
weight, size, color and fields; hidden elements are marked hidden.
Offered as a download.

**Arguments**

- `filename`: file to write
- `format`: "graphology", or "sigma" for the older sigma.js JSON ({nodes: [{id, label, x, y, size, color, attributes}], edges: [...]}) that Gephi's JSON Exporter makes
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

Example: exportJSON("graph.json")

### `exportKML(filename='graph.kml', lat=None, lon=None, bom=False)`

Write the graph for Google Earth and other maps: each node with
coordinates a placemark (its color, label and fields), each edge
between two placed nodes a line (its color and width). Offered as a
download.

**Arguments**

- `filename`: file to write
- `lat`: node field holding latitude (default: found by name, latitude or lat)
- `lon`: node field holding longitude (default: found by name, longitude, lon or lng)
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

Example: exportKML("x.kml", lat="y", lon="x")

### `exportSHP(filename='graph.zip', lat=None, lon=None)`

Write shapefiles for GIS (QGIS, ArcGIS) in a zip: nodes.shp (points, with name, label, color and the node fields)
and edges.shp (lines between placed nodes, with source, target,
weight, color and the edge fields), in WGS 84 longitude/latitude.
Field names are cut to 10 characters, as the format requires. Offered
as a download.

**Arguments**

- `filename`: file to write (a .zip)
- `lat`: node field holding latitude (default: found by name, latitude or lat)
- `lon`: node field holding longitude (default: found by name, longitude, lon or lng)

Example: exportSHP("graph.zip")

### `makeFromBluesky(handle, depth=1, limit=100, mode='follows', maxNodes=500)`

Open a Bluesky account's network from the public API: the account
and the accounts it follows (or that follow it), with directed
"follows" edges. Nodes are
named after their handles with punctuation as underscores, so they are
variables (bsky.app is bsky_app; the handle field keeps bsky.app), and
get did, followers, follows, posts and description; labels are
display names.

**Arguments**

- `handle`: the account's handle, e.g. "alice.bsky.social"
- `depth`: 1: the account and its accounts. 1.5: the ego network, those plus every follow among them all (both ways) but no one else (about n^2/60 requests for n accounts, so keep limit modest). 2, 3, ...: also fetches the same for each account found, adding the ties among them and new accounts
- `limit`: the most accounts to fetch for each account
- `mode`: "follows" (whom it follows), "followers" (who follows it) or "both"
- `maxNodes`: the most accounts in all

Example: makeFromBluesky("alice.bsky.social", depth=1.5, mode="both")

### `makeFromCooccurrence(filename, column=None, separator=';', sheet=None, keep=True)`

Build a network of the values that share a cell: each row's list
links every pair in it, as co-authors on a paper or keywords on an
article. Nodes get `count` (rows they appear in); edges `weight`
(rows they share).

**Arguments**

- `filename`: path of a .csv, .tsv or .xlsx file
- `column`: the column holding the lists: a header name or a number (0 = first; default: the first column whose cells hold lists)
- `separator`: what splits a cell's list, e.g. ";", "," or "|"
- `sheet`: for .xlsx, the sheet to read
- `keep`: true also adds a node for a value that never shares a row

Example: makeFromCooccurrence("papers.csv", "authors")

### `makeFromExcel(filename, sheet=None, nodes=None, directed=False, source=None, target=None, interaction=None, weight=None, header=True)`

Replace the graph with an Excel workbook read as makeFromCSV reads
tables: an edge sheet (Source, Target[, Type, Weight, Label, ...]), an
adjacency matrix or list; with a node sheet (Id[, Label, ...]) too
when the workbook has one. Other columns become fields.
makeFromCSV("data.xlsx") does the same.

**Arguments**

- `filename`: path of the .xlsx workbook
- `sheet`: the edge sheet, by name or number (0 = first)
- `nodes`: the node sheet's name, or another file (.xlsx or .csv) holding the node table
- `directed`: true makes edges without a Type column directed; false (the default) leaves them undirected
- `source`: column holding each edge's source, by header or number from 0, as in makeFromCSV
- `target`: column holding each edge's target
- `interaction`: column holding the type of interaction (stored in the edge field `interaction`)
- `weight`: column holding the edge weight
- `header`: false reads a sheet without a header row

Example: makeFromExcel("data.xlsx")

### `makeFromJSON(filename, id=None)`

Replace the graph with graphology JSON
(sigma.js 2 and later; what exportJSON writes) or the older sigma.js
JSON that Gephi's JSON Exporter makes: positions, sizes, colors,
labels, hidden elements, directed or undirected edges, weights, and
every other attribute as a field.

**Arguments**

- `filename`: path of the JSON file to read
- `id`: the node field to name the nodes by, e.g. id="label" (default: the JSON node keys)

Example: makeFromJSON("graph.json")

### `makeFromRDF(filename, format=None, types=True)`

Replace the graph with RDF data (Turtle, N-Triples or RDF/XML). Each resource becomes a node (labeled by rdfs:label,
foaf:name, skos:prefLabel or its local name; its IRI in `uri`), each
property linking two resources an edge (its name in `predicate`), and
each literal property a node field (numbers and booleans typed). For
SPARQL endpoints use makeFromSPARQL.

**Arguments**

- `filename`: path of the RDF file
- `format`: "turtle", "nt" or "xml" (default: from the extension or content)
- `types`: false keeps rdf:type as a `type` field instead of edges to class nodes

Example: makeFromRDF("data.ttl")

## States and morphing

### `analyzeStates(analysis, states=None)`

Runs an analysis in every saved state, counting only what each state
shows (shownOnly), and saves the fields it sets into that state: after
analyzeStates(pagerank), pagerank[2000] reads a node's score in 2000,
and plotTrajectory(v1, measure=pagerank) charts it across the states.
The graph goes back to how it was afterward.

**Arguments**

- `analysis`: a command or computed field (pagerank, betweenness, louvainClusters) or any function of no arguments (lambda: louvainClusters(seed=1))
- `states`: a state name or list of names (default: all saved states except slides)

### `deleteState(state)`

Deletes a saved state (undo brings it back).

**Arguments**

- `state`: the state's name

### `getEdgeAppearAfter()`

The current edgeAppearAfter fraction (see setEdgeAppearAfter).

### `getEdgeDisappearBy()`

The current edgeDisappearBy fraction (see setEdgeDisappearBy).

### `getNodeAppearAfter()`

The current nodeAppearAfter fraction (see setNodeAppearAfter).

### `getNodeDisappearBy()`

The current nodeDisappearBy fraction (see setNodeDisappearBy).

### `getStates()`

Names of the saved states.

### `layoutStates(states=None, stability=0.5, online=False, groups=None, seed=0, layout=None, weight=None, similarity=False)`

Lays out every saved state again so that a sequence reads well: the
states as a whole are laid out once, then each state on its own, pulled
toward that shared layout (Foresighted Layout with Tolerance, Diehl and
Goerg). Keeps the graph's scale; changes only the saved positions, so
morph(state) or stateGallery() shows them. Returns a row per state: its
nodes and how far they moved, on average, from the state before.

**Arguments**

- `states`: the state names, in order (default: all saved states)
- `stability`: 0..1: 1 puts a node in the same place in every state (only what changes moves: easy to follow, but each state is drawn less well); 0 lays each state out for itself (then turned to line up with the others); in between trades one for the other
- `online`: true lays out the states one after another instead, each starting where the one before left off and pulled toward it, the harder the longer a node has been there (a new node starts among its neighbors): for long sequences or ones still growing, and graphs too big to lay out all at once
- `groups`: a node field naming each node's group (best one from trackCommunities, e.g. community_track): each group gets one place for the whole sequence and pulls its members toward it, so a node that changes group visibly moves (not with online=true)
- `seed`: random seed, for a repeatable layout
- `layout`: a layout command (or its name, "kamadaKawai") run in each state on its own instead, starting from where the state before left each node; stability, online and groups don't apply
- `weight`: an edge field of lengths for the built-in layout (default: every edge one hop)
- `similarity`: true reads weight as closeness instead: length 1 / weight, so heavier ties pull nodes closer

### `loadState(state)`

Loads a state saved with saveState: restores which nodes and edges
exist and all their values.

**Arguments**

- `state`: the name of a saved state

### `morph(state, duration=1000, align=False, staged=True, path='straight', center=None, follow=True)`

Animates from the current display to a saved state.

**Arguments**

- `state`: the name of a saved state
- `duration`: how long the animation takes, in milliseconds
- `align`: true first turns (and if it helps, mirrors) and shifts the state's layout to sit as close as it can to the current one, so nodes don't travel only because a layout came out rotated (states laid out separately); the graph then ends up turned, not exactly as saved, so it's off by default and wrong where orientation means something (a map, axes)
- `staged`: true animates in steps: what goes fades out (in red), then the nodes move, then what comes fades in (in green); false does it all at once (timed by setNodeAppearAfter and the like)
- `path`: "straight" (straight lines) or "polar" (arcs around center): polar is easier to follow when a radial or circular layout turns or changes its center (recenter does this)
- `center`: for path="polar", the node the arcs go around, moving from where it is to where it goes (default: the middle of the graph)
- `follow`: true moves the view with the nodes to fit where they end up; false leaves the camera where it is

### `recenter(node, duration=1000)`

Lays the graph out as a radial tree around a node (radialLayout) and
animates there along arcs, so the move reads as the
tree turning about its center rather than everything flying across
(Yee, Fisher, Dhamija and Hearst, Animated exploration of dynamic
graphs with radial layout, 2001). The new center takes the old one's
place on screen, and the old center stays in the same direction from
it, so a series of recenter() calls walks through the graph
without losing your bearings.

**Arguments**

- `node`: the node to put at the center
- `duration`: how long the animation takes, in milliseconds

### `renameState(state, name)`

Renames a saved state, keeping its place in the list.

**Arguments**

- `state`: the state's name now
- `name`: its new name; a state already called that is replaced

### `saveState(state)`

Saves the current graph (which nodes and edges exist, and all field
values) as a named state, for loadState, morph and field[name].

**Arguments**

- `state`: the state's name: a string or number (a field stands for its name); saving under an existing name replaces that state

### `scratch()`

with scratch(): runs the block, then puts the graph back as it was
(which nodes and edges exist, and every value): for trying things out,
such as removing nodes and measuring the result. Fields made inside the
block are removed too; print or keep in variables what you want to keep.

### `setEdgeAppearAfter(v)`

Sets the fraction of a morph by which edgeAppearAfter takes effect.

**Arguments**

- `v`: a fraction from 0 to 1 (values outside are clamped)

### `setEdgeDisappearBy(v)`

Sets the fraction of a morph by which edgeDisappearBy takes effect.

**Arguments**

- `v`: a fraction from 0 to 1 (values outside are clamped)

### `setNodeAppearAfter(v)`

Sets the fraction of a morph by which nodeAppearAfter takes effect.

**Arguments**

- `v`: a fraction from 0 to 1 (values outside are clamped)

### `setNodeDisappearBy(v)`

Sets the fraction of a morph by which nodeDisappearBy takes effect.

**Arguments**

- `v`: a fraction from 0 to 1 (values outside are clamped)

### `shownOnly()`

with shownOnly(): ... runs the block as if hidden nodes and edges
weren't there, then puts them back. Analyses (pagerank(),
betweenness, louvainClusters(), graphStats() ...) normally count every
node and edge, shown or not; inside the block they count only what
is shown, as in a state made by makeSnapshots or revealUpTo. Results
stored in fields stay (hidden nodes get the field's default).
analyzeStates does this for every saved state.

### `sideBySide(right=None, left=None)`

Splits the display in two, a saved state beside the live graph (or
another state), each drawn as it was saved (positions, colors, sizes,
which nodes and edges exist). Pointing at a node or edge on one side
highlights the same one on the other; clicking one on the right selects
it in the live graph. Each side's menu switches it to another state.
The right side marks what differs from the left: nodes only on the
right get a green border, nodes only on the left show as faint red
ghosts.

**Arguments**

- `right`: the state shown on the right (default: the latest saved state); false closes the split
- `left`: the state shown on the left (default: the live graph)

Example: sideBySide("before"); sideBySide("a", "b")

### `snapshot(name=None, live=False, view=False)`

Puts a small picture of the network as it is now into the console.
With a name it also saves the state (as saveState does), and clicking
the picture loads it again.

**Arguments**

- `name`: save the state under this name too (default: just the picture)
- `live`: true draws it so pointing at a node in it picks out the same node in the graph (up to 3000 nodes and edges; bigger networks stay a plain image)
- `view`: true shows only what the graph view shows now (after zooming in, that region, in the view's shape); with a name the whole state is still saved

Example: snapshot("before"); snapshot(live=true); snapshot(view=true)

## Ranges (existence intervals)

### `addRange(obj, spec)`

Attaches an existence range to nodes or edges, adding to any range
they already have.

**Arguments**

- `obj`: a node, an edge, or a set or list of them
- `spec`: the range: a string like "1,5-10,20" (time 1, the period 5..10 inclusive, and 20), a number, a (low, high) pair, or a list of these

### `addTimed(obj, field, value, spec)`

Gives a field a value on nodes or edges for a time (networkDynamic's
activate.vertex.attribute): the value holds over each spell [onset,
terminus) of spec, replacing earlier values over that time. showTime(t)
and makeSnapshots set the field to the value in force; at other times
the field has its default. Saved with the graph.

**Arguments**

- `obj`: a node, an edge, or a set or list of them
- `field`: the field's name (made if missing, typed by the value)
- `value`: the value over that time
- `spec`: when: a (onset, terminus) pair, a number (an instant), a string like "1-3,5-8" or a list of these

Example: addTimed(v1, "status", "ill", (3, 8))

### `getRange(obj)`

The range of a node or edge as a string, e.g. "1,5-10,20".

**Arguments**

- `obj`: the node or edge

### `getTimed(obj, field, at=None)`

A field's timed value on a node or edge at a time (addTimed), or
with no time all of its spells as (onset, terminus, value).

**Arguments**

- `obj`: the node or edge
- `field`: the field (or its name)
- `at`: the time (default: list every spell)

Example: getTimed(v1, "status", 5)

### `isActive(obj, onset, terminus=None, rule='any')`

Is a node or edge on at a time, or over the spell [onset, terminus)
(networkDynamic's is.active)? Its ranges are read as spells; an
element without ranges is always on. Returns true or false, or for
a set or list a list of them.

**Arguments**

- `obj`: a node, an edge, or a set or list of them
- `onset`: the time, or the start of the spell
- `terminus`: the end of the spell (default: just the time onset)
- `rule`: "any": on at some time in the spell; "all": on throughout it

Example: isActive(g.edges[0], 0, 1)

### `makeFromSpells(filename, nodes=None, directed=False)`

Replace the graph with a dynamic network from a spell table, as
networkDynamic's networkDynamic(edge.spells=, vertex.spells=): a row
per spell with columns onset, terminus, tail and head (also from/to
or source/target); with other names, the first four columns in that
order, as networkDynamic reads them. Each spell [onset, terminus) becomes a range on
its edge: one edge per edge.id when the table has that column, else
per pair of nodes. Columns networkDynamic writes besides
(onset.censored, terminus.censored, duration) are skipped; any
other column is a time-varying value of the edge over its spell
(addTimed), e.g. weight. spellTable(filename=) writes such a table.
Values "Inf" and "-Inf" are open-ended spells.

**Arguments**

- `filename`: the edge spells, a CSV or TSV file
- `nodes`: a node spell table to read too: onset, terminus and vertex.id (or node, name, id); other columns are time-varying node values. Nodes it leaves out are on all the time
- `directed`: true makes the edges directed

Example: makeFromSpells("edge_spells.csv", "vertex_spells.csv")

### `makeFromWaves(waves, start=0, directed=None)`

Combine several networks (panel waves) into one dynamic network,
as networkDynamic(network.list=): wave k (from 0) is the spell
[start + k, start + k + 1), so each edge's range says in which waves
it was there; makeSnapshots, spellDurations, temporalReach and
tergm then read the waves. Each wave is a saved state or a graph
file (any format makeFromFile reads); nodes match by name. Node and
edge fields keep their values from the last wave they are in. Nodes
get ranges only when some wave lacks them.

**Arguments**

- `waves`: a list of saved states' names or file names, in order
- `start`: the time of the first wave
- `directed`: true makes the edges of wave files without their own direction (edge lists, tables) directed

Example: makeFromWaves(["wave1.csv", "wave2.csv", "wave3.csv"])

### `plotSpells(of='edges', elements=None, start=None, end=None)`

A timeline of spells (ndtv's timeline): a row per edge or node
across time, with a bar for each spell, in the element's color.
Pointing at a bar highlights its element in the graph. Rows go in
order of first onset. An instant (a range lo-lo) is a dot.

**Arguments**

- `of`: "edges", "nodes" or "both" (nodes first)
- `elements`: just these nodes or edges (default: all with ranges)
- `start`: the window's start (default: the first onset)
- `end`: the window's end (default: the last terminus)

Example: plotSpells("both")

### `searchContained(spec)`

Nodes and edges whose range lies inside the given range.

**Arguments**

- `spec`: the range to compare with: a string like "1,5-10,20", a number, a (low, high) pair, or a list of these

### `searchContains(spec)`

Nodes and edges whose range contains the given range.

**Arguments**

- `spec`: the range to compare with: a string like "1,5-10,20", a number, a (low, high) pair, or a list of these

### `searchExact(spec)`

Nodes and edges whose range equals the given range.

**Arguments**

- `spec`: the range to compare with: a string like "1,5-10,20", a number, a (low, high) pair, or a list of these

### `searchOverlap(spec)`

Nodes and edges whose range overlaps the given range.

**Arguments**

- `spec`: the range to compare with: a string like "1,5-10,20", a number, a (low, high) pair, or a list of these

### `spellDurations(of='edges', counts=False, start=None, end=None, direction=None, show=True)`

How long ties or nodes are on, from their ranges read as spells
(tsna's edgeDuration, tiedDuration and vertexDuration). Spells are cut
to the window, so durations of spells that are censored (on at its
start or end) are lower bounds. Returns the values; for edges, ties
and nodes also stores them in a field (edge_duration, tied_duration,
node_duration; with counts, edge_spells, tied_spells, node_spells),
prints the mean and plots a histogram.

**Arguments**

- `of`: what to measure: "edges" (each edge's total time on), "spells" (each spell), "dyads" (each pair of nodes, adding up parallel edges), "ties" (each node's total time tied, over its edges) or "nodes" (each node's own ranges)
- `counts`: true counts spells instead of adding up their time
- `start`: the window's start (default: the first onset of any range)
- `end`: the window's end (default: the last terminus)
- `direction`: for "ties" with directed edges: "out" (the default), "in" or "both"
- `show`: false prints and plots nothing

Example: spellDurations("spells"); mean(edge_duration)

### `spellTable(of='edges', start=None, end=None, filename=None)`

A row per spell, as networkDynamic's as.data.frame: onset,
terminus, the edge's two nodes (or the node), duration, and whether
the spell is censored, that is, reaches the start or end of the
window and may have begun earlier or gone on later. Spells are cut
to the window. A range lo-hi is the spell [lo, hi), lasting hi - lo.

**Arguments**

- `of`: "edges" or "nodes"
- `start`: the window's start (default: the first onset of any range)
- `end`: the window's end (default: the last terminus)
- `filename`: also writes the table as CSV with networkDynamic's column names (onset, terminus, tail, head or vertex.id, onset.censored, terminus.censored, duration, edge.id), which makeFromSpells reads

Example: spellTable() >> table

## Charts

### `exportChart(chart=None, filename='chart.png')`

Save a chart as an image. The same as the save button in the
chart's title bar.

**Arguments**

- `chart`: what a chart command returned (c = plotHistogram(degree)), a chart's title, or None for the newest chart
- `filename`: the file to write; its ending picks the format: .svg (vector, colors and fonts written in), .png (three times screen resolution), .pdf (vector) or .json (a Vega-Lite spec with the data in it, for the Vega editor or Altair)

Like exportPNG, the file is downloaded, or added to the zip after
startImages(), so a loop can save one per step:

```
startImages("charts.zip")
for f in [degree, pagerank, betweenness]:
    plotHistogram(f).save(f.name + ".svg")
stopImages()
```

### `liveCharts(on=True)`

Make every chart live, now and from now on: each is recomputed after
any command that changes the graph or the display. (The Live button on
a chart does it for one chart.)

**Arguments**

- `on`: false turns live charts off again

### `plotChord(field, weight=None, count=12)`

Chord diagram of the links between the groups of a node field: each
group an arc on a circle (its length the group's total links), each
ribbon the links between two groups (its width at each end the flow out
of that end; a ribbon back into the same arc is the links inside a
group). Directed edges count from source to target; undirected ones
both ways. Click an arc to select its nodes, a ribbon to select its
edges. With directed edges each ribbon fades from its main source to
its target, as the CHORDination study's experts preferred.

**Arguments**

- `field`: the node field whose values are the groups
- `weight`: an edge field to sum instead of counting edges
- `count`: the most groups shown; beyond it the smallest are merged into "(other)" (0 shows them all). Chord diagrams read best with about ten groups (Wang et al., CHORDination, 2024)

### `plotDistrib(field, sortField=None, log=False, horizontal=False)`

Each element's value of a field, in rank order. Dragging across bars
selects them; the range stays, drag it to move it, right-click it for
the menu, double-click it to clear it.

**Arguments**

- `field`: a numeric node or edge field
- `sortField`: another field to order the elements by (default: field)
- `log`: true draws the values on a log axis
- `horizontal`: true draws a row per element, largest at the top

### `plotFrequency(field, log=False, cumulative=False, fit=False, kmin=None, shift=0)`

Plot, for each value of a numeric field, the fraction of nodes (or
edges) with that value: the degree distribution p(k). Pointing at the
chart highlights the elements with that value.

**Arguments**

- `field`: a numeric node or edge field
- `log`: true draws both axes on log scales (a power law is then a straight line; zeros are left out)
- `cumulative`: true plots the fraction with that value or more (the complementary cumulative distribution, smoother for heavy tails)
- `fit`: true adds a power law fitted by maximum likelihood (fitPowerLaw) as a dashed line
- `kmin`: where the fitted power law starts (default: chosen as fitPowerLaw does)
- `shift`: fit a power law in k + shift rather than k

Example: plotFrequency(degree)

### `plotHistogram(field, bins=10, log=False, title=None, horizontal=False, mark=None)`

Histogram of a numeric field's values in equal-width bins.

**Arguments**

- `field`: a numeric field, or a list of numbers (eigenvalues, delivery times)
- `bins`: how many bins
- `log`: true uses bins of equal width on a log scale (for heavy-tailed values such as degree; values <= 0 are left out) and a log count axis
- `title`: the chart's title (default: from the field)
- `horizontal`: true draws the bars across, one row per bin
- `mark`: a value to draw a dashed line at (an observed statistic against simulated ones); the bins stretch to take it in

The chart it returns holds the numbers too: .counts (how many in
each bin) and .bins (the bins' edges, one more than the counts), as
numpy.histogram gives them.

Example: plotHistogram([...], 20, title="Eigenvalues")

### `plotLine(data, title='Chart', xlabel='x', ylabel='y', log=False, logX=None, logY=None, dots=False, xrange=None, yrange=None, dashed=None, highlight=None, palette=None, links=None)`

Draw a line chart. A chart with the same title replaces the last
one, so calling it in a loop updates it.

**Arguments**

- `data`: [(x, y), ...] pairs, or {"infected": pts1, "recovered": pts2} for one line per series
- `title`: the chart's title
- `xlabel`: the x axis label
- `ylabel`: the y axis label
- `log`: true makes both axes logarithmic (points <= 0 are left out)
- `logX`: true or false: whether the x axis is logarithmic (default: as log)
- `logY`: true or false: whether the y axis is logarithmic (default: as log)
- `dots`: true marks each point
- `xrange`: (lo, hi) fixes the x axis
- `yrange`: (lo, hi) fixes the y axis, e.g. (0.8, 1) for values near 1
- `dashed`: series names drawn dashed and without dots (for theory curves and fits), e.g. ["fit"]
- `highlight`: series names whose points are drawn large, so a single point stands out among simulated ones, e.g. ["this network"]
- `palette`: series colors: {"infected": red, "infected (theory)": red}, a list in series order, or a color scale's name ("Set2") whose colors are taken in turn
- `links`: {series name: elements} ties a line to nodes or edges: pointing at it highlights them, clicking selects them, and pointing at them in the graph thickens the line

### `plotScatter(x, y=None, log=False, logX=None, logY=None, ends=False, title=None, xlabel=None, ylabel=None, line=None, xrange=None, yrange=None, elements=None)`

Plot one dot per node (or edge) at (x, y), in its own color;
pointing at a dot highlights its element and clicking selects it.
Dragging a box around dots selects them; the box stays, drag it to
move it, right-click it for the menu, double-click it to clear it. A
chart with the same title replaces the last one.

**Arguments**

- `x`: a numeric field for the x axis; or data: [(x, y), ...] or {"name": points, ...}
- `y`: a numeric field for the y axis (not needed for data or with ends)
- `log`: true uses log scales on both axes (values <= 0 are left out)
- `logX`: true or false: whether the x axis is logarithmic (default: as log)
- `logY`: true or false: whether the y axis is logarithmic (default: as log)
- `ends`: true plots, for every edge, the value of the node field x at one end against the other (both ways round for undirected edges), which shows assortative mixing
- `title`: the chart's title (default: from the fields)
- `xlabel`: the x axis label (default: from the field)
- `ylabel`: the y axis label (default: from the field)
- `line`: a reference line, [(x0, y0), (x1, y1), ...], e.g. y = x
- `xrange`: (lo, hi) fixes the x axis
- `yrange`: (lo, hi) fixes the y axis
- `elements`: plot just these nodes or edges (default: all)

Example: plotScatter(degree, betweenness); plotScatter(age, ends=true)

### `plotSizes(field, horizontal=False)`

Bar chart of how many elements share each value of a field (largest
first).

**Arguments**

- `field`: a node or edge field
- `horizontal`: true draws a row per value, which leaves room for long names

### `plotSizesPie(field)`

Pie chart of how many elements share each value of a field.

**Arguments**

- `field`: a node or edge field

### `showDendrogram(merges=None, nodes=None, heights=None, cut=None, field=None, title=None, paint=False)`

Draw a hierarchy as a tree: by default the last one found
(walktrapClusters(), fastGreedyClusters(), hierarchicalClusters()...).
Pointing at a branch highlights its nodes; clicking selects them.

**Arguments**

- `merges`: a list of pairs in merge order, where 0..n-1 are the nodes (leaves) and merge i makes cluster n + i (igraph's and scipy's convention). Default: the last hierarchy
- `nodes`: the leaves, in order (default: every node)
- `heights`: each merge's height (default: its step)
- `cut`: k: color the k groups left in the chart when the last merges are undone
- `field`: with cut, also store each node's group (0 = largest) in this node field
- `title`: the chart's title
- `paint`: with cut, true also colors the nodes by their group

### `showMatrix(order=None, weight=None, nodes=None, title=None, numbers=False, rows=None, cols=None, matrix=None)`

Draw the adjacency matrix: a row and a column per node, and a dark
cell where an edge joins them. Rows run from the sending node to the
receiving one for directed edges. Parallel edges add up; an
undirected self-edge counts 2 on the diagonal (1 if directed), as in
the usual definition. Hovering a cell highlights its edge and two
nodes; clicking selects them. Up to 600 rows and columns.

**Arguments**

- `order`: a field to sort the rows and columns by (a community, a group, a degree), with lines between groups, so blocks and nested patterns show; or "rcm" (reverse Cuthill-McKee) or "seriation" (spectral, by the Fiedler vector), which gather ties near the diagonal so blocks show without a field; or "dendrogram", the leaf order of the last hierarchy (hierarchicalClusters, walktrapClusters, ...)
- `weight`: an edge field: darker cells for bigger values
- `nodes`: limit the matrix to these nodes (default: all)
- `title`: the chart's title
- `numbers`: true writes each cell's value, zeros included (for small matrices)
- `rows`: with cols, two sets of nodes for a rectangular matrix, e.g. the incidence matrix of a two-mode network
- `cols`: the column nodes, with rows
- `matrix`: a matrix of values for every pair, drawn instead of the edges (communication(...), readMatrix(...); m.show() does the same)

Example: showMatrix(rows=(kind == 'group'), cols=(kind == 'person'), numbers=true)

## Interface building (panels, widgets, timers, events)

### `Action(name, label=None)`

One of GUESS's own commands, for a menu or toolbar.

**Arguments**

- `name`: which command: "open", "save", "png", "svg", "sample", "share-link", "share-viewer", "table", "style", "filter", "variables", "help", "history", "search", "stop", "tour", "manual", "fit", the tools "tool:select", "tool:lens", "tool:path", "tool:heat", "tool:paint", "tool:cluster", "tools" (the whole tool strip, for a toolbar) or "source" (an app's code)
- `label`: the text shown (default: the command's own)

Example: Action("save")

### `after(seconds, fn, name=None)`

Calls fn() once after `seconds` seconds; returns a timer with .stop().

**Arguments**

- `seconds`: how long to wait
- `fn`: the function to call, with no arguments
- `name`: a name for the timer, as for every()

### `Button(*a, **k)`

Button(text, onClick=fn): calls fn() when clicked; .enabled turns it on/off.

### `Chart(*a, **k)`

Chart(lambda: plotHistogram(degree)) puts a chart inside a panel
instead of the dock: the function makes the chart (any plot command, or
an Altair chart) and runs again after every command, so the chart
follows the graph. .refresh() redraws it now.

### `Checkbox(*a, **k)`

Checkbox(text, checked=False, onChange=fn): calls fn(checked) when toggled.

### `Column(*a, **k)`

Column(*widgets): widgets one under another.

### `Dropdown(*a, **k)`

Dropdown(options, value=None, label="", onChange=fn): a choice list; calls
fn(value) when the selection changes.

### `every(seconds, fn, name=None)`

Calls fn() every `seconds` seconds; returns a timer with .stop().

**Arguments**

- `seconds`: the time between calls
- `fn`: the function to call, with no arguments
- `name`: a name for the timer: it replaces (stops) an earlier timer of that name, and stopTimers(name) or getTimer(name) find it

### `everyPaced(fn, steps=None, slow=0.9, fast=0.15, ramp=3, name=None)`

Calls fn() again and again, slow-fast-slow, so a process can be followed
on screen: `slow` seconds apart for the first `ramp` calls, speeding up
to `fast`, and slowing down again over the last `ramp` calls. Returns a
timer with .stop().

**Arguments**

- `fn`: the function to call, with no arguments; when steps isn't given it returns how many calls are left (an int), and returning False stops
- `steps`: how many calls, when that is known (default: as fn() says)
- `slow`: seconds between calls at the start and end (default 0.9)
- `fast`: seconds between calls in the middle (default 0.15)
- `ramp`: how many calls the speeding up and slowing down take (default 3)
- `name`: a name for the timer, as for every()

Example: everyPaced(step)

### `getTimer(name)`

The running timer started with this name (every, after, everyPaced), or
None if there is none or it has stopped.

**Arguments**

- `name`: the name the timer was started with

Example: getTimer("sim")

### `Group(*a, **k)`

Group(title, *widgets, collapsed=False): a titled box that can be folded.

### `Label(*a, **k)`

Label(text): a line of text in a panel; set .text to change it.
Label(lambda: f"{len(sel)} selected") is live: the function runs again
after every command and the label follows.

### `linkTo(element, text=None)`

Markdown for a small chip naming a node (or edge): in a Markdown panel,
pointing at the chip highlights the element in the graph and clicking
selects it. Good for listing a queue, a path or search results beside the
graph:

```
Markdown(lambda: "Queue: " + " ".join(linkTo(n) for n in queue))
```

**Arguments**

- `element`: the node or edge
- `text`: the text shown instead of its name (e.g. "v3 (d=2)")

### `Markdown(*a, **k)`

Markdown(text): a block of formatted text in a panel (headings, **bold**,
*italics*, `code`, lists and links). Set .text to change it; a function
makes it live, like Label.

### `Menu(title, *items)`

A menu for ui.menubar.

**Arguments**

- `title`: the menu's name in the menu bar

After the title come the items: MenuItem, Action, Separator (or "-").

### `MenuItem(*a, **k)`

MenuItem(label, run="code" or onClick=fn, shortcut=""): an item for
Menu(...) or a menu bar. run= runs Gython as a command (one undo step).

### `openURL(url)`

Opens a web page in a new browser tab.

**Arguments**

- `url`: the page's address

### `Panel(*a, **k)`

Panel(title, *widgets, position="bottom", vertical=False). Show with
ui.dock(p), or place it with ui.layout(left=p, …). position is "bottom",
"right" or "left".

### `PlayButton(*a, **k)`

PlayButton(step, every=0.6, text="Run", pauseText="Pause"): a button that
runs step() again and again and pauses on the next click. step() returning
False ends the run (as does steps=, a number of calls); paced=True runs it
slow-fast-slow (everyPaced; slow=, fast= and ramp= as there). onDone=fn is
called when a run ends by itself.
.play(), .pause() and .playing work from code.

### `Row(*a, **k)`

Row(*widgets): widgets side by side.

### `Separator()`

Separator(): a line between menu or toolbar items.

### `Slider(*a, **k)`

Slider(min, max, value=None, step=1, label="", onChange=None, onSlide=None).
onChange fires on release, onSlide while dragging.

### `Step(*a, **k)`

Step(title, *widgets, onEnter=None): one step of a Story, a stretch of
text (and controls) the reader scrolls through. onEnter() runs when the
step comes into view: set the graph up for what the step says.

### `stopTimers(name=None)`

Stops timers started with every, after or everyPaced.

**Arguments**

- `name`: only the timer started with this name (default: all timers)

Example: stopTimers("sim")

### `Story(*a, **k)`

Story(Step("Start", Markdown(...), onEnter=fn), Step(...), ...): a
scrollytelling column. The steps run down the panel with room between
them; as the reader scrolls, the step that reaches the middle becomes
the current one (the others fade), its onEnter() runs, then the Story's
onChange(title), as for Tabs. The graph beside it stays put and changes
with the story. .selected is the current step's title; setting it
scrolls there. A faded step's live charts and text are drawn when it
scrolls into view, then wait until it is current. When the reader asks
for reduced motion, everyPaced runs straight to its end.

### `Tab(*a, **k)`

Tab(title, *widgets): one page of a Tabs.

### `Tabs(*a, **k)`

Tabs(Tab("Network", …), Tab("Style", View("style")), …): tabbed pages
in a panel; .selected is the title of the tab showing.

### `TextField(*a, **k)`

TextField(value="", placeholder="", onEnter=None): onEnter(text) on Return.

### `View(*a, **k)`

View(name) puts one of GUESS's own views inside a panel or tab: "table"
(the data table), "style", "filter", "variables", "help", "timeline" or
"console".

## Sessions and apps

### `exportApp(filename='app.guess', script=None, bom=False)`

Saves a session that opens as an app: with ?app=1 the console is hidden
and a script runs on load, e.g. to dock panels and set graphevents
handlers.

**Arguments**

- `filename`: the file to write (default app.guess)
- `script`: the code to run on load: Gython source, or the name of a .py file (default: none)
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

### `makeFromSession(filename)`

Loads a .guess session file, replacing the current graph.

**Arguments**

- `filename`: the .guess file to read

### `saveSession(filename='session.guess', bom=False)`

Saves the graph, fields, states, hulls, legends and view to a .guess
file (downloaded by the browser), with the console's cells, notes and
pictures, shown again (not run) when the file is opened. User
variables are not saved.

**Arguments**

- `filename`: the file to write (default session.guess)
- `bom`: true starts the file with a UTF-8 byte-order mark (Excel needs one to read accented or non-Latin text; default false)

## Checking an install (selfCheck)

### `selfCheck(save=True)`

Checks that this install of GUESS works: reading the sample graphs,
saving and reopening files with unusual names, the compiled models,
igraph, and that seeded generators, layouts and model fits give the
same results as on the machine GUESS was built on. Each check prints
PASS, FAIL or SKIP. It works in a scratch graph and goes back to yours
after (your undo history starts afresh). The full log, with platform
details, tracebacks and a checklist to do by hand, is saved as
guess-selfcheck-<date>.log (downloaded in the app): send it with a bug
report.

**Arguments**

- `save`: false prints the summary without saving the log or images

## Statistical results: fit >> table, compare models

### `compareModels(fits, names=None)`

Lines up several fits (ergm, saom, bergm, qapRegression, ...) in one
table: a row per effect, with each model's estimate and standard
error side by side ("m1 estimate", "m1 se", ...; empty where a model
doesn't have the effect), then rows for n, log-likelihood, AIC and
BIC where the fits have them. Show it with >> table.

**Arguments**

- `fits`: a list of fits
- `names`: a name per fit for the column headers (default m1, m2, ...)

Example: compareModels([m1, m2], names=["edges", "edges + mutual"]) >> table

## Tests and scores: ROC and AUC, adjusted p-values, local false discovery rates, ranks

### `adjustP(pvalues, method='BH')`

Adjusts p-values for testing many things at once, as R's p.adjust.
Returns the adjusted values in the same order (a dict for a field);
keep the ones below 0.05.

**Arguments**

- `pvalues`: a list of p-values, or a numeric field
- `method`: "BH" (Benjamini-Hochberg: the false discovery rate), "BY" (Benjamini-Yekutieli: the same under any dependence), "bonferroni", "holm" or "hochberg" (the chance of any false positive), or "none"

Example: adjustP([0.01, 0.04, 0.03])

### `localFDR(values, statistic='normal', cutoff=None, show=True)`

False discovery rates for many test statistics at once, with the
null distribution estimated from the data (an empirical null, as
fdrtool; Strimmer 2008). For each value it gives the p-value, the
q-value (tail-area false discovery rate: keep q < 0.05) and the local
fdr (the chance this one is null). Returns {"pvalue", "qvalue",
"lfdr", "eta0" (the share of nulls), "cutoff", and "sd" or "kappa"
(the null's width)}; lists in the input order, or dicts for a field.

**Arguments**

- `values`: the statistics: a list or a numeric field
- `statistic`: "normal" (z-scores; the null is normal with a fitted spread), "correlation" (correlations; the null has fitted degrees of freedom kappa) or "pvalue"
- `cutoff`: where the null is fitted: values of |statistic| below it (p-values above it) are taken as mostly null; default: the 75% quantile of |values| (the 25% quantile of p-values), as fdrtool's cutoff.method="pct0"
- `show`: true prints a summary

Example: localFDR(zscores)

### `rankValues(values, descending=False)`

Ranks numbers from 1 (the smallest), ties sharing their average
rank, as R's rank. Returns a list in the input order, or {element:
rank} for a field.

**Arguments**

- `values`: a list of numbers or a numeric field
- `descending`: true ranks the largest first

Example: rankValues(betweenness, descending=true)

### `roc(scores, labels, plot=False, show=True, k=None)`

How well a score separates two kinds of things: the ROC curve and
its area (AUC, the chance that a positive scores above a negative;
ties count half; 0.5 is chance). Use it for link prediction (a score
per pair, 1 where there is an edge), a classifier, or a centrality
against a known group. Returns {"auc", "averagePrecision" (as
scikit-learn's average_precision_score), "fpr", "tpr", "thresholds"},
and "precision" ({k: the share of positives among the k top scores})
when k is given; ties at the k-th score count as broken at random.

**Arguments**

- `scores`: a numeric field, or a list of numbers
- `labels`: what is positive: a field (true or nonzero is positive), a set of nodes or edges (members are positive) when scores is a field, or a list of 0/1 in the order of scores
- `plot`: true draws the curve
- `show`: true prints the AUC
- `k`: a number or a list of numbers for precision at k

Example: roc(betweenness, dept == 'dept1', k=[5, 10])

## SQL

### `sql(query)`

Two tables are materialized in an in-memory SQLite database on each call:


```
nodes(name, <every node field>)
edges(__edgeid, node1, node2, directed, <every edge field>)
```



```
sql("SELECT dept, count(*) FROM nodes GROUP BY dept ORDER BY 2 DESC")
sql("SELECT name FROM nodes WHERE x > y")            -> a set of nodes
sql("SELECT __edgeid FROM edges WHERE freq > 100")   -> a set of edges
sql("UPDATE nodes SET color = 'red' WHERE dept = 'dept3'")
```


SELECTs whose only column is `name` (nodes) or `__edgeid` (edges) return graph
elements, so they combine with the rest of Gython; other queries return rows.
UPDATEs are written back through the normal field setters (the display
updates). Inserting or deleting rows is not supported — use addNode/remove.

**Arguments**

- `query`: the SQL statement, as a string (SQLite dialect)

## Output formats: tables, summaries and counts in the console

### `formats()`

formats() lists the kinds of values, the format each is shown in, and
the formats there are (see setFormat, showAs and value >> format).

### `resetFormats()`

resetFormats() goes back to the default output for everything.

### `setFormat(target, format=None)`

Show every value of a kind in a format from now on.

**Arguments**

- `target`: the kind of value: node, edge, set, groups, values, fieldvalue, dict or other; or a command, for just its results: setFormat(louvainClusters, table)
- `format`: the format (see formats()), or a function that gets the value and returns what to show. None goes back to the default

Example: setFormat("groups", table); setFormat("set", summary)

### `showAs(value, format='list')`

Print a value in an output format, as value >> format does.

**Arguments**

- `value`: the value to show
- `format`: the format: list, folded, table, summary, count or plain (see formats()), by name or as the format itself

Example: showAs(louvainClusters(), table); showAs(sel, "summary")

## Colors

### `averageColor(c1, c2)`

The color halfway between two colors, as an "r,g,b,a" string.

**Arguments**

- `c1`: first color (a name, "r,g,b", "#rrggbb" and so on)
- `c2`: second color

### `colorNames(mode='default')`

Which color names GUESS knows besides its own: "r" loads R's 657
colors() names (grey66, firebrick3, steelblue4 ...), "default" drops
them. A name in both (gray, orange, purple ...) has R's color in R mode
and GUESS's again after "default"; nodes colored by it follow, and
exported files write it as r,g,b in the current mode. A
new name is usable bare (grey66) unless a field, command or variable has
it, and always quoted ("grey66"); colors set by the new names are stored
as r,g,b, so exported files read anywhere. Settings → Console → R color
names runs colorNames("r") at start-up.

**Arguments**

- `mode`: "r" (R's colors()) or "default" (GUESS's names only)

Example: colorNames("r")

### `distinctColors(count, seed=1)`

Clearly different colors (as "r,g,b" strings): the categorical
palette colorize(field) uses. The first 10 are Tableau 10, a palette
chosen by hand; more are picked to stay as different as possible from
those and from each other.

**Arguments**

- `count`: how many colors (past 256 the 256 repeat)
- `seed`: random seed for picking them (the same seed gives the same palette)

### `generateColors(*args, palette=None, count=None)`

Colors along a gradient, generateColors(start, end, count) or
generateColors(start, middle, end, count), or colors from a named
palette, generateColors("viridis", 8) (see palettes).

**Arguments**

- `palette`: name of a color palette (see palettes), instead of giving it first
- `count`: how many colors, instead of giving it last

Example: generateColors(palette="viridis", count=8)

### `randomColor(alpha=None)`

A random color as an "r,g,b" string.

**Arguments**

- `alpha`: opacity from 0 to 255, added as a fourth part "r,g,b,a" (default: none, an opaque "r,g,b")

## Color scales: ColorBrewer, viridis, turbo, Tableau and more

### `addPalette(name, colors, kind='categorical')`

Add a palette of your own, usable by name anywhere a palette is:
dept >> color(palette="100distinct"), colorize(dept, "100distinct").
A list also works directly:
dept >> color(palette=[red, blue, green]). Palettes you add last until the
page is reloaded (add them again then, or keep the line in a script).

**Arguments**

- `name`: the palette's name
- `colors`: a list of colors (names, "#hex" or "r,g,b")
- `kind`: "categorical" (each value takes the next color, the largest group first), "sequential" or "diverging" (colors spread over the sorted values)

Example: addPalette("100distinct", distinctColors(100))

### `palette(name)`

A palette by name: .colors() lists its colors, .at(0.3) is the color
30% of the way along, .colors(5) five colors from it, .reversed() runs
the other way. Anywhere a palette is taken, its name works too:
colorBy(degree, "viridis"), colorize(dept, "Set2"),
generateColors("RdBu", 7), GradientLegend("magma", 0, 10). Add "_r" to
a name to reverse it ("viridis_r"), and [lo:hi] to keep part of it
("plasma[0.25:0.75]", the same as palette("plasma").trim(0.25, 0.75)).

**Arguments**

- `name`: the palette's name; palettes() lists them all

Example: palette("viridis")

### `palettes(kind=None)`

List the built-in palettes with a preview of each: sequential
(Blues, viridis, magma, turbo, …), diverging (RdBu, Spectral, …),
cyclical (rainbow, sinebow) and categorical (Set2, tableau10, …).
From ColorBrewer, d3 and Vega.

**Arguments**

- `kind`: list only one kind: "sequential", "diverging", "cyclical" or "categorical" (default: all)

Example: palettes("diverging")

## Examples

The same examples are searchable in the app's Help panel and command palette (Cmd/Ctrl+K).

### Basics

**Color nodes by a query**

```python
(freq > 100).color = red
```

**Set several fields at once**

```python
(dept == 'dept3').set(color=orange, size=20)
(v1 +> v2).set(freq=30)
```

**Nodes with a field value**

```python
dept == 'dept3'
```

**Pattern match names**

```python
name like 'v1%'
```

**Combine queries**

```python
(dept == 'dept1') & (totaldegree > 3)
```

**Loop over a set**

```python
for n in (dept == 'dept3'):
    n.labelvisible = true
```

**Edges between two groups**

```python
(dept == 'dept1') <-> (dept == 'dept3')
```

**Directed edges**

```python
v1 -> g.nodes
```

**Any edges touching a node**

```python
v1 ? g.nodes
```

**Add edges with an operator**

```python
v1 +> v2
(dept == 'dept1') <+> (dept == 'dept3')
```

**Remove edges with an operator**

```python
v1 </> v2
(dept == 'dept1') /> g.nodes
```

**Neighbors of a node**

```python
v1.getNeighbors()
```

**Add nodes and edges**

```python
addNode('zed', color=red)
addEdge(zed, v1)
```

**Remove and restore**

```python
remove(totaldegree == 0)
add(g.deleted)
```

**Undo the last command**

```python
undo()
```

**Check that this install works**

```python
selfCheck()
```

**Show a result as a table**

```python
(dept == 'dept1') >> table
louvainClusters() >> table
```

**Hide a result**

```python
louvainClusters();
```

**Act on the selection**

```python
sel.color = red
showOnly(sel)
```

**The top nodes by a field**

```python
highest(degree, 5)
lowest(pagerank, 3)
```

**Filter with your own test**

```python
g.edges.where(lambda e: e.node1.dept != e.node2.dept)
```

**Try something, then put it back**

```python
with scratch():
    remove(highest(betweenness, 5))
    print(len(giantComponent()))
```

**Lighter, darker, transparent colors**

```python
(dept == 'dept1').color = red.lighter()
(dept == 'dept2').color = blue.alpha(120)
```

### Appearance

**A color per category**

```python
dept >> color
```

**Gradient by value**

```python
freq >> color(yellow, red, transform='log')
```

**Size by importance**

```python
pagerank >> size
```

**Size by rank of a field**

```python
totaldegree >> size(5, 30, transform='rank')
```

**Labels from a field**

```python
dept >> label
```

**Shapes per category**

```python
dept >> shape
legendFor(dept, encoding='shape')
```

**Shapes for a number (more sides for more)**

```python
degree >> shape
legendFor(degree, encoding='shape')
```

**Legend for a mapping**

```python
dept >> color
legendFor(dept)
```

**Edge width by weight**

```python
freq >> width(1, 8)
```

**Several edges between two nodes**

```python
multiEdges('lanes')
multiEdges('merge', expand='click')
multiEdges('badge')
multiEdges()
```

**Curved, mixed-color edges**

```python
curvedEdges(true)
setEdgeColorMode('mixed')
```

**Line styles and arrowheads**

```python
directed >> linestyle
g.edges.arrowhead = 'swept'
```

**Marks on edges by kind**

```python
directed >> edgemark
g.edges.markat = 0.7
```

**Tapered or arrowed directed edges**

```python
directedEdges('taper')
directedEdges('arrow')
```

**Readable labels**

```python
labelOutlines()
hideOverlappingLabels()
```

**A different value for each node**

```python
g.nodes.size = lambda n: 4 + n.degree
g.nodes.size = 4 + 2 * g.nodes.degree
g.nodes.color = dept.map({'dept1': red}, default=lightgray)
```

**Edges between named nodes**

```python
edgeBetween('v1', 'v19').color = red
pathEdges(['v1', 'v19', 'v40']).width = 4
a, b = g.edges[0]
```

**A Run/Pause button**

```python
sim = State(t=0)
def step():
    sim.t += 1
    return sim.t < 20
ui.dock(Panel('Run', PlayButton(step)))
```

**Label font**

```python
labelFont("Georgia, serif", weight="bold")
labelFont()
```

**Fonts you can use**

```python
listFonts()
```

**Colors in an order of your own**

```python
dept.order = ["dept3", "dept1"]
dept.order = "value"
dept >> color(palette="pajek")
dept.distinct
```

**Palettes and their colors**

```python
palettes()
pal = palette("pajek").colors()
addPalette("mine", [red, blue, green])
```

**Where the nodes crowd (density map)**

```python
densityMap()
densityMap(pagerank, palette="Reds", heat=false)
removeDensityMap()
```

**Shade a group**

```python
encircle(dept == 'dept1', 'hull', lavender.alpha(90))
```

**Ellipse or box around a group**

```python
encircle(dept == 'dept1')
encircle(dept == 'dept2', 'box')
```

**A shape around every group**

```python
dept >> hull
```

**Groups that open as you zoom in**

```python
louvainClusters() >> zoomGroups
```

**Labels only when zoomed in**

```python
g.nodes.labelvisible = true
degree >> labelzoom(4, 0)
```

**Soft blobs around groups**

```python
dept >> hull('blob')
dept >> hull('blob', connect=true)
```

**A bubble that avoids other nodes**

```python
encircle(dept == 'dept1', 'bubble')
```

**Groups as countries on a map**

```python
encircleBy(dept, 'map')
```

**A line through each group**

```python
encircle(dept == 'dept1', 'line')
```

**Tied groups in different colors**

```python
colorize(dept, adjacent=true)
```

**Ask an AI for code**

```python
useModel("ollama", "llama3.2")
# then type a request and press Option/Alt+Enter
```

**Rings around a node**

```python
focusLayout(v1)
focusLayout(v1, group=dept)
```

**Nearer the center by a value**

```python
centralityLayout(pagerank)
```

**A timeline that still reads as a network**

```python
constrainedStressLayout(x=degree)
```

**Pull communities apart (Ricci flow)**

```python
ricciLayout()
(ricciflow > 2).color = red
```

**Find hidden groups in a hairball**

```python
backboneLayout()
(backbone == false).color = '200,200,200,60'
```

**Uncertain edges as an animation (NetHOPs)**

```python
h = netHOPs(p, samples=50)
h.alpha = 1
h.stop()
```

**Send a message along edges**

```python
sendMessage(v1, v9)
playMessages(speed=2)
```

**A set draws its own shape**

```python
(dept == 'dept1').encircle('blob')
(dept == 'dept1').encircle(visible=false)
```

**A shape that follows a query**

```python
encircle("dept == 'dept1'", 'blob')
```

**Style a group's shape**

```python
h = encircle(dept == 'dept1', 'blob')
h.strokecolor = red
h.strokewidth = 2
h.color = '100,149,237,60'
```

**Dark background**

```python
setDisplayBackground(black)
```

**Save a named style**

```python
defineStyle('by dept', ['dept >> color', 'legendFor(dept)'])
applyStyle('by dept')
```

**Polygon nodes**

```python
(dept == 'dept1').style = polygon(5)
polygonBy(dept, 3, 8)
```

**Word cloud of a text field**

```python
wordCloud(dept)
```

### Layouts

**ForceAtlas2**

```python
forceAtlas2Layout()
```

**ForceAtlas2, tighter clusters**

```python
forceAtlas2Layout(linLog=true, preventOverlap=true)
```

**GEM layout**

```python
gemLayout()
```

**Kamada-Kawai**

```python
kkLayout()
```

**Hierarchy**

```python
sugiyamaLayout()
```

**Hive plot**

```python
hiveLayout(dept, pagerank, axes=5)
```

**Radial around a node**

```python
radialLayout(v1)
```

**Remove overlaps**

```python
noverlapLayout()
```

**Pack components**

```python
binPackLayout()
```

**Rotate / mirror**

```python
rotateLayout(90)
mirrorLayout()
```

**One column per group**

```python
multipartiteLayout(dept)
```

**Rings by importance**

```python
concentricLayout(degree)
```

**Hubs inside, the rest outside**

```python
dualCircleLayout(10)
```

**Order by a field, untangle the rest**

```python
orderedLayout(degree)
```

**Hairball Buster plot**

```python
hairballLayout()
g.edges.visible = false
```

**Nested circles by group**

```python
circlePackLayout(dept)
```

**A box per group**

```python
groupInABoxLayout(dept)
```

**Layers in 3D-style planes**

```python
isometricLayout(dept)
```

**Two centers of gravity**

```python
forceAtlas2Layout(gravitySources=[v1, v73])
```

**Spread out part of a layout**

```python
rescaleLayout(dept == 'dept1', 1.5)
```

**Stars, rings and grids (structure-aware)**

```python
motifLayout(outline=true)
```

### Analysis

**Summary statistics**

```python
graphStats()
```

**Communities**

```python
louvainClusters()
colorize(louvain_class)
```

**Most central nodes**

```python
sortBy(pagerank)[-10:]
```

**Label the hubs**

```python
(betweenness > 1000).labelvisible = true
```

**Shortest path**

```python
shortestPath(v1, v14).color = red
```

**Distance heat map**

```python
heatMap(v1)
```

**Groups as charts**

```python
plotSizesPie(dept)
```

**Chord diagram of groups**

```python
plotChord(dept)
```

**Network as a chord diagram**

```python
dept >> color
chordLayout(dept)
```

**A drawing of each cluster**

```python
louvainClusters()
clusterGallery(relayout=true)
```

**A drawing of each group**

```python
groupBy(dept) >> gallery
```

**A matrix as a heatmap**

```python
compareClusters([louvain_class, infomap_class, dept]) >> heatmap
[[1, 2], [3, 4]] >> heatmap(palette="viridis")
```

**Pipe a result into a chart**

```python
groupBy(dept) >> barchart
degree > 3 >> scatterplot[degree, betweenness]
degree > 1 >> histogram[betweenness]
resolutionSweep(chart=false) >> linechart["resolution", "communities"]
```

**Just some columns of a table**

```python
resolutionSweep(chart=false) >> table["resolution", "communities"]
dept == 'dept1' >> table[degree, betweenness]
```

**Saved states as a film strip**

```python
saveState(1)
circleLayout()
saveState(2)
stateGallery()
```

**A stable layout for a sequence of states**

```python
layoutStates(stability=0.5)
layoutStates(layout=kkLayout)
layoutStates(weight=calls, similarity=true)
stateGallery()
```

**States from timestamps**

```python
makeSnapshots(year, step=1)
layoutStates()
stateGallery()
```

**States from ranges (spells)**

```python
makeSnapshots(step=1)
makeSnapshots(step=5, window=5, rule='all', prefix='w5_')
```

**Dynamic network from a spell table or waves**

```python
makeFromSpells('edge_spells.csv', 'vertex_spells.csv')
makeFromWaves(['w1', 'w2', 'w3'])
spellTable(filename='spells.csv')
```

**How long ties last (spells)**

```python
spellDurations('spells')
spellDurations('ties')
spellTable() >> table
plotSpells('both')
```

**Any measure over time**

```python
makeSnapshots(step=1)
statsOverTime(states=true, measures=[transitivity, 'edges + mutual'])
```

**How communities change over time**

```python
trackCommunities(louvain_class)
plotFlow(community_track)
```

**Communities in every state, smoothed**

```python
clusterStates()
trackCommunities(leiden_class)
plotFlow(community_track)
```

**Measure each state as it was**

```python
analyzeStates(pagerank)
plotTrajectory(v1, measure=pagerank)
```

**A node's degree across states**

```python
plotTrajectory(v1)
```

**Move the center of a radial layout**

```python
recenter(v1)
```

**Compare with a saved state**

```python
saveState('before')
frLayout()
sideBySide('before')
```

**Distribution chart**

```python
plotHistogram(pagerank)
```

**SQL over fields**

```python
sql('select dept, count(*) from nodes group by dept')
```

**Weak points**

```python
bridges().color = red
cutNodes().size = 30
```

**Who is near whom: a proximity graph**

```python
geoLayout()
proximityGraph("gabriel")
```

**Where flows go: Rihll and Wilson's model**

```python
interactionModel("retail", alpha=1.05, beta=0.1)
terminal >> color
W >> size(5, 40)
```

**Similar assemblages (Brainerd-Robinson)**

```python
makeFromSimilarity("counts.csv", threshold=0.65, method="brainerd-robinson")
```

**How much can a measure be trusted if data are missing**

```python
missingData(betweenness)
```

**Kinship: a genealogy as a P-graph, and its kinship core**

```python
makeFromGenealogy("people.csv", spouse="spouse")
```

**Read a file from the web**

```python
makeFromCSV(download("https://.../edges.csv"))
```

**Backbone**

```python
showOnly(spanningTree(maximum=True))
```

**Brokers**

```python
sortBy(constraint)[:5]
```

**Homophily**

```python
assortativity(dept)
mixingMatrix(dept)
```

**Compare partitions**

```python
louvainClusters()
compareClusters(louvain_class, dept)
```

**Compare several community methods**

```python
louvainClusters()
infomapClusters()
sbmClusters(count=None)
compareClusters([louvain_class, infomap_class, sbm_class], method='ami')
plotFlow([louvain_class, infomap_class, sbm_class])
```

**Which communities do two methods agree on?**

```python
matchClusters(louvain_class, infomap_class)
matchClusters(louvain_class, infomap_class, contingency=true)
```

**Nodes the methods dispute**

```python
clusterAgreement([louvain_class, infomap_class, sbm_class])
colorize(agreement)
```

**Consensus clustering**

```python
consensusClusters()
colorize(consensus_class)
```

**Communities with missing ties (EdgeBoost)**

```python
edgeBoostClusters()
edgeBoostClusters(method="infomap", link="jaccard")
```

**Communities by significance or surprise**

```python
significanceClusters()
surpriseClusters()
surpriseClusters(initial=leiden_class)
```

**Relational event model**

```python
relationalEvents(day)
relationalEvents(day, covariates=["team"])
relationalEvents("events.csv", controls=20)
```

**Relational events: relevent's terms, timing, diagnostics**

```python
fit = relationalEvents(day, stats=["CovInt(icr)", "PSAB-BA", "PSAB-BY", "RRecSnd", "NTDegRec"])
relationalEvents(day, stats=["intercept", "CovSnd(female)"], ordinal=False)
relationalEvents(day, nodes="all")
fit["ranks"]; fit["match"]; fit["bic"]
pShiftCount(day)
```

**Simulate relational events (in-silico experiments)**

```python
sim = simulateEvents(fit, seed=1)
simulateEvents(fit, coef={"PSAB-BA": 0})
simulateEvents(fit, prefix=firstHalf, until=50)
simulateEvents(["PSAB-BA", "RRecSnd"], coef=[2, 1], events=100)
```

**Social relations model (sender, receiver, relationship variance)**

```python
socialRelations()
socialRelations(edges=(relation == "advice"))
socialRelations(covariates=[level])
```

**Impute missing ties of non-respondents**

```python
imputeTies(missing=[a5, a12])
imputeTies(method="model", covariates=[office])
remove(imputed > 0)
```

**Network scale-up: hidden population size**

```python
scaleUp("survey.csv", known={"michael": 4800, "nurses": 9500}, hidden="injects_drugs", N=1000000, seed=1)
```

**Network kernel density**

```python
networkDensity("crashes.csv", 150) >> table
networkDensity(pts, 300, method="simple", kernel="triangle")
```

**Network K-function**

```python
networkK("crashes.csv", [50, 100, 200]) >> table
```

**Are the communities more than chance?**

```python
clusterSignificance()
```

**Communities at every scale**

```python
resolutionSweep()
louvainClusters(resolution=2)
```

**Number of groups by description length (SBM)**

```python
sbmClusters(count=None)
```

**Communities in sparse networks (non-backtracking)**

```python
nonBacktrackingClusters()
```

**Overlapping communities by SLPA**

```python
slpaClusters()
showOverlaps(slpa_classes)
compareClusters(slpa_classes, cpm_classes, method='onmi')
```

**Any networkx algorithm**

```python
import networkx as nx
setField(nx.community.greedy_modularity_communities(toNetworkX()), 'greedy')
colorize(greedy)
```

**Classic networks**

```python
makeSample('karate')
colorize(club)
```

**Leiden communities**

```python
leidenClusters()
colorize(leiden_class)
```

**Communities in directed graphs**

```python
infomapClusters()
colorize(infomap_class)
```

**Similar nodes**

```python
similarTo(v1).color = red
```

**Likely missing links**

```python
predictLinks(10)
```

**Find a pattern**

```python
findPattern([('a','b'), ('b','c'), ('c','a')])
```

**Large-graph layout**

```python
forceAtlasGLayout()
```

**Layered drawing (Graphviz)**

```python
dotLayout(rankdir='LR')
```

**Stress layout (Graphviz)**

```python
neatoLayout()
```

**Remove overlaps, keep shape**

```python
prismLayout()
```

**Labels inside nodes**

```python
g.nodes.labelvisible = true
fitNodesToLabels()
```

**Labels where there's room**

```python
g.nodes.labelvisible = true
g.nodes.labelpos = 'outside'
```

**Labels off the edges**

```python
g.nodes.labelpos = 'outside'
labelPlacement('particles')
```

**Polish label positions**

```python
optimizeLabels(2)
```

**Fade what isn't selected**

```python
selectionStyle(color=orange, width=3, dim=0.15)
```

**Fade the rest while pointing**

```python
hoverStyle(color=yellow, dim=0.15)
```

**Your own selection highlight**

```python
def look(sel, rest):
    sel.color = red
    rest.labelvisible = false
onSelect(look)
```

**Labels that stay readable when zooming**

```python
constantLabelSize()
```

**Pause the display on a big graph**

```python
pauseDisplay()
forceAtlas2Layout()
pauseDisplay(false)
```

**Fisheye lens (focus + context)**

```python
fisheyeLens(distortion=3, mode="polar")
```

**Excentric labeling lens**

```python
excentricLens(radius=80)
```

**Label size by a field**

```python
pagerank >> labelsize(0.8, 2)
```

**Edge labels**

```python
freq >> label
edgeLabelsAlong()
```

**Katz and prestige**

```python
highest(katz, 5)
highest(domain_prestige, 5)
```

**Bridging centrality**

```python
bridging >> color(yellow, red)
highest(bridging, 5)
```

**Weighted bridging**

```python
weightedBridging()
highest(wbridging, 5)
```

**Maximal cliques**

```python
cliques(4)
```

**Test link prediction**

```python
evaluateLinks('all')
```

**Coordinates from MDS**

```python
mds(2)
scatterLayout(mds1, mds2)
```

**Chinese Whispers communities**

```python
chineseWhispersClusters()
colorize(cw_class)
```

**Markov clustering (MCL)**

```python
mclClusters(inflation=2)
colorize(mcl_class)
```

**Clusters of nearby nodes**

```python
dbscanClusters()
colorize(dbscan_class)
```

**Dense complexes (MCODE)**

```python
mcodeClusters()
(mcode_class == 0).color = red
```

**Overlapping communities**

```python
cs = cliquePercolationClusters(3)
showOverlaps(cs)
```

**Compare the layers of a multiplex network**

```python
Edge.kind = ''
g.edges.kind = lambda e: 'inside' if e.node1.dept == e.node2.dept else 'across'
layerStats(kind)
colorize(participation)
```

**Edges inside groups vs bridges (curvature)**

```python
ricci >> color
colorize(forman)
```

**How sure is a centrality ranking?**

```python
centralityRange(betweenness)
colorize(betweenness_top)
```

**Which rankings does every centrality index agree on?**

```python
dominance()
rankIntervals()
colorize(dominates)
```

**Fold repeated edges into one**

```python
groupEdges()
groupEdges(by=directed, weight='max')
```

**Communities of edges**

```python
linkCommunities()
showOverlaps(link_classes)
```

**Communities as matrices (NodeTrix)**

```python
nodeTrix()
groupLinks('bundled')
expandAll()
```

**Overlapping communities by ego-splitting**

```python
egoSplitClusters()
showOverlaps(ego_classes)
```

**Pajek networks, projects, partitions and vectors**

```python
exportPajek('g.paj', partitions=[dept], vectors=[pagerank])
readPartition('groups.clu')
```

**Generalized blockmodel (core-periphery)**

```python
blockmodel(model=[['com','dnc'],['dnc','nul']], restarts=3)
```

**Cohesive subgroups (n-cliques, k-plexes, lambda sets)**

```python
nCliques(2)
nClans(2)
kPlexes(2, smallest=4)
lambdaSets(3)
```

**Simmelian ties and local bridges**

```python
simmelianTies().color = red
localBridges(4).width = 4
```

**Directed structure (Krackhardt hierarchy)**

```python
krackhardt()
transitivity(directed=true)
cyclicity()
reciprocity(method='dyad')
```

**Same people, same places in another graph**

```python
copyLayout('friends')
copyColors('friends')
```

**Dyad census and sna's reciprocity (grecip)**

```python
dyadCensus()
reciprocity('dyadic')
reciprocity('edgewise.lrr')
```

**Factions and crowds (UCINET, Moody)**

```python
factions(4)
crowds()
compareClusters(crowd, faction)
```

**Positions: CONCOR, REGE, hierarchical clustering**

```python
concor(splits=2)
hierarchicalClusters('rege', 'average', 3)
showDendrogram()
showMatrix(order='dendrogram')
```

**Line graph, transitive closure**

```python
lineGraph()
use('main')
transitiveClosure()
```

**Ties over time: sliding windows, tie change**

```python
w = slidingWindow(year, 5)
showOnly(w[0])
tieChange(1999, 2000)
```

**Local community around seed nodes**

```python
localCommunity(v73)
```

**Motif census (vs. random rewiring)**

```python
motifCensus(size=4)
```

**Graphlet orbits and signatures**

```python
graphletOrbits()
graphletSimilar(v1, count=5)
graphletAgreement("main")
```

**Triangles and paths by node type**

```python
typedMotifs(dept, panel=true)
```

**How many cliques of each size**

```python
cliqueCensus(perNode=true)
```

**Butterflies and bitriangles (two-mode)**

```python
butterflies(kind)
bitriangles(kind)
```

**Summarize as cliques, stars, chains, cores (VoG)**

```python
structures(panel=true)
```

**Group by a field and by links (k-SNAP)**

```python
snapGroups(dept, k=30)
collapseBy(snap_class)
```

**Supernodes, superedges, corrections**

```python
s = supergraph()
s['supernodes']
collapseBy(supernode, smallest=2)
```

**Key players (reach, fragment, closeness, intercentrality)**

```python
keyPlayers(5, goal='fragment')
keyPlayers(3, goal='intercentrality')
```

**Network formation: pairwise stability**

```python
pairwiseStability(delta=0.6, cost=0.1)
pairwiseStability(steps=200)
```

**Network formation: one-sided links (Nash networks)**

```python
oneSidedLinks(steps=0)
oneSidedLinks('one-way', cost=0.5, steps=500)
```

**Myerson value: fair shares of the network**

```python
myersonValue()
colorize(myerson)
```

**Local public goods: who invests, who free-rides**

```python
publicGoodsEquilibrium()
publicGoodsEquilibrium('dynamics', delta=0.5)
```

**Diffusion centrality**

```python
diffusionCentrality()
diffusionCentrality(p=0.2, T=3)
```

**RolX roles: soft, explained structural roles**

```python
r = rolxRoles()
r.explain
colorize(rolx)
```

**Forest fire model**

```python
makeForestFire(500)
```

**Sample a large graph**

```python
sampleGraph(100, method='forestfire')
```

**Infer a network from cascades**

```python
inferNetwork(cs, model='netinf')
```

**How did the network grow?**

```python
statsOverTime(year)
```

**Hop plot and effective diameter**

```python
hopPlot()
effectiveDiameter(0.9)
```

**Temporal motifs**

```python
temporalMotifs(time, 3600)
```

**Time-respecting paths and reach**

```python
temporalReach(v1, time, end='1d', maxWait='6h')
temporalPath(v1, v2, time, kind='fastest')
temporalCentrality(time)
```

**Paths over spells (tsna)**

```python
temporalReach(v1, stepTime=1)
temporalReach(v1, backward=true)
plotTransmission()
temporalCentrality()
```

**Adoption thresholds and diffusion curves**

```python
adoptionCurve(adopted)
adoptionThresholds(adopted)
adoptionInfluence(adopted, window=3)
```

**Track communities over time**

```python
trackCommunities(louvain_class)
```

**Fit a Kronecker graph**

```python
kf = kronFit()
print(kf)
```

**Generate a Kronecker graph**

```python
makeKronecker([[0.9, 0.5], [0.5, 0.1]], 10)
```

**Fit a Multiplicative Attribute Graph**

```python
mf = magFit(attributes=4)
print(mf)
```

**Generate a MAG graph**

```python
makeMAG(500, [0.5, 0.3], [[[0.9, 0.4], [0.4, 0.1]], [[0.8, 0.2], [0.2, 0.8]]])
colorize(mag1)
```

**R-MAT recursive matrix graph**

```python
makeRMat(1024, 5000)
```

**Geometric preferential attachment**

```python
makeGeoPrefAttach(1000, 2, 0.08)
```

**Random two-mode (bipartite) graph**

```python
makeRandomBipartite(30, 15, 80)
project(kind, 1)
```

**Hierarchical network (Ravasz-Barabasi)**

```python
makeHierarchical(3)
plotScatter(degree, clustering)
```

**Random regular graph**

```python
makeRandomRegular(100, 4)
```

**Random graph with a given dyad census (U|MAN)**

```python
makeUMAN(30, 0.1, 0.2, 0.7)
dyadCensus()
```

**Groups sharing the same items (fraud rings)**

```python
sharedItemGroups(kind, 'person', ['phone', 'address'])
colorize(shared_group)
```

**Signed triads: balance and status**

```python
signedTriads()
signedTriads(test='status')
```

**Motif clusters (higher-order spectral)**

```python
motifClusters('triangle', count=4)
colorize(motif_class)
```

**Network community profile (NCP plot)**

```python
ncpPlot(seeds=50)
```

**Cascades from an event log**

```python
c = cascadesFromEvents(infected_at, 1)
inferNetwork(c.times)
```

**Fit an SIR/SEIR epidemic curve**

```python
fitEpidemic(onset, model='SIR')
```

**Overlapping communities with strengths (BigCLAM)**

```python
bigclamClusters(count=12)
showOverlaps(bigclam_classes)
```

**Communities from links and attributes (CESNA)**

```python
cesnaClusters([dept, jobfun], count=12)
showOverlaps(cesna_classes)
```

**Senders and receivers in directed communities (CoDA)**

```python
codaClusters(count=12)
showOverlaps(coda_classes)
```

**Brokerage roles (Gould-Fernandez)**

```python
brokerage(dept)
```

**Centralization of the whole graph**

```python
centralization(degree)
centralization(betweenness)
```

**Reach, k-betweenness and power centrality**

```python
reachCentrality(2)
kBetweenness(2)
powerCentrality(-0.1)
```

**Betweenness on a big graph, estimated**

```python
approxBetweenness(500)
highest(approx_betweenness, 10)
```

**Information, efficiency and hierarchy**

```python
highest(information, 5)
highest(burt_hierarchy, 5)
```

**sna centralities: Gil-Schmidt, prestige, flow, load**

```python
gilSchmidt()
prestige('eigenvector')
flowBetweenness()
loadCentrality()
structureStatistics()
```

**Several informants' reports: consensus and accuracy**

```python
consensus(reporter, 'central.graph')
bbnam(reporter, model='actor')
```

**sna's gtrans transitivity measures**

```python
transitivity(measure='strong')
transitivity(measure='rank')
```

**Group centrality of a set of nodes**

```python
groupCentrality(dept == 'dept0')
```

**Ego-network composition**

```python
egoStats(dept)
egoStats(dept, write=true)
```

**Reconstruct a network from its dynamics**

```python
runs = [degroot(seed=k, show=false) for k in range(5)]
saveRuns(runs, 'runs.csv')
makeFromTimeSeries('runs.csv', day='run', beep='step', method='lasso')
```

**Thresholded correlated edge weights (ThredgeCorr)**

```python
makeThredgeCorr(250, covariance=0.25, degree=10)
```

**Voter model: opinions until consensus**

```python
h = voter(4)
voter(4, sync=false, unfriend=true)
```

**Simulate any node-state dynamics**

```python
simulateStates(start, rule, steps=50)
```

**Opinion influence (Friedkin-Johnsen)**

```python
opinionInfluence(degree, 0.8)
```

**Change detection over time (CUSUM)**

```python
changePoints([5, 6, 5, 5, 6, 5, 9, 9, 10])
```

**Correspondence analysis of a two-mode network**

```python
makeSample('davis')
correspondenceAnalysis(bipartite, layout=true)
```

**Closeness within k steps**

```python
kCloseness(2)
```

**Immediate impact of removing nodes**

```python
immediateImpact(highest(betweenness, 3))
immediateImpact(3, trials=20)
```

**Power law, lognormal or exponential?**

```python
fitDistribution(degree)
```

**Compare two distributions (KS test)**

```python
ksTest(degree, dept == 'dept1', nodes=dept == 'dept0')
```

**ORA measures: radiality, vitality, spanners**

```python
highest(radiality, 5)
modularityVitality(dept)
boundarySpanners(dept)
superFriends()
oraStats()
```

**ORA meta-network: agents, tasks, knowledge, resources**

```python
makeSample('org')
metaNetwork()
metaStyle()
metaLayout()
M, agents, tasks = metaMatrix('agent', 'task')
composeNetworks('agent', 'task', 'knowledge')
```

**ORA organization design: congruence, workload, key entities**

```python
makeSample('org')
congruence()
workload()
exclusivity()
taskCompletion()
situationAwareness()
potentialErrors()
keyEntities(3)
```

**Add a two-mode table to a meta-network**

```python
addTwoMode('skills.csv', 'person', 'skill', classes=('agent', 'knowledge'))
```

**Time-series psychological networks (graphicalVAR, mlVAR)**

```python
makeFromTimeSeries('diary.csv', day='day', beep='beep')
makeFromTimeSeries('esm.csv', id='id', day='day', beep='beep', method='mlVAR')
use('contemporaneous')
```

**Meeting strangers and friends of friends (hybrid growth)**

```python
makeHybridGrowth(2000, m=4, randomShare=0.3)
fitHybridGrowth()
```

**Decentralised search (greedy routing)**

```python
makeKleinbergRandom(30, 2)
greedyRoute()
greedyRoute(nd0, nd899).color = red
```

**Financial contagion (cascades of defaults)**

```python
financialContagion('egj', value=gdp, shock={greece: 303}, integration=0.33, threshold=0.93)
financialContagion('eisenberg-noe', value=cash, shock=[bank1])
financialContagion('debtrank', value=equity, shock=[bank1])
```

**Psychological network (partial correlations)**

```python
makeFromPartialCorrelations('survey.csv', correlation='auto')
networkStability()
nodePredictability()
differenceTest()
netSimulator()
```

**Place nodes in a latent social space (latent space model)**

```python
r = latentSpace(groups=2)
r['top']                                  # likeliest missing ties
```

**Bridge centrality between groups**

```python
bridgeCentrality(dept)
```

**Gene co-expression modules (WGCNA)**

```python
makeFromCoexpression('expression.csv')
eigengenes()
```

**E-I index**

```python
eiIndex(dept)
```

**Segregation indices (Freeman, Coleman, spectral)**

```python
segregationIndex(dept)
```

**Seeds that spread furthest (influence maximization)**

```python
seeds = influenceMax(5, beta=0.1)
seeds >> table(influence, degree)
```

**Is the network unusual? (CUG test)**

```python
cugTest('transitivity')
cugTest('eiIndex', field=dept)
```

**Co-citation and bibliographic coupling**

```python
cocitation()
bibliographicCoupling(method='salton')
```

**Animal associations (half-weight index)**

```python
makeFromTwoMode('sightings.csv', 'sighting', 'animal')
project(kind, 'animal', method='hwi', backbone='fdsm')
```

**Islands in a weighted network**

```python
islands(weight, smallest=3, largest=30)
```

**Pathfinder backbone**

```python
showOnly(pathfinder(weight))
```

**Weighted or directed cores**

```python
generalizedCore('sum', weight=weight)
```

**Summarize a text (TextRank, LexRank)**

```python
makeFromSentences('article.txt')
for n in sorted(highest(pagerank, 5), key=lambda n: n.position): print(n.text)
```

**Classify nodes from a few known labels**

```python
classifyNodes(side, method='diffusion')
classificationScores(club, side_diffusion)
```

**Spread labels from a few seed nodes**

```python
harmonicScores(good, bad)
colorize(hscore)
```

**Keep small components close to the rest**

```python
pullComponents(False)  # off; pullComponents() turns it back on
```

**Random-walk distance from a node**

```python
walkDistance(v1)
colorize(commute)
```

**Is it planar, a tree, a DAG...? (graph tests)**

```python
graphTests()
isPlanar()
```

**Strahler numbers (how branched)**

```python
strahler()
colorize(strahler_number)
```

**Levels of a DAG**

```python
dagLevel()
colorize(dag_level)
```

**Second-order centrality (random-walk return times)**

```python
secondOrderCentrality()
colorize(second_order)
```

**Edge strength and strength clusters**

```python
edgeStrength()
strengthClusters()
```

**Split a field at its histogram valleys**

```python
convolutionClusters(degree)
```

**Co-author network from a BibTeX file**

```python
makeFromBibTeX('refs.bib')
```

**Read a TGF or bare adjacency-matrix file**

```python
makeFromTGF('graph.tgf')
makeFromMatrix('matrix.txt')
```

**A folder as a tree**

```python
makeFromFolder('.')
```

**Generate trees and planar graphs**

```python
makeCompleteTree(3, 2)
makeRandomTree(50)
makeRandomPlanar(50)
```

**Parallel coordinates of node fields**

```python
plotParallel(degree, pagerank, betweenness)
```

**Scatter-plot matrix of node fields**

```python
plotScatterMatrix(degree, pagerank, betweenness)
```

**Everyone within a few steps**

```python
v1.neighbors(hops=3)
(dept == 'dept4').neighbors(via=freq > 100)
```

**Find a pattern (Cypher-style MATCH)**

```python
m = match('(a)-[r]-(b)-(c)', a=dept == 'dept4', c=dept == 'dept9')
m.a.color = red
match('(a)-(b)-(c)', without='(a)-(c)')
```

**Count a pattern for every node**

```python
countPattern('(n)-(m)', m=dept == 'dept9', name='dept9_ties')
```

**All paths between nodes or groups**

```python
paths(v1, v40).color = red
paths(v1, dept == 'dept9', length=(2, 4), avoid=dept == 'dept1')
paths(v1, v40, k=3)
```

**Name a group's shape (hull label)**

```python
dept >> hull(label=true)
h = encircle(dept == 'dept3', label='Dept 3', labelshape='pill')
```

**Is it two-mode? Split it into its sides**

```python
isBipartite()
twoColor()
bipartivity()
bipartize(edges=true)
```

**Two-mode network: indices, modules, backbone**

```python
twoModeStats(kind)
twoModeClusters(kind)
nestedness(kind, method='temperature', nulls=100)
project(kind, 'woman', backbone='hypergeometric')
```

**Rank both sides of a two-mode network**

```python
biRank(kind)
biRank(kind, query=v1)
```

**Nodes with similar neighbours (SimRank)**

```python
simRank(v1)
simRank()
```

**QAP: correlate and regress relations**

```python
qapCorrelation(freq, (dept, 'same'))
qapRegression('edges', [freq, (dept, 'same')])
qapRegression('edges', [(dept, 'same')], logistic=true)
```

**Is the pattern more than chance? (permutation tests)**

```python
permutationTest('eiIndex', dept)
nodeAnova(degree, dept)
autocorrelation(degree)
joinCounts(dept)
blockDensity(dept)
```

**A yes/no outcome from node measures (logistic)**

```python
nodeRegression(fought, [female, grade, degree], logistic=true)
```

**Does a node follow its neighbours? (network autocorrelation model)**

```python
networkRegression(seniority, [age])
networkRegression(seniority, [age], model='error')
networkRegression(seniority, [age], model='both', errors='clubs')
```

**Bicliques, power graphs, matchings, driver nodes**

```python
maxBiclique(kind, by='edges')
powerGraph()
stableMatching(kind)
driverNodes()
```

**UpSet plot: combinations of sets**

```python
Node.fruit = []
v1.fruit = ['plum', 'apple']
v2.fruit = ['apple']
plotUpset(fruit, degree > 5)
```

**Remove overlaps but keep the shape (FORBID)**

```python
forbidLayout()
```

**Treemap of a tree**

```python
treemapLayout(size=totaldegree)
```

**Bubble tree**

```python
bubbleTreeLayout()
```

**Fast layout for a big graph (PivotMDS)**

```python
pivotMDSLayout()
```

**Tutte (barycentric) drawing**

```python
tutteLayout()
```

**Line up or space out the selected nodes**

```python
alignNodes('left')
distributeNodes('x')
```

**Pack components tightly (polyomino)**

```python
polyominoLayout()
```

**Signed network: k balanced groups**

```python
signedClusters(3)
```

**How balanced is a signed network**

```python
balanceScore()
balanceScore('walk')
balanceScore('frustration')
```

**Signed degree, eigenvector and PN index**

```python
signedDegree(write=true)
signedEigenvector() >> color
pnIndex() >> size
```

**Signed blockmodel with your own blocks**

```python
signedBlockmodel([[1, -1], [-1, 1]])
```

**Is a signed network more balanced than chance**

```python
balanceScore(trials=100)
balanceScore(trials=100, null='rewire')
```

**Signed clustering, Katz and status**

```python
signedClustering() >> color
katzCentrality(weight=sign)
statusConsistency()
```

**Predict the signs of ties**

```python
predictSigns() >> color
```

**Signed groups without a count; SPONGE**

```python
correlationClusters()
spongeClusters(3)
```

**Entropies of categorical variables**

```python
entropies([dept, jobfun], measure='joint')
d = dyadVariables([dept], ties=true)
divergenceTest('tie', 'dept', data=d)
```

**Combine two graphs**

```python
combineGraphs('other', 'union')
```

**Reverse or merge edge directions**

```python
reverseEdges()
toUndirected('sum')
```

**Load a statnet example dataset (R's data())**

```python
loadStatnetData('faux.mesa.high')
ergm('edges + nodematch(Grade)')
```

**Fit an ERGM (is it homophily?)**

```python
f = ergm('edges + nodematch(dept) + gwesp(0.5)')
ergmGOF(f)
```

**ERGM: homophily per group, a pairwise covariate**

```python
ergm('edges + mutual + nodematch(grade, diff=true) + edgecov(clubs)')
```

**ERGM: degrees, shared partners, triads, two-mode**

```python
ergm('edges + gwesp(0.5, type="OSP") + idegree([0, 1]) + nodemix(dept)')
ergm('edges + b1factor(kind) + gwb2degree(0.5)', bipartite=kind)
```

**ERGM: constraints, offsets, missing ties**

```python
ergm('edges + gwesp(0.5)', constraints='degrees')
ergm('offset(edges) + triangle', offsetCoef=[-1.5])
ergm('edges + nodematch(dept)', missing=unobserved)
```

**ERGM: estimate the gwesp decay, check the MCMC**

```python
f = ergm('edges + gwesp(fixed=false)', init='CD', verbose=true)
ergmDiagnostics(f)
```

**ERGM for counts (valued ties)**

```python
f = ergm('sum + nonzero + nodematch(club) + transitiveweights', response='weight', reference='Poisson')
ergmGOF(f)
simulateERGM('sum + nonzero', coef=[0.3, -1], response='weight', count=1000, monitor='transitiveweights')
```

**ERGM formulas as code: keep, change, count**

```python
m = model(edges + nodematch(dept))
f = ergm(m + gwesp(0.5))
ergm(f.model - gwesp(0.5) + triangle)
ergmStats(edges + triangle + kstar(2))
```

**ERGM operators: filters, subgraphs, interactions**

```python
ergmStats(F(edges, absdiff(grade) < 1) + S(edges + mutual, group == 'Turks'))
ergm(edges + mutual + Symmetrize(absdiff(grade), 'strong') + nodefactor(grade):nodefactor(sex))
```

**Model ties forming and lasting (TERGM)**

```python
f = tergm(Form(edges + nodematch(dept)) + Persist(edges), states=['t1', 't2', 't3'])
ergmGOF(f)
```

**Simulate a TERGM forward**

```python
simulateTERGM(f, steps=100, monitor=edges + mutual)
simulateTERGM(Form(edges) + Persist(edges), coef=[-2.5, 0.7], steps=100, ranges=true)
spellDurations('spells')
```

**Run an ERGM in continuous time (ergmgp)**

```python
simulateEGP(edges + esp(0), coef=[-2, 0.5], time=100, checkpoints=10, ranges=true)
simulateEGP(Form(edges + nodematch(x)) + Persist(edges), coef=[-3, 1, 2], time=50)
simulateEGP(fit, duration=10, time=120, runs=25, save=false)
egpHazard(edges + esp(0), coef=[-1.5, 0.3]) >> table
```

**Fit a TERGM to one network (EGMME)**

```python
f = tergm(Form(edges + gwesp(0.5)) + Persist(offset(edges)), estimate='EGMME', targets=edges + gwesp(0.5), offsetCoef=[2.2])
simulateTERGM(f, steps=100, monitor=edges)
```

**Your own ERGM term (ergm.userterms)**

```python
registerTerm('mindegree', lambda A, k: (A.sum(1) >= k).sum())
ergm(edges + mindegree(2))
```

**ERGM from ego data (ergm.ego)**

```python
e = egoSample(100, seed=1)
egoMixing(e, 'race', rowprob=true)
f = ergmEgo(e, edges + degree(0) + nodematch(race), popsize=1000)
ergmGOF(f)
simulateERGM(f, count=5, popsize=2000)
```

**Results as a table; comparing models**

```python
m1 = ergm(edges)
m2 = ergm(edges + triangle)
m2 >> table
compareModels([m1, m2], names=['edges', '+ triangle'])
```

**Bayesian ERGM (Bergm)**

```python
f = bergm(edges + kstar(2), iterations=2000)
ergmDiagnostics(f)
ergmGOF(f)
```

**Panel networks by bootstrapped pseudolikelihood (btergm)**

```python
f = btergm(edges + mutual + memory(type='stability') + delrecip + timecov, states=['w1', 'w2', 'w3'], R=500)
ergmGOF(f)
```

**Latent space clusters and random effects (latentnet)**

```python
f = ergmm(euclidean(d=2, G=3) + rreceiver)
pieChart([latent_p0, latent_p1, latent_p2])
ergmDiagnostics(f)
ergmGOF(f, chart=true)
f.mkl
```

**Panel networks: friends over waves (SAOM, RSiena)**

```python
s = saom(outdegree + recip + transTrip + cycle3 + simX(smoke), waves=['w1', 'w2', 'w3'])
saom(s.model + inPopSqrt, waves=['w1', 'w2', 'w3'])
saom(outdegree + recip + transTrip + egoX(drink) + altX(drink) + simX(drink) + Behaviour(drink, linear + quad + avSim), waves=['w1', 'w2', 'w3'])
simulateSAOM(s)
saomPath(s, period=1) >> table
saom(outdegree + recip + transTrip, waves=['w1', 'w2', 'w3'], method='ml')
saom(outdegree + recip + simX(drink) + Behaviour(drink, linear + quad + avSim), waves=['w1', 'w2', 'w3'], method='ml')
saom(outdegree + recip + transTrip, waves=['w1', 'w2', 'w3'], method='bayes')
saom(outdegree + recip + egoX(mood) + Behaviour(mood, avAlt, continuous=true), waves=['w1', 'w2', 'w3'])
```

**SAOM: test effects and check the fit**

```python
s = saom(outdegree + recip + transTrip + test(cycle3), waves=['w1', 'w2', 'w3'])
saomTest(s)
saomTest(s, recip + transTrip)
saomTest(s, time=true)
saomGOF(s, chart=true)
```

**SAOM: several groups, meta-analysis, two networks, two-mode networks**

```python
saom(outdegree + recip + transTrip + egoX(age), waves=['w1', 'w2', 'w3'], group=classroom)
saom(outdegree + recip, waves=[['a1', 'a2'], ['b1', 'b2', 'b3']])
saomMeta([fa, fb, fc])
saom(outdegree + recip + crprod + Network(advice, outdegree + recip + crprod + to), waves=['w1', 'w2', 'w3'])
saom(outdegree + cycle4 + inPopSqrt + altX(members), waves=['w1', 'w2', 'w3'], bipartite=kind)
saom(outdegree + cycle4 + egoX(z) + Behaviour(z, linear + quad + outdeg), waves=['w1', 'w2', 'w3'], bipartite=kind)
saomGOF(s2, network=advice)
saomPath(sg, group='b')
simulateSAOM(sg)
saom(outdegree + recip, waves=[['a1', 'a2'], ['b1', 'b2'], ['c1', 'c2']], method='bayes', random=['recip'])
```

**SAOM: real panels (missing answers, joiners and leavers, fixed ties, rate effects)**

```python
saom(outdegree + recip + transTrip, waves=['w1', 'w2', 'w3'], missing=[None, ['Ann', 'Bob'], None])
saom(outdegree + recip, waves=['w1', 'w2', 'w3'], structural=M)        # M: 10 can't exist, 11 can't end
saom(outdegree + recip + rate(outRate) + rate(egoX(age)), waves=['w1', 'w2', 'w3'])
saom(outdegree + Network(advice, outdegree + rate(inRate)), waves=['w1', 'w2', 'w3'], missing=[None, ['Ann'], None])
saom(outdegree + recip, waves=['w1', 'w2', 'w3'], group=classroom, missing=[[None, ['Ann'], None], None])
```

**Box plots and density curves**

```python
t = simulateEGP(edges + triangle, coef=[-2, 0.1], events=150, checkpoints=25, runs=25, save=false)
plotBox(t, ['edges', 'triangle'], by='events')
plotDensity(t, 'edges')
```

**ERGM GOF plot (statnet's plot(gof))**

```python
ergmGOF(f, chart=true)
```

**ERGM: transitive ties, mixing cells, degree by group**

```python
ergm('edges + mutual + transitiveties + cyclicalties')
ergmStats('mm(grade, levels2=true) + degree([0, 1], by=sex) + absdiff(age, pow=2)')
ergm('edges + nodefactor(race, levels=-LARGEST)')
```

**ERGM for several layers of ties (ergm.multi)**

```python
f = ergm('L(edges, advice) + L(edges, friends) + L(mutual, advice & friends) + CMBL()', layers=relation)
ergmStats('mutualL([advice, friends]) + twostarL([advice, friends], "out")', layers=relation)
ergmGOF(f)
```

**ERGM for several networks at once (ergm.multi)**

```python
f = ergm('N(edges + mutual, ~log(n)) + N(nodematch(sponsorship))', networks=network)
ergmGOF(f, GOF=triangle)
```

**Draw many networks from an ERGM**

```python
simulateERGM(f, count=100)
simulateERGM(f, count=100, constraints='edges')
```

**Nodes that play the same role**

```python
roleClusters(4)
colorize(role_class)
similarTo(v1, method='role')
```

**How alike are two graphs?**

```python
compareGraphs()
```

**Bundle edges**

```python
bundleEdges()
```

**Route edges around nodes**

```python
routeEdges()
routeEdges('ortho')
```

**Force-directed edge bundling**

```python
bundleEdges(method='fdeb')
```

### Filtering and selection

**Show only a core**

```python
showOnly(kCore(3))
```

**Ego network**

```python
showOnly(egoNetwork(v1, 2))
```

**Largest component**

```python
showOnly(giantComponent())
```

**Edges inside communities**

```python
showOnly(intraEdges(louvain_class))
```

**Show everything again**

```python
showAll()
```

**The k-brace core**

```python
showOnly(kBrace(2))
```

**Keep nodes listed in a file**

```python
showOnly(readNames('keep.txt'))
```

**Select from code**

```python
select(dept == 'dept2')
```

**Act on the selection**

```python
sel.color = orange
center(sel)
```

**Table of a set**

```python
table(dept == 'dept3')
```

### Files and sessions

**Load Gephi's format**

```python
makeFromGEXF('graph.gexf')
```

**Load spreadsheets**

```python
makeFromCSV('edges.csv', 'nodes.csv')
```

**Export for Gephi**

```python
exportGEXF('graph.gexf')
```

**Save a session**

```python
saveSession('work.guess')
```

**Save or open a project (.zip)**

```python
exportProject("study.zip")
exportProject("study.zip", files=["edges.csv", "helpers.gy"])
openProject("study.zip")
```

**Save what you ran**

```python
saveHistory('work.py')
```

**Snapshot and morph**

```python
saveState('before')
circleLayout()
morph('before', 2000)
```

**A picture of the network in the console**

```python
snapshot()
snapshot('before')
```

**A note in the console**

```python
%md
## Degree
The **hubs** are in red.
```

**Random graph**

```python
makeBarabasiAlbertRandom(5, 2, 300)
```

**Small-world graph**

```python
makeWattsStrogatz(100, 4, 0.1)
```

**Open an Excel workbook**

```python
makeFromExcel('network.xlsx')
```

**Open any network file**

```python
makeFromFile('network.xml')
```

**Choose the edge columns**

```python
makeFromCSV('ppi.tsv', source='gene_a', target='gene_b', interaction='type')
```

**Read SAS transport files (.xpt)**

```python
makeFromFile('edges.xpt')
makeFromCSV('nodes.xpt', id='row')
```

**Open a Cytoscape SIF file**

```python
makeFromSIF('network.sif')
colorize(interaction)
```

**Open Cytoscape.js JSON**

```python
makeFromCYJS('network.cyjs')
```

**Export for Cytoscape**

```python
exportCYJS('graph.cyjs')
```

**Open a CX or CX2 network**

```python
makeFromCX('network.cx2')
```

**Open XGMML**

```python
makeFromXGMML('network.xgmml')
```

**Networks from a Cytoscape session**

```python
makeFromCYS('analysis.cys', 'all')
```

**Interactions from IntAct (MITAB)**

```python
makeFromMITAB('intact.txt')
```

**PSI-MI XML interactions**

```python
makeFromPSIMI('interactions.xml')
```

**A systems biology model (SBML)**

```python
makeFromSBML('model.xml')
```

**A Reactome pathway (BioPAX)**

```python
makeFromBioPAX('pathway.owl')
```

**A KEGG map**

```python
makeFromKGML('hsa04115.xml')
```

**A WikiPathways pathway**

```python
makeFromGPML('WP707.gpml')
```

**Co-authors from a list column**

```python
makeFromCooccurrence('papers.csv', 'authors', ';')
```

**Open RDF / Turtle**

```python
makeFromRDF('foaf.ttl')
```

**A Bluesky follow network**

```python
makeFromBluesky('bsky.app', limit=50)
```

**A Bluesky ego network (an account and the ties among its contacts)**

```python
makeFromBluesky('bsky.app', depth=1.5, limit=50, mode='both')
```

**Change a field's type**

```python
castField(year, INTEGER)
```

**An interactive web page**

```python
exportHTML('graph.html')
```

**Export for sigma.js**

```python
exportJSON('graph.json')
```

**Export to Google Earth**

```python
exportKML('graph.kml')
```

**Export shapefiles for GIS**

```python
exportSHP('graph.zip')
```

**Follow a live stream**

```python
streamFrom('http://localhost:8080/workspace1?operation=getGraph')
```

**Let an AI assistant help**

```python
connectAssistant()
```

### Interface building

**A slider that filters**

```python
s = Slider(freq.min, freq.max, label='min freq')
def update(v):
    (freq < v).visible = false
    (freq >= v).visible = true
s.onChange = update
ui.dock(Panel('Filter', s))
```

**React to clicks**

```python
graphevents.clickNode = lambda n: center([n] + n.getNeighbors())
```

**Record a movie**

```python
startMovie(30, 'run.webm')
gemLayout()
stopMovie()
startMovie(10, 'run.gif')
```

**Save an image per step, as one zip**

```python
startImages('steps.zip')
for k in [1, 2, 3]:
    (degree >= k).color = red
    exportPNG('step_%d.png' % k)
stopImages()
```

**Arrange the window like an app**

```python
ui.layout(left=Tabs(Tab('About', Markdown('### My app')), Tab('Style', View('style'))), bottom=View('table'))
```

**A live label**

```python
ui.statusbar(Label(lambda: f'{len(sel)} selected'))
```

**Your own menu**

```python
ui.menubar(Menu('Tools', MenuItem('Communities', run='louvainClusters()'), Action('table')), keep=['Help'])
```

## Fields

Built-in node fields:

| field | type | default |
|---|---|---|
| `name` | VARCHAR | None (read-only) |
| `x` | DOUBLE | 500.0 |
| `y` | DOUBLE | 500.0 |
| `visible` | BOOLEAN | True |
| `color` | VARCHAR | 'cornflowerblue' |
| `strokecolor` | VARCHAR | None |
| `strokewidth` | DOUBLE | 0.0 |
| `labelcolor` | VARCHAR | None |
| `fixed` | BOOLEAN | False |
| `style` | INTEGER | 2 |
| `width` | DOUBLE | 10.0 |
| `height` | DOUBLE | 10.0 |
| `label` | VARCHAR | None |
| `image` | VARCHAR | None |
| `labelvisible` | BOOLEAN | False |
| `labelpos` | VARCHAR | 'right' |
| `labelsize` | DOUBLE | 1.0 |
| `labelrotation` | DOUBLE | 0.0 |
| `labelzoom` | DOUBLE | 0.0 |
| `minzoom` | DOUBLE | 0.0 |
| `maxzoom` | DOUBLE | 0.0 |
| `indegree` | INTEGER | 0 (read-only) |
| `outdegree` | INTEGER | 0 (read-only) |
| `totaldegree` | INTEGER | 0 (read-only) |
| `degree` | INTEGER | 0 (read-only) |

Built-in edge fields:

| field | type | default |
|---|---|---|
| `node1` | VARCHAR | None (read-only) |
| `node2` | VARCHAR | None (read-only) |
| `directed` | BOOLEAN | False (read-only) |
| `source` | VARCHAR | None (read-only) |
| `destination` | VARCHAR | None (read-only) |
| `color` | VARCHAR | 'dandelion' |
| `labelcolor` | VARCHAR | None |
| `visible` | BOOLEAN | True |
| `width` | DOUBLE | 2.0 |
| `weight` | DOUBLE | 1.0 |
| `label` | VARCHAR | None |
| `labelvisible` | BOOLEAN | False |
| `labelsize` | DOUBLE | 1.0 |
| `linestyle` | VARCHAR | 'solid' |
| `arrowhead` | VARCHAR | 'triangle' |
| `arc` | DOUBLE | 0.0 |
| `edgemark` | VARCHAR | 'none' |
| `markat` | DOUBLE | 0.5 |
| `marksize` | DOUBLE | 1.0 |
| `markcolor` | VARCHAR | None |
| `labelzoom` | DOUBLE | 0.0 |
| `minzoom` | DOUBLE | 0.0 |
| `maxzoom` | DOUBLE | 0.0 |

Computed node fields (calculated the first time they are used, by name or
as `n.<field>`; `recompute()` after editing the graph): `pagerank`, `hub`, `authority`, `eigenvector`, `wpagerank`, `whub`, `wauthority`, `weigenvector`, `closeness`, `harmonic`, `incloseness`, `outcloseness`, `eccentricity`, `clustering`, `triangles`, `coreness`, `strength`, `instrength`, `outstrength`, `wbetweenness`, `wcloseness`, `stress`, `subgraph_centrality`, `laplacian_centrality`, `component`, `strongcomponent`, `betweenness`, `degrank`, `hits`, `rwbetweenness`, `knn`; edge field `betweenness`.

## Gython syntax

Gython is Python 3 plus these graph operators (see the CHI 2006 paper):

| expression | meaning |
|---|---|
| `freq > 10` | elements whose field matches (`==`, `!=`, `<`, `>`, `<=`, `>=`, `like`) |
| `(freq > 10).color = blue` | setting a field on a set sets it on every element |
| `a & b`, `a \| b` | intersection / union of element sets |
| `a -> b`, `a <- b` | directed edges from a to b / from b to a |
| `a <-> b`, `a - b` | undirected edges between a and b |
| `a ? b` | any edges between a and b |
| `s.difference(t)` | set difference |
| `bob[1999].color` | a value in a saved state |
| `Node rcontains 5` | range queries (`rcontains`, `roverlaps`, `rcontained`) |
| `g.nodes`, `g.edges` | all nodes / edges |
| `sel` | the current display selection |
