# Gython API reference

Generated from the docstrings by `py/tools/gen_api_docs.py`; do not edit by hand.
In the console, `help(name)` shows the same text, and hovering a command name
in an executed cell shows it as a tooltip.

Commands can be called without parentheses when they take no arguments
(`gemLayout` is `gemLayout()`). Colors are names (`red`), `"r,g,b[,a]"` or `"#rrggbb"`.

## Contents

- [Graph structure, loading and saving, mapping, view](#graph-structure-loading-and-saving-mapping-view) (418)
- [Undo, redo, history and logging](#undo-redo-history-and-logging) (6)
- [Statistics, communities, filters and paths](#statistics-communities-filters-and-paths) (23)
- [Clustering and generators](#clustering-and-generators) (11)
- [More measures: Katz, prestige, bridging, cliques, MDS, k-brace; field tools and generators](#more-measures-katz-prestige-bridging-cliques-mds-k-brace;-field-tools-and-generators) (13)
- [More clustering: Chinese Whispers, MCL, DBSCAN, MCODE, overlapping communities](#more-clustering-chinese-whispers-mcl-dbscan-mcode-overlapping-communities) (10)
- [Comparing layers (multiplex), edge curvature, how sure a centrality ranking is](#comparing-layers-multiplex-edge-curvature-how-sure-a-centrality-ranking-is) (2)
- [Structure: bridges, cut nodes, backbones, directed graphs, mixing, comparing partitions](#structure-bridges-cut-nodes-backbones-directed-graphs-mixing-comparing-partitions) (16)
- [Cohesive subgroups, Krackhardt hierarchy, CONCOR/REGE positions, line graphs, sliding windows](#cohesive-subgroups-krackhardt-hierarchy-concor/rege-positions-line-graphs-sliding-windows) (15)
- [Centralization, reach, power and group centrality; ego-network composition (UCINET)](#centralization-reach-power-and-group-centrality;-ego-network-composition-ucinet) (6)
- [networkx bridge and sample graphs](#networkx-bridge-and-sample-graphs) (4)
- [igraph: communities, large-graph layouts, similarity, patterns, cuts and flows](#igraph-communities-large-graph-layouts-similarity-patterns-cuts-and-flows) (29)
- [Graphviz layouts: dot, neato, sfdp, fdp, circo, twopi, osage; overlap removal](#graphviz-layouts-dot-neato-sfdp-fdp-circo-twopi-osage;-overlap-removal) (10)
- [ELK layouts (Eclipse Layout Kernel): layered, trees, radial, stress, force, packing](#elk-layouts-eclipse-layout-kernel-layered-trees-radial-stress-force-packing) (1)
- [Cola layout (WebCola): constrained stress layout, no overlaps, flow](#cola-layout-webcola-constrained-stress-layout-no-overlaps-flow) (1)
- [CiSE: clusters drawn as circles](#cise-clusters-drawn-as-circles) (1)
- [Layouts](#layouts) (38)
- [Spatial networks: proximity graphs (Gabriel, Delaunay, nearest neighbors) and interaction models (gravity, Rihll-Wilson, radiation)](#spatial-networks-proximity-graphs-gabriel-delaunay-nearest-neighbors-and-interaction-models-gravity-rihll-wilson-radiation) (2)
- [Structure-aware layout (motifLayout, after LUMINA)](#structure-aware-layout-motiflayout-after-lumina) (1)
- [More layouts: multipartite, concentric, ordered, circle packing, isometric layers](#more-layouts-multipartite-concentric-ordered-circle-packing-isometric-layers) (7)
- [Display: hulls, legends, background, edges, labels, selection, export](#display-hulls-legends-background-edges-labels-selection-export) (54)
- [Styles and visual mappings](#styles-and-visual-mappings) (15)
- [Pie nodes, borders and edge bundling](#pie-nodes-borders-and-edge-bundling) (6)
- [Grouping: collapse and expand](#grouping-collapse-and-expand) (10)
- [Several graphs: subgraphs and tabs](#several-graphs-subgraphs-and-tabs) (9)
- [Time: ranges, years and the timeline](#time-ranges-years-and-the-timeline) (1)
- [Presentations (slides)](#presentations-slides) (6)
- [Data from the web: URLs, SPARQL, NDEx, Neo4j, packages](#data-from-the-web-urls-sparql-ndex-neo4j-packages) (14)
- [Standalone web pages (exportHTML)](#standalone-web-pages-exporthtml) (2)
- [Live graph streams (Gephi streaming protocol)](#live-graph-streams-gephi-streaming-protocol) (2)
- [AI assistants (MCP bridge)](#ai-assistants-mcp-bridge) (2)
- [Cytoscape formats: SIF, NNF, Cytoscape.js JSON, CX/CX2, XGMML, .cys sessions](#cytoscape-formats-sif-nnf-cytoscape.js-json-cx/cx2-xgmml-.cys-sessions) (7)
- [Biology formats: PSI-MI (MITAB, XML), SBML, BioPAX, KEGG KGML, WikiPathways GPML](#biology-formats-psi-mi-mitab-xml-sbml-biopax-kegg-kgml-wikipathways-gpml) (7)
- [Import and export: Excel, RDF, Bluesky, JSON, KML, shapefiles, standalone HTML](#import-and-export-excel-rdf-bluesky-json-kml-shapefiles-standalone-html) (8)
- [States and morphing](#states-and-morphing) (18)
- [Ranges (existence intervals)](#ranges-existence-intervals) (6)
- [Charts](#charts) (12)
- [Interface building (panels, widgets, timers, events)](#interface-building-panels-widgets-timers-events) (29)
- [Sessions and apps](#sessions-and-apps) (3)
- [SQL](#sql) (1)
- [Output formats: tables, summaries and counts in the console](#output-formats-tables-summaries-and-counts-in-the-console) (4)
- [Colors](#colors) (4)
- [Color scales: ColorBrewer, viridis, turbo, Tableau and more](#color-scales-colorbrewer-viridis-turbo-tableau-and-more) (3)
- [Examples](#examples)
- [Fields](#fields)
- [Gython syntax](#gython-syntax)

## Graph structure, loading and saving, mapping, view

### `add(seq)`

Re-add removed nodes/edges, e.g. add(g.deleted).

### `addDirectedEdge(source, target, **attrs)`

addDirectedEdge(source, target) adds a directed edge from source to
target (by node or name).

### `addEdge(source, target, **attrs)`

addEdge(source, target) adds an undirected edge between two nodes (by
node or name); field values may follow, addEdge(v1, v2, weight=3).

### `addEdgeField(name, type='VARCHAR', default=None)`

Create an edge field, e.g. addEdgeField("kind", VARCHAR, "").

### `addNode(name, **attrs)`

Add a node (or return the existing one with that name). addNode(vx)
with a removed node puts it back, with its field values.

### `addNodeField(name, type='VARCHAR', default=None)`

Create a node field, e.g. addNodeField("score", DOUBLE, 0).

### `addTwoMode(filename, a, b, classes=('agent', 'task'), weight=None, relation=None)`

addTwoMode("assignments.csv", "person", "task") adds a table of ties,
one row per pair, to the current graph as one block of a meta-network:
values in column a are nodes of class classes[0] (default "agent"),
column b of classes[1] ("task"). A value matches an existing node of
that class by label or name; others become new nodes with their class
set. weight= names a numeric column (repeated rows add up) and
relation= sets the edges' `relation`. Unlike makeFromTwoMode, which
replaces the graph, this adds to it.

### `addUndirectedEdge(source, target, **attrs)`

addUndirectedEdge(source, target) adds an undirected edge between two
nodes (by node or name), as addEdge does.

### `adoptionCurve(time, weight=None, direction=None)`

adoptionCurve(adopted) follows an innovation through the network,
`adopted` being a node field with when each node took it up (a number
or a date; empty: never). Returns a table with a row per period (each
distinct adoption time): adopters, cumulative, share (of all nodes:
the S-shaped curve), atRisk (not yet adopted), hazard (adopters /
atRisk) and exposure (the mean share of contacts who had already
adopted, among those at risk). Contacts are a node's neighbours; on
directed ties, the nodes it points to (direction="in": those pointing
to it, "both"); weight= an edge field weighs them. Prints a Bass fit
(p: adopting on one's own, q: by imitation) and a discrete-time
logistic regression of adopting in a period on exposure at its start,
with a linear time trend, among those at risk: is exposure tied to
adopting beyond the general rise over time?

### `adoptionInfluence(time, window=3, direction=None)`

adoptionInfluence(adopted, window=3) asks, for each adopter, how
closely its adoption follows its contacts' and leads theirs (Myers
2000; Valente et al. 2015), looking `window` periods back and ahead
(days, for dates) and counting an adoption k periods away as 1/k:

```
susceptibility   of those who adopted 1..window periods before
                 it, the (1/k-weighted) share who were its contacts
infectiousness   of those who adopted 1..window periods after it,
                 the share who count it as a contact
```

Each runs 0..1; empty when nobody adopted in the window, or for
non-adopters. A high infectiousness with many adopters in the
window is telling; with one or two it is noise. Contacts as in
adoptionCurve (unweighted). Returns the adopters, most infectious
first.

### `adoptionThresholds(time, weight=None, direction=None)`

adoptionThresholds(adopted) stores in `threshold` each adopter's
exposure when it adopted (Valente 1996): the share of its contacts
(weighted by weight=, an edge field) who had adopted strictly before
it. Empty for those who never adopted or have no contacts. Each
adopter's `adopter_type` crosses time with threshold: "early, low
threshold", "early, high threshold", "late, low threshold" or "late,
high threshold", early and low meaning below the adopters' mean.
Early adopters with high thresholds held out against little;
late ones with low thresholds held out though their contacts had
adopted. Contacts as in adoptionCurve. Returns the adopters in order
of adoption, e.g. adoptionThresholds(adopted) >> table(adopted,
threshold, adopter_type).

### `alignNodes(side='left', nodes=None)`

alignNodes("left") lines up the selected nodes (all nodes if none are
selected) on the leftmost left edge; side is left, right or center (the
same x) or top, bottom or middle (the same y); center and middle use the
middle of the nodes' bounding box. alignNodes(side, nodes) aligns those
nodes instead.

### `autocorrelation(field, permutations=1000, seed=0)`

autocorrelation(field) measures whether tied nodes have similar
values of a numeric node field: Moran's I (like a correlation across
the ties: above its expected value -1/(n-1) when neighbors are
alike) and Geary's C (from squared differences across the ties: below
1 when neighbors are alike). p-values from shuffling the values
among the nodes. Returns {"moran": {...}, "geary": {...}}, each with
observed, expected, nullMean, range95 and p.

### `averageEdgeColor(edges=None)`

Color edges the average of their endpoint colors (all edges by default).

### `backboneLayout(keep=0.2, length=50)`

backboneLayout() lays the graph out by its backbone, the edges most
embedded in dense groups (quadrilateral Simmelian backbone, Nocaj,
Ortmann & Brandes 2015; graphlayouts' layout_as_backbone): edges are
weighted by the quadrangles they're in, re-weighted by how much their
ends' strongest neighbors overlap, and the strongest `keep` share
(0.2) plus every maximum spanning tree is laid out by stress. Hidden
groups in a hairball come apart. Every edge stays drawn; the edge
field backbone says which ones shaped the layout, e.g.
(backbone == false).color = '200,200,200,60'.

### `bestAttack(methods=None, target=0.1, reinsert=False, weights=None)`

bestAttack() runs several dismantling attacks (dismantle) and ranks
them by how fast they break the network: auc (area under the
largest-piece curve up to the target; lower) and removed (the share
of nodes it took; lower). By default: degree, adaptive degree,
betweenness, adaptive betweenness, collective influence (l=1 and 2),
CoreHD and random failures. methods= your own list, as dismantle
calls (paramGrid(dismantle, method=["ci", "corehd"], reinsert=[false,
true])). Each attack's order is kept in the field attack_1,
attack_2, ...; click a method's name to color by it. weights= as
in bestLayout. The graph isn't changed.

### `bestBackbone(methods=None, keep=0.2, weight='weight', weights=None, apply=True, name='backbone')`

bestBackbone() extracts several backbones (the edges that matter
most) and ranks them by what they preserve. Direction is ignored and
parallel edges are added up. Methods:

```
disparity      edges carrying an unusual share of a node's strength
               (Serrano et al. 2009)
noise          weight beyond what the ends' strengths predict, in
               standard deviations (after Coscia & Neffke 2017)
threshold      the heaviest edges
strongest      each edge's best rank among either end's edges
               (as keepStrongest)
quadrilateral  edges embedded in many 4-cycles (Nocaj et al. 2015;
               ignores weights; as backboneLayout)
spanning       a maximum spanning tree (its own size)
pathfinder     PFNET(r=inf), the union of maximum spanning trees
               (its own size, as pathfinder)
```

The ranked methods keep the top keep= share of the edges (0.2), so
they're compared at the same size. Measures (higher is better):

```
edges        share of edges kept (lower: a backbone should be small)
weight       share of the total weight kept
nodes        share of linked nodes still linked
giant        share of nodes in the largest component
strength     how well node strengths keep their order (Spearman)
communities  how alike Louvain communities are before and after (NMI)
```

When the edges' weights are all the same, threshold is left out and
weight isn't scored. weights= as in bestLayout. Each backbone is kept as the edge
field backbone_<method> (click a method's name to show only it);
apply=true copies the winner into backbone (name= another) and shows
only its edges (showAll() brings the rest back).

### `bestClusters(methods=None, weights=None, apply=True, truth=None, seeds=3, each=None, name='best_class', consensus=False)`

bestClusters() runs several community-detection methods and ranks
their partitions, returning a table best first (score 1 = best on
every measure, 0 = worst). By default it tries louvainClusters,
leidenClusters, infomapClusters, walktrapClusters,
fastGreedyClusters, labelPropagationClusters and
eigenvectorClusters.
methods= your own list, as commands:
bestClusters(["louvainClusters(resolution=2)", "sbmClusters(count=4)"]).
Measures (undirected, with edge weights):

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
With truth=, only truth is scored unless you give weights.
weights= as in bestLayout: {"modularity": 2, "agreement": 0}, or a
measure's name to rank by that alone.
seeds= runs per method for stability (1 skips it). each= stops a
method after that many seconds (only methods that report progress
notice it).
consensus=true also ranks a "consensus" row: the methods' partitions
combined as consensusClusters(fields=...) does (each method counts
once), stored in consensus_class. Its stability comes from combining
each seed's reruns. It sits in the middle of the methods, so it
tends to win on agreement; weights={"agreement": 0} drops that edge.
Each method keeps its own field (louvain_class, ...); click a
method's name in the table to color by it. apply=true also copies
the winner into best_class (name= another).

### `bestCommunication(target, measures=None, weight='weight', length=None, position=None, pairs='all', weights=None)`

bestCommunication(fc) asks which model of communication best
explains a relation between nodes, e.g. functional connectivity
read with readMatrix: it computes each communication matrix and
ranks them by the Spearman correlation with the target over pairs
of nodes (the sign is flipped for measures where less means more,
such as path length, so higher is always better). pairs="unconnected"
uses only pairs with no direct edge, where the models differ most
(Goni et al. 2014). Click a measure to compute its matrix as m.

### `bestLayout(layouts=None, weights=None, apply=True, tries=1, gallery=False, cache=True)`

bestLayout() tries several layouts from the current positions, measures
each with layoutStats(), and keeps the best one, returning a table of
every layout's statistics and score (1 = best on every measure, 0 =
worst). By default it tries one quick layout from each family:
forceAtlas2Layout(linLog=true) (energy), frLayout (spring),
kkLayout (stress), lglLayout (multilevel) and motifLayout
(structure first).
layouts= your own list, as commands: bestLayout(["kkLayout()",
"forceAtlas2Layout(linLog=true)", "circleLayout(dept)"]).
weights= how much each measure counts (1 by default, 0 for
edgeOrthogonality):
weights={"crossings": 3, "overlaps": 0} (the others keep their
defaults), or a measure's name to
rank by that alone: weights="stress".
apply=false only compares: the graph stays as it was. Every layout
tried is kept as a saved state named after it, so morph("kkLayout()")
(or clicking its name in the table) goes back to it.
tries= runs each layout that many times, the first from the current
positions and the others from random ones, and keeps its best run.
When labels are showing, labelClutter (labels sitting on a node,
edge or another label) is scored too, with every layout scaled to
the size of the drawing you started from, so spreading nodes far
apart doesn't win by shrinking the labels in comparison.
Columns: time (seconds) and displacement (how far the layout moved
nodes from where they started, after allowing for shifting, scaling
and turning; give it a weight to prefer layouts that keep your
drawing's shape) are reported but not scored.
Each layout is kept as a state named after it, so you can look:
morph("kkLayout()") or loadState("kkLayout()") (these restore the
whole graph as it was during the search).
Runs are remembered: running the same layout again from the same
positions, on a graph whose nodes, edges and data haven't changed
(colors don't count), reuses the result, so changing weights= or
adding layouts to the list only runs what's new. Running bestLayout
again on the drawing the last search left starts from where that
search started, so the layouts are compared from the same place. cache=false runs
everything again (for a layout with seed=None, say).
gallery=true opens pictures of every layout tried, side by side, best
first (stateGallery); click one to go back to it.
To compare settings, give a grid: bestLayout(paramGrid(bigAngleLayout,
cosine=[0, 1, 3], sine=[0, 1, 3])); the table gets a column per
setting.
The whole search is one undo step.

### `bestLinks(methods=None, hide=0.1, folds=3, weights=None, count=20, add=False, seed=0)`

bestLinks() compares link-prediction methods: for each of `folds`
rounds it hides a share of the edges (hide=0.1), scores the unlinked
pairs from what's left with every method, and measures how well the
hidden edges come out on top, as evaluateLinks does:

```
auc        how often a hidden edge outscores a pair that was never
           linked (0.5 is chance; higher)
precision  of the top-scored pairs, as many as were hidden, the
           share that are hidden edges (higher)
```

Both are means over the folds (aucSpread and precisionSpread give
their standard deviation). methods= a list of predictLinks methods
(default: "adamic_adar", "jaccard", "common", "resource"). weights=
as in bestLayout. Returns a table, best first; it then lists the
winner's top `count` predictions (predictLinks); add=true adds
them as edges. Click a method's name to list its predictions. The
graph isn't changed unless add=true.

### `bestModel(models=None, samples=5, weights=None, seed=0, each=None)`

bestModel() fits several random-graph models to the graph,
draws `samples` graphs from each and ranks the models by how well
their graphs match this one (direction ignored; up to 2000 nodes):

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
models= can also hold generator calls, to fit a model's parameters
by trying them: bestModel(paramGrid(makeWattsStrogatz, n=34, k=[2, 4, 6],
p=[0.01, 0.1, 0.3])) runs each call `samples` times (with seed=0,
1, ... when it takes a seed, and without a layout) on a scratch graph,
so yours isn't touched, and ranks them with the built-in models
you list; the table has a column per parameter that varies. This is a
search by simulation, not a likelihood fit. each= stops one call
after that many seconds. weights= as in bestLayout. Returns a table, best
first; click a model's name to draw one of its graphs in a new tab
(the degree-corrected model has no generator).

### `bicluster(field, k=2, weight=None, seed=0, name='bicluster_class')`

bicluster(kind, k) groups both sides at once into k blocks whose
rows and columns link mostly to each other (spectral co-clustering,
Dhillon 2001), as biclustering does for genes and conditions.
weight= an edge field. Nodes without links get -1. Stores the block
in bicluster_class (name= another) and returns the blocks;
showMatrix(order=bicluster_class) shows them.

### `bigAngleLayout(length=80, iterations=300, cosine=1.0, sine=1.0, seed=0)`

bigAngleLayout() runs BIGANGLE (Huang, Eades, Hong and Lin, 2013) from
the current positions: a spring layout with two more forces, one that
opens edge crossings toward right angles and one that spreads each
node's edges evenly around it. In the authors' study it gave fewer
crossings, wider crossing angles and more even edges than the plain
spring layout, and people read its drawings faster and more accurately.
length= the natural edge length; iterations= steps; cosine= and sine=
scale the two extra forces (0 turns one off: both 0 is the plain
spring layout). It suits small graphs (the paper drew 10-50 nodes);
crossings are checked between every pair of edges.

### `bigclamClusters(count=None, seed=0, name='bigclam', minStrength=None)`

bigclamClusters() finds overlapping communities with BigCLAM (Yang
& Leskovec 2013, ported from SNAP): every node gets a strength of
membership in every community, and two nodes are likelier to be
linked the more communities they share strongly (P = 1 -
exp(-sum of products of strengths)). A node is in a community when
its strength there exceeds sqrt(-log(1 - density)) (minStrength=
another cut). count: how many communities to fit; None chooses it by
hiding some edges and keeping the count that predicts them best
(slower). Stores bigclam_classes ("0;2"), bigclam_count and the raw
strengths bigclam0, bigclam1, ... (0 = none; name= another prefix);
returns the communities, largest first (members strongest first).
showOverlaps(bigclam_classes) draws them; resize(bigclam0) shows
one community's core. Direction and weights are ignored. seed=None
varies the result.

### `bipartivity(method='spectral', seed=0, name='bipartivity')`

bipartivity() measures how close the network is to two-mode (1 = it
is; ignoring direction, weights and loops):

```
"spectral"     Estrada and Rodriguez-Velazquez's beta (2005): the
               share of closed walks of even length. Also stores each
               node's own beta in the field bipartivity (name= another).
"frustration"  Holme et al. (2003): 1 - the share of edges inside a
               side, for the best split found (annealing, seed=).
"szeged"       Pisanski and Randic's Sz/Sz* (2008), from the Szeged
               index and its revised form, within each connected
               piece (all-pairs distances; up to about 3,000 nodes).
```

Returns the value.

### `bipartize(edges=False, seed=0)`

bipartize() finds nodes whose removal leaves a two-mode network (the
odd cycle transversal problem); bipartize(edges=true) finds edges
instead (edge bipartization). Both are NP-complete, so these are
heuristics: for edges, those inside a side of the best two-way split
found by annealing (seed=); for nodes, the best-connected node of
each odd cycle, keeping only those still needed. Returns the set;
e.g. bipartize().color = red, or remove(bipartize(true)).

### `biRank(field, alpha=0.85, beta=0.85, weight=None, query=None, count=5, name='birank')`

biRank(kind) ranks both sides of a two-mode network together
(BiRank, He et al. 2017): a woman ranks high when she goes to
high-ranked events, and an event when high-ranked women go. Each
tie's push is divided by the square root of both ends' degrees, so a
busy node can't win on activity alone. alpha (0.85) is how much the
first kind's scores (the field's first value) come from their ties
rather than from the prior; beta the same for the other kind. The
prior is uniform, or with query= a node or set of nodes the ranking
is personalised to them (each side's query nodes share its prior; a
side with none in the query gets none). weight= an edge field to use
as tie strength. Stores the score in the field birank (name=
another; the scores of each kind sum to about 1 with the uniform
prior) and returns a table of the `count` top nodes of each kind.

### `bitriangles(field=None)`

bitriangles() counts the bitriangles of a two-mode network: cycles of
six, three nodes from each side (Opsahl 2013's two-mode analog of a
triangle). The sides come from the two-valued node field given
(bitriangles(kind)), or from two-coloring the graph. Counted from the
triangles of one side's projection, with the nodes each pair shares
(inclusion-exclusion; no exhaustive search, unlike cycleCounts(6)).

### `blockDensity(field, permutations=1000, seed=0)`

blockDensity(field) prints the density of ties within and between
the groups of a node field (the share of possible ties present; the
diagonal is within each group) with the expected density, that of the
whole network. It tests whether ties stay within groups: the
difference between the density within groups and between them,
against shuffling the field's values among the nodes. Returns
{"density": {value: {value: d}}, "expected", "within", "between",
"difference", "nullMean", "range95", "p", "permutations"}.

### `blockmodel(count=None, model='structural', restarts=10, seed=0, name='block', density=0.5)`

blockmodel(3, model="structural") finds a generalized blockmodel
(Doreian, Batagelj & Ferligoj, Generalized Blockmodeling, 2005; Pajek's
Operations > Blockmodeling): it splits the nodes into count clusters
(default 3) so that the ties between every pair of clusters (a block) fit an ideal
block type as closely as possible, and reports the error: how many ties
would have to be added or removed for a perfect fit.
model="structural": every block is null (no ties) or complete (all
ties), i.e. structural equivalence. model="regular": null or regular
(every node in the row cluster sends a tie into the column cluster and
every node there receives one), i.e. regular equivalence: same kind of
ties to the same kinds of others (bosses each have some workers).
Or prespecify the model, as in Pajek's MDL files: a count x count list
of rows, each cell a block type or a list of allowed types, e.g.
[["com", "com"], ["com", "nul"]] for core-periphery (cluster 0 the core).
Block types: "nul" null, "com" complete, "reg" regular, "rre"
row-regular (every row has a tie), "cre" column-regular, "rdo"
row-dominant (one row node tied to every column node), "cdo"
column-dominant, "den" density at least density= (default 0.5),
"dnc" don't care. Self-ties are ignored, so a
complete diagonal block needs every tie except to itself.
The error is minimized by relocation (moving a node to another cluster
or swapping two, keeping improvements) from restarts= random partitions
(default 10; seed= makes it repeatable), stopping early at error 0.
It is a local search: more restarts can find a lower error, and
regular models especially have many near-optimal partitions.
Undirected graphs count each tie once. Writes each node's cluster to
the field name= (default block): with "structural"/"regular" 0 is
the largest cluster; with your own model, cluster i is row i of it.
Returns the result (print it, or .error, .image, .clusters, .sizes).
Unlike blockModelClusters (structural equivalence only, by
correlating tie profiles and clustering them: fast, but no error and
no choice of model), this fits the model you choose and reports how
well it fits. Time: about 0.1-2 s per restart at 400 nodes and 3
clusters, growing with nodes squared and with count; up to 1500 nodes.
Self-ties and edge weights are ignored (binary blockmodeling).

### `bootstrapPercolation(k=2, trials=10, seed=0, show=True)`

bootstrapPercolation(k) asks how much of the network ends up active
when a random share f of the nodes starts active and any node with
at least k active neighbors becomes active too, until nothing
changes. Returns [(f, final active share)] for f from 0 to 1 and
charts it: for k >= 2 the jump to (nearly) everything is sudden, a
discontinuous transition (Artime et al. 2024, Fig. 1d). Averaged
over trials. The graph isn't changed.

### `boundarySpanners(field, name='spanner')`

boundarySpanners(group) finds ORA's boundary spanners: nodes that
are their group's only tie to some other group, so the two groups
lose touch without them. Stores in spanner the number of groups each
node alone connects its group to (0 for most nodes) and returns the
spanners. Direction is ignored.

```
boundarySpanners(dept)
spanner >> color
```

### `bowTie(name='bowtie')`

bowTie() splits a directed network the way the Web was described in
2000: the largest strongly connected component ("core"), the nodes that
can reach it but not be reached from it ("in"), those reached from it
that can't reach back ("out"), "tube" nodes on paths from in to out that
bypass the core, "tendril" nodes hanging off in or out, and "other"
for nodes outside the core's weakly connected component. Sets the node
field bowtie (name= another) and returns it, with the part sizes in
.sizes, e.g. {"core": 224, "in": 89, ...}.
Undirected edges count both ways.

### `bridgeCentrality(field, weight=None)`

bridgeCentrality(community) finds the nodes that tie one group to
another (Jones, Ma & McNally 2019), for symptoms that link two
disorders or people who link two teams. field gives each node's
group. It stores bridge_strength (total size of a node's edges into
other groups), bridge_ei (their signed sum: one-step expected
influence), bridge_closeness (1 / average distance to the nodes of
other groups, edges as long as 1/size) and bridge_betweenness
(shortest paths between other groups that pass through it). weight=
an edge field; default pcor if there is one, else weight, else 1.
Returns the nodes by bridge strength.

### `brokerage(field, name='brokerage')`

brokerage(field) counts, for every node, the five brokerage roles of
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
brokerage_coordinator, ... (name= another prefix), with the total in
brokerage_total. Returns a table of the nodes with any brokerage, most first.

### `bubbleTreeLayout(root=None)`

bubbleTreeLayout() draws each component as a Bubble Tree (Grivet et
al. 2006) of its breadth-first spanning tree (from the best-connected
node, or from root): every node sits at the center of a circle (its
bubble) holding its subtree, with its children's bubbles on a ring
around it, leaving an opening toward its parent, so edges stay short
and subtrees never overlap. The bubbles are outlined; any later layout
removes them.

### `butterflies(field=None, name='butterfly_count')`

butterflies() counts the butterflies of a two-mode network: two nodes
on one side both linked to the same two on the other (a 2x2 biclique, the
smallest cycle a two-mode network can have; Robins-Alexander clustering
is built on them). Each node and edge gets the number of butterflies it
is in, in the field butterfly_count (name= another). The sides come from
the two-valued node field given (butterflies(kind)), or from
two-coloring the graph. Counted through wedges, from whichever side has
fewer (Sanei-Mehri et al. 2018): fast on large sparse networks. Returns
the total.

### `cascadesFromEvents(events, window, name='cascade', minSize=2, show=True)`

cascadesFromEvents(events, window) finds cascades in a log of
events (posts, purchases, calls, infections): an event at node v
follows an event at a neighbor u (an edge u - v, or u -> v when
directed) that happened before it, at most `window` earlier
(0 < t_v - t_u <= window); chains of such events form a cascade
(SNAP's CascGraph / CascFind; Leskovec et al. 2007). Events can be:

```
a node field              one event per node (blank or negative: none)
[(node, time), ...]       several events per node allowed
[(item, node, time), ...] item = what spread (a meme, a product, a
                          URL): only events of the same item chain
[(item, node, time, src)] src = the node it replied to / reshared
                          from: follows src's event instead of
                          the graph (no edge needed; None = graph)
"events.csv"              rows node,time or item,node,time[,source]
```

Nodes are nodes or names. Cascades with fewer than minSize (2)
events are left out. Stores `cascade` on nodes (0 = largest; -1 =
none; a node in several takes the largest) and `cascade_edge` on
the edges events traveled along. Prints a table (size = nodes,
events, depth = longest chain of hops, duration, start node; point at
a row to see the cascade), charts the size distribution, and returns
the cascades, largest first, each a set of its nodes and the edges
it traveled (c.edges is every edge touching its nodes, as for any set);
.times is [{node: time}, ...] for inferNetwork(c.times) to guess who
passed it to whom without the graph. Time grows with events x degree.

### `center(*d)`

center() fits the whole graph; center(seq) zooms to the given elements.

### `centralityLayout(field='degree', group=None, shrink=10, length=50)`

centralityLayout(field) puts the node with the highest value of a
numeric field (degree, pagerank, betweenness, ...) in the center and
every other node at a distance that grows as its value falls, then
arranges the angles by stress so linked nodes stay near each other
(Brandes & Pich 2011, graphlayouts' layout_with_centrality). Unlike
concentricLayout, the radius follows the value exactly instead of a
few rings. group= a node field keeps each group in its own angular
sector, shrink= degrees of gap between sectors (10); length= pixels
per hop (sets the overall size).

### `cesnaClusters(fields, count=None, alpha=0.5, seed=0, name='cesna', minStrength=None)`

cesnaClusters(fields) finds overlapping communities from the links
and from node attributes together, with CESNA (Yang, McAuley &
Leskovec 2013, ported from SNAP): like bigclamClusters, but each
community also predicts attributes (a logistic model per attribute),
so nodes that share attributes are drawn together and each community
is described by the attributes it raises. fields: node fields, e.g.
cesnaClusters([dept, jobfun]); text fields become one yes/no
attribute per value (dept=sales), true/false fields stay as they
are, numbers become "above the median". alpha (0-1, default 0.5):
the weight of the attributes against the links. Stores cesna_classes,
cesna_count and strengths cesna0, cesna1, ... (name= another prefix);
prints and labels each community with its most characteristic
attributes. count=None chooses the number of communities by
cross-validation (slower).

### `changePoints(series, column=None, baseline=None, k=0.5, h=None, method='cusum', show=True)`

changePoints(series) finds when a measure over time changed, as
ORA's change detection does: it takes the mean and standard deviation
of the first `baseline` values (a third of them, at least 3), and

```
method="cusum"     (Page 1954) adds up standardized deviations
                   beyond k (0.5) in each direction and flags a
                   point when either sum passes h (4): small
                   lasting shifts show up
method="shewhart"  flags a single value more than h (3) standard
                   deviations from the mean: sudden jumps
```

series: a list of numbers, of (x, y) pairs, or a table such as
statsOverTime's with column= the measure:

```
changePoints([5, 6, 5, 5, 6, 5, 9, 9, 10])
changePoints(statsOverTime(year, show=false), "density")
changePoints(values, method="shewhart", baseline=10)
```

Plots the series with the flagged points marked and returns
{"change": x of the first flagged point (None: no change), "index",
"flags": every flagged x, "mean", "sd"}.

### `clearMessages()`

clearMessages() removes every message.

### `cliqueCensus(maxSize=None, perNode=False, limit=50000000)`

cliqueCensus() counts the cliques of every size from 3 up (groups where
everyone is linked to everyone; a triangle is a 3-clique), every clique,
not just the largest ones, which largestCliques() gives. maxSize=5 stops
at 5. perNode=true also stores in each node how many cliques of each
size it is in, in fields cliques3, cliques4, ... Each clique is found
once, grown only toward later nodes of a degeneracy order (kClist,
Danisch et al. 2018): quick on sparse graphs, but dense ones can have
very many cliques; it stops with an error after `limit` of them.
Direction is ignored. Returns {size: count}.

### `clusterAgreement(fields, name='agreement')`

clusterAgreement([louvain_class, leiden_class, infomap_class]) gives
every node an agreement (0-1, in the field agreement; name= another):
across each pair of results, the share of the nodes grouped with it
in one that are grouped with it in the other too. 1 = the results
agree where it belongs; low values are boundary nodes the methods
dispute (agreement >> color shows them). Returns the mean.

### `clusterGallery(field=None, relayout=False, count=60, order='size', columns=None, live=False, images=False, side='right')`

clusterGallery(louvain_class) opens a gallery with a small drawing of each
group of a node field (largest first, up to count), each scaled to fit
its tile. relayout=true lays each group out on its own (a spring
layout of just its nodes and the edges among them) instead of keeping
its place in the whole drawing. Hovering a tile highlights its nodes,
clicking selects them; pointing at nodes in the graph lights up their
tiles. With no field, the newest clustering (a *_class field).
order= sets the order of the tiles: "size" (largest first, the default),
"value" (by the field's value), a numeric node field (highest group
average first, e.g. order=pagerank), or a list of values; a leading
"-" reverses it ("-size": smallest first). columns=1 shows one tile
per row (wider tiles); the default fits as many as the panel allows.
live=true redraws it after every change to the graph (or click Live
on the panel). images=true draws each tile as a picture (PNG) instead
of SVG, which is much lighter with many or big clusters (count=500).
side="bottom" puts the tiles in one long row under the graph instead.
Any groups can go in a gallery too: groupBy(dept) >> gallery.
(clusterView is its old name.)

### `clusterSignificance(samples=20, resolution=1.0, seed=0)`

clusterSignificance() asks whether the communities are more than
chance: modularity is high even in random networks (Guimera et al.
2004), so it compares the modularity Louvain finds here with what it
finds in `samples` (20) random networks with the same degrees
(edge-end swaps). Reports both, the z-score and an empirical p-value
(the null isn't normal, so trust p over z). Edge weights and
direction are ignored.

### `clusterStates(states=None, resolution=1.0, smooth=True, seed=0, name='leiden_class')`

clusterStates() finds communities (Leiden) in every saved state and
saves them into each state's `name` field (leiden_class). smooth=true
(the default) starts each state from the communities of the one
before, so groups only change where the graph does, instead of
reshuffling at every step; then trackCommunities(leiden_class) and
plotFlow follow them. Returns a row per state: its groups and how
much they agree with the state before (NMI: 1 the same, 0 unrelated).

### `codaClusters(count=None, seed=0, name='coda', minStrength=None)`

codaClusters() finds communities in a directed network with CoDA
(Yang, McAuley & Leskovec 2014, ported from SNAP): each node gets a
sending and a receiving strength for every community, and u -> v is
likelier the more u sends to communities v receives in. A community
can be cohesive (its senders are its receivers: a group that talks
among itself) or 2-mode (senders differ from receivers: fans and
stars, buyers and sellers). A node is a sender (receiver) of a
community when its strength exceeds sqrt(-log(1 - density));
minStrength= another cut. Stores coda_classes (communities a node
sends or receives in), coda_count, and strengths coda_out0,
coda_in0, ... (name= another prefix); prints each community's kind,
senders and receivers; returns the communities, largest first.
Undirected edges count both ways. count=None chooses the number by
cross-validation (slower).

### `collapseMotifs(kind='fan', smallest=3)`

collapseMotifs("fan") collapses every motif found by findMotifs into
one meta-node (labeled with the kind and its size), which simplifies
the drawing without losing anything: expand(node) or expandAll() bring
the members back. Returns the meta-nodes.

### `collectiveInfluence(l=2, name='ci')`

collectiveInfluence() stores each node's collective influence (Morone
and Makse 2015) in the field ci: (k - 1) times the sum of (k - 1) over
the nodes exactly l steps away (l=2). High CI marks the nodes whose
removal breaks the network apart soonest, including ones that are
not hubs but sit next to many; dismantle("ci") removes them one at a
time, recomputing as it goes. Returns the field.

### `colorBy(field, start=None, end=None, middle=None, palette=None, transform='linear', midpoint=None)`

colorBy(field, start, end) colors elements along a gradient in
proportion to a numeric field's value; colorBy(field, palette="viridis")
uses a palette instead (see palettes; colorBy(field, "viridis")
is the same; "RdBu" with midpoint=0 for diverging data). transform may
be "linear", "log", "sqrt" or "rank"; middle=color adds a midpoint
color. midpoint=value makes a diverging gradient: that value gets the
middle color (white unless given) and the ends are equally far from
it, so equal changes up and down look equally strong, e.g.
colorBy(lfc, blue, red, midpoint=0) for fold changes. Compare
colorize, which spaces distinct values evenly.

### `colorByPhase(field, period=None, saturation=0.75, lightness=0.55)`

colorByPhase(phase) colors elements around a color wheel by a cyclic
value such as an oscillator's phase or an angle, so values a whole
period apart get the same color and nearby values similar ones (unlike
colorBy, whose ends differ). period= is the length of one cycle (default
2*pi; 360 for degrees, 24 for hours).

### `colorGraph(strategy='DSATUR', show=True, name='color_class')`

colorGraph() gives every node a color class (color_class, 0, 1,
2, ...; name= another field) so that no two neighbors share one,
using as few as it can find (greedy coloring; strategy "DSATUR"
(default), "largest_first", "smallest_last" or "random_sequential");
show=true also colors the nodes by class. Returns the classes (as
groups, largest first: len(colorGraph()) is the number of colors).
Planar networks (maps) never need more than four, though greedy
methods sometimes use five.

### `colorize(field, *cs, palette=None, transform=None, order=None)`

colorize(field) picks colors to suit the field: each value its own
clearly different color for text, true/false and group ids (louvain_class
and the like; the largest group first, see distinctColors), a gradient
for numbers (viridis; diverging around 0 when the values cross it, and
a sqrt or log transform when they are skewed; transform= overrides it,
"linear", "log", "sqrt" or "rank"). colorize(field, start, end) or
colorize(field, start, middle, end) a gradient over the sorted values.
colorize(field, palette="Set2") uses a palette (see palettes;
colorize(field, "Set2") is the same): a categorical one ("Set2",
"tableau10") gives the largest group its first color; a sequential or
diverging one ("Blues", "viridis", "RdBu") runs over the sorted
values. palette="distinct" treats any field, numbers included, as
classes: each value its own clearly different color, as many as needed.
colorize(field, {"dept1": red, "dept2": blue}) colors the listed values
(as field >> color({...}) does); the rest keep their color. Classes
take colors in the field's order (dept.order = ["dept3", "dept1"],
"value", "text"; the largest group first when it has none); order=
overrides it for this call: colorize(dept, "pajek", order="value").

### `combineGraphs(other, how='union', name=None)`

combineGraphs(other, how) combines this graph with another graph of the
session (a tab; see graphNames()) into a new one, matching nodes by name,
as Pajek's Networks menu does:

```
"union"         nodes and edges of both; weights of matching edges add up
"intersection"  edges in both (weight: the smaller)
"difference"    edges of this graph that the other lacks
"multiply"      the matrix product: an edge a -> c weighted by the sum
                over b of weight(a, b) x weight(b, c), e.g. authors x
                papers times papers x papers gives authors x papers
                cited; undirected inputs give undirected edges when
                the product is symmetric
```

Edges are matched with their direction (undirected ones either way).
The result opens in a new tab; use(name) goes back.

### `communication(measure='spe', weight='weight', length=None, position=None, show=True)`

communication(measure) computes a communication matrix: for every
pair of nodes, how well a signal could travel from one to the other
under a model of how signals move (Seguin, Sporns and Zalesky 2023).
Returns a matrix m: m.row(v) puts v's values to every node in a node
field (colorize it: where would stimulating v reach?), m.column(v)
those into v, m.at(a, b) one value, m.mean() the average, m.show()
draws it; qapCorrelation(m, fc) compares it with another relation.
Measures, from routing to diffusion:

```
"spe"   shortest path efficiency, 1/length (the default); "spl"
        the length itself; "hops" the fewest steps
"navigation"  greedy routing: each node passes the signal to its
        neighbor nearest the target in space (fields x, y and
        z if there is one; position=[...] others). Prints the
        share of pairs it reaches and how its paths compare
        with the shortest; failed pairs are None
"search"  search information: the bits a random walk would need
        to follow the shortest path (lower = easier to find)
"transitivity"  path transitivity: how many local detours
        surround the shortest path
"mfpt"  mean first passage time of a random walk (steps);
        "diffusion" its inverse
"communicability"  all walks, shorter ones counting more
```

weight= the edge field of connection strengths (more = stronger;
None counts each edge as 1). Path measures need lengths: 1/weight
by default, length="log" for -log(weight/max), or an edge field of
physical lengths (e.g. fiber_length). Direction is ignored.

### `compareGraphs(*states, models=True, seed=0)`

compareGraphs() says how alike whole graphs are, by NetLSD
(Tsitsulin et al. 2018): how heat spreads over each graph at 250 time
scales, from within a neighborhood to the whole graph, compared as a
distance (0 = indistinguishable; only the order and relative size of
distances mean anything). It compares the current graph with saved
states (saveState; name some, or all are used) and, with
models=true, with random graphs of the same size: "random" (same
nodes and edges), "same degrees" (edges rewired, degrees kept),
"scale-free" (Barabasi-Albert) and "small-world" (Watts-Strogatz).
The nearest model hints at what kind of network this is. Returns a
table, nearest first. Up to 2000 nodes; direction is ignored.

### `complement(seq)`

Everything (nodes if seq has nodes, edges if it has edges) not in seq.

### `composeNetworks(a, b, c, relation=None, weight='count', tab=False, name=None)`

composeNetworks("agent", "task", "knowledge") derives a-c ties through b, as
ORA's matrix algebra does: block agent x task times block task x
knowledge gives the knowledge each agent's tasks need. Each nonzero
product becomes an edge with relation "derived:agent-task-knowledge"
and weight = the product (how many tasks link them; weight="binary"
makes every weight 1). Running it again replaces that set; undo()
removes it. a == c (agent, task, agent: agents sharing tasks) gives
ties between different nodes only. relation= uses only ties with
that relation (see metaMatrix). tab=true puts just the a and c nodes
and the derived ties in a new graph instead (name= names it; use()
goes back).

### `condenseGraph()`

removeDisconnected, removeSelfLoops, then alternate removeLeaves and
shortcutNodes until nothing changes. Returns [removed, added].

### `congruence(agent='agent', task='task', knowledge='knowledge', resource='resource', relation=None)`

congruence() measures how well who-knows-what and who-has-what match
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
CMU-ISR-20-110); class names and relation= as in blocks(); help in
the module orgdesign for each formula.

### `consensusClusters(fields=None, runs=10, threshold=0.5, resolution=1.0, seed=0, name='consensus_class')`

consensusClusters() combines many community detections into one
(Lancichinetti & Fortunato 2012): it runs Louvain `runs` times (10)
with different seeds, counts for every pair of nodes the share of
runs that group them together, keeps the pairs at or above
threshold (0.5) as a weighted network and clusters that, repeating
until every run agrees. The result is steadier than any single run.
fields=[louvain_class, infomap_class, ...] starts from results you
already have instead (each method then counts once; nodes the
methods split are settled by Louvain on the shared network).
resolution as in louvainClusters. Stores consensus_class (name=
another) and agreement (as clusterAgreement, for the starting
results).

### `constrainedStressLayout(x=None, y=None, length=50)`

constrainedStressLayout(x=year) puts every node at its value of a
numeric field along one axis (x= left to right, or y= upwards) and
arranges the other axis by stress, so it reads as a timeline or a
ranking and still as a network (graphlayouts'
layout_with_constrained_stress). The field's range is spread over as
many hops as the graph is wide; length= pixels per hop.

### `convolutionClusters(field, width=None, name='convolution_class')`

convolutionClusters(field) splits nodes into classes by the values of a
numeric node field (Melancon and Sallaberry 2008): the values are
histogrammed, the histogram is smoothed with a Gaussian of standard
deviation width, and it is cut at the valleys (local minima) of the
smoothed curve; nodes between two cuts share a class. The default width
is Silverman's rule of thumb; a smaller width gives more classes. Try
plotHistogram(field) to see the valleys. Nodes without a number get -1.
Stores convolution_class (0 = largest; name= another field) and returns
the classes.

### `copyNode(template, name, **extra)`

Create node `name` with all field values copied from `template`.

### `corePeriphery(name='core')`

corePeriphery() splits the nodes into a densely connected core and a
periphery that links to the core but hardly to itself (Newman, Networks,
section 14.7.3; Borgatti and Everett's discrete model): the split that
best matches the ideal pattern where every pair involving a core node
is linked and no pair of peripheral nodes is. Sets the node field
core (1 in the core, 0 outside; name= another) and returns it, with
.size (the core's size) and .fit (the correlation with the ideal
pattern). Direction is ignored.

### `correspondenceAnalysis(field, rows=None, weight=None, name='ca', layout=False)`

correspondenceAnalysis(kind) places both sides of a two-mode
network on the same map (Greenacre 1984; ORA's Correspondence
Analysis): rows (nodes whose kind is `rows`, by default its first
value) and columns (the other side) that share ties sit close
together, and the first axis is the strongest pattern in who goes
with what. It is the SVD of the standardized residuals of the row x
column table; weight= an edge field counts ties by weight.

```
correspondenceAnalysis(kind)
correspondenceAnalysis(kind, layout=true)    # also draw it
```

Coordinates go in ca1 and ca2 (name= another prefix; nodes with no
ties get none). Prints each axis's share of the inertia (how much of
the pattern it shows) and returns the two fields.

### `countPattern(pattern, at=None, name='pattern_count', without=None, **conditions)`

countPattern(pattern, name=condition, ...) counts, for every node,
the matches of a pattern it takes part in as `at` (default: the
pattern's first named node), and stores the count in a field
(pattern_count; name= another), as Cypher's COUNT { } does:

```
countPattern("(n)-(m)", m=dept == 'dept9', name="dept9_ties")
countPattern("(n)-(a)-(b)-(n)", name="triangles")
```

Conditions and without= as in match(). Returns the field.

### `cugTest(measure, models=('density', 'degrees'), field=None, samples=200, seed=0)`

cugTest("transitivity") is a conditional uniform graph (CUG) test:
is a statistic of this network unusual for random networks that share
some of its features? Each model draws `samples` random networks on
the same nodes:

```
"density"  the same number of edges, placed at random (G(n, m))
"degrees"  every node keeps its degree, edges rewired by swaps
```

measure= "transitivity", "clustering" (average local), "reciprocity",
"degreeAssortativity", "averagePathLength" and "diameter" (over pairs
that can reach each other), "components", "centralization" (Freeman's,
of degree), or with field=: "eiIndex" and "assortativity" (the nodes
keep their values, the edges move). A function works too: it gets a
networkx graph and returns a number. Returns a table, a row per
model: observed, nullMean, range95 (middle 95% of the random
networks), pGreater and pLess (shares at least / at most as extreme,
counting the observed network). Direction is kept; parallel edges
count once.

### `cycleCounts(maxLength=6, limit=5000000)`

cycleCounts(maxLength) counts the simple cycles of each length from 3
to maxLength (default 6), ignoring direction: {length: count}. In a
two-mode network only even lengths occur. The search is exhaustive;
it stops with an error after `limit` steps (try a smaller maxLength).

### `dagLevel(name='dag_level')`

dagLevel() gives each node of a directed acyclic graph its level: 0 for a
source (no incoming edges), otherwise one more than the highest level
among the nodes with an edge into it, i.e. the length of the longest path
reaching it. Useful as a layer for hierarchical drawings. Raises an
error when an edge is undirected or the graph has a cycle. Stored in
dag_level (name=...); returns the field.

### `demo(step=None)`

demo() starts a guided tour of GUESS for newcomers, from selecting
nodes to communities, what-if analysis, Altair charts, a contagion model
and a small app. Each step explains an idea and runs its code as a
normal console cell. demo() picks up where you left the tour; demo(1)
starts it again, demo(9) at step 9, demo("advanced") at the first step
of that level (basic, intermediate, advanced). If you have a graph of
your own, the tour opens the sample in a new graph tab and leaves yours alone.

### `densification(time, steps=20, show=True)`

densification(year) asks whether a growing network gets denser: as
it grows, edges e(t) ~ nodes(t)^a (Leskovec, Kleinberg & Faloutsos
2005). `time` is an edge field (a number or date); the network at time t
is the edges up to t and the nodes they touch, measured at `steps` times;
repeated ties between the same two nodes count once.
a = 1: mean degree stays the same as it grows (sparse, as most models
assume); a > 1: it densifies (1.1-1.7 in citation, patent and
collaboration networks); a = 2: a fixed share of all pairs (dense, as
graphon models imply). Returns {"a", "points"} and, when show, draws
the log-log line with its fit.

### `density()`

The share of all possible node pairs that are linked: linked pairs
divided by n(n-1)/2 (parallel edges count once, self-loops not at all).
Direction counts: when any edge is directed, linked ordered pairs
divided by n(n-1), an undirected edge linking both ways (so a -> b
alone is 1/2 of the pair, a -> b plus b -> a all of it).

### `densityMap(weight=None, radius=None, levels=4, palette='Blues', heat=True, lines=True, opacity=0.6)`

densityMap() shades the space under the graph by how crowded it is
with nodes (a heatmap) and draws contour lines around the dense areas.
densityMap(sales) weights each node by a numeric field instead of
counting it once (missing or negative values count 0).
radius= is how far each node spreads, in graph units (default: from
the spacing of the nodes); levels= is the number of contour lines, or
a list of levels as fractions of the peak, e.g. [0.25, 0.5, 0.75];
palette= any palette (palettes()); heat=false draws only the
lines, lines=false only the heat; opacity= the heat's strongest
opacity. It follows layouts and hidden nodes. removeDensityMap().

### `differenceTest(a=None, b=None, measure='strength')`

differenceTest(a, b) asks whether node a's strength really differs
from node b's, from networkStability()'s resamples (bootnet's
bootstrapped difference test): the middle 95% of the resampled
differences, significant when it leaves out 0. measure="expected
influence", or two edges with measure="edge". With no a and b it
prints every significantly different pair. Returns {"difference",
"low", "high", "significant"} (a list of them for all pairs).

### `disableExtension(name)`

disableExtension("brokerage") turns an extension off: its commands go
away now and it doesn't load at start-up, but it stays installed
(enableExtension brings it back).

### `dismantle(method='ci', target=0.1, reinsert=False, l=2, seed=0, name='attack_order', show=True)`

dismantle() removes nodes, as an attacker would, until the largest
connected piece holds at most target= of the nodes (0.1), and says
how many it took. The graph isn't changed. method= the attack:

```
"degree", "betweenness", "pagerank"   highest first, ranked once
"adaptive degree", "adaptive betweenness", "adaptive pagerank"
               ranked again as nodes go (betweenness and PageRank
               every 1% of the nodes)
"ci"           collective influence (Morone and Makse 2015), l=2
               steps out, recomputed as nodes go
"corehd"       the highest degree in the 2-core until there is no
               core, then trees cut at their centers (Zdeborova
               et al. 2016); fast and among the best
"random"       failures, for comparison
or a node field (highest first).
```

reinsert=true then puts back the removed nodes the attack didn't
need, those that join the smallest pieces first (Braunstein et al.
2016): it lowers the count for every method.
Stores the order of removal in the node field attack_order (1 =
first; attack_order >> color shows it; name= another), charts the
largest piece against the share removed, and returns {"nodes":
removed nodes in order, "removed": how many, "share": as a share of
all nodes, "auc": area under the curve up to the target (lower
means a faster break-up; the measure in Artime et al. 2024),
"curve": [(share removed, largest piece share)]}. Direction is
ignored. bestAttack() compares the methods.

### `distance(source, target)`

distance(source, target): the straight-line distance between two
nodes' positions on screen.

### `distributeNodes(axis='x', nodes=None)`

distributeNodes("x") spreads the selected nodes (all nodes if none are
selected) so their centers are evenly spaced along x between the two
outermost ones, keeping their order; distributeNodes("y") does the same
vertically. distributeNodes(axis, nodes) spreads those nodes instead.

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

driverNodes() finds a smallest set of nodes from which a linear
dynamic system on the network can be steered to any state (structural
controllability, Liu, Slotine and Barabasi 2011): the nodes left
unmatched by a maximum matching of the edges' heads to their tails.
Edges should be directed (an undirected edge counts both ways). Marks
them in the field driver (name= another), prints their share n_D and
returns them.

### `duplicate(items, dx=20, dy=20)`

duplicate(items, dx=20, dy=20) copies the nodes in items, every field,
dx and dy to the right and down, with the edges among them; it returns the
copies. A copy of bob is bob_2 (or bob_3, ...); a label that was the name
becomes the new name, one set by hand is kept. Edges to nodes outside items
are not copied. Edit mode's Ctrl/Cmd+D runs it on the selection.

### `edgeBetween(a, b)`

edgeBetween("Alice", "Bob") is the set of edges joining two nodes
(given by name or as nodes), in either direction; usually one edge,
empty when they aren't linked. edgeBetween(a, b).color = red styles it;
edgeBetween(a, b)[0] is the edge itself.

### `edgeBoostClusters(method='louvain', link='common', runs=50, share=None, threshold=None, seed=0, name='edgeboost_class')`

edgeBoostClusters() finds communities that survive missing ties
(EdgeBoost: Burgess, Adar & Cafarella 2016). It adds a random batch of
likely-but-absent ties to the network, scored by link prediction
(link="common" neighbours, "jaccard", "adamic_adar" or "local_path"),
clusters it (method="louvain", "leiden", "infomap", "walktrap" or
"labelpropagation"), and repeats `runs` times (50). Nodes grouped
together in many runs form the communities: the cutoff is the number
of runs that best separates steady groups (threshold=0.8 fixes it at
80% of runs), and nodes in no steady group of three or more join the
group they share most runs with. share=0.1 adds ties equal to 10% of
the edges each run instead of a random number. Helps most on sparse
or partly observed networks. Stores edgeboost_class (name= another).
Example: edgeBoostClusters(method="infomap", link="jaccard")

### `edgeCrossings(pairs=False)`

edgeCrossings() counts the pairs of edges that cross in the current
drawing, with edges as they are drawn: straight, routed through bends
(bundling, orthogonal routing) or curved (curvedEdges); edges sharing
a node don't count. pairs=true returns the crossing pairs instead, e.g.
for e1, e2 in edgeCrossings(pairs=true): e1.color = red. A planar
network can be drawn with no crossings; finding such a drawing is
another matter.

### `edgeData(*args)`

edgeData(field, ...) or edgeData(edges, field, ...): one row per edge
(`name` is "a-b"), with `_edge`, the edge's id, for linking.

### `edgeStrength(name='edge_strength')`

edgeStrength() measures how embedded each edge is in its neighborhood
(Auber, Chiricota, Jourdan and Melancon 2003): it counts the triangles
and squares through the edge, relative to how many there could be. Edges
inside dense groups score high; a bridge between groups scores 0, so
hiding or cutting weak edges reveals the groups (see strengthClusters).
Directions are ignored. Stored in the edge field edge_strength
(name=...); returns the field.

### `effectiveDiameter(q=0.9, samples=None)`

effectiveDiameter() is the number of hops within which 90% (q=0.9)
of the connected pairs of nodes lie, interpolated between whole hops
(Leskovec, Kleinberg, Faloutsos 2005; SNAP's definition). Less
sensitive to a few long paths than the diameter. From every node, or
`samples` random ones (by default 1000 when there are over 2000
nodes). Direction is ignored.

### `effectiveDistance(node, weight='weight', name='eff_distance')`

effectiveDistance(node) measures how 'close' every node is to
node through a travel network, as an epidemic would see it
(Brockmann and Helbing, Science 2013). From node m, the share of m's
traffic (weight) that goes to n is P; the step m -> n costs
1 - ln P, so busy routes are short and a route among many is long.
Stores the shortest total in `eff_distance` (name=...; unreachable
nodes get None) and marks the edges of the shortest-path tree in the
edge field `eff_tree`. Arrival times of real epidemics grow almost
linearly with it. Returns the field.

### `eigengenes(traits=None)`

eigengenes() returns each module's eigengene from the last
makeFromCoexpression: {module: [one value per sample]}, the
module's main up-and-down pattern. eigengenes(traits), with traits
a dict {name: [one number per sample]}, instead prints and returns
the correlation of every module with every trait and its p-value
(Fisher z), WGCNA's module-trait table.

### `eiIndex(field)`

eiIndex(field) is Krackhardt and Stern's E-I index: (external ties -
internal ties) / all ties, where internal ties join two nodes with the
same value of field. -1: every tie stays inside its group; +1: every tie
crosses groups. Returns {"overall": ..., "groups": {value: index}} (a
group's index counts the ties of its members) and stores each node's own
index in the node field ei.

### `einverse(seq)`

All edges not in seq.

### `embed(dims=8, walks=10, length=40, window=5, p=1.0, q=1.0, seed=0, name='emb')`

embed(dims=8) gives every node coordinates in `dims` dimensions such
that nodes in similar network positions are close (node2vec, Grover
and Leskovec 2016): random walks from every node (`walks` of `length`
steps; p and q bias them toward returning or exploring), then a
factorization of how often nodes co-occur within `window` steps. The
coordinates are stored in fields emb0, emb1, ... (name=...), ready for
scatterLayout(emb0, emb1), similarity searches or a classifier
(toNetworkX(), or export the table). Fine up to a few thousand nodes.

### `enableExtension(name)`

enableExtension("brokerage") turns an extension back on and loads it.

### `enrichment(seq, sets, background=None, count=10, smallest=2, show=True)`

enrichment(seq, sets) tests which sets (from readSets, or any
{name: [node names]}) are over-represented among the nodes, against
the background (default: every node in the graph that is in at least
one set). For each set it gives the overlap k of n nodes, the set's
size K among the N background nodes, the fold enrichment
(k/n)/(K/N), the hypergeometric p-value and the Benjamini-Hochberg
q-value (the false discovery rate over all sets tested). Sets with
fewer than smallest background members are skipped. Prints the `count`
rows by p-value and returns all rows as dicts, best first.

### `ergm(formula, estimate=None, samples=500, interval=None, burnin=None, seed=0)`

ergm("edges + nodematch(dept) + gwesp(0.5)") fits an exponential random
graph model to the graph: how likely each tie is given the rest of the
network and the nodes' fields. A positive estimate means networks with
more of that statistic are more likely (homophily for nodematch,
closure for gwesp). Terms: edges, mutual, sender, receiver, triangle, ttriple, ctriple,
kstar(k), istar(k), ostar(k), gwesp(decay), gwdegree(decay),
gwidegree(decay), gwodegree(decay), degree(k), isolates,
nodematch(field), nodecov(field), nodeicov(field), nodeocov(field),
absdiff(field), nodefactor(field), named as in statnet's ergm.
sender and receiver give each node (but the first) its own out-tie
and in-tie effect, so "edges + sender + receiver + mutual" is Holland
& Leinhardt's p1 model (directed networks, up to 200 nodes).
estimate="MPLE" (pseudo-likelihood, fast; the exact MLE when no term
depends on other ties) or "MLE" (MCMC, the default when one does).
samples, interval and burnin tune the MCMC. The network is directed
if any edge is. Returns the fit (fit.coef, fit.se, fit.table);
ergmGOF(fit) checks it and simulateERGM(fit) draws a network from it.
Written from the published methods (Hunter & Handcock 2006 and
others; see the manual), up to 3000 nodes.

### `ergmGOF(fit, samples=50, seed=0)`

ergmGOF(fit) checks an ERGM fit (Hunter, Goodreau & Handcock 2008):
it simulates `samples` networks from the fitted model and compares them
with the observed one on the degree distribution, edgewise shared
partners (ESP) and geodesic distances, statistics the model wasn't
fitted to. Each row gives the observed count, the simulated mean and
middle 95%, and a p-value: small p (and observed outside the range)
marks where the model misses. Returns the table.

### `estimateGraphon(k=None, show=True)`

estimateGraphon() estimates the graphon behind the graph by a
simplified sort-and-smooth (Chan & Airoldi 2014): the nodes are put in
order of degree (lowest first), the ordered adjacency matrix is cut
into k x k equal blocks (k defaults to sqrt(n)/2, at least 2), and each
block's density estimates W there. That works when nodes with
different u have different expected degrees (W's row averages
differ), the method's assumption. Returns the k x k matrix and stores
each node's block in the node field `graphon_block`; show=true draws
it as a matrix chart. As Crane (2018, chapter 6) stresses, graphon
models imply dense graphs (a positive share of all pairs tied), which
real large networks rarely are: use it for dense networks or for
teaching. Edge direction, weights and repeats are ignored.

### `exclusivity(agent='agent', task='task', knowledge='knowledge', resource='resource', relation=None, count=10)`

exclusivity() finds single points of failure among the agents of a
meta-network (see metaNetwork), as node fields:

```
knowledge_exclusivity, resource_exclusivity, task_exclusivity
    sum over its items of exp(1 - how many agents have that item):
    1 for each item only it has, less the more others share it
knowledge_access, resource_access   1 if it alone has some item and
    has a single contact, and for that contact (the access index)
```

Prints the top `count` agents and returns the knowledge_exclusivity field.

### `execfile(filename)`

Run a Gython script file in the current namespace.

### `expandLayers(field, order=None, directed=False, name='layers')`

expandLayers(kind) turns a multiplex network (one set of nodes,
several kinds of edge, told apart by the edge field `kind`) into a
multilayer one in a new graph tab: a copy of every node in each layer
it has edges in, the layer's edges between the copies, and
"interlayer" edges joining each node's copies in consecutive layers
(order= a list of the layer values; default sorted). directed=true
points the interlayer edges forward, as for time: a temporal network
where nothing travels back in time. Copies keep the node's position
and get `layer` and `original`; run isometricLayout(layer) to stack
the layers. use(name) goes back to the original (the message names it).

### `exportCluster(nodes, filename='cluster.cls')`

exportCluster(degree > 3) writes a Pajek cluster (.cls): the vertex
numbers of some nodes (a set, a list, or a BOOLEAN node field: its true
nodes), in the vertex order exportPajek uses. readCluster reads it back.
Offered as a download.

### `exportCSV(filename='edges.csv', table='edges')`

exportCSV("edges.csv") writes the edge table (Source, Target, Type, Weight,
Label and edge fields); exportCSV("nodes.csv", "nodes") the node table.

### `exportDL(filename='graph.dl')`

exportDL("graph.dl") writes the graph as UCINET DL (an edge list with
weights). UCINET ties are directed, so an undirected edge is written both
ways. Offered as a download.

### `exportDOT(filename='graph.dot', clusters='cluster', layout=True)`

exportDOT("graph.dot") writes the graph for Graphviz: positions (fixed
nodes pinned with !), sizes, shapes, colors, labels, hidden elements and
every user field; nodes are grouped into cluster subgraphs by the field
named by clusters= (default `cluster`, e.g. clusters="louvain_class").
layout=False leaves positions out so Graphviz lays the graph out itself.
makeFromDOT reads it back. Offered as a download.

### `exportExcel(filename='graph.xlsx')`

exportExcel("graph.xlsx") writes an Excel workbook with an Edges sheet
(Source, Target, Type, Weight, Label, edge fields) and a Nodes sheet (Id,
Label, node fields), as exportCSV writes them; makeFromExcel reads it
back. Offered as a download.

### `exportGDF(filename)`

Write the graph to a GDF file (offered as a download in the browser).

### `exportGEXF(filename='graph.gexf')`

Write the graph as GEXF 1.3 for Gephi (offered as a download).

### `exportGML(filename)`

Write the graph as GML (networkx, igraph, yEd, Cytoscape and Gephi read
it): fields, positions, colors and sizes. Offered as a download.

### `exportGraphML(filename)`

Write the graph as GraphML (offered as a download in the browser).

### `exportMermaid(filename='graph.mmd', direction='LR', clusters='cluster')`

exportMermaid("graph.mmd") writes the graph as a Mermaid flowchart, to
paste into Markdown (GitHub, GitLab, Notion, Obsidian) or the Mermaid
live editor: node labels and shapes, directed (-->) and undirected (---)
links with labels, dotted and thick lines, and colors as classDef
classes. direction= is TB, BT, LR or RL; nodes are grouped into
subgraphs by the field named by clusters= (default `cluster`). Mermaid
lays the chart out itself, so positions are not kept. Hidden elements
are left out. Offered as a download.

### `exportNNF(filename='graph.nnf', network='graph')`

exportNNF("graph.nnf") writes the graph as Cytoscape's nested network
format: each edge in its network (the edge field `network`, or
network=) with its interaction. Offered as a download.

### `exportPajek(filename=None, partitions=None, vectors=None)`

exportPajek("graph.net") writes the graph for Pajek: vertices with
labels and positions, directed edges as *Arcs and undirected ones as
*Edges with their weights (and time ranges). partitions= and vectors=
take node fields (one, or a list) and write a Pajek project (.paj)
instead, e.g. exportPajek("g.paj", partitions=[cluster], vectors=pagerank).
A text field is numbered 1, 2, ... in sorted order. Offered as a download.

### `exportPajekZip(filename='graph.zip', partitions=None, vectors=None, clusters=None, permutations=None)`

exportPajekZip("graph.zip") writes a zip of Pajek files: the network
(graph.net), a project with everything in it (graph.paj, which Pajek
opens in one go), and a file per node field: a partition (.clu) for
whole numbers and for text that groups nodes (fewer distinct values
than half the nodes), a vector (.vec) for decimals, a cluster (.cls)
for true/false fields. partitions=, vectors=, clusters= and
permutations= (.per) choose the fields instead, e.g.
exportPajekZip("g.zip", partitions=[dept], vectors=pagerank). Offered
as a download.

### `exportPartition(field, filename=None)`

exportPartition(cluster) writes a node field as a Pajek partition
(cluster.clu), in the vertex order exportPajek uses. A text field is
numbered 1, 2, ... in sorted order; no value is 0. Offered as a download.

### `exportPermutation(field, filename=None)`

exportPermutation(degree) writes a Pajek permutation (degree.per): each
vertex's place, 1 to n, when the nodes are sorted by the field (smallest
first), in the vertex order exportPajek uses. readPermutation reads it
back. Offered as a download.

### `exportProject(filename='project.zip', files=None, script=None)`

exportProject("work.zip") saves a project (openProject reopens it):
a zip of data files and scripts with __init__.gy as the main script.
files=[...] names the files to include (data, other scripts); without
it, the files the open graphs were loaded from. script= is the main
script, as source text or the name of a .py file; without it, every
command run this session (as saveHistory writes them). Files given by
a full path are stored by their name alone, and the script is changed
to match. Offered as a download.
Example: exportProject("study.zip", files=["edges.csv", "helpers.py"])

### `exportRDF(filename='graph.nt')`

exportRDF("graph.nt") writes the graph as RDF N-Triples (also valid
Turtle, so "graph.ttl" works): each node is a resource (its `uri` field,
or urn:guess:node:<name>) with an rdfs:label and its fields as typed
values; each edge a triple whose property is the edge's `predicate` (or
its label). Edge fields aren't written. makeFromRDF reads it back.
Offered as a download.

### `exportSIF(filename='graph.sif')`

exportSIF("graph.sif") writes the graph as Cytoscape's SIF: one line per
edge (source, interaction, target; the interaction from the edge field
`interaction`, `relation` or `predicate`, or the label) and each
unconnected node on its own. Names only: no fields or positions. Offered
as a download.

### `exportTGF(filename='graph.tgf')`

exportTGF("graph.tgf") writes the graph as Trivial Graph Format (yEd):
node names and labels, then edges with their labels. makeFromTGF reads it
back (as directed edges). Offered as a download.

### `exportTikZ(filename='graph.tex', width=8)`

exportTikZ("fig.tex") writes the graph as a TikZ picture for LaTeX,
`width` cm wide, from the node and edge fields: positions, sizes, shapes,
colors, visible labels, line styles, arrows and arcs (hidden elements are
left out). Include it with `\input{fig.tex}` after `\usepackage{tikz}` and
`\usetikzlibrary{shapes.geometric, arrows.meta, backgrounds, decorations.markings}`.
Screen-only effects (bundled edges, hulls) and annotations (drawText and other
drawings, legends) are not drawn; use the SVG export for those.
Offered as a download.

### `exportTLP(filename='graph.tlp')`

exportTLP("graph.tlp") writes the graph as a Tulip TLP file: labels,
positions, colors, sizes and every user field as properties. Tulip edges
are directed, so an undirected edge is written both ways. Offered as a
download.

### `exportVector(field, filename=None)`

exportVector(pagerank) writes a number node field as a Pajek vector
(pagerank.vec), in the vertex order exportPajek uses. Offered as a download.

### `exportVNA(filename='graph.vna')`

exportVNA("graph.vna") writes the graph as NetDraw VNA: node fields,
positions, colors, sizes, labels and hidden nodes, and ties with their
weight and text fields (number edge fields are left out: VNA reads a
tie's only number as its weight). Ties are directed, so an undirected
edge is written both ways. Offered as a download.

### `exportXGMML(filename='graph.xgmml')`

exportXGMML("graph.xgmml") writes the graph as XGMML (Cytoscape): names,
labels, every user field, positions, sizes, shapes, colors and edge
widths. makeFromXGMML reads it back. Offered as a download.

### `extensions()`

extensions() lists the installed extensions: name, version, whether
it's on, its commands, with links to turn each off or on and to remove
it. It returns a list of extensions with .name, .version, .enabled,
.loaded, .commands, .description and .error (why it didn't load).

### `extinctions(orders=('random', 'degree'), trials=10, seed=0, show=True)`

extinctions() simulates species loss in a food web: species are
removed one at a time ("primary" extinctions) and any species left
with nothing to eat dies out too ("secondary" extinctions; species
that eat nothing in the web, the basal ones, never starve). orders:
"random" (averaged over `trials`), "degree" (most connected first),
"least" (least connected first), "basal" (producers first) or a node
field (highest first). Plots the share of species surviving against
the share removed, and prints R50, the share of primary removals
that brings total losses to half the species (higher = more robust).
The graph isn't changed. Returns {order: [(removed, surviving)...]}.

### `findCycles(maxLength=5, among=None, limit=1000)`

findCycles(maxLength=5) finds directed cycles (A -> B -> ... -> A)
of up to maxLength nodes, e.g. money sent round a ring of accounts
back to where it started. among=nodes restricts the search. Each
cycle is a set of its nodes and edges (shortest first); at most
`limit` are returned. Undirected edges count both ways.

### `findDuplicates(field=None, threshold=0.85, among=None, count=50, show=True)`

findDuplicates(name) lists pairs of nodes whose values of a text
field look like the same entity: compared after normalizing (case,
accents, punctuation, word order, company suffixes and titles like
Ltd, Inc, Mr), scored 0..1 by string similarity, best first, at least
`threshold`. among=nodes restricts the search (e.g. one kind of
entity). Default field: label. Prints the first `count` pairs and
returns them all as (node, node, score) for review and mergeNodes; it
never merges anything itself.

### `findEdges(seq)`

The edges among the members of a (possibly mixed) set.

### `findMotifs(kind='fan', smallest=3, show=True)`

findMotifs("fan") finds NodeXL-style motifs, the small repeated
shapes that clutter big drawings:

```
"fan"        several leaves (nodes with one neighbor) on the same node
"connector"  several nodes linked to exactly the same 2-4 others and
             nothing else (e.g. people who all know the same two)
"clique"     groups where everyone is linked to everyone (each node
             in at most one, largest first)
```

with at least `smallest` members. Returns the groups (members only);
collapseMotifs(kind) replaces each with one meta-node.

### `findNodes(seq)`

The nodes among the members of a (possibly mixed) set.

### `fitDistribution(field='degree', xmin=None)`

fitDistribution(degree) fits a power law, a lognormal and an
exponential to the values of a numeric node field (or a list of
numbers) from xmin up, by maximum likelihood, and compares each pair
by Vuong's log-likelihood ratio test, as Clauset, Shalizi & Newman
(2009) recommend: R > 0 favors the first, and p says whether the
difference could be chance (p > 0.1: the data can't tell them apart).
With xmin left out it is chosen as fitPowerLaw does. Whole numbers
are fitted as continuous values from xmin - 1/2 (their approximation).

```
fitDistribution(degree)
fitDistribution(strength, xmin=2)
```

Returns {"xmin", "n", "powerlaw": {"alpha", "loglik"}, "lognormal":
{"mu", "sigma", "loglik"}, "exponential": {"rate", "loglik"},
"compare": [{"pair", "R", "p", "favors"}, ...]}.

### `fitEpidemic(cases=None, model='SIR', population=None, kind='incidence', show=True, seed=0)`

fitEpidemic(cases) fits a compartmental epidemic model to an
outbreak's curve by least squares, assuming a well-mixed population
(everyone equally likely to meet everyone: compare with spread() and
outbreaks() on the contact network, where clusters and hubs bend the
curve). Cases can be:

```
[3, 5, 9, ...]       counts per day (day 0 first)
{day: count}         missing days count 0
a node field         onset days, counted per day (e.g. onset, or
                     infected_at after spread(); negative = never)
nothing              infected_at from the last spread()
```

kind="incidence" (default): new cases per day; "prevalence": number
currently infected each day. model="SIR" (beta = transmission rate,
gamma = recovery rate per day) or "SEIR" (+ sigma = 1 / mean latent
period; cases counted when infected). population: N, by default the
number of nodes for a node field; for counts, estimated too (poorly
determined until the curve has turned). The fit starts at the first
case, with I0 (fitted) infected. Prints the parameters and
R0 = beta / gamma, plots observed vs fitted, and returns them
(.beta .gamma .sigma .R0 .I0 .N .rmse .fitted). Note the rates are
per day of a continuous model, not spread()'s chances per contact
per step. A few seconds for a few hundred days (SNAP's sir.cpp).

### `fitHollywood(edges=None)`

fitHollywood() estimates the Hollywood model's alpha and theta by
maximum likelihood (Crane 2018, eq. 9.13), treating the graph's edges
as a sequence of interactions: every edge counts once, parallel edges
included, a self-loop adds 2 to its node's degree, and only nodes with
an edge count. The likelihood depends only on the number of nodes, of
edges and of nodes of each degree. Returns a result with alpha, theta,
loglik, vertices, edges and exponent (1 + alpha, the implied power-law
degree exponent); fit.predictNew(m) gives the expected number of new
nodes in the next m edges. edges= fits only those edges, e.g.
fitHollywood(arrival <= 100).

### `fitNodesToLabels(seq=None, padding=4)`

fitNodesToLabels() puts each node's label inside it (labelpos =
"inside") and resizes the node to fit the label, as in a flowchart or a
Graphviz drawing; fitNodesToLabels(dept == 'dept3') does some nodes.
padding is the space around the text. Labels with line breaks
(`\n`) make taller nodes.

### `fitPowerLaw(field='degree', kmin=None, shift=0)`

fitPowerLaw(degree) fits a power law p(k) ~ k^-alpha to the values
of a numeric node field (or a list of numbers) from kmin up, by maximum likelihood (Newman,
Networks, eq. 10.9, with the -1/2 correction for whole numbers), not
by drawing a line through a log-log plot. With kmin left out it is
chosen as the value that makes the fitted distribution closest to the
data (the smallest Kolmogorov-Smirnov distance; Clauset, Shalizi and
Newman 2009). Returns {"alpha", "sigma" (its standard error), "kmin",
"n" (values in the tail), "ks"}. shift=a fits a power law in k + a
rather than k, as Price's model gives (p_k ~ (k + a)^-alpha); kmin and
the returned kmin stay in units of k. plotFrequency(degree, cumulative=true,
log=true, fit=true) draws the fit.

### `floatRange(a, b, inc)`

Like range() but for floats.

### `flowCentrality(chain, outcome=None, success=True, name='flow')`

flowCentrality(chain) stores in flow each node's share of the chains
(edges grouped by the edge field chain, e.g. possession) it takes part
in as passer or receiver (Duch, Waitzman & Amaral 2010), and returns
the field. outcome= an edge field counts only the chains in which some
edge's outcome matches success: true (default) means any true-ish
value, a list any of its values, anything else that value.

```
flowCentrality(possession)
flowCentrality(possession, outcome=shot)              # chains ending in a shot
flowCentrality(possession, outcome=result, success=["goal", "saved"])
```

name= another field.

### `focusLayout(node, group=None, shrink=10, length=50)`

focusLayout(node) puts node in the center and every other node on a
ring at its distance (in hops) from it, arranging each ring by stress
so the whole graph stays readable, not just a spanning tree (Brandes &
Pich 2011, graphlayouts' layout_with_focus). group= a node field keeps
each group in its own angular sector, shrink= degrees of gap between
sectors (10). length= the least pixels per hop; the rings are spread
further when needed so every ring has room for its nodes. Nodes not
connected to the focus stay where they are.

### `forbidLayout(margin=5)`

forbidLayout() removes node overlaps while keeping the layout's shape
(FORBID, Giovannangeli et al. 2022): it finds the smallest enlargement of
the layout from which a stress minimization can separate the nodes,
moving overlapping pairs just apart (margin between them) and keeping
the distances of the others. Nodes are treated as discs; fixed nodes
stay put. Compared with noverlapLayout(), neighborhoods and relative
positions change less.

### `generalizedCore(method='degree', mode='all', weight='weight', name='gcore')`

generalizedCore() gives each node its generalized core number
(Batagelj and Zaversnik 2002): the largest t such that the node is in
a group where every member scores at least t on the group's internal
ties. method: "degree" (the usual k-core), "sum" (sum of the weights of
ties inside: a weighted core) or "max" (strongest tie inside). mode:
"all", "in" or "out" (which ties count, for directed networks).
Stores the core number in gcore (name= another); showOnly(gcore >= t)
shows the t-core. coreness is the undirected degree version.

### `geoDistance(name='km', lat=None, lon=None)`

geoDistance() stores each edge's great-circle length in kilometres
(from its ends' latitude and longitude fields, as geoLayout finds them)
in the edge field `km` (or name=...). Use it as a cost:
shortestPath(source, target, weight=km) is the shortest route by
distance. Returns the field.

### `geoLayout(lat=None, lon=None, projection='mercator', map='auto', width=1000, land=None, borders=None, parallels=(29.5, 45.5), center=(-96.0, 37.5))`

geoLayout() places nodes by their latitude and longitude fields
(found by name: latitude/lat and longitude/lon/lng, or pass them:
geoLayout(lat, lon)) and draws a map underneath. projection:
"mercator" (default; shapes kept, high latitudes enlarged),
"equirectangular" (longitude and latitude as x and y) or "albers"
(equal-area conic; with parallels= and center=, US by default, which
suits the lower 48 states). map: "world" (land outlines), "usa" (the
states), None for no map, or "auto" (usa when every node is in the
US, else world). land= and borders= set the map's colors (default:
light or dark gray to suit the theme). The layout fits nodes into
`width` units across; nodes without coordinates are set in a row
below. Outlines: Natural Earth 1:110m, public domain.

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

graphletAgreement("other") compares this graph with another open
graph (see graphNames()) by graphlet degree distribution agreement
(Przulj 2007): for each of the 15 orbits, how alike the two
distributions of "how many nodes touch the orbit k times" are (1 =
identical, 0 = nothing in common), then their arithmetic and geometric
means. Networks of the same kind (two protein networks, say) agree more
than a network and a random graph of the same size. An orbit no node
touches in either graph counts as agreeing fully. Returns {"arithmetic",
"geometric", "orbits": the 15 agreements}. Example:
graphletAgreement("main")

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

graphletSimilar(v1) finds the nodes whose graphlet orbit counts
(their graphlet degree signature) are most like v1's, by Milenkovic and
Przulj's (2008) signature similarity: 1 means the same counts in every
orbit; orbits that other orbits don't already imply weigh more, and
counts are compared on a log scale so hubs aren't all alike. Stores
gdv_similarity on every node and returns the count most similar (not v1
itself). Nodes in the same position in the wiring tend to score high
even when far apart. Example: graphletSimilar(v1, count=5)

### `graphTests()`

graphTests() prints every test (simple, connected, acyclic, tree,
biconnected, triconnected, planar, outerplanar) as one yes/no table, with
the counts behind them; point at a count to see those nodes or edges.

### `groupAndSortBy(*d)`

Like groupBy, with the groups ordered by value.

### `groupBy(*d)`

groupBy(field) or groupBy(seq, field): groups of elements sharing a value.

### `groupEdges(by=None, count='count', **combine)`

groupEdges() turns the parallel edges between each pair of nodes
(same direction) into one edge; groupEdges(by=kind) keeps one per
pair and kind (by= a field or a list of them). Fields are combined
as you say, field="how": amount="sum", date="min" (earliest),
"mean", "max", "first", "last", "mode" (most common), "unique" (the
different values as text, e.g. "wire, cash"). weight is summed
unless you say otherwise; any other field keeps the first edge's
value. The edge field `count` (count= another name, or None) says
how many edges each stands for (grouping again adds them up).
Self-loops are grouped too. One undo step: undo() brings the
separate edges back. Returns the number of edges removed.

### `groupRepresentation(name, draw, prepare=None, legend=None, size=None, fill=True, shape=None)`

groupRepresentation("bars", draw) adds a way to draw collapsed
groups, for showGroupsAs("bars", ...). draw(group, **options) returns
marks made with Glyph.wedge, Glyph.rect, Glyph.line and Glyph.dot, in
the node's box (0 to 1 across and down); group.members, group.edges
(the links among them) and group.count(field) describe it. Optional:
prepare(groups, **options) returns the options to draw every group
with; legend(**options) the legend's [(label, color), ...]; size(n)
the node's side for n members; fill=false draws on the canvas color;
shape= a node style (2 is a circle).

### `groupRepresentations()`

The ways collapsed groups can be drawn (showGroupsAs).

### `groupStats(field, count=12, show=True)`

groupStats(louvain_class) profiles each group of nodes sharing a
value of a field: size, internal edges, density (the share of its
node pairs that are linked; parallel edges count once), boundary edges (to the rest), conductance (boundary
/ all edges touching the group: low = well separated), and the
group's most connected member. Prints the largest `count` groups and
returns a row per group, largest first; a dense, isolated group of
entities that should be unrelated is a classic red flag.

### `harden(swaps=1000, seed=0, show=True)`

harden() rewires the network to survive attacks on its hubs better,
keeping every node's degree (Schneider et al. 2011): it picks two
edges a-b and c-d at random, tries a-d and c-b instead, and keeps
the swap if the robustness R against a degree attack goes up. Tries
`swaps` swaps; the result tends toward an "onion": hubs linked to
each other, rings of lower degree around them. Prints R before and
after and returns {"before", "after", "accepted"}. Changes the
graph's edges (undo() takes it back); swapped edges lose their field
values. Direction is ignored.

### `harmonicScores(positive, negative, weight='weight', name='hscore')`

harmonicScores(positive, negative) learns from a few labeled nodes
(Zhu, Ghahramani and Lafferty 2003): the positive nodes are held at 1,
the negative ones at 0, and every other node gets the weighted average
of its neighbors. A node's score is the chance that a random walk from
it reaches a positive node before a negative one, so it says how far
each node leans to each side; e.g. seed words "good" and "bad" in a
word network give every other word a sentiment. Directions are
ignored; weight= names the edge weights. Nodes in parts of the graph
with no seed get no score (None). Stored in hscore (name=...);
returns the field.

### `help(obj=None, console=False)`

help() opens the help browser (searchable commands and examples; also
F1 or Cmd/Ctrl+K for the command palette); help(command) shows that
command's documentation in it. console=true also prints it here.
Outside the app (a Python kernel), it's printed.

### `hideDisconnected()`

Hide nodes with no edges other than self loops.

### `highest(field, count=10, seq=None)`

highest(degree) is the 10 nodes (or edges) with the largest degree,
largest first; highest(degree, 5), or highest(degree, 5, seq) within a
set. Elements without a value are left out.

### `hopPlot(samples=None, show=True)`

hopPlot() plots, for each number of hops h, the share of (node,
node) pairs that are within h hops of each other (each node counts
itself at h = 0, as in SNAP), from a breadth-first search from every
node, or from `samples` random nodes (by default 1000 when there are
over 2000 nodes). The curve flattens at the share of pairs that are
connected at all; the effective diameter (printed) is where it reaches
90% of that. Direction is ignored. Returns [(h, share), ...].

### `immediateImpact(nodes, trials=20, seed=0, perNode=False)`

immediateImpact(nodes) measures the whole network with and without
the given nodes (ORA's immediate impact: what is lost if they leave),
on a copy; the graph is not changed. Measures: nodes, edges, density,
components, largest share (of the nodes left), average distance
(between connected pairs), diameter, clustering, and Freeman's
degree and betweenness centralization. Direction is ignored.

```
immediateImpact([v1])
immediateImpact(dept == "IT")
immediateImpact(3, trials=50)      # 3 random nodes, averaged over 50 draws
```

A number removes that many random nodes `trials` times (seed=) and
gives the mean after and its spread (sd), to compare a chosen set
with chance. perNode=true also stores, per remaining node, the change
in degree and betweenness in impact_degree and impact_betweenness.
Returns a table: measure, before, after, change.

### `imputeTies(missing=None, respondent='respondent', method='reconstruct', covariates=None, imputations=1, seed=0, name='imputed')`

imputeTies() fills in the outgoing ties of non-respondents in a
directed network: people who were named by others but never filled in
the survey themselves. Leaving their ties out makes them look like
isolates who name nobody; imputing guesses them.

The non-respondents are missing= (a list of nodes) or, by default, the
nodes whose `respondent` field is false (respondent= another node
field). Any outgoing ties they already have are left alone and not
used. method= "reconstruct" (default) adds i -> j wherever j named i,
on the idea that ties are mostly mutual; ties between two
non-respondents are drawn at the observed density. "preferential"
draws ties to popular people: j is picked with chance proportional to
its in-degree + 1, about as many ties per person as the respondents
report. "model" fits a logistic model on the dyads that were observed,
tie ~ reciprocity + log(1 + target's in-degree) (+ covariates= node
fields: same value for text, absolute difference for numbers), prints
its coefficients and draws ties by its probabilities (Huisman 2009;
Krause, Huisman and Snijders 2018).

New edges get the edge field `imputed` (name= another) set to 1;
observed ones have 0, so colorize(imputed) shows them and
remove(imputed > 0) takes them out. imputations=5 draws five times and
keeps the ties drawn in at least half of them, with `imputed` the
share of draws that had the tie. seed= fixes the draws. Returns the
new edges; one undo step.
Example: imputeTies(method="model", covariates=[dept])

### `inferNetwork(time, model='netinf', edges=None, alpha=1.0, delay='exponential', horizon=None, name='inferred')`

inferNetwork(cascades) guesses who infected whom (or who copied
whom) from nothing but when each node was infected, in many
cascades (outbreaks, rumors, adoptions, citations of one idea). It
opens a new tab, `name` ("inferred"), with the current graph's nodes
(and any new names in the data) and the inferred directed edges, from
likely infector to infected, with `weight` (see below) and `rank`
(1 = strongest). Cascades can be:

```
a node field             one cascade: infected_at from spread()
                         (missing or negative = never infected)
[field1, field2, ...]    one cascade per field
[{v1: 0, v7: 2.5}, ...]  one dict of node (or name) -> time per cascade
[(c, node, time), ...]   events; c names the cascade
"events.csv"             rows cascade,node,time (or node,time: one cascade)
```

A node can be in many cascades; only the earliest time in each counts.
Models:

```
"netinf"   (default) NetInf (Gomez-Rodriguez, Leskovec & Krause
           2010): greedily adds the edges that best explain every
           cascade as a tree, each infection blamed on its likeliest
           earlier infector. edges= how many (default: as many as
           nodes seen in the cascades). weight = the edge's gain in
           log-likelihood when it was added
"netrate"  NetRate (Gomez-Rodriguez, Balduzzi & Schoelkopf 2011):
           a transmission rate for every pair, the convex maximum
           likelihood that also uses who was NOT infected (until the
           cascade's last infection, or its first + horizon: give
           the observation window when you know it, it helps).
           weight = the rate (expected transmissions per unit of
           time); keeps the edges= highest rates (same default)
```

delay: how long transmission takes, "exponential" (default; alpha is
the rate, 1 / the mean delay), "powerlaw" (alpha > 1 the exponent) or
"rayleigh". Only infections strictly later than the infector count.
If the graph you came from has edges, says how many inferred edges
it contains (precision) and how many of its edges were found (recall).
A few hundred nodes and cascades take seconds.

### `influenceMax(k, model='cascade', beta=0.1, weight=None, samples=20000, seed=0, name='influencer')`

influenceMax(5) picks the 5 seed nodes that together reach the most
nodes, on average, when something spreads from them (Kempe, Kleinberg
and Tardos 2003): who to give free samples, or whom to brief first.
model="cascade" (independent cascade, as spread(model="cascade")):
each newly reached node gets one chance, beta, to pass it to each
neighbor (weight=field: 1 - (1 - beta)**w for an edge of weight w).
model="linear" (linear threshold): each node has a random threshold
and is reached when the reached share of its neighbors (by weight)
passes it. Picks are greedy, each adding the most expected reach,
which is within 63% of the best possible set; reach is estimated from
`samples` reverse-reachable sets (Borgs et al. 2014): random nodes and
everyone who could have reached each. Directed edges are followed in
their direction. Stores `influence` (a node's own expected reach,
itself included) and `name` (1 for the first pick, 2 for the next;
0 for the rest), prints the expected reach as seeds are added
(estimated again on fresh samples, since the picks look best on the
samples they were chosen with), and returns the seeds in the order
chosen.

### `installExtension(filename, confirm=False)`

installExtension("brokerage.gy") shows what an extension would add (its
commands, any GUESS commands it takes over, its code) and a link that
installs it; installExtension("brokerage.gy", confirm=true) installs it
at once. Installed extensions load every time GUESS starts (in the browser
they're kept by this browser; in the desktop app in ~/.guess/extensions).

A file is an extension only if it starts with a docstring holding the
lines `extension: <name>` and `version: <number>` (also, optionally,
`guess: >=2.0` and `requires: <packages>`). In it, @command makes a
function a command, @command(replaces="name") takes over GUESS's command
of that name, and export(value) makes a value visible in the console;
everything else stays inside the extension. Installing a newer version
replaces the old one. See extensions(), disableExtension(), removeExtension().

### `internalLinks(field, side, name='internal')`

internalLinks(kind, side) marks the links that the projection onto
`side` doesn't need (Allali, Magnien and Latapy 2013): removing an
internal link leaves project(kind, side) unchanged, because every pair
it joins also shares another partner. Sets the edge field internal
(true/false; name= another) and each side node's internal_degree,
prints how many links are internal and how many absent links are
internal pairs (adding one wouldn't change the projection either), and
returns the internal links.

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

### `isConnected()`

isConnected() is True when every node can reach every other, ignoring
direction (weakly connected). An empty graph is not connected.

### `islands(weight='weight', smallest=2, largest=None, name='island')`

islands(weight) finds the islands of a valued network (Zaversnik and
Batagelj 2004), Pajek's way to find the cohesive parts of a big weighted
network: an island is a connected group whose internal ties (a spanning
tree of them) are all stronger than any tie leaving it. With an edge
field they are line islands; with a node field, vertex islands (every
member's value above that of any neighbor outside). Islands nest; this
keeps the largest ones with between `smallest` and `largest` members
(default: up to a third of the nodes), so each node is in at most one.
Stores island (0 = the largest, -1 = in none) and returns the islands.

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

joinCounts(field) counts the ties between each pair of values of a
node field (join counts, Cliff and Ord 1981) next to the count
expected if the values were spread at random over the nodes, their
ratio (above 1: more ties than chance) and a p-value from shuffling
the values among the nodes. It is mixingMatrix(field) with expected
counts. Direction counts when the ties are directed. Returns the
table.

### `katzCentrality(alpha=None, beta=1.0, name='katz')`

katzCentrality(alpha, beta) gives each node x = alpha A x + beta: the
importance its in-neighbors pass on (scaled by alpha) plus a free amount
beta, so even nodes no one points to count. alpha must be below 1/kappa1
(the largest eigenvalue of A; returned along with the field) for the
sum to converge; small alpha ranks nodes almost by degree, alpha near
1/kappa1 almost like eigenvector centrality. With alpha left out it is
0.85/kappa1. Edges follow their direction (undirected ones both ways).
Stores the values in the field katz (name= another) and returns it,
with .alpha (the alpha used) and .limit (1/kappa1).

### `kCloseness(k=2, mode='out', name='kcloseness')`

kCloseness(k) is closeness counting only the nodes within k steps
(radius-limited closeness): with r of the n - 1 other nodes within k
steps at total distance s, it is (r / (n - 1)) x (r / s), so a node
close to many nodes nearby scores high, and the graph beyond k steps
does not matter. mode="out" follows directed edges forwards, "in"
backwards, "both" either way (as reachCentrality).

```
kCloseness(2)
highest(kcloseness, 5)
```

Stored in kcloseness (name= another) and returned.

### `kComponents(k=2, name='kcomponent_class')`

kComponents(k) finds the k-components: the largest groups of nodes in
which every pair is joined by at least k node-independent paths (k = 1:
components; 2: bicomponents; 3: tricomponents). Unlike k-cores they need
the paths, not just the degrees. Returns them as groups, largest first,
and stores each node's in the field kcomponent_class (name= another;
-1 for none). A node can belong to more than one, e.g. a cut node
shared by two bicomponents: the field holds the largest. Direction is
ignored. Exact for k <= 2; for k >= 3 uses networkx's k_components
(Moody and White), which can be slow on big graphs.

### `keepStrongest(k=3, weight='weight')`

keepStrongest(k) removes every edge that is not among the k strongest
(by weight) of at least one of its two nodes, Pajek's "all lines except
k highest per vertex": a quick backbone for dense similarity networks.
Ties at the k-th weight are kept. undo() brings the edges back.

### `keyEntities(count=5, compare=None, agent='agent', task='task', knowledge='knowledge', resource='resource', relation=None)`

keyEntities() is ORA's Key Entities report for a meta-network (see
metaNetwork): for each class, the top `count` nodes by the measures
that matter for it -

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

A value more than 1 sd above its class's mean is marked "+".
compare= a saved state (saveState) recomputes everything there and
adds the value then and the change. Returns
{class: {measure: [{"node", "value", "high", "before", "change"}]}}.

### `keyPlayers(k, goal='reach', name='key')`

keyPlayers(5) picks a set of k nodes that together matter most
(Borgatti's key player problem, 2006), greedily one at a time as SNAP's
MaxCPGreedyBetter does: each pick is the node that improves the set's
score most. goal="reach" (default): reach the most nodes in one step
(the set plus its neighbors: group degree, e.g. who to tell so news
spreads). goal="fragment": break the network apart the most when the
set is removed, scored by the share of the remaining node pairs that
can no longer reach each other (Borgatti's F; 1 = all cut off). goal=
"closeness": be close to everyone, scored by the average of
1/distance from the set to each other node (0 if unreachable), and
reports the average distance. Marks the set in the field key (name=
another) and returns its nodes in the order chosen. Direction is
ignored. reach and fragment handle tens of thousands of nodes (fragment
recomputes the cut points for each pick: about k x a second per
100,000 edges); closeness needs a full distance table and stops at
5,000 nodes.

### `kronFit(size=2, iterations=50, samples=20, warmup=None, seed=0)`

kronFit() fits a stochastic Kronecker graph to the graph (KronFit,
Leskovec et al. 2010): a small size x size initiator matrix whose
k-th Kronecker power gives every pair of the size^k nodes its
probability of an edge (the graph is padded with isolated nodes up
to the next power of size, as SNAP does). The fit climbs the
log-likelihood by gradient steps, averaging over ways of matching the
graph's nodes to the model's (sampled by Metropolis node swaps);
samples= batches of swaps averaged per step, warmup= batches before
each (default: about 10 tries per node).
A cell 0 near 1 with small others means a core-periphery hierarchy.
Returns the fit (fit.initiator, fit.loglik) and shows the graph
against one generated from it; makeKronecker(fit) generates more.
Undirected edges count both ways. Ported from SNAP (BSD, Leskovec).

### `ksTest(field, other, nodes=None)`

ksTest(degree, other) asks whether a node field has the same
distribution in two samples, by the two-sample Kolmogorov-Smirnov
test: D is the largest gap between their cumulative distributions,
p (asymptotic) how often two samples from one distribution differ that
much. other: the name of another graph of the session (same field
there; degree, indegree and outdegree are counted from its edges), a
set of nodes, or a list of numbers. nodes= limits the first sample to
some nodes, so two groups can be compared:

```
ksTest(degree, "other graph")
ksTest(degree, dept == "B", nodes=dept == "A")
ksTest([1, 2, 3, 4], [2, 3, 4, 5])
```

Returns {"D", "p", "n1", "n2"}.

### `labelCluster(nodes, value, field='cluster', relabel=True)`

labelCluster(nodes, value, field="cluster") puts `value` in `field` for
each of the nodes (a set, or a list of node names), making the field if
needed: INTEGER for a number, VARCHAR for text; nodes not labeled hold
None. relabel=False leaves nodes that already have a value alone. The
Cluster tool writes one of these per selection. Returns the nodes labeled.

### `labelSizeBy(field, smallest=0.8, largest=2.0, transform='linear')`

labelSizeBy(field, 0.8, 2) scales labels (of nodes, or of edges for an
edge field) in proportion to a numeric field: 1 is the normal size. Sets
the labelsize field; transform as in resize ("linear", "log", "sqrt", "rank").

### `lastClick()`

lastClick() is where the display was last clicked, as (x, y) in graph
coordinates, or None before the first click.

### `latentSpace(dims=2, covariates=None, groups=None, layout=True, seed=0)`

latentSpace() fits Hoff, Raftery and Handcock's latent space model:
every node gets a position in an unseen "social space", and the chance
of a tie falls with distance, logit P(tie) = alpha - |z_i - z_j|.
Positions are stored in latent0, latent1 (one field per dimension) and
the nodes are moved there (layout=false leaves them). Prints alpha,
the log-likelihood, AIC/BIC and the AUC (how well the fitted
probabilities separate ties from non-ties), and the absent ties the
model finds most likely.

covariates=[office, seniority] adds a term per node field: for text,
1 when the two share a value ("same.office"); for numbers, the
absolute difference ("absdiff.seniority"). Their beta says how much
the field matters beyond position. groups=3 then clusters the positions
into 3 Gaussian groups, stored in latent_group (a two-stage stand-in
for Handcock et al.'s clustered model). Positions are identified only
up to rotation, reflection and shift; they are centred at 0.
Example: r = latentSpace(covariates=[gender], groups=2)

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

lesion(nodes) asks what losing some nodes would do to communication
between the rest (Grayson et al. 2016, where removing a monkey's
amygdala in silico predicted the change in its brain activity): it
computes a communication matrix with and without them, prints the
overall change, and stores in the node field lesion_effect each
surviving node's change in its mean communication with the others
(as a share: -0.2 = 20% less; name= another). measure= as in
communication; for lengths and times the sign is flipped, so
negative always means worse. The graph isn't changed. Returns the
matrix of changes.

### `loadExtension(filename)`

loadExtension("draft.gy") loads an extension for this session only,
without installing it: for trying one out while writing it (run it again
after each edit).

### `localCommunity(seeds, alpha=0.15, motif=None, name='local')`

localCommunity(v1) finds the best-separated group of nodes around one
or more seed nodes (a node, a list or a set): a random walk that keeps
jumping back to the seeds (approximate personalized PageRank,
Andersen, Chung & Lang 2006) ranks the nearby nodes, then the group
is grown one node at a time in that order and the size with the lowest
conductance (edges leaving the group / edges touching it; low = well
separated) is kept, as in Leskovec et al.'s network community
profile (2009). alpha is the chance of jumping back at each step:
larger keeps the community smaller and tighter. motif="triangle"
weights each edge by the triangles it is in and minimizes triangle
conductance instead (MAPPR, Yin, Benson, Leskovec & Gleich 2017), so
the group cuts as few triangles as possible; the seeds must then be in
a triangle. Marks the members in the field local (name= another),
charts conductance against group size, and returns the members.
Direction is ignored. Seeds in different parts of the network give
one combined group.

### `lombardiEdges(iterations=300, maxAngle=70, live=None)`

lombardiEdges() turns the edges into circular arcs, without moving
any node, so that each node's edges leave it as evenly spread as
possible (a "near-Lombardi" drawing, after the artist Mark Lombardi;
Chernobelskiy et al., GD 2011). Each edge's bend is the angle, in
degrees, at which it leaves its ends, stored in its `arc` field (0 =
straight; at most `maxAngle`). Returns lombardiness() before and after.
straightenEdges() undoes it. live=true also keeps it so: dragging a
node refits the arcs of its edges as it moves; live=false stops that
(the arcs stay).

### `lombardiLayout(iterations=400, seed=0)`

lombardiLayout() makes a Lombardi-style drawing: circular-arc edges,
with each node's edges leaving it at (nearly) equal angles. It is the
tangent-based spring embedder of Chernobelskiy et al. (GD 2011):
attraction (d - k)/d along edges and repulsion k^2/d^3 between all
pairs place the nodes, while a tangential force turns each edge's
chord so that the angles both ends want for it agree, and each
node's fan of edge tangents turns to fit; edges then get the arc
that matches (stored in `arc`, as by lombardiEdges). Returns
lombardiness() of the straight-line drawing it starts from and of
the result. Best for small and medium graphs (up to a few hundred
nodes).

### `lombardiness()`

lombardiness() scores how close the drawing is to a Lombardi drawing,
0-100: 100 when every node's edges leave it at equal angles (as
measured by their tangents, so arcs count; see lombardiEdges). Nodes
with one edge are always perfect (Chernobelskiy et al., GD 2011).

### `louvainLevels(resolution=1.0, seed=0)`

louvainLevels() runs Louvain and keeps every level it passes
through: louvain_level1 is the coarsest communities, then finer ones,
each inside one of the level above. It returns the fields from coarse
to fine, so zoomGroups(louvainLevels()) opens communities into
smaller ones as you zoom in.

### `lowest(field, count=10, seq=None)`

lowest(degree, 5): the 5 with the smallest degree, smallest first
(see highest).

### `magFit(attributes=4, iterations=20, estep=3, seed=0)`

magFit(attributes=4) fits a Multiplicative Attribute Graph model (Kim
& Leskovec 2012): every node has `attributes` hidden yes/no
attributes, attribute l being 1 with probability mu_l, and a node
links to another with probability the product over attributes of
theta_l[its value][the other's value], so each attribute can make
like link to like (large diagonal) or form a core and periphery.
Fitted by variational EM in the spirit of SNAP's MagFit (a simpler
mean-field version; see the manual). Returns the fit (fit.mu,
fit.thetas, fit.loglik, a lower bound on the log-likelihood) and
shows the graph against one generated from it; makeMAG(fit)
generates more. Undirected edges count both ways.

### `makeBlockModel(sizes, p_in, p_out=None, seed=0, layout=True)`

makeBlockModel([30, 30, 40], 0.3, 0.02) makes a stochastic block model:
nodes in groups of the given sizes, each pair inside a group joined with
probability p_in and each pair in different groups with p_out, so the
network has community structure (Newman, Networks, section 12.11.6).
p_in can instead be a matrix of probabilities between groups. The node
field `block` gives each node's group (0, 1, ...).

### `makeCompleteTree(depth=3, children=2)`

makeCompleteTree(3, 2) makes a complete (balanced) tree: a root
with `children` children, each with `children` of its own, down to
`depth` levels below the root; makeCompleteTree(3, 2) has 15 nodes.
Nodes are nd0 (the root), nd1, ... level by level; drawn with treeLayout.

### `makeConfigurationModel(degrees, simple=False, seed=0, layout=True)`

makeConfigurationModel([3, 2, 2, 1, ...]) replaces the graph with a
random network with exactly those degrees: each node gets that many
"stubs" (half-edges) and the stubs are paired up uniformly at random
(Newman, Networks, section 12.1). Some pairs make self-loops or join
nodes already joined; simple=true deletes those afterward (so some
degrees come out lower). degrees can be a node field of the current
graph, e.g. makeConfigurationModel(degree), which randomizes a network
keeping its degrees. The node field `stubs` keeps each node's intended
degree. The degrees must add up to an even number. Returns the counts of
self-loops and repeated edges. layout=false skips the force-directed
layout (for when you lay it out yourself). (GUESS's degree field counts a self-loop
once; in the book's convention it adds 2 to the degree, which is what
`stubs` holds.)

### `makeCopyingModel(n, c=3, copy=0.5, seed=0, layout=True)`

makeCopyingModel(n, c, copy) grows a directed network by node copying
(Newman, Networks, section 13.5, after Kleinberg et al.): each new node
picks an existing node at random and goes through its c out-links; each
one is copied with probability `copy`, otherwise replaced by a link to
a node chosen uniformly at random. Without any preference this gives a
power-law in-degree distribution with exponent 1 + 1/copy (it is Price's
model with a = c(1 - copy)/copy). Starts from c + 1 nodes each linking
to all the others. Fields: `born` (arrival step, on nodes and edges)
and `copied` (the index of the node copied, -1 for the first nodes).

### `makeExpectedDegree(weights, seed=0, layout=True)`

makeExpectedDegree([5.5, 3, 1.2, ...]) replaces the graph with a random
network in which each pair i, j is joined independently with
probability w_i w_j / sum(w) (at most 1), so node i's expected degree is
about w_i: the Chung-Lu model, the configuration model's cousin with
independent edges (Newman, Networks, section 12.1.2). weights can be a
node field of the current graph. No self-loops or repeated edges. The
node field `expected` keeps w. layout=false skips the layout.

### `makeForestFire(n, forward=0.37, backward=0.32, seed=0, directed=True, layout=True)`

makeForestFire(n) grows a network by the forest fire model
(Leskovec, Kleinberg & Faloutsos 2005; ported from SNAP): each new node
picks a random existing node as its ambassador and links to it, then
"burns" outwards: from every node reached it follows a random number of
that node's out-links (geometric, mean forward / (1 - forward)) and
in-links (mean backward / (1 - backward)) to nodes not yet reached,
and links to every node the fire reaches. Like real networks it gets
heavy-tailed degrees, communities and densification (edges grow faster
than nodes, so the mean degree rises) with a shrinking diameter.
forward=0.37, backward=0.32 are the paper's values; higher values give
much denser graphs. Edges point from the new node to the old one
(directed=false makes them undirected). The field `born` gives every
node's and edge's arrival step, so revealUpTo(step) replays the growth.

### `makeFromBibTeX(filename, mode='coauthor')`

makeFromBibTeX("refs.bib") builds a co-authorship network from a
BibTeX file: a node per author, linked when they wrote a paper
together; the edge weight is the number of papers they share. Nodes
get `papers` (how many papers) and `first_year` and `last_year` (from
the entries' years). "Last, First" and "First Last" are the same
person, and LaTeX accents ({\"u}, \'e) are turned into letters, so
Müller, M{\"u}ller and M\"uller match. mode="papers" makes a two-mode
network instead: papers and authors, each paper linked to its authors,
with `kind` ("paper" or "author"), ready for bipartiteLayout(kind) or
project(kind, "author"); papers get `title`, `year` and `type`
(article, inproceedings, ...). @string abbreviations are applied;
@comment and @preamble are ignored.

### `makeFromCalls(target)`

makeFromCalls("package.module") builds a call graph of a module (a
module name or a .py file): a node per function and method, an edge
from each to the functions it calls. Calls are matched by name
(f(), self.f(), cls.f(), Class.f()), so it's an approximation: calls
through variables, other modules or dynamic dispatch are missed.
Nodes get `function` (Class.name or name), `cls`, `lines`, `params`
and `public` (no leading underscore); edges get `weight`, the number
of call sites.

### `makeFromCoexpression(filename, power=None, minSize=20, mergeCut=0.25, signed=False, count=5, id=None, columns=None)`

makeFromCoexpression("expression.csv") finds co-expression modules
as WGCNA does (Zhang & Horvath 2005): one row per gene (the first
column or id= names it), one numeric column per sample. Genes are
correlated across samples and the correlations raised to a power
that makes connectivity roughly scale-free (power=None picks the
smallest of 1-10, 12, ..., 20 whose fit R^2 reaches 0.8; signed=true
keeps only positive co-expression). Topological overlap (how many
strong partners two genes share) is clustered by average linkage
and the tree cut top-down while both halves keep at least minSize
genes; modules whose eigengenes (first principal component)
correlate above 1 - mergeCut are merged. Nodes get `module` (0 =
largest; -1 = in no module, WGCNA's grey) and `kME` (correlation
with their module's eigengene: hubs are near 1); each gene is linked
to its `count` highest-overlap partners (weight = overlap).
eigengenes() then relates modules to sample traits. Up to 3000
genes: keep the most variable ones. Returns the modules.

### `makeFromCSV(filename, nodes=None, directed=False, source=None, target=None, interaction=None, weight=None, header=True, id=None)`

makeFromCSV("edges.csv") replaces the graph with a spreadsheet table as
Gephi reads it: an edge table (Source, Target[, Type, Weight, Label, ...]),
an adjacency matrix or an adjacency list. makeFromCSV("edges.csv",
"nodes.csv") also reads a node table (Id[, Label, ...]). Opening just a node
table adds its columns to the current graph's nodes (matched by Id).
Other columns become fields. Edges are undirected by default (directed=false)
unless a Type column says otherwise; directed=true makes edges without a
Type directed.

As in Cytoscape, any columns can hold the edges: source= and target=
name them (by header, or number from 0), interaction= the type of
interaction (stored in the edge field `interaction`) and weight= the
weight: makeFromCSV("ppi.tsv", source="gene_a", target="gene_b",
interaction="type"). header=false reads a table without a header row
(columns col1, col2, …; source=0, target=1 pick them).
A node table needs an Id column, or id= names the column that holds
the nodes' names (makeFromCSV("sites.csv", id="Site") adds a site
table to a network already open, matching "Tri-R Pueblo" to the node
Tri_R_Pueblo too). A name column becomes the label when there is no
Label column.

### `makeFromDL(filename)`

Replace the current graph with a UCINET DL file (fullmatrix, edgelist1, nodelist1).

### `makeFromDOT(filename)`

Replace the current graph with a Graphviz DOT file (.dot, .gv): node
and edge statements, subgraphs (cluster_* members get a `cluster` field),
default attributes; pos, color/fillcolor, label, width/height, shape,
penwidth and weight map to GUESS, other attributes become fields.

### `makeFromFolder(path='.', bundled=False)`

makeFromFolder() draws the current folder as a tree: a node per
file and folder, each linked from the folder that holds it. In the
browser the current folder holds the files you uploaded (File →
Files…); bundled=true also shows the datasets that come with GUESS.
Nodes get `kind` ("file" or "folder"), `ext` (".csv", ...) and `size`
in bytes (a folder's is the total of everything in it). Stops after
5,000 entries; symbolic links are not followed.

### `makeFromGDF(filename)`

Replace the current graph with the contents of a GDF file.

### `makeFromGenealogy(table, person='person', father='father', mother='mother', spouse=None, label=None)`

makeFromGenealogy("people.csv") builds a P-graph (White and Jorion):
a node for each couple, and an edge for each person, from their
parents' couple to their own (a single person when no spouse is
known). The table has a row per person (or per person and spouse)
with columns person, father and mother; spouse= and label= name
optional columns. table may also be a list of dicts, such as the rows
sparql() returns. Cycles in a P-graph are marriages between relatives
or children of the same ancestors through two lines: the largest
bicomponent, its "kinship core", is in node field core, and the
printout gives the share of couples in it (structural endogamy).

### `makeFromGephi(filename)`

makeFromGephi("project.gephi") replaces the current graph with the
graph in a Gephi project: nodes and edges, their columns as fields,
positions, colors and sizes, edge weights, edge types (the edge field
`relation`) and time intervals (as ranges, see showTime). Columns that
change over time become text ("3 [1920, 1925]; 5 [1925, 1930]").

### `makeFromGEXF(filename)`

Replace the current graph with a GEXF file (Gephi's format): attributes,
colors, positions, sizes, edge weights and thickness.

### `makeFromGloBI(taxa, interaction='eats', limit=500, server='https://api.globalbioticinteractions.org')`

makeFromGloBI(["Vulpes vulpes", "Lynx lynx"]) opens observed species
interactions from the Global Biotic Interactions database (GloBI):
for each taxon, what it `interaction`s (eats, preysOn, pollinates,
parasiteOf, visitsFlowersOf, ...), up to `limit` records each.
Feeding links run from food to eater, other kinds from the taxon to
its partner. Edges get `weight` (records) and `interaction`; nodes
`taxon` (the full name) and `query` (true for the taxa you asked
for). GloBI aggregates many studies with their own licenses: cite
GloBI and the sources you use.

### `makeFromGML(filename)`

Replace the current graph with a GML file (Graph Modeling Language, as
written by networkx, igraph, yEd and Cytoscape: labels, graphics x/y,
fill color, size and shape, and every other attribute as a field). For
compatibility with GUESS 2006, a GraphML (XML) file works too.

### `makeFromGraphML(filename)`

Replace the current graph with a GraphML file.

### `makeFromImports(target, external=False, tests=False, level=None)`

makeFromImports("networkx") builds the import graph of a Python
package (an installed package's name, or a folder or file of
source): a node per module, an edge from each module to each module
of the package it imports (importer -> imported). Nodes get `module`
(the dotted name), `package` (its parent package), `depth`, `lines`,
`functions` and `classes`; edges get `weight` (import statements) and
`toplevel` (false when every import between the two happens inside a
function: a deferred import, often used to dodge an import cycle).
external=true also adds the outside packages imported (`external`
true). level=k merges modules below depth k into their parent (e.g.
level=2 gives one node per subpackage). Test modules are skipped
unless tests=true. The code is parsed, never run.

### `makeFromMap(region='usa')`

makeFromMap("usa") makes the network of the lower 48 US states, an
edge wherever two share a border (touching at a single point, like
the Four Corners, doesn't count); makeFromMap("world") does the same
for countries.
Nodes get `abbrev`, `latitude`, `longitude` (and `continent` for
countries) and are placed on a map. Such networks are planar (when
each region is one piece of land), which is why four colors always
suffice to color a map. Data: Natural Earth 1:50m, public domain.

### `makeFromMatrix(filename, directed=None, threshold=0)`

makeFromMatrix("matrix.csv") reads a square table of numbers (comma,
tab or space separated) as an adjacency matrix: the number in row i,
column j is the weight of the edge from node i to node j. A first row
and/or first column of names labels the nodes (otherwise n1, n2, ...).
Cells not above threshold (0) make no edge; the diagonal is ignored.
A symmetric matrix gives undirected edges unless directed=true.
(makeFromCSV also reads a matrix whose top-left cell is empty and
whose first row and column hold the names.)

### `makeFromMermaid(filename, layout=True)`

makeFromMermaid("chart.mmd") replaces the current graph with a Mermaid
flowchart (flowchart/graph TD, LR, ...): node shapes and labels, every link
form (-->, ---, -.->, ==>, --o, <-->, with labels), chains and & groups,
subgraphs (a `cluster` field, drawn as labeled hulls), style, classDef
and class colors. Mermaid has no positions, so the chart is laid out in
layers in its own direction (layout=false scatters the nodes instead).

### `makeFromPajek(filename, network=None)`

makeFromPajek("file.net") replaces the current graph with a Pajek
network; nodes are named pajek1, pajek2, ... with the file's labels.
Arcs are directed, edges undirected, line values become `weight`.
Relation numbers (*Arcs :2 "friend") go into the edge field `relation`;
a two-mode network (*Vertices 30 10) gets a node field `kind` (1 for the
first 10 vertices, 2 for the rest), ready for project(kind, 1); time
intervals like [5-10,12-*] become ranges for showTime and rcontains.
A Pajek project (.paj) loads its first network (network=2 or
network="name" picks another) and each partition (INTEGER field),
vector (DOUBLE field), permutation (INTEGER field) and cluster (BOOLEAN
field) that fits its vertices.

### `makeFromPartialCorrelations(filename, columns=None, method='glasso', gamma=None, correlation='pearson', threshold=False, refit=False, binarize=None, id=None)`

makeFromPartialCorrelations("survey.csv") builds the network
psychologists draw between questionnaire items or symptoms: one node
per numeric column, one row per person, and an edge where two
variables are still related after every other variable is held
fixed (a partial correlation). method:
"glasso" (default) shrinks small partial correlations to zero with
the graphical lasso and picks the amount by the extended BIC
(gamma=0.5; 0 keeps more edges, 1 fewer), as qgraph's EBICglasso;
threshold=true also drops entries below a theoretical bound (fewer
false edges) and refit=true refits the chosen edges without
shrinking. "ggmModSelect" refits each candidate structure without
shrinking and then adds or drops single edges while the BIC
(gamma=0) improves: better than glasso with many people.
"pcor" keeps every partial correlation. "ising" is for yes/no
answers (0/1 columns; binarize=k turns values above k into 1):
each item is predicted from the rest by L1 logistic regression
(IsingFit; gamma=0.25). "mgm" mixes the two: logistic for 0/1
columns, linear for the rest (a mixed graphical model).
correlation: "pearson", "spearman" (ranks), "polychoric" (answers on
short scales as cut-up normal variables) or "auto" (qgraph's
cor_auto: polychoric for columns of at most 7 levels). A column
named id, text columns and rows with a blank are left out;
columns=[...] picks the variables. Edges get `pcor` (signed weight)
and `weight` (its size); nodes get `mean`, `strength` and
`expected_influence` (negative edges subtract). networkStability()
then tests how far to trust it.

### `makeFromSentences(filename, method='textrank', threshold=0.1, by='sentence', stopwords=None)`

makeFromSentences("article.txt") builds a sentence network, as
TextRank (Mihalcea and Tarau 2004) and LexRank (Erkan and Radev 2004) do
for summaries: one node per sentence (by="paragraph" or "line" for
other units), linked when they share words (common words and
stopwords=[...] left out). The weight is

```
"textrank"  the number of shared words / (log length + log length),
            the default; long, content-rich sentences come out on top
"lexrank"   the cosine of their tf-idf word vectors (0 to 1); short
            sentences can score high, e.g. lines of dialogue
```

Pairs less similar than threshold (0.1) are not linked. Nodes get
`text`, `position` (0 for the first sentence) and `words`. The
sentences with the highest pagerank are a summary; personalizedPagerank
of the sentences about a topic gives a summary focused on it.

### `makeFromSimilarity(filename, count=5, threshold=None, method='cosine', id=None, columns=None, features=None, values=None, mutual=False)`

makeFromSimilarity("profiles.csv") links each row of a feature table
to the `count` rows most similar to it (count=5), or, with threshold=t, every
pair at least t similar. The table is wide (an id column, here the
first or id=..., then numeric columns; columns=[...] picks them, and
text columns become node fields) or long, one row per (id, feature,
value): features="keyword", values="score" (values default to 1).
method: "cosine" (default; profiles pointing the same way),
"correlation" (same ups and downs), "jaccard" (shared nonzero
features), "euclidean" (close values; 1/(1+distance)) or
"brainerd-robinson" (archaeology's measure for assemblages: counts
become proportions and similarity is 1 - half the summed differences,
0 = nothing in common, 1 = the same mix; multiply by 200 for the
classic 0-200 scale). mutual=true
keeps only pairs that are in each other's top count. Edges get `weight`
= similarity. Typical uses: co-expression networks, documents by
term profile, people by votes or answers.

### `makeFromText(filename, terms=None, by='paragraph', window=None, minCount=3, maxTerms=60, caseSensitive=False, stopwords=None)`

makeFromText("story.txt", terms) builds a co-occurrence network: one
node per term, linked when two terms occur in the same paragraph
(by="sentence" or "line" for smaller units; window=k for within k
words of each other, in the same paragraph). terms is a list of names, or a dict from each
node's name to its aliases, e.g. {"Holmes": ["Holmes", "Sherlock"],
"Adler": ["Irene Adler", "Miss Adler", "the woman"]} (matching ignores
case unless caseSensitive=true). Without terms, the maxTerms most
frequent words (at least minCount times, minus common words and
stopwords=[...]) are used. Nodes get `count` (occurrences), `units`
(paragraphs etc. containing them) and `first` (the first unit, for
story order); edges get `weight`, the number of shared units (or
windows).

### `makeFromTGF(filename)`

makeFromTGF("graph.tgf") reads a Trivial Graph Format file (yEd
writes it): one node per line ("id label"), a line with just #, then
one edge per line ("source target label"). Edges are directed, as
yEd reads them; the labels become node and edge labels.

### `makeFromTLP(filename)`

makeFromTLP("graph.tlp") replaces the current graph with a Tulip TLP
file: its nodes and (directed) edges, labels, positions, colors and sizes
(viewLabel, viewLayout, viewColor, viewSize), its other properties as
fields, and each node's subgraph (cluster) in the node field `subgraph`.

### `makeFromTwoMode(filename, a=None, b=None, weight=None)`

makeFromTwoMode("paper-authors.csv", "paper", "author") reads a table
with one row per pair (a paper and one of its authors, a gene and one
of its terms, a person and an event) as a two-mode network: a node
for every value of each column, an edge for every row, and `kind` set
to the column's name, ready for bipartiteLayout(kind) or
project(kind, "author"). a= and b= name the columns (default: the
first two); weight= names a numeric column to use as edge weight.
Repeated rows add to the weight.

### `makeFromVNA(filename)`

makeFromVNA("net.vna") replaces the current graph with a NetDraw VNA
file: node attributes become node fields, each relation column of the
ties an edge field (ties are directed; a row with every relation 0 is no
tie), and the node and tie properties (x, y, color, size, shortlabel,
active) set positions, colors, sizes, labels and what's visible.

### `makeGeoPrefAttach(n, m, radius, seed=0)`

makeGeoPrefAttach(n, m, radius) grows a network in space by
geometric preferential attachment (Flaxman, Frieze & Vera 2006; ported
from SNAP): nodes arrive one at a time at random places in the unit
square, and each links to m of the earlier nodes within distance
radius, picked with probability proportional to their degree + 1
(fewer if fewer are that close; a node with none nearby stays alone).
You get hubs, like preferential attachment, but only local ones:
degrees are heavy-tailed while every edge is short, as in road,
wireless or neighborhood networks. Nodes are drawn where they landed
(x, y), so the picture shows the geometry. (SNAP puts the points on a
sphere to avoid edge effects; nodes near the square's border here have
fewer neighbors.) `born` gives each node's and edge's arrival step,
so revealUpTo(step) replays the growth. Each step compares the new node
with all earlier ones: 10,000 nodes take a few seconds.

### `makeGraphon(n, W, seed=0, layout=True)`

makeGraphon(200, W) replaces the graph with a W-random graph (Crane
2018, chapter 6): each node i gets a latent u_i drawn uniformly from
(0, 1), kept in the node field `latent_u`, and each pair i < j is
joined with probability W(u_i, u_j). W is a function of two numbers,
e.g. lambda x, y: x * y; a k x k matrix of probabilities, a step
function on k equal blocks of (0, 1); or "ranked" (W = u v). Undirected,
no self-loops. Graphon models give dense graphs (edges grow like n^2).
estimateGraphon() estimates W back. layout=false skips the layout.

### `makeGrowingNetwork(n, m=2, gamma=1.0, a=1.0, extra=0.0, remove=0.0, seed=0, layout=True)`

makeGrowingNetwork(n, m, gamma, a) grows an undirected network one node
at a time (Newman, Networks, sections 13.2 and 13.4). Each new node links
to m existing nodes chosen with probability proportional to
(degree + a)^gamma: gamma = 1 is linear preferential attachment (a
power law), gamma < 1 gives a stretched exponential, gamma > 1
"condensation" where one node gets a finite share of all edges, and
gamma = 0 is uniform attachment. extra= adds that many edges per step
(on average) between existing nodes, both ends chosen the same way;
remove= deletes that many random edges per step. Every node and edge
has a `born` step; removed edges stay in the graph, hidden, with the
step they were removed in `died` (-1 for edges still there), so
revealUpTo(step) replays additions and removals.

### `makeHierarchical(levels=3)`

makeHierarchical(levels) builds the Ravasz-Barabasi deterministic
hierarchical network (Ravasz & Barabasi 2003; ported from SNAP's
GenBaraHierar), with 5^levels nodes: start from a module of 5 (a hub
joined to a ring of 4), make 4 copies of it and link the outer nodes
of the copies to the original hub; make 4 copies of those 25, link
the nodes that are outer at every level to the main hub; and so on.
Degrees follow a power law, yet clustering stays high, and the
clustering of a node falls with its degree as C(k) ~ 1/k: hubs join
modules that aren't otherwise linked. Try
plotScatter(degree, clustering). Fields: `module` (which 5-node module,
0, 1, ...) and `level` (0 for outer nodes, 1 for a module's hub, 2 for
the hub of 25, ..., levels for the main hub nd0). Drawn as the paper's
nested squares. levels runs from 1 to 6 (15,625 nodes).

### `makeHollywood(edges, alpha=0.5, theta=1.0, seed=0, layout=True)`

makeHollywood(500, alpha=0.5, theta=1) replaces the graph with a
network grown one edge (one interaction: a call, an email, a film) at a
time by the Hollywood process (Crane & Dempsey 2018; Crane 2018,
section 9.7). Each end of a new edge, sender then receiver, is an
existing node i with probability proportional to degree_i - alpha, or a
new node with probability proportional to theta + alpha * (nodes so
far). Edges point from sender to receiver; repeated pairs stay as
parallel edges and a node may meet itself. alpha (0 <= alpha < 1) sets
the power-law degree tail, exponent 1 + alpha (sparse when alpha >
1/2); theta (> -alpha) makes new nodes more common early on. The edge
field `arrival` (1, 2, ...) is each edge's place in the sequence, so it can
be replayed. fitHollywood() estimates alpha and theta back. (The
book's finite-population regime, alpha < 0, isn't supported.)
layout=false skips the layout.

### `makeKronecker(initiator, k=None, seed=0, directed=None, isolates=True, layout=True)`

makeKronecker([[0.9, 0.5], [0.5, 0.1]], 8) replaces the graph with a
stochastic Kronecker graph of 2^8 nodes: the initiator's 8th Kronecker
power gives each pair of nodes its edge probability. Edges are placed
one at a time as in SNAP's KronGen: about sum(initiator)^k of them
(half that many when undirected), each found by descending k levels,
choosing a cell of the initiator in proportion to its value; repeats
and self-loops are drawn again. initiator can be a kronFit(...)
result, which also gives k and the direction by default. directed
defaults to true for a matrix. isolates=false leaves out the nodes no
edge reached (a fitted graph was padded with isolated nodes up to a
power of the initiator's size, so this is closer to compare).

### `makeLFR(n=250, tau1=2.5, tau2=1.5, mu=0.1, degree=10, maxDegree=None, minCommunity=20, seed=0, layout=True)`

makeLFR(n, tau1, tau2, mu) makes a Lancichinetti-Fortunato-Radicchi
benchmark network: power-law degrees (exponent tau1) and community sizes
(exponent tau2), with a share mu of each node's edges leaving its
community (Newman, Networks, section 14.6.2). mu near 0 gives obvious
communities; past about 0.5 they stop being communities at all. The
node field `community` holds the planted groups (0 = largest), to
compare with what an algorithm finds: compareClusters(louvain_class,
community). degree= is the mean degree. The construction fails for some
seeds, so up to ten seeds from seed= (default 0) are tried, the same
ones every time; if all fail, try larger communities or a lower mu.

### `makeMAG(n, mu=None, thetas=None, seed=0, directed=None, layout=True)`

makeMAG(500, [0.5, 0.3], [[[0.9, 0.4], [0.4, 0.1]], [[0.8, 0.2], [0.2, 0.8]]])
replaces the graph with a Multiplicative Attribute Graph: each of n
nodes gets binary attributes (attribute l is 1 with probability
mu[l]) and each pair is linked with probability the product over l
of thetas[l][a][b], a and b being the two nodes' values. The
attributes are kept as node fields mag0, mag1, ... (colorize(mag0)).
makeMAG(fit) or makeMAG(fit, n) generates from a magFit(...) result
(n defaults to the fitted graph's size). Sampled exactly, pattern by
pattern. directed defaults to the fit's direction, else false.

### `makeNicheModel(species=30, connectance=0.15, seed=0)`

makeNicheModel(species, connectance) builds a food web with the niche
model (Williams and Martinez 2000), which reproduces the structure of
real food webs well: each species has a niche value (0..1) and eats
every species whose niche falls in a range below its own. connectance
(links / species^2) is typically 0.05-0.3. Edges run from food to
eater; nodes get `niche` and `range`. Species left without any link
are dropped. seed= gives a different web.

### `makePriceModel(n, c=3, a=1.0, seed=0, layout=True)`

makePriceModel(n, c, a) grows a citation network by Price's model
(Newman, Networks, section 13.1): papers arrive one at a time, and each
cites c earlier papers (on average, when c isn't a whole number),
chosen with probability proportional to in-degree + a, so the
much-cited get cited more (cumulative advantage). The in-degrees end up
with a power-law tail of exponent 2 + a/c. Uses Newman's fast method:
with probability c/(c + a) copy a citation made by a random earlier
paper, otherwise pick a paper uniformly. Edges point from citing to
cited. The field `born` gives each node's and edge's arrival step (paper
k arrives at step k), so revealUpTo(step) replays the growth.

### `makeRandomBipartite(n1, n2, m=None, p=None, seed=0, layout=True)`

makeRandomBipartite(n1, n2, m) makes a random two-mode network
(SNAP's GenRndBipart): n1 nodes a0, a1, ... and n2 nodes b0, b1, ...,
and m distinct edges, each joining an a to a b chosen uniformly at
random; with p= instead of m, every a-b pair is joined independently
with probability p. Nodes get `kind` (1 for the a's, 2 for the b's,
as makeFromPajek does for two-mode files), ready for
bipartiteLayout(kind), project(kind, 1) or nestedness(kind): a null
model for affiliation networks such as the Southern Women
(makeSample("davis")). Drawn in two rows (layout=false skips that).

### `makeRandomPlanar(n=50, seed=None, drop=0.0)`

makeRandomPlanar(50) makes a random planar network: start from a
triangle and repeatedly put a new node inside a randomly chosen
triangle, joined to its three corners (a random Apollonian network).
Every face is a triangle, so it has 3n - 6 edges, the most a planar
network can have; degrees are very uneven (early nodes become hubs).
It is drawn with no edges crossing. drop=0.3 then removes about 30%
of the edges at random, keeping it connected. seed= repeats it.

### `makeRandomRegular(n, k, seed=0, layout=True)`

makeRandomRegular(n, k) makes a random network in which every node
has exactly k neighbors (no self-loops or repeated edges), chosen
uniformly among all such networks (SNAP's GenRndDegK; networkx's
random_regular_graph). The null model with no degree variation at
all: compare clustering or path lengths against it. n x k must be even.

### `makeRandomTree(n=50, seed=None)`

makeRandomTree(50) makes a random tree on n nodes, every one of the
n^(n-2) labeled trees equally likely (decoded from a random Prüfer
sequence). Such trees are long and thin: their height grows like
the square root of n. seed= repeats a tree. Drawn with treeLayout
from nd0.

### `makeRMat(n, m, a=0.57, b=0.19, c=0.19, d=0.05, seed=0, directed=True, layout=True)`

makeRMat(n, m) makes an R-MAT graph (Chakrabarti, Zhan & Faloutsos
2004; ported from SNAP): each of the m edges is placed by splitting the
adjacency matrix into four quarters again and again, going into the
top-left with probability a, top-right b, bottom-left c and
bottom-right d, until one cell is left. Uneven a, b, c, d give
heavy-tailed degrees, communities within communities and a small
diameter, like the web or social networks; a = b = c = d = 0.25 is an
ordinary random graph, and a larger a makes the hubs bigger. The
defaults are the paper's. a, b, c, d are rescaled to add up to 1. As in
SNAP, each level's probabilities get a little random noise (smoothing
the degree distribution). The matrix is 2^k wide for the smallest
2^k >= n; draws outside the n nodes, self-loops and repeats are thrown
away and redrawn, so you get exactly n nodes and m distinct edges
(directed=false: undirected). Up to about a million edges in a few
seconds.

### `makeSnapshots(time, step=None, steps=10, window=None)`

makeSnapshots(year) turns timestamped data into saved states, one
per step of time, ready for layoutStates, stateGallery, morph and
trackCommunities. time: an edge field (each edge happens at its time;
a node is there from its first edge) or a node field (an edge once
both its ends are). step= the time between states (a number, or for
dates a number of days or "12h", "2w", "3mo", "1y"); without it,
steps= even steps from the first time to the last. window= how long
an edge stays after its time (same units as step): window=step gives
disjoint slices, window=None (the default) keeps everything so far
(a growing network); a node shows while it has an edge in the window
(or, for a node field, its time is in it). Each state is saved under
its time and shows only what is there then (the rest hidden); the
graph is left showing the last one. Returns the state names.

### `match(pattern, without=None, limit=10000, distinct=True, **conditions)`

match(pattern, name=condition, ...) finds every place a pattern
occurs, as in Cypher's MATCH. The pattern is ASCII art: nodes in
parentheses, (a) or (), joined by - (any direction), -> or <-, with
a name in brackets for an edge you want to refer to: -[r]-, -[r]->.
Commas join chains, "(a)-(b), (a)-(c)"; a name used twice is the same
node. Each name can take a condition, a set (dept == 'dept4', freq >
100, v1) or a function of the element:

```
match("(a)-[r]-(b)", a=dept == 'dept4', b=dept == 'dept9', r=freq > 100)
match("(a)-(b)-(c)-(a)")                       triangles
match("(a)-(b)-(c)", without="(a)-(c)")        open triads
```

without= is a pattern over the same names that must not also occur.
Different names are different nodes. Returns the matches (each a set
of its nodes and edges, with the names as attributes: m[0].a); m.a
is everything bound to a, so m.a.color = red. The same nodes and
edges matched in another order count once (distinct=false keeps
both); at most `limit` matches.

### `matchClusters(field1, field2, contingency=False)`

matchClusters(louvain_class, infomap_class) pairs each community of
the first result with its best match in the second: the group sharing
the most members by Jaccard (shared / either), the share of the
community it holds, and how many groups of the second it is spread
over (1 = kept whole). Low Jaccard marks communities the two results
disagree on; a community over many pieces was split. contingency=true
gives the cross table instead: a row per group of the first, a column
per group of the second, counting nodes in both. Works with a field
of known groups (dept) too.

### `maxBiclique(field, by='nodes')`

maxBiclique(kind) finds a largest biclique: nodes from each side such
that every one is linked to every one on the other side (both sides
non-empty). by="nodes" maximizes the number of nodes, exactly (König's
theorem, one matching per edge); by="edges" maximizes the number of
links, by a heuristic over the common partners of pairs of nodes (the
exact problem is NP-complete). Returns its nodes and edges.

### `mergeNodes(*nodes, name=None)`

mergeNodes(a, b, ...) merges nodes that are the same entity into
the first (or name=...): every edge of the others moves to it
(parallel edges are combined, adding their weights; edges between the
merged nodes disappear), empty fields of the kept node are filled
from the others, `aliases` records the other names and labels, and
`merged` counts the nodes it stands for. One undo step. Also takes a
set or a list of pairs from findDuplicates (each pair merged).

### `messageTime(t)`

messageTime(t) shows the messages as they are at time t (paused).

### `metaLayout()`

metaLayout() places each class of a meta-network (see metaNetwork)
in its own band, ordered to reduce crossings (multipartiteLayout by
the class field, as rows).

### `metaMatrix(rows, cols, relation=None, weight=None)`

metaMatrix("agent", "task") returns (matrix, row nodes, column nodes):
the ties between two classes of a meta-network (see metaNetwork) as a
numpy matrix, a row per agent and a column per task in graph order.
Undirected ties count both ways, directed ones from the row's node to
the column's; repeated ties add up, or weight= adds an edge field
instead. relation= keeps only ties with that `relation`; without it
every tie counts except the ones composeNetworks() derived.
E.g. M, agents, tasks = metaMatrix("agent", "task"); M.sum(axis=1)
is each agent's number of tasks.

### `metaNetwork(field='nodeclass')`

metaNetwork() treats the graph as an ORA meta-network: the node field
`nodeclass` (or metaNetwork(field)) says each node's class, any
values, ORA's being agent, organization, knowledge, resource, task,
event, location and belief. A tie's type follows from its ends'
classes; an edge field `relation` tells apart several networks
between the same classes. Prints and returns the classes with their
node counts and each pair of classes (and relation) with its ties and
density; the field is remembered (and saved with the session) for
metaMatrix, composeNetworks, addTwoMode, metaStyle and metaLayout.

### `metaStyle()`

metaStyle() colors and shapes the nodes by class (see metaNetwork):
ORA's classes always get the same look (agent blue circles, task
teal hexagons, knowledge green diamonds, resource red triangles, ...),
other values the next distinct colors and polygons, with a legend.

### `minCostFlow(source, target, amount, capacity='capacity', cost='weight', name='flow')`

minCostFlow(source, target, 100) finds the cheapest way to send
`amount` units from source to target: each edge can carry up to its
`capacity` field (missing or empty = unlimited) at its `cost` field
per unit (default: weight; missing = 1). Direction is followed for
directed edges; an undirected edge can carry flow either way. Stores
each edge's flow in flow (name= another field) and returns the total
cost (an error if the amount can't get through).

### `missingData(measure='degree', kind='nodes', shares=None, trials=100, seed=0, show=True)`

missingData(betweenness) asks how much a measure can be trusted when
some of the network is missing, as archaeological networks always are
(Brughmans and Peeples, Archaeological Network Science, chapter 5;
Borgatti et al. 2006): it removes a random share of the nodes (or,
kind="edges", of the edges), computes the measure again, and compares
the surviving nodes' values with the full network's by rank
correlation (Spearman's rho: 1 = the same order, 0 = none of it).
shares= the shares removed (default 0.1, 0.2, ... 0.9), each
`trials` times (100). measure= a node field (betweenness, pagerank,
coreness, ...) or "degree". Returns a table (missing, mean rho and the
5th and 95th percentiles) and, with show=true, plots it. The graph
isn't changed.

### `modularityVitality(field, weight=None, name='vitality')`

modularityVitality(group) is how much each node adds to the
modularity of a grouping (Magelinski, Bartulovic & Carley 2021, ORA's
hub and bridge modularity vitality): modularity with the node minus
modularity without it (and its ties), the grouping unchanged.
Positive: a hub that holds its group together; negative: a bridge
whose ties cross groups (removing it makes the groups clearer).

```
modularityVitality(dept)
lowest(vitality, 5)        # the strongest bridges
```

Direction is ignored; weight= an edge field. Stored in vitality
(name= another) and returned, with .modularity.

### `moduleRoles(modules, weight=None)`

moduleRoles(community) gives each node's role in a network of
modules (Guimera and Amaral 2005), as used to find the hubs of
brain networks: module_z, how much more connected the node is
within its own module than its module-mates (a z-score), and
module_participation, how evenly its links spread over modules (0
= all in its own). The field module_role names the role:
"provincial hub" (z >= 2.5, most links at home), "connector hub"
(z >= 2.5, links spread over modules), "connector" (not a hub, but
P > 0.62) or "peripheral". modules: a node field of module labels
(from a clustering, e.g. louvainClusters()). weight= an edge field
to count link strengths.

### `motifCensus(size=3, trials=20, seed=0, directed=None)`

motifCensus() counts every connected pattern of 3 nodes (size=4: of
4 nodes; up to 6 in undirected networks) in the network, as induced
subgraphs, and compares each count with `trials` randomized copies that
keep every node's degree (edge swaps): z = (count - random mean) /
random sd. A large positive z marks a motif, a pattern far more common
than chance (Milo et al. 2002). Counting by igraph's RAND-ESU. Motif
ids are igraph's isomorphism classes; undirected patterns are named
(open triad, triangle; for 4 nodes star, path, tailed triangle, cycle,
diamond, clique). directed=None follows the graph. showMotifs() draws
every pattern with its count. Pointing at a count shows the nodes
taking part in that pattern when there are at most 200,000 patterns.
Returns a row per pattern.

### `motifClusters(motif='triangle', count=2, name='motif_class')`

motifClusters("triangle") splits the network where it cuts the fewest
motifs rather than the fewest edges (Benson, Gleich & Leskovec,
Science 2016). Each pair of nodes is weighted by the number of motif
instances containing both; the Fiedler vector of that weighted graph's
normalized Laplacian orders the nodes, and the prefix of lowest motif
conductance (motifs cut / motifs touching the smaller side) is one
cluster. count > 2 bisects again, each time the cluster with the most
motif volume, so clusters come from recursive bisection, not k-means.
motif: "edge" (ordinary spectral clustering), "triangle" (direction
ignored), or the directed three-node motifs "M1".."M13" of the
paper (M1 the cycle a->b->c->a, M4 the all-reciprocal triangle,
M5 the feed-forward loop a->b, b->c, a->c; M8..M13 are open wedges)
and "bifan" (a->c, a->d, b->c, b->d). Arrows must match exactly
(an undirected edge counts as reciprocal). Nodes in no instance get
-1; if the motifs fall into separate pieces those are split first
(conductance 0). Writes the categorical field motif_class (0 = the
largest cluster; name= another), prints each cluster's size and motif
conductance and returns the clusters. Up to 5000 nodes in motifs
(a dense eigendecomposition).

### `multiEdges(style='fan', order=None, at=None, maxSpread=0.4, expand=None)`

multiEdges(style) sets how several edges between the same two
nodes are drawn; the edges themselves don't change (groupEdges()
merges them in the data). Styles:

```
"fan"      curves spreading out (the default), at most maxSpread of
           the edge's length to each side; self-loops nest
"lanes"    straight lines side by side, like rail tracks
"merge"    one edge per pair: as wide as its edges together, in
           their most common color; the hover tip counts them
"stripes"  one band per pair made of each edge's color and width
           (color by kind first to see the mix)
"badge"    one edge with the number of edges in a bubble
"ticks"    one edge with a tick per member, placed along it by
           at= (a number or date field: earliest at the source end)
```

order=kind puts edges with the same value in the same lane on every
pair (fan, lanes, stripes). expand="click" (or "hover") opens a
merged pair into a fan on click (or while the pointer is on it).
multiEdges() goes back to the default.

### `ncpPlot(seeds=50, alpha=(0.1, 0.01, 0.002), maxSize=None, seed=0)`

ncpPlot() draws the network community profile (Leskovec, Lang,
Dasgupta & Mahoney 2009): for every group size k, the lowest
conductance (edges leaving / edges touching the group; low = well
separated) of any group of k nodes found, on log-log axes. Groups come
from personalized PageRank sweeps (as localCommunity) started at
`seeds` random nodes with each `alpha` (smaller reaches further), so
it is an estimate from above. Reading it: a curve that falls with size
means ever larger, ever better communities (as in a grid or a
well-clustered network, minimum near the cluster size); a dip at small
sizes followed by a rise, typical of large social and information
networks, means there are small well-separated communities (tens to
a hundred nodes) but no large ones -- big groups are no better
separated than random ones. The minimum is marked. maxSize limits the
sizes (default half the nodes). Only the largest connected piece is
used (Leskovec et al. do the same). Prints the best groups at the five
lowest-conductance sizes (linked) and returns rows of size,
conductance and, for those five, the nodes. Direction is ignored.

### `nestedness(field, rows=None, method='nodf', weight=None, nulls=0, seed=0, show=True)`

nestedness(kind) measures how nested a two-mode network is: in a
nested plant-pollinator network, the specialists interact with
subsets of the species the generalists interact with. kind is the
field saying which side each node is on; rows= names one side
(default: the first value). method:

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

nulls=100 also compares with 100 random networks keeping every node's
number of partners (curveball swaps, seed=; weights shuffled over the
new links for wnodf) and returns {"value", "null", "z", "p"}: p is
the share of random networks at least as nested.

### `netHOPs(probability=None, samples=100, alpha=0.5, speed=0.5, seed=0, communities=True, hulls=None, length=60, tween=0.4)`

netHOPs(probability) animates network hypothetical outcome plots
(Zhang, Adar & Hullman 2021): when each edge exists only with some
probability, it samples `samples` realizations (each edge kept
independently with its probability) and shows them one after another,
so you judge uncertainty by how often things appear: an edge, a path,
an isolate, a community. probability= an edge field (or its name), a
number, or a function of an edge; by default a field named
probability, prob or p, or weight if it lies between 0 and 1.
alpha= anchors the layout: each realization's stress layout is blended
with a reference layout of the average distances, (1 - alpha) *
own + alpha * reference (0: each on its own, 1: nodes never move).
speed= seconds per realization. tween= the share of each realization's
time spent changing to it (0.4): vanishing edges fade out, nodes
glide, new edges fade in, so it's clearer what changed; 0 jumps, as
the authors' prototype did. communities=true colors Louvain
communities matched across realizations, so the same community keeps
its color (Tableau 10); hulls="hull", "blob" or "bubble" also draws a
shape around each. Stores hops_stability (0..1: how many
realizations a node stays linked to and in a community with its most
constant partner) and hops_frequency (the share of realizations an
edge is in). Follows the authors' R code and graphlayouts'
layout_as_dynamic. Returns the animation: .play(), .pause(),
.show(k), .stop() (puts the graph back), .alpha, .speed, and
.values(f) for a statistic's distribution, e.g. h.values(nx.density).

### `netSimulator(sizes=(100, 250, 500, 1000), reps=20, seed=0)`

netSimulator() asks how many people the last
makeFromPartialCorrelations network needs (bootnet's netSimulator):
it treats that network as the truth, draws `reps` data sets of each
size from it (normal data, cut at the observed thresholds when the
columns are ordinal) and re-estimates them the same way. Prints and
returns, per size, the mean sensitivity (true edges found),
specificity (absent edges left out) and correlation of estimated
with true edge weights. Gaussian methods only.

### `networkDensity(events, bandwidth, kernel='quartic', method='equal', x='x', y='y', length=None, name='kde', count=10)`

networkDensity(events, bandwidth) estimates how densely events
(crashes, crimes, shops) lie along a street network, measuring
distance along the streets rather than as the crow flies (network
kernel density). events is a list of (x, y) points, rows with x and y
columns, or a CSV file name; each is snapped to the nearest edge.
Node positions come from the x and y fields (x=lon, y=lat for map
data); an edge's length is the straight line between its ends, or a
field: length=km (see geoDistance). bandwidth is how far, along the
network, an event's influence reaches, in the same units.
method "equal" (default; Okabe et al. 2009) splits the kernel evenly
at every junction, so each event adds exactly one to the total
(except mass lost at dead ends); "simple" (Xie and Yan 2008) uses the
shortest network distance unsplit, which over-counts near junctions.
kernel: "quartic" (default), "epanechnikov", "triangle" or "uniform".
Stores events per unit length in the edge field kde (its mean
along the edge) and the node field kde (the value arriving at
the node), name= another; returns a table of the `count` densest edges.
Example: networkDensity("crashes.csv", 300) >> table

### `networkK(events, distances=None, simulations=99, seed=0, x='x', y='y', length=None)`

networkK(events, distances) asks whether events cluster along a
network at each distance, by Okabe and Yamada's network K-function:
K(t) is the network length times the share of event pairs within
network distance t. It compares K with `simulations` (99) sets of
the same number of points spread at random along the network
(seed= for the same draw), whose lowest and highest K make the
envelope: K above it means clustered at that distance, below it
dispersed. distances: a list, or a number of steps (default 10) up to
half the largest distance between two events. events, x=, y= and
length= are as in networkDensity. Up to 3000 nodes. Returns a table of
distance, K, low, high and pattern ("clustered", "random" or "dispersed").
Example: networkK("crashes.csv", [100, 200, 400, 800], simulations=199) >> table

### `networkRegression(y, predictors, model='lag', weight=None, normalize=True)`

networkRegression(y, [x1, x2, ...]) regresses the node field y on
other numeric node fields while letting nodes influence their
neighbours (a network autocorrelation model), e.g.
networkRegression(wealth, [degree], model="lag").
model="lag" (network effects): y = rho W y + X b + e, where W y is
the average of a node's neighbours' y; rho > 0 means nodes resemble
those they are tied to beyond what the predictors explain.
model="error" (network disturbances): the errors are correlated
through the ties instead (lambda). model="both" fits both terms,
which are hard to tell apart with one W, so treat it with care.
W[i, j] is the tie from i to j: on directed graphs a node is
influenced by those it points to. weight= an edge field to use as
tie strengths; normalize=false keeps raw sums instead of averages
(rows of nodes with no ties stay zero). Nodes missing a value are
left out, with their ties. Fitted by maximum likelihood; prints and
returns coefficients with standard errors, z and p, rho/lambda,
sigma², log-likelihood, AIC and a likelihood-ratio test against
ordinary regression.

### `networkStability(boots=200, seed=0)`

networkStability() asks how far the last makeFromPartialCorrelations
network can be trusted, by redoing it on resampled people (Epskamp,
Borsboom & Fried 2018). Each edge gets `low` and `high`, the middle
95% of its pcor over `boots` resamples with replacement, and `kept`,
the share of resamples in which it appears. Then another `boots`
subsamples drop 5% to 75% of the people, and the correlation-
stability (CS) coefficient of strength and expected influence is the
largest share that can go while, in 95% of the subsamples at that
share, the centralities still correlate at least 0.7 with the full
network's. Read CS above 0.5 as stable and below 0.25 as not to be
interpreted. Returns {"strength": cs, "expected influence": cs};
differenceTest() then uses the resamples. It refits the network
2 x boots times: seconds for ten variables with glasso, longer for
many variables, polychoric correlations, ising or mgm.

### `ninverse(seq)`

All nodes not in seq.

### `nodeAnova(y, group, permutations=1000, seed=0)`

nodeAnova(y, group) asks whether the node field y differs between
the groups of a field (one-way analysis of variance), e.g.
nodeAnova(betweenness, dept). The F statistic's p-value comes from
shuffling y among the nodes. Returns the group means, the share of
variance the groups explain (r2, also as eta2, the name in
sport and psychology papers) and {"F", "nullMean", "range95",
"p", "permutations"}.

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

### `nodeRegression(y, predictors, permutations=1000, seed=0)`

nodeRegression(y, [x1, x2, ...]) regresses the node field y on
other numeric node fields (ordinary least squares), e.g.
nodeRegression(betweenness, [degree, age]). p-values come from
shuffling y among the nodes, as UCINET's node-level regression does.
Nodes missing a value are left out. Prints and returns the
coefficients, standardized coefficients, p-values and R².

### `nodeTTest(y, group, permutations=1000, seed=0)`

nodeTTest(y, group) compares the mean of the node field y between
the two values of group, e.g. nodeTTest(degree, gender). Nodes in a
network aren't independent, so the p-value comes from shuffling y
among the nodes (as UCINET's node-level t-test). Returns the two
means and {"difference" (first minus second), "nullMean", "range95",
"p", "permutations"}.

### `oddCycle()`

oddCycle(): the nodes and edges of a short cycle of odd length, the
proof that the graph isn't two-mode (an empty set if it is).

### `offspring(cases=None, show=True, name='offspring')`

offspring() reads a transmission tree (directed edges from infector
to infected) and counts how many each case infected (its outdegree).
Returns them with R (the mean), the dispersion k of a negative
binomial fitted to them (small k, below 1: a few superspreaders cause
most transmission), the share who infected no one, and the share of
transmissions caused by the top 20% of cases. offspring(cases) uses
only those cases, e.g. offspring(onset < 28); their infections count
wherever they lead. Stores the count in the field `offspring` (name=
another).

### `openProject(filename)`

openProject("work.zip") opens a project: a zip of data files and
Python or Gython scripts whose __init__.gy is the main script. Every
file is unpacked into a folder named after the zip ("work/"), then
__init__.gy runs with that folder as the working folder, so it reads
its files by their names in the zip (makeFromGDF("data.gdf"),
execfile("helpers.gy"), import helpers for .py modules). Other
scripts run only if __init__.gy runs them. Opening such a zip in the page does this.
Example: openProject("work.zip")

### `opinionInfluence(opinion, susceptibility=0.5, mode='in', weight=None, steps=None, name=None, show=True)`

opinionInfluence(opinion) settles opinions by Friedkin & Johnsen's
(1999) model, as ORA's belief propagation: each round every node
takes a mix of its neighbors' current opinions and its own starting
one, x = A W x + (1 - A) x0. W averages the neighbors (row-normalized,
by weight= an edge field if given); A is the susceptibility, a number
from 0 (never moves: keeps x0) to 1 (only listens: plain averaging,
DeGroot), or a node field of such numbers. mode="in": a node listens
to those with ties to it (undirected ties count both ways); "out": to
those it points to; "both". Nodes with no one to listen to keep
their opinion.

```
opinionInfluence(score, 0.8)
opinionInfluence(score, stubborn, mode="both")
opinionInfluence(score, 0.9, steps=10)     # ten rounds, plotted
```

Runs to convergence, or exactly `steps` rounds (then .trajectory has
each round's values, plotted for up to 30 nodes). Stored in
name + "_settled" (or name=) and returned, with .rounds and .converged.

### `oraStats(level=None)`

oraStats() gives ORA's measures of organizational architecture
(Carley 2002, as defined in the ORA User's Guide). Ties are read as a
binary matrix: an undirected edge is a tie each way.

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

With level= a numeric node field (dagLevel() makes one) or a root
node (levels = distance from it), also gives lateral links: the share
of ties between two nodes on the same level.

```
oraStats()
oraStats(dag_level)
```

Distances follow directed edges. Returns a dict.

### `outbreaks(runs=200, seeds=1, model='SIR', beta=0.3, gamma=0.1, threshold=0.5, immune=None, weight=None, steps=1000, large=0.1, seed=0, name='risk', show=True, waning=0.05, sigma=0.5, duration=None)`

outbreaks(runs) repeats spread() many times, because one simulated
outbreak is an anecdote. Each run starts from `seeds` random nodes (a
number) or from the given nodes. immune=nodes (vaccinated, isolated)
can't be infected or start an outbreak; weight=field makes long
contacts riskier (see spread). Stores each node's share of runs it was
reached in `risk` (name=...), charts the final sizes (hover a bar to see
where those outbreaks started), and returns them
(.mean, .median, .large = share of runs reaching more than `large` of
the nodes).

### `overloadCascade(seeds=1, alpha=0.2, name='failed', show=True)`

overloadCascade(seeds, alpha) runs a Motter-Lai cascade (2002), the
model of blackouts in power grids: each node's load is its
betweenness (how many shortest paths pass through it) and it can carry
(1 + alpha) times its starting load. The seed nodes fail; loads are
recomputed on what's left, and every node now over its capacity fails
too, until none is. seeds: nodes, or a number to fail that many of
the most loaded. Stores the step at which each node failed in the
field failed (0 = the seeds; name= another), prints each step and
returns {"failed": count, "share": of all nodes, "steps": , "largest":
largest piece share left, "history": [(step, failed so far, largest
share)]}. The graph isn't changed. Recomputing betweenness each step
costs about n x m: up to a few thousand nodes.

### `overviewMap(on=True)`

overviewMap() shows a small map of the whole graph in the bottom-right
corner, with a box around the part in view: click or drag in it to move
there, scroll over it to zoom. overviewMap(false) hides it. The browser
remembers the choice (also View → Overview map).

### `paramGrid(command, **params)`

paramGrid(bigAngleLayout, cosine=[0, 1, 3], sine=[0, 1]) lists the calls
for every combination of the values, as console code:
["bigAngleLayout(cosine=0, sine=0)", "bigAngleLayout(cosine=0, sine=1)",
...], ready for bestLayout, bestClusters or a for loop:
bestLayout(paramGrid(bigAngleLayout, cosine=[0, 1, 3], sine=[0, 1, 3])).
A single value is kept fixed (iterations=500); command can be code
with arguments already: paramGrid("forceAtlas2Layout(linLog=true)",
scaling=[1, 2, 5]). Join grids with +. The best* tables get a column
for each parameter that varies.

### `passMotifs(chain, order, length=3, show=True)`

passMotifs(chain, order) counts the patterns of `length` consecutive
edges (3 by default) inside each chain: the edges of a chain (grouped
by the edge field chain, e.g. possession) are put in order of the edge
field order (e.g. seq), and every run of length edges is labeled by
who appears first: A passes to B, then for three passes B -> A -> B is
ABAB, B -> A -> C ABAC, B -> C -> A ABCA, B -> C -> B ABCB and
B -> C -> D ABCD (Gyarmati, Kwak & Rodriguez 2014). An edge whose
source is not the previous edge's target breaks the run (the ball was
lost or the log has a gap), so no pattern spans it. Prints the counts
and shares (show=false: quietly) and returns {pattern: count}.

```
passMotifs(possession, seq)
```

### `pathEdges(path)`

pathEdges(path) is the set of edges along a path given as a list of
nodes (or names), e.g. pathEdges(["a", "b", "c"]).width = 4. For each
step a -> b: the edges that go that way (undirected ones, or directed
a -> b; parallel edges included), or, if there are none, any edge
joining the two. A step with no edge is skipped.

### `pathfinder(weight='weight', r=inf, q=None, distances=False, name='pathfinder')`

pathfinder(weight) finds the Pathfinder network (PFNET(r, q),
Schvaneveldt 1990), the backbone used to map co-citation and co-word
networks: an edge is kept only if no path of at most q edges joins its
ends more closely. Weights are similarities (stronger = closer, taken as
distance 1/w; 0 = no tie, never kept) unless distances=true. r sets how a path's length adds up:
infinity (default) = its longest step, 1 = the sum, 2 = Euclidean; q
(default: any number of steps) limits the paths compared. Each edge gets
the boolean field pathfinder (name= another); showOnly(pathfinder)
shows the backbone. Returns the kept edges. The default (r = infinity,
any number of steps, undirected) is fast on any size; other settings
compare all paths and handle up to 1000 nodes.

### `paths(source, target=None, length=None, via=None, avoid=None, direction='both', k=None, weight=None, limit=1000)`

paths(source, target) finds paths between nodes or sets of nodes, as
Cypher's variable-length patterns and Gremlin's repeat() do:

```
paths(v1, v40)                          all shortest paths
paths(v1, dept == 'dept9', length=(2, 4))   every simple path of 2 to 4 edges
paths(v1, length=3)                     every path of 3 edges from v1
paths(v1, v40, k=5)                     the 5 shortest (k shortest paths)
```

via= only uses those edges (freq > 50, or a function of the edge);
avoid= keeps those nodes off the path's inside (dept == 'dept1');
direction="out" follows directed edges forward (undirected edges
always count); weight= an edge field read as each edge's length
(for the shortest and k shortest). Between two sets, the shortest
are the shortest between any pair. Returns the paths, each a set of
its nodes and edges in order with .length (edges) and .cost; so
paths(v1, v40).color = red, p.shortest(), p.where(lambda p: ...),
p.length. At most `limit` paths.

### `pauseDisplay(on=True)`

pauseDisplay() stops sending changes to the graph view while you work
on a large graph: layouts stop animating (they run faster and send
nothing until they finish), and coloring, sizing and filtering update
nothing on screen. The console works as usual. pauseDisplay(false), or
the Resume button over the view, sends everything that changed in one
go and fits the view if a layout asked to. View → Pause display
toggles it.

### `pauseMessages()`

pauseMessages() stops the messages where they are.

### `permutationTest(measure, field, permutations=1000, seed=0)`

permutationTest(measure, field) compares eiIndex(field),
assortativity(field) or modularity(field) (measure= "eiIndex",
"assortativity" or "modularity") with its values when the field's
values are shuffled among the nodes, the ties staying where they are:
is the grouping really tied to the network? e.g.
permutationTest("eiIndex", dept). Returns {"observed", "nullMean",
"range95", "p", "permutations"}.

### `pivotMDSLayout(pivots=50)`

pivotMDSLayout() places nodes by PivotMDS (Brandes and Pich 2006):
classical scaling of the hop distances to 50 well-spread pivot nodes, fast
on large graphs; pivots= uses more or fewer. Each connected component is
laid out on its own and the components are packed side by side.

### `playMessages(speed=None, loop=None, at=None)`

playMessages() plays the messages (from where the clock is; from
the start once they've all arrived). speed= 2 is twice as fast;
loop=true starts over at the end; at= jumps to a time first.

### `plotFlow(field, states=None, count=12, title=None, side='bottom')`

plotFlow(community_track) draws how the groups of a node field
(communities, departments) change across saved states, as an
alluvial chart: a column per state with a bar per group, and bands for
the nodes that go from a group in one state to a group in the next,
so splits, merges and nodes changing sides show as bands dividing and
joining. Best after trackCommunities(field), whose ids stay the same
across states. Only shown nodes count; beyond count groups (12) the
smallest in each state are put together as "(other)". Pointing at a
bar or band highlights its nodes. It opens under the graph, below
the film strip (side="right": with the other charts).
plotFlow([louvain_class, infomap_class, sbm_class]) compares community
results instead: a column per field, in the graph as it is now, so the
bands show which communities the methods agree on and which one
splits or merges another's.

### `plotParallel(*fields, color=None, title=None)`

plotParallel(degree, pagerank, betweenness) draws parallel coordinates
in the dock: one line per node across an axis per numeric node field,
each axis scaled to its own min–max (labeled in real values). Lines
take their node's color, or color=field. Dragging along an axis draws a
box that selects the nodes in that range and grays the other lines;
drag the box to move it, and boxes on several axes must all hold
(double-click clears one). Pointing at a line highlights its node. With no
fields, the graph's numeric fields (up to 6). Draws at most 1000 nodes
(a random sample); a brush still selects every matching node.

### `plotScatterMatrix(*fields, title=None)`

plotScatterMatrix(degree, pagerank, betweenness) shows a scatter plot
for every pair of numeric node fields, one dot per node in its color.
Dragging a box in any cell selects the nodes in it and grays the others
in every cell (double-click clears). With no fields, the graph's numeric
fields (up to 4). Draws at most 8000 dots in all (a random sample of
nodes); a brush still selects every matching node.

### `plotSpectrum(matrix='laplacian')`

plotSpectrum() charts the eigenvalues of the Laplacian (or
"adjacency", "normalized") in order, one dot each: count the zeros
to count components; a small second eigenvalue means the network
nearly splits in two.

### `plotTrajectory(nodes, measure='degree', states=None, count=12)`

plotTrajectory(v1) charts how a node changes across saved states:
a line per node through the states, of measure: "degree" (its shown
edges in each state) or any numeric node field as it was saved
(pagerank, if you ran it before each saveState). nodes: a node, a
list or a query (the first count, 12). A node not shown in a state
has no point there.

### `plotUpset(*sets, max=40, title=None)`

plotUpset(fruit) draws an UpSet plot in the dock: how many nodes (or
edges) have each exact combination of sets. A set is an item of a
list field (plotUpset(fruit): one set per fruit), a field of overlapping
groups such as cpm_classes ("0;2": one set per group), a true/false field,
or a query or set of elements (plotUpset(fruit, degree > 5)). Bars on
top count each combination (largest first, at most max=); the dots
below show which sets make it up; bars beside count each set. Pointing
at a bar or a column of dots highlights its elements, clicking selects
them (shift-click adds), right-click gives the selection menu.
Elements in none of the sets aren't counted.

### `polyominoLayout(spacing=None)`

polyominoLayout() packs the connected components tightly around the
largest (Freivalds et al. 2001): each component's nodes and edges are
drawn onto a grid of cells and, biggest first, it goes to the place
nearest the center where its cells meet no others, so small components
fill the gaps of larger ones. Components keep their own layout and are
only moved. spacing= sets the least gap between components (default: the
typical node size).

### `potentialErrors(similarity=0.5, agent='agent', task='task', knowledge='knowledge', relation=None)`

potentialErrors() lists agent pairs of a meta-network (see
metaNetwork) who would be expected to interact - they share a task,
or their knowledge overlaps (Jaccard similarity >= similarity) - but
have no tie, where coordination may fail. Each row shows the shared
tasks, the knowledge similarity and the expertise each could get from
the other (share of what one lacks that the other knows), the
measures ORA's Potential Errors report uses. Returns a list of dicts.

### `powerGraph(minEdges=4, show=True, name='powernode')`

powerGraph() compresses the network into power nodes (sets of nodes)
and power edges (Royer et al. 2008): a power edge between two power
nodes stands for all the links between them (a biclique, or a star
when one side is a single node), and a power node joined to itself for
a clique. Candidates are each node's neighbors and the common
neighbors of pairs; the power edge covering most links not yet covered
is taken, while it covers at least minEdges. Prints the edge
reduction, numbers the power nodes in the field powernode (name=
another; a node keeps its first), draws them (show=false skips) and
returns one set per power edge: its nodes and the links it covers.

### `qapCorrelation(x, y, permutations=1000, seed=0)`

qapCorrelation(x, y) is the correlation between two relations over
all pairs of nodes, e.g. qapCorrelation(freq, (dept, "same")): do
frequent ties join people of the same department? A relation is
"edges", an edge field, another graph's name, a matrix
(communication(...), readMatrix(...)), or a node field made
dyadic: (field, "same"), (field, "difference"), (field, "sender") or
(field, "receiver"). The p-value comes from relabeling the nodes of
y at random (QAP, Krackhardt 1988), which keeps each relation's
structure intact; permutations= how many, seed= for repeatable
results. Returns {"r", "nullMean", "range95", "p", "permutations"}.

### `qapRegression(y, predictors, permutations=1000, seed=0, method='dsp', logistic=False)`

qapRegression(y, [x1, x2, ...]) regresses one relation on others
over all pairs of nodes (MR-QAP), e.g.
qapRegression("edges", [freq, (dept, "same")]). Relations are given as
in qapCorrelation. p-values come from node permutations:
method="dsp" (the default) permutes each predictor's part that the
others don't explain (double semi-partialling, Dekker, Krackhardt and
Snijders 2007), which stays reliable when predictors are correlated;
method="y" permutes y (Krackhardt 1988). logistic=true fits a
logistic regression, for 0/1 ties (y counts as 1 where it is above
0). Prints and returns the coefficients, standardized coefficients
(odds ratios when logistic), p-values and R² (McFadden's when
logistic).

### `rankFromPreferences(prefs, smooth=1.0, weight=None, name='rank')`

rankFromPreferences(prefs) scores every node so that preferred nodes
score higher, and nodes linked in the network score alike (ranking on
graph data, Agarwal 2006): it minimizes the squared misses
sum w (f(a) - f(b) - 1)^2 over the preferences plus smooth x
sum over edges of weight x (f(u) - f(v))^2. prefs: a set of directed
edges (each from the preferred node; edges of another graph work by
name) or a list of (better, worse) or (better, worse, weight) pairs
of nodes or names. Nodes without preferences get scores from their
neighbors. Stores the score in rank (name= another), prints how many
preferences it keeps, and returns the field.

### `rankIntervals(expected=True, samples=1000, seed=0, count=10)`

rankIntervals() gives each node the best and worst rank (1 = most
central) it can have under any centrality index that respects
neighbourhood inclusion (see dominance()): rank_best is 1 + the
number of nodes that dominate it, rank_worst is the number of nodes
minus the number it dominates; tied nodes share an interval. With
expected=True it also stores rank_expected, the average rank over all
rankings consistent with the order: counted exactly up to 16 nodes,
estimated above that from `samples` draws of a random-swap Markov
chain (seed= for repeatable numbers). The estimate is rough: on a few
dozen nodes it is typically within half a rank, and on thousands of
nodes the chain mixes slowly, so read it as a coarse ordering. Prints
how many nodes have a fixed rank and returns a table of the `count`
nodes by expected rank (by best rank with expected=False).
Example: rankIntervals(samples=2000).

### `rankNodes(name='rank', alpha=0.0, endorsements=False)`

rankNodes() places the nodes of a directed network on a ladder so that
edges mostly point the same way (Newman, Networks, section 14.7.4): the
SpringRank method (De Bacco, Larremore and Moore 2018), where each edge
i -> j is a spring pulling i one unit above j, as in dominance networks
(i beat j) or who-hires-whose-graduates (j hired from i).
endorsements=true reads each edge the other way, j above i, for links,
citations or votes, where pointing to someone ranks them up. Sets the
node field rank (higher = above; name= another) and returns it, with
.agreement: the share of edges that agree with the ladder. alpha > 0
pulls ranks toward 0 (useful when the network is in pieces).

### `readCluster(filename, name=None)`

readCluster("core.cls") reads a Pajek cluster, a list of vertex numbers,
as a BOOLEAN node field (true for its vertices) and returns those nodes.
name= names the field (default: the file's name).

### `readMatrix(filename, label=None)`

readMatrix("fc.csv") reads a square table of numbers (comma, tab
or space separated), e.g. functional connectivity, as a matrix over
the graph's nodes: rows and columns match the nodes by name when the
first row is a header of names, else in the graph's node order.
Returns a matrix like communication() does (m.row(v), m.show(),
qapCorrelation(m, ...)).

### `readPartition(filename, name=None)`

readPartition("groups.clu") adds a Pajek partition as an INTEGER node
field, one value per vertex in Pajek order (pajek1, pajek2, ... for a
graph from makeFromPajek). name= names the field (default: the file's name).

### `readPermutation(filename, name=None)`

readPermutation("order.per") adds a Pajek permutation as an INTEGER node
field: each vertex's place in an order (1 to n, each once), in Pajek vertex
order, e.g. for sortBy(order) or circleLayout(order). name= names the field
(default: the file's name).

### `readSets(filename, item=None, set=None, where=None)`

readSets("go.csv") reads a table with one row per (item, set) pair,
e.g. gene,term, into {set: {items}} for enrichment(). item= and set=
name the columns (default: the first two); where={"aspect": "process"}
keeps only matching rows. A row's set may list several, separated by
";" or "|".

### `readVector(filename, name=None)`

readVector("sizes.vec") adds a Pajek vector as a DOUBLE node field, one
value per vertex in Pajek order. name= names the field (default: the file's name).

### `reconnectEdge(edge, end, node)`

reconnectEdge(e, bob, jane) moves the end of edge e that is at bob over to
jane, keeping its direction and fields (it is a new edge; e is removed).
Returns the new edge. In Edit mode, dragging an edge's end runs it.

### `relationalEvents(events, stats=None, covariates=None, controls=None, seed=0)`

relationalEvents(time) fits a relational event model (Butts 2008):
why the next event (an email, call or message) went from this sender
to this receiver rather than any other pair. Events are the edges
(sender -> receiver) at their edge field `time` (numbers or dates),
a list of (sender, receiver, time), or a CSV file of
sender,receiver,time rows. Every ordered pair of nodes that takes
part in some event could have been next; each term below raises or
lowers a pair's chance, counted over the events strictly before:

```
inertia       i has sent to j before (habit)
reciprocity   j has sent to i before (returning the favour)
senderOut     i has sent many events (busy senders)
receiverIn    j has received many (popular receivers)
transitivity  how many k with i -> k -> j (a friend's contact)
```

Counts enter as log(1 + count). stats= picks some of these (a
name or a list). covariates= node fields: a numeric field adds
"sender x" and "receiver x" terms, any other adds "same x" (1 when
both ends share the value). The full risk set has n(n-1) pairs per
event; on big data (or with controls=k) each event is compared with
k pairs drawn at random instead (case-control sampling; seed= fixes
the draw), which estimates the same coefficients with wider
errors. Prints and returns coefficients, standard errors, z, p and
exp(coef), the factor by which one unit of the term multiplies a
pair's rate.
Example: relationalEvents(time, covariates=["dept"])

### `reloadExtensions()`

reloadExtensions() loads every installed extension again: in the desktop
app it reads ~/.guess/extensions anew, so edits to the files there take effect.

### `remove(seq)`

Remove nodes and/or edges (a node takes its edges). Undo with add(...).
As in the original, a removed node's name still refers to it, so
add(name) or addNode(name) puts it back.

### `removeComplete(seq)`

Remove nodes and/or edges permanently (they cannot be re-added).

### `removeDensityMap()`

removeDensityMap() takes away the density map (densityMap()).

### `removeDisconnected()`

Remove (and return) nodes with no edges other than self loops.

### `removeEdge(e)`

Remove one edge.

### `removeExtension(name, confirm=False)`

removeExtension("brokerage") offers to uninstall an extension (a link
that does it); removeExtension("brokerage", confirm=true) does it at once.
Its commands go away and its code is deleted from this browser or folder.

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

### `removeSelfLoops()`

Remove (and return) all edges whose endpoints are the same node.

### `renameNode(node, name)`

renameNode(bob, "robert") gives a node another name: the variable bob
becomes robert, and a label that was the name follows it. Refused when
another node or a command already has that name. Undo puts it back.
In Edit mode, the name field in Properties runs it.

### `report(filename=None, count=5)`

report() writes a one-page summary of the graph: size, density,
components, degree distribution, path lengths, clustering,
assortativity, the `count` nodes by degree, betweenness and PageRank,
and the communities if any have been found (louvain_class,
leiden_class, infomap_class). report("summary.html") saves it as a web
page (offered as a download in the browser) and report("summary.md")
as Markdown; with no name it's printed. Returns the Markdown.

### `resize(field, smallest=None, largest=None, transform=None, which=None)`

resize(field) sizes nodes (or edge widths, for an edge field) by a
field, choosing what suits it:

```
the scale      numbers in proportion to their value, with a sqrt or
               log transform when they are skewed (degree, pagerank);
               text, true/false and group ids evenly by rank
the sizes      from the layout: nodes between about a fifth and two
               thirds of the typical spacing between them, edges
               from 0.5 to a few units wide
```

Override any of it: resize(degree, 5, 40), resize(pagerank,
transform="log"); transform is "linear", "log", "sqrt" or "rank"
(evenly spaced distinct values). which="width" or "height" sizes only
that side of the nodes (degree >> width).

### `resizeRandom(field, smallest, largest)`

Give each distinct value of field a random size (or edge width) between smallest and largest.

### `resolutionSweep(resolutions=None, runs=5, seed=0, chart=True)`

resolutionSweep() runs Louvain at a range of resolutions (0.25 to
4) to show communities at every scale, past modularity's resolution
limit: for each, the number of communities, the modularity (at
resolution 1), the stability (mean NMI between `runs` runs with
different seeds; 1 = every run agrees) and the change from the
previous resolution (1 - NMI; 0 = the same communities). Resolutions where stability is high and
the change small are robust scales; louvainClusters(resolution=r)
then keeps one. resolutions= your own list. chart=true also plots
stability and communities against resolution.

### `reverseEdges(seq=None)`

reverseEdges() turns every directed edge around (Pajek's Transpose);
reverseEdges(seq) only those edges. Fields are kept; undirected edges
stay as they are. Returns the new edges; undo() turns them back.

### `ricciLayout(iterations=10, length=50)`

ricciLayout() lays the graph out by Ricci flow (Ni et al. 2019): each
round, every edge's length changes by its Ollivier-Ricci curvature
(see the ricci field), so bridges between groups stretch and edges
inside groups shrink; after `iterations` rounds the lengths are laid
out by stress. Communities come apart, joined by long ties. The final
lengths go in the edge field ricciflow (average 1), e.g.
(ricciflow > 2).color = red marks the stretched bridges. Direction
and weights are ignored; it solves one small transport problem per
edge per round, so it suits graphs up to a few thousand edges.

### `richClub(normalized=True, trials=5, seed=0, show=True)`

richClub() asks whether the well-connected nodes are densely linked
to each other: for each degree k, the rich-club coefficient is the
density of the links among nodes with degree > k. normalized=True
divides it by the same coefficient in degree-preserving random
networks (averaged over `trials`): above 1 = a rich club (hubs prefer
each other, as in airline or scientific elites), below 1 = hubs avoid
each other. Prints a table and returns {k: value}.

### `robustness(orders=('random', 'degree'), trials=5, seed=0, show=True, target=0.5, edges=False, measure='largest', second=False)`

robustness() asks how the network falls apart as nodes fail: for
each way of removing nodes it gives the share of nodes still in the
largest connected piece after removing each share of them, and plots
the curves. orders: "random" (failures; averaged over `trials`
random orders), "degree", "betweenness" or "pagerank" (attacks,
ranked once at the start), "adaptive" or "adaptive degree", "adaptive
betweenness", "adaptive pagerank" (ranked again as nodes go), "ci",
"corehd" (as in dismantle), or a node field (highest first). The
graph isn't changed. Returns {order: [(removed share, largest-piece
share), ...]} and prints, for each order, the robustness R (the
mean largest-piece share over all removals, Schneider et al. 2011;
0.5 at best, lower is more fragile) and the share removed at which
the largest piece drops below target= (half). Many real networks
shrug off random failures but break quickly under attack.
second=true also charts the second-largest piece, dashed: it peaks
where the network breaks apart. measure="efficiency" charts global
efficiency (mean 1/distance over pairs, as a share of its starting
value) instead of the largest piece, at 40 points. edges=true attacks links instead: orders
"random", "betweenness", "adaptive betweenness" (edge betweenness)
or an edge field, against the share of links removed.

### `roleClusters(count=4, seed=0, name='role_class')`

roleClusters(count=4) groups nodes by the part they play in the
graph's structure (GraphWave signatures, as roleEmbed, grouped by
k-means): hubs with hubs, bridges with bridges, peripheral nodes with
each other, wherever they are. Unlike communities, a role's nodes
need not be connected. Stores role_class (0 = the largest role) and
returns the roles, largest first; colorize(role_class) shows them.
similarTo(v, method="role") ranks the nodes most like one node.

### `roleEmbed(dims=8, name='role')`

roleEmbed(dims=8) gives every node coordinates that describe its
position in the graph's structure rather than where it is: nodes
playing the same part (the hubs of different clusters, bridges,
leaves on the periphery) get close coordinates even when they are far
apart. GraphWave (Donnat et al. 2018): how heat placed on a node
spreads over the graph, summarized and reduced to `dims` principal
components, stored in fields role0, role1, ... (name= another prefix).
embed() instead puts nodes that are near each other close together.
Up to 2000 nodes; direction and weights are ignored.

### `rolxRoles(count=None, iterations=3, seed=0, name='rolx')`

rolxRoles() finds structural roles that explain themselves (RolX,
Henderson et al. 2012, as in SNAP): every node is described by
ReFeX features (degree, edges inside and leaving its ego network,
and the totals and means of its neighbors' features, recursively
for up to `iterations` rounds, dropping near-duplicates), and those
are split by non-negative matrix factorization into roles. Each node
belongs to every role in some share: its main role is in field rolx
(0 = the largest role) and its shares in rolx0, rolx1, ... (0..1,
summing to 1), so pieChart([rolx0, rolx1, rolx2]) draws them.
count=None picks the number of roles (2..8) by minimum description
length; or give it. Each role is explained by the features where its
members are well above or below the graph's average, with a tag
(hub, clique member, peripheral, bridge) when clear. Returns the roles,
largest first (.explain, .memberships, .features); colorize(rolx).
Unlike roleClusters (GraphWave, hard clusters), roles are soft and
described. Direction counts only for in/out degree.

### `sampleGraph(n, method='forestfire', seed=0, name=None, seeds=None)`

sampleGraph(100) opens a sample of about 100 nodes of the current
graph in a new tab (keeping fields, positions and look; use() goes
back) and shows how it compares with the whole: nodes, edges, mean
degree, clustering and components. Methods (Leskovec & Faloutsos 2006):

```
"forestfire"  (default) burn outwards from a random node, following
              a geometric number of each reached node's links
              (mean 2.3, ignoring direction), restarting elsewhere
              when the fire dies; the sample keeps the edges among
              the burned nodes. Best at keeping degree and
              clustering shapes
"randomwalk"  walk from a random node, flying back to it with
              probability 0.15 a step (jumping to a new start if
              stuck); edges among the visited nodes
"nodes"       n nodes chosen at random and the edges among them
              (sparser than the original)
"edges"       random edges and their ends, until about n nodes
              (keeps only the chosen edges; favors hubs)
```

and the schemes of survey and measurement studies (Crane 2018, ch. 3):

```
"snowball"    from `seeds` random people, ask each for their
              contacts, then ask those, wave by wave, until about
              n nodes; the last wave isn't asked, so ties among
              its members are missing
"ego"         random egos, each with their contacts and the ties
              among those (the ego networks a survey collects)
"traceroute"  shortest paths from `seeds` random sources to random
              targets (as traceroute maps the Internet), keeping
              only the edges on the paths; it makes even a random
              graph's degrees look heavy-tailed
```

seeds: the number of starting points for snowball and traceroute
(default 1 and 3).

### `sbmClusters(count=2, degreeCorrected=True, restarts=5, seed=0, name='sbm_class')`

sbmClusters(count) divides the nodes into count groups by fitting a
stochastic block model by maximum likelihood (Newman, Networks,
section 14.4; Karrer and Newman 2011): the groups that make the
observed edges most probable. degreeCorrected=True (the default)
allows hubs and small nodes in the same group; the plain model
(False) tends to put hubs in one group and everyone else in another,
as on the karate club. Uses Kernighan-Lin passes of single-node moves
from `restarts` random starts and keeps the best. Stores the groups in
sbm_class (0 = largest; name= another field) and returns them, with
the fit's log-likelihood in .loglik.
count=None chooses the number of groups too, by minimum description
length (Peixoto 2013): the fit plus the cost of describing the model,
so more groups must earn their place; it tries 1 to sqrt(n) (at most
12), printing each one's description length (lower is better).
Edge direction and self-loops are ignored. Meant for networks of up to
a few hundred nodes.

### `scaleUp(filename=None, known=None, hidden=None, N=None, method='ratio', visibility=1.0, samples=1000, seed=None, id=None, name='netsize')`

scaleUp("survey.csv", known={"michael": 4000, "teachers": 9000},
hidden="drug_users", N=1000000) estimates hidden population sizes by
the network scale-up method, from answers to "how many X do you
know?". Each row of the table is a respondent (first column, or id=,
is the name) and becomes a node with its answers as fields; with no
filename the current graph's nodes and fields are used. known maps
answer columns to the true size of those groups, N is the whole
population, hidden is one column or a list. Each respondent gets
`netsize` (name=...), their estimated number of acquaintances:
N * (their known answers) / (sum of known sizes). A hidden group's
size is N * (its answers) / (all netsizes) with method="ratio"
(default, Killworth's estimate) or the average of each respondent's
own ratio with method="mean". visibility=0.7 (a number, or a dict per
hidden group) corrects for respondents not knowing that 30% of the
group's members are in it. Returns a table: one row per group, with
95% intervals from resampling respondents samples=1000 times (seed=
for repeatable ones); known groups are estimated from the others as a
check, and `overdispersion` near 1 means answers vary as much as
chance allows, well above 1 that the group is clustered.
Example: scaleUp("cookbooks/data/scaleup-SIMULATED.csv", known={"michael": 4800, "nurses": 9500, "postal_workers": 2200}, hidden="injects_drugs", N=1000000, seed=1)

### `secondOrderCentrality(weight='weight', name='second_order')`

secondOrderCentrality() rates nodes by how regularly a random walker
comes back to them (Kermarrec, Le Merrer, Sericola and Tredan 2011): each
node gets self-loops weighing (largest degree - its degree) so the walk
visits every node equally often in the long run, and the score is the
standard deviation of the time between visits. LOWER means MORE central:
a walker returns to a central node at steady intervals, to a peripheral
one in bursts. Computed exactly from the walk's fundamental matrix,
separately for each connected part (scores compare only within a part;
a lone node gets 0), up to MAX_DENSE nodes per part. Directions are
ignored; weight= names the edge weights. Stored in second_order
(name=...); returns the field.

### `segregationIndex(field, name='ssi')`

segregationIndex(field) measures how far ties stay inside the groups
given by field, three ways:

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
                 eigenvector. Stored in the node field `name`;
                 0 for nodes without ties inside their group
```

Directed ties count from their sender; nodes without a value are left
out. Prints Freeman's index and returns a table per group: nodes,
within (share of ties inside), expected, coleman and ssi (the group's
mean spectral index).

### `sendMessage(*path, at=0, duration=1, color=None, size=None)`

sendMessage(a, b) sends a message (a small dot) from node a to node
b along the edge between them, or along a shortest path if they
aren't neighbors. It also takes an edge (node1 to node2), several
nodes or edges in order, or a path: sendMessage(shortestPath(v1, v9)).
at= when it leaves (seconds), duration= the time per edge; color= and
size= (default: from the theme and the nodes). The page plays the
messages, with a bar to pause, scrub, change speed or loop; see also
playMessages, pauseMessages, messageTime and clearMessages. E.g. a
broadcast, one hop a second:

```
for n in v1.getNeighbors(): sendMessage(v1, n)
```

Returns the message (.start, .duration, .color, .size; .end is when
it arrives).

### `setApiKey(key=None, provider=None, remember=False)`

setApiKey("…") sets the key for the language model GUESS uses to
help write code; provider= switches provider too ("anthropic",
"openai", "ollama", "lmstudio" or "custom"). The key stays in this
page (remember=true keeps it in this browser) and is blanked out
wherever the code is shown or kept. With no key, it opens Edit →
Settings to type it there instead. On the dev server, a key in .env
(ANTHROPIC_API_KEY, OPENAI_API_KEY) is used without setting one.

### `setDirected(seq, directed=True)`

setDirected(edges) makes these edges directed, from their first node
to their second; setDirected(edges, false) makes them undirected.
Fields are kept. Returns the new edges; undo() turns them back.
(toDirected and toUndirected change every edge, merging pairs.)

### `setTimeLimit(seconds=0)`

setTimeLimit(30) stops any console run that takes longer than 30
seconds, as if you had pressed Stop; setTimeLimit(0) (or no argument)
removes the limit. Layouts stop where they are and keep their
positions. Calls into compiled code (igraph, numpy, Graphviz) only
notice the stop when they return. For one command, use
`with timeLimit(10):` instead. This session only.

### `settings()`

settings() opens Edit → Settings (the language model and other preferences).

### `sharedItemGroups(field=None, members=None, items=None, minMembers=3, minItems=2, name='shared_group')`

sharedItemGroups(kind, "person", ["phone", "address"]) finds groups
of at least minMembers nodes that ALL link to the same at least
minItems items: complete bipartite cores, such as three people
sharing the same two phones, or (on the web) pages that all link to
the same few sites. field splits nodes into kinds: members are the
nodes whose value is `members` (default: the first value when there
are two), items those of the value(s) `items` (default: every other
value). With no field, a directed graph's sources are members of the
nodes they point to (Kumar et al.'s trawling), and an undirected
graph's nodes are members of their neighbors. Only maximal groups
are kept: adding a member or an item breaks them. Marks the field
shared_group (0 = the biggest group, -1 = none; a node in several
keeps the biggest) and shared_group_role ("member" or "item"), and
returns a table, biggest first; pointing at a cell shows the group.
Apriori search (as SNAP's trawling): stops past 200,000 candidate
item sets, so very large cores need higher minimums.

### `shortcutNodes()`

Repeatedly replace degree-2 nodes by an edge between their neighbors.
If the neighbors are already joined the node just goes, which can
leave new leaves. Returns [removed, added]; removed holds the nodes
and their edges.

### `showChart(chart, title=None, inline=False)`

showChart(chart, title=None) shows an Altair chart in the dock (a cell
whose value is a chart does this by itself). Hovering a mark highlights
its nodes, clicking selects them, right-click opens the element menu;
interval selections (brushes) select what they cover. inline=true
draws it in the console under the cell instead (as chart >> inline).

### `showGroupsAs(kind='node', groups=None, **options)`

showGroupsAs("pie", by=dept) draws every collapsed group (or just
groups=...) as a pie of its members' values of dept; "thumbnail" as a
small drawing of its members and links; "hull" as the shape around
its members, where they were; "matrix" as an adjacency matrix (as
matrixGroup); "node" as a plain node again. groupRepresentations() lists
them all; groupRepresentation() adds your own. Without groups=, matrices
keep their matrix (unless "matrix" is asked for).

### `showMotifs(size=3, trials=0, seed=0, directed=None, name=None, panel=False, side='right')`

showMotifs(4) draws every connected pattern of 4 nodes (3 to 6
undirected, 3 or 4 directed) as a small graph in a grid, in a new tab,
each labeled with how often it occurs in the network as an induced
subgraph (igraph's RAND-ESU), and its name when it has one. trials=20
adds each count's z-score against that many degree-keeping rewirings
(as motifCensus does), and colors the patterns by it: red far more
common than chance, blue far rarer. Patterns are in igraph's
isomorphism-class order, so grids of different networks line up. The
nodes of each pattern carry `motif` (its id), `count` and `z`. use()
goes back. Returns the rows, as motifCensus does, each with the
drawn pattern in "pattern": showMotifs(4) >> table lists them, and
pointing at a row highlights its pattern (clicking shows it).
panel=true shows the patterns in a gallery panel instead, beside the
network, which stays as it is (side="bottom": in a row under it).

### `showSource(obj, show=True)`

showSource(command) shows the Python code of a GUESS command, and
showSource(field) the code that computes a computed field such as
showSource(pagerank) or showSource(betweenness), with the file and line it
comes from, in a window with a Copy button (to start your own version).
A short wrapper is followed into the helpers it calls. Many measures
hand the work to igraph or networkx when they can: the code shows where,
and a note says which library ran. show=false prints the code instead.

### `signedClusters(count=2, sign='sign', alpha=0.5, restarts=20, seed=0, name='signed_class')`

signedClusters(count) divides a signed network (an edge field `sign`,
positive for friendly ties and negative for hostile ones) into `count`
groups as balanced as possible (Doreian and Mrvar 1996): it minimizes
alpha x (negative ties inside groups) + (1 - alpha) x (positive ties
between groups), weighted by |sign|, by moving nodes between groups from
`restarts` random starts. 0 error: a perfectly balanced (count-clusterable)
network. structuralBalance() is the two-camp test. Stores signed_class
and returns the groups; the error is printed and kept as .error.

### `signedTriads(sign='sign', trials=0, seed=0, test='auto')`

signedTriads() counts the triangles of a signed network (an edge
field of +1/-1 or "+"/"-") by their signs and says which are more or
less common than chance (Leskovec, Huttenlocher & Kleinberg 2010).
test="balance" (undirected graphs) counts +++, ++-, +-- and ---
triangles and compares each with the count expected if the same
share of positive edges were placed at random: surprise is that
difference in standard deviations (above 2 or below -2 is unlikely
by chance). Balance theory ("the enemy of my enemy is my friend")
predicts +++ and +-- above chance, ++- and --- below. trials=100
shuffles the signs that many times instead of using the formula.
test="status" (directed graphs) looks at each link A -> B in the
context of every X linked to both (16 kinds of context: direction
and sign of A-X and X-B). Status theory reads A +> X as "X is above
A" and A -> X negative as "X is below A"; it predicts the sign of
A -> B against A's usual share of positive links (generative
surprise) and B's usual share of positive links received (receptive
surprise). Each row says whether balance and status got that context
right. Pointing at a count shows the edges.

### `significanceClusters(runs=3, initial=None, seed=0, name='significance_class')`

significanceClusters() finds communities that maximize significance
(Traag, Krings & Van Dooren 2013): for each community, how unlikely its
density is in a random graph as dense as the whole one, summed. Unlike
modularity it has no resolution limit, so small dense groups are kept
apart in big networks, and it tends to find more, smaller communities.
Edge weights are ignored. It refines modularity's answer and `runs`
(3) runs from single nodes and keeps the best; initial=field also
refines an answer you have (initial=leiden_class). Stored in
significance_class (name= another).
Example: significanceClusters(initial=louvain_class)

### `simRank(node=None, count=10, decay=0.8, iterations=10, name='simrank')`

simRank(v1) scores how alike every node is to v1 by SimRank (Jeh and
Widom 2002): two nodes are alike when their neighbours are alike, so
two papers cited by similar papers match even if no paper cites both.
A node is 1 alike with itself; each step away multiplies by decay
(0.8). Directed edges use in-neighbours (who points at the node, e.g.
who cites a paper); undirected edges use all neighbours. Repeats the
update `iterations` times (10: the scores are then within
decay^11, about 0.09 at 0.8, of their limit, and the order settles
sooner). Stores each node's score against v1 in the field simrank
(name= another; 0 for v1 itself) and returns a table of the `count`
most alike nodes. simRank() with no node returns the `count` most
alike pairs instead. Up to 5000 nodes (it keeps every pair's score).

### `simulateERGM(fit, seed=0)`

simulateERGM(fit) replaces the graph's edges with a network drawn from
the fitted model, keeping the nodes and their positions, so you can
see what the model thinks networks like this look like; undo() brings
the real edges back. For a tergm(...) fit it draws the next step from
the current graph: ties form and persist by the fitted models.

### `situationAwareness(interaction=None, proximity=None, similarity=None, alpha=1.0, beta=1.0, delta=1.0, gamma=1.0, mu=1.0, agent='agent', name='awareness')`

situationAwareness() is ORA's shared situation awareness (Graham
2005): for each pair of agents

```
SSA(i,j) = alpha e(i)e(j) + beta P(i,j) + delta S(i,j)/(gamma d(i,j)) + mu [i and j both ways linked]
```

e eigenvector centrality and d distance in the interaction network
(agent ties with relation == interaction, default all), P and S the
agent ties whose relation is proximity= and similarity= (none if
not given). The node field `awareness` is each agent's row sum / the
largest; returns {"network": mean awareness, "dyad": matrix, "agents": nodes}.
ORA does not publish default weights: they are 1.

### `skitter(field)`

Nodes around a circle ordered by field; radius shrinks with outdegree.

### `smallWorld(trials=10, seed=0)`

smallWorld() compares the network with random ones of the same
degrees (degree-preserving rewiring, averaged over trials): its
clustering C and characteristic path length L against theirs, and
the small-world index sigma = (C/C_random) / (L/L_random)
(Humphries and Gurney 2008); above 1, and clearly so, means
clustered like a lattice yet as short as a random graph. Unweighted;
L is measured within the largest connected piece. Returns {"C",
"L", "C_random", "L_random", "sigma"}.

### `snapGroups(by=None, k=10, name='snap_class', show=True)`

snapGroups(dept, k) groups nodes by a field and then by how they
connect (k-SNAP, Tian et al. 2008): it starts from the groups of `by`
(a field or list of fields; None: one group) and repeatedly splits
the group whose members disagree most about linking to some other
group, into those with a tie there and those without, until there
are k groups or every member of a group links to the same groups.
Writes the group number to snap_class (name= another), prints each
group with its values and the groups it links to, and returns the
field. collapseBy(snap_class) then draws the summary. Direction is
ignored.

### `socialRelations(weight=None, edges=None, covariates=None)`

socialRelations() fits Kenny's social relations model: every
directed value y_ij = mean + sender effect of i + receiver effect of j
+ a relationship part. It says how much of the variation comes from
who is sending (some people name many others), who is receiving (some
are named by many) and the particular pair. Sender and receiver
effects are stored in srm_sender and srm_receiver. Prints the variance
of each part and its share of the total, the generalized reciprocity
correlation (do people who send much also receive much?) and the
dyadic reciprocity correlation (beyond that, is a pair's i->j value
matched by j->i?).

Without weight= a value is 1 if there is an edge i->j and 0 if not;
weight= an edge field uses its value (parallel edges add up). An
absent edge always counts as 0, never as missing. An undirected edge
counts in both directions. edges= uses only those edges, e.g.
edges=(relation == "advice"); every node still takes part.
covariates=[age, dept] first regresses the values on node fields (a
number gives a sender term, a receiver term and the absolute
difference; text gives "same value") and decomposes what is left.
Estimates are the ANOVA ones of Warner, Kenny and Stoto (1979) for a
single group; a variance estimate can come out negative, which means
"about zero".
Example: r = socialRelations(edges=(relation == "advice"))

### `sortBy(*d, descending=False)`

sortBy(field) or sortBy(seq, field), smallest first;
descending=true for largest first.

### `spectralLayout()`

spectralLayout() places the nodes by the eigenvectors of the
normalized Laplacian with the smallest non-zero eigenvalues (Hall 1970;
Pajek's Layout/EigenValues): connected nodes land close and clusters
separate, with no randomness. Each component is laid out on its own,
then they are packed (binPackLayout). Exact eigenvectors: up to a few
thousand nodes.

### `spectrum(matrix='laplacian')`

spectrum() returns the eigenvalues of the graph Laplacian L = D - A,
smallest first; spectrum("adjacency") those of A (largest first),
spectrum("normalized") of the normalized Laplacian I - D^-1/2 A D^-1/2.
Direction and weights are ignored (edges count once each way). The
Laplacian has as many zero eigenvalues as the network has
components; the second smallest is the algebraic connectivity.

### `spread(seeds, model='SIR', beta=0.3, gamma=0.1, threshold=0.5, steps=100, seed=0, show=True, immune=None, weight=None, waning=0.05, sigma=0.5, duration=None)`

spread([v1, v2], model="SIR") simulates something spreading from
the seed nodes, one step at a time:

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
             neighbors are (complex contagion: ideas, adoption)
```

duration=k makes every infection last exactly k steps (instead of
recovering with probability gamma); SIR is then exactly bond percolation
with transmissibility T = 1 - (1 - beta)**k.
Directed edges are followed in their direction. immune=nodes can't be
infected (vaccinated, say: state V). weight=field makes long contacts
riskier: beta is then the chance per unit of weight, so an edge of
weight w transmits with chance 1 - (1 - beta)**w per step. Stores
`infected_at` (the step a node was reached; -1 = never), `state`
(S, E, I, R or V at the end), `infected_steps` (steps spent
infected, e.g. for SIS prevalence by degree) and `infected_by` (the
name of the node that first passed it on; "" for seeds and the
threshold model), plots how many are in each state at each step, and
returns those counts. Replay it with showTime(t, infected_at), or
watch it pass from node to node:

```
for n in infected_by != "":
    sendMessage(g.getNodeByName(n.infected_by), n, at=n.infected_at - 1)
```

outbreaks() repeats it many times.

### `stableMatching(field, prefer='weight', preferBack=None, proposers=None, highest=True)`

stableMatching(kind) pairs the two sides so that no two nodes would
both rather be with each other than with their partners (Gale and
Shapley 1962; the stable marriage problem). Each node ranks its
partners in the network by the edge field prefer= (higher first;
highest=false for ranks, lower first); preferBack= gives the other
side its own ranking field. proposers= names the side that proposes
(default the field's first value); the result is the best stable
matching for that side. Returns the matched edges.

### `State(**values)`

State(t=0, timer=None): values that functions (button handlers, timer
steps) share and change, read and set as attributes: sim.t += 1. Any
attribute can be added later (sim.best = v1).

### `stateGallery(states=None, captions=None, title='Saved states', side='bottom', columns=None, images=False, pictures=False, changes=True)`

stateGallery() shows the saved states as a film strip: a small
drawing of each, as saved (positions, colors), in one long row under
the graph. Pointing at a node in a frame picks out the same node in
every frame and in the graph, so you can follow it through time;
clicking a frame morphs to that state. states= the names (all saved
states by default, in the order saved); captions= a line under each
frame, a list or {state: text}. side="right" puts the frames in a
grid down the right instead (columns=1: one per row); images=true
draws them as pictures (lighter for big graphs, but nodes in them
can't be pointed at). changes=true (the default) marks in each frame
what is new since the frame before (ringed in green) and leaves faint
red ghosts where nodes left; the caption counts them (+5 −2 nodes). pictures=true opens the older gallery of
full-size pictures drawn by the display itself (what
bestLayout(gallery=true) shows).

### `statsOverTime(time=None, steps=10, measures=('nodes', 'edges', 'density', 'giant', 'diameter', 'clustering'), states=None, show=True)`

statsOverTime(year) measures the graph as it grows: at `steps`
times from the first to the last value of a numeric or date field
(an edge field: an edge counts from its time, a node from its first
edge; a node field: a node counts from its time, an edge once both
ends are there), it takes everything up to then and measures nodes,
edges, density, giant (share of nodes in the largest connected
piece), diameter (effective diameter: hops within which 90% of
connected pairs lie; from 200 sampled nodes on snapshots over 400
nodes) and clustering (average local clustering). With no field it
uses existence ranges (addRange; a range's start is when an element
appears), or saved states: statsOverTime(states=true) measures every
saved state (or name some: states=[1999, 2000]). Plots the measures
and, when nodes and edges are both measured, prints the
densification exponent a in edges ~ nodes^a (Leskovec et al. 2005:
a > 1, average degree grows as graphs grow, and the effective
diameter often shrinks). Direction is ignored. Returns the rows.

### `strahler(root=None, name='strahler_number')`

strahler() gives each node its Strahler number, how branched the part of
the graph hanging below it is (Horton 1945, Strahler 1952): a leaf is 1, a
node takes its largest child's number, plus one when two children share
that largest number. Big numbers mark the trunk, small ones twigs, so it
is a good size or color for exploring big trees (Auber 2002). On a
directed acyclic graph the children are a node's successors. Any other
graph is read as a tree: a breadth-first spanning tree of each connected
part, rooted at root= (a node) or else at the middle of its longest
shortest path (the center, for a tree); edges outside that tree are
ignored. Stored in strahler_number (name=...); returns the field.

### `straightenEdges()`

straightenEdges() makes every edge straight again: no arcs (arc = 0,
from lombardiEdges), no bends (from edge routing or bundleEdges) and no
curves (curvedEdges(true)). Parallel edges between the same two nodes
still curve apart, so each stays visible.

### `strengthClusters(name='strength_class')`

strengthClusters() finds groups by cutting weak edges (Auber, Chiricota,
Jourdan and Melancon 2003): edges are ranked by edgeStrength, every edge
weaker than a threshold is dropped, and the connected parts that remain
are the clusters. The threshold is the one giving the highest
modularity (the paper uses the MQ measure; modularity is the usual
score elsewhere in GUESS). Stores strength_class (0 = largest; name=
another field) and returns the clusters.

### `structuralBalance(sign='sign', name='camp')`

structuralBalance(sign) tests a signed network (an edge field of +1/-1,
or "+"/"-") for structural balance: every cycle has an even number of
negative edges, so no triangle has exactly one or three. Harary's
theorem says a balanced network splits into (at most) two camps with
positive edges inside and negative edges between; the node field `camp`
(0 or 1) gets that split, or for an unbalanced network one that follows
a spanning tree. Returns {"balanced": ..., "unbalanced": [(a, b, c), ...]
(triangles with an odd number of negative edges), "frustrated": [edges
that disagree with the camps]}. Direction is ignored.

### `structures(k=10, method='greedy', panel=False, collapse=False, side='right', name='structure', show=True)`

structures() summarizes the network as a short list of familiar
shapes (VoG, Koutra et al. 2014): cliques and near cliques, stars,
chains, and bipartite cores (full or near). Candidates come from
repeatedly removing the biggest hubs (SlashBurn): each hub's
neighborhood, and the pieces that break off. Each is labeled with the
shape that describes it in the fewest bits, and a shape is kept only
if it makes the description of the whole network (shapes plus their
missing and extra edges) shorter: minimum description length.
method="top" keeps the k best by their own saving instead. Returns
the first k shapes as rows (type, nodes, size, bits saved, and the
parts: hub and spokes, left and right sides of a core, or a chain's
order), largest saving first; each node's first shape goes in the field structure
(name= another; -1 for none). panel=true draws them in a gallery
(click one to select it); collapse=true folds each into one node.
Direction is ignored.

### `superFriends(min=1, weight=None, name='superfriends')`

superFriends(min) counts each node's super friends (ORA): others
it has strong ties with in both directions, each way weighing at least
`min` (by weight= an edge field, else the number of edges; an
undirected edge counts both ways).

```
superFriends()                 # reciprocated ties
superFriends(5, weight=freq)   # at least 5 messages each way
```

Stored in superfriends (name= another) and returned.

### `supergraph(lossless=True, name='supernode', collapse=False, seed=0, show=True)`

supergraph() compresses the network into supernodes (groups of
nodes), superedges (every pair across two supernodes, or inside one,
is linked) and corrections (edges to add or remove), merging nodes
two steps apart while the total shrinks (minimum description length;
Navlakha et al. 2008). With the corrections it rebuilds the network
exactly; lossless=false drops them and reports how many pairs the
summary gets wrong. Writes each node's supernode to supernode (name=
another), prints the sizes, and returns a dict: supernodes (sets of
two or more nodes), superedges (pairs of supernode numbers), add and
remove (pairs of nodes). collapse=true folds supernodes of two or
more nodes into meta-nodes (or collapseBy(supernode, smallest=2)).
Direction is ignored.

### `surpriseClusters(runs=3, initial=None, seed=0, name='surprise_class')`

surpriseClusters() finds communities that maximize asymptotical
surprise (Traag, Aldecoa & Delvenne 2015): how much larger the share of
edges inside communities is than the share of node pairs inside them.
It also prints the exact surprise of the result (Aldecoa & Marin 2011:
-log10 of the chance that random edges put at least as many inside).
Like significance it has no resolution limit. Edge weights are ignored.
runs= and initial= as in significanceClusters. Stored in
surprise_class (name= another).
Example: surpriseClusters(runs=10)

### `taskCompletion(agent='agent', task='task', knowledge='knowledge', resource='resource', relation=None)`

taskCompletion() asks whether the agents on each task of a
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

### `temporalCentrality(time, start=None, end=None, direction=None)`

temporalCentrality(time) measures every node by time-respecting
journeys that start at `start` (default: the first event) and end by
`end` (default: the last; for dates also a length, end="1d"):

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

Prints the mean temporal and static reach. A node met late in the
data has little time left, so its numbers are low: compare nodes
that were active over the same period, or set start=.

### `temporalMotifs(time, delta, show=True)`

temporalMotifs(time, delta) counts the 36 kinds of three-event
motifs in a temporal network (Paranjape, Benson, Leskovec 2017): three
edges, in time order, on two or three nodes, all within `delta` of the
first. `time` is a numeric or date edge field (for dates delta is in
days, or "12h", "30min", "2w"); each edge is one timestamped event, so
use parallel edges for repeated contacts. Prints the paper's 6 x 6
grid: M5,1 M5,2 M6,1 M6,2 are two-node motifs (e.g. M5,1 = a->b,
b->a, a->b ping-pong), M1,3 M1,4 M2,3 M2,4 M3,5 M3,6 M4,5 M4,6 are
triangles, the other 24 are stars. Undirected edges count as node1 ->
node2; self-loops and edges without a time are skipped; events at the
same time are taken in edge order. Returns the grid as 6 lists of 6
counts (grid[i-1][j-1] is M i,j). SNAP's fast counting algorithms:
time grows roughly with the number of edges, plus triangles.

### `temporalPath(source, target, time, start=None, end=None, direction=None)`

temporalPath(a, b, time) is the earliest-arriving journey from a to b
through contacts in time order (see temporalReach): its edges, in
order, or an empty list when b can't be reached. Each edge's time is
later than the one before.

### `temporalReach(source, time, start=None, end=None, direction=None)`

temporalReach(v1, time) asks whom v1 could reach through contacts
that happen in time order (each edge an event at its `time`, a
number or a date): v1 meets b, then b meets c later, and so on.
Starts at `start` (default: the first event) and stops at `end`
(default: the last; for dates also a length, end="1d"). Stores, for every node
reached, `arrival` (the earliest time it could have it) and
`reached_by` (the node it got it from; blank for the source and the
unreached), prints how many it reaches against how many a static
path reaches, and returns the nodes reached, earliest first.
Directed edges pass things in their direction; direction="in"
reverses them (a reply edge author -> parent passes news from the
parent), "both" ignores it.

### `tergm(formation, persistence, states=None, estimate=None, samples=500, interval=None, burnin=None, seed=0)`

tergm("edges + nodematch(dept)", "edges", ["s1", "s2", "s3"]) fits a
separable temporal ERGM (Krivitsky & Handcock 2014) to a network saved
at several moments (saveState): one model for which ties form between
one moment and the next (Form~ terms, fitted on the dyads that were
not tied) and one for which ties persist (Persist~ terms, on the dyads
that were). Each transition counts; node fields are read at the start
of each. states: the saved states in time order (default: all, in the
order saved). Terms and estimate= as in ergm. Returns the fit;
simulateERGM(fit) draws the next step from the current graph.

### `timeLimit(seconds)`

with timeLimit(10): forceLayout() runs the block for at most 10
seconds, then carries on after it: a layout keeps the positions it
reached, a simulation or an ERGM fit stops where it is. Works in
scripts too. Long-running commands notice the limit when they report
progress, so a single call into compiled code (igraph, numpy,
Graphviz) runs to its end first. setTimeLimit(s) limits every
console run instead.

### `toDirected()`

toDirected() replaces every undirected edge by two directed edges,
one each way, with the same fields (Pajek's Edges to Arcs). undo()
goes back.

### `toUndirected(combine='sum', weight='weight')`

toUndirected() makes every directed edge undirected, merging a -> b
and b -> a (and parallel edges) into one edge whose weight is the
"sum" (default), "max", "min" or "mean" of theirs (Pajek's Arcs to
Edges). Other fields come from the first edge. undo() goes back.

### `tourReset()`

tourReset() puts the tour's sample graph back as each tour step expects:
removed people and ties come back, and colors, sizes, labels and legends go
back to how they were when the tour started, and the whole graph is in view.
Positions stay.

### `trackCommunities(field, states=None, threshold=0.3, name='community_track', show=True)`

trackCommunities(community) follows the groups of a node field
(communities, clusters) through saved states (saveState; all of them
in order, or states=[...]). Groups of consecutive states are matched
when their Jaccard similarity (shared nodes / all their nodes) is at
least `threshold` (Greene et al. 2010). Each matched group gets an
event: continue, growth or shrink (one to one), merge (several
groups become one), split (one becomes several); unmatched groups
are a birth or, in the earlier state, a death. Each community keeps a
stable id across states: the closest match inherits it, the rest get
new ones. The ids are stored in the node field `name` (community_track)
in every state (community_track[2000], and loadState/morph show them)
and, for the latest state, on the graph now: colorize(community_track)
colors a community the same in every state. Prints the events
(pointing at a community shows its nodes), plots community sizes
across states and returns the events.

### `travelingSalesman(stops=None, weight='weight', cycle=True)`

travelingSalesman(stops) finds a short route that visits every node
in `stops` (default: all) and returns to the start (cycle=False: an
open path), traveling along the graph's edges with `weight` as the
length (missing = 1); a stop can be passed through more than once.
It's an approximation (Christofides' algorithm on undirected graphs,
a greedy method otherwise), fine for planning, not a proof of
optimality. Returns the route's nodes and edges in order; .length
holds its total length.

### `treemapLayout(size=None, root=None)`

treemapLayout() draws the graph as a squarified treemap (Bruls et al.
2000) of its breadth-first spanning tree (from the best-connected node
of each component, or from root): every node becomes a rectangle, each
leaf a cell with an area set by the node field size (default 1 each)
and each inner node a header bar across the top of the box holding its
subtree. Node widths, heights and shapes are changed; edges are left
as they are (hide them for a plain treemap).

### `trophicLevels(name='trophic')`

trophicLevels() computes each species' prey-averaged trophic level
(`trophic`, name= another field: 1 for species that eat nothing in the
web, otherwise 1 + the mean level of what it eats), `omnivory` (the
spread of its food's levels: 0 = eats on one level) and `role`
(basal: eats nothing here; top: nothing eats it; else intermediate).
Prints a summary and returns the trophic field.

### `tutteLayout(outer=None)`

tutteLayout() draws each connected component as a Tutte barycentric
embedding: an outer cycle is pinned evenly on a circle and every other
node sits at the average of its neighbors (planar, 3-connected graphs
come out with no crossings). The cycle is the largest face of a planar
embedding when the component is planar, else a long cycle found by
depth-first search from the best-connected node;
tutteLayout(outer=[a, b, c, ...]) pins those nodes, in that order, instead.
Components without a cycle (trees) keep their layout.

### `twoColor(name='side')`

twoColor() splits a two-mode network into its two sides: each node
gets 1 or 2 in the field side (name= another), so every edge joins a
1 to a 2. Each connected piece is split on its own, its larger side
getting 1. For bipartiteLayout(side), project(side, 1),
twoModeStats(side) and the rest. Fails, showing an odd cycle, if the
graph isn't two-mode (see bipartize()).

### `twoModeCentrality(field, measure='degree', mode='dot', name=None)`

twoModeCentrality(kind, measure) stores a centrality normalized for a
two-mode network, where a node can only reach the other side directly
(Borgatti and Everett 1997): "degree" (partners / size of the other
side), "closeness", "betweenness", or "clustering" (Latapy et al.
2008: how much a node's partners are shared with nodes like it;
mode "dot", "min" or "max"). The field is named bi_<measure> (name=
another) and returned.

### `twoModeClusters(field, method='lpawb', weight=None, seed=0, name='twomode_class')`

twoModeClusters(kind) finds communities in a two-mode network by
Barber's bipartite modularity Q_B (2007), which only expects links
across the two sides: method "lpawb" (LPAwb+, Beckett 2016: label
propagation, then merging modules while Q_B rises; the default) or
"brim" (Barber's BRIM from random starts, seed=). weight= an edge
field. Each module holds nodes of both sides. Stores the module in
twomode_class (name= another), prints Q_B and returns the modules.

### `twoModeCore(field, k1, k2, name='twomode_core')`

twoModeCore(kind, k1, k2) finds the (k1, k2)-core of a two-mode network
(Ahmed, Batagelj et al. 2007): the largest part in which every node of the
first kind (the first value of field, in sorted order) has at least k1
neighbors and every node of the second at least k2. Ties within a kind
are ignored. Marks members with the boolean field twomode_core and
returns them; showOnly(twomode_core) shows the core.

### `twoModeStats(field, rows=None, weight=None)`

twoModeStats(kind) prints and returns the standard measures of a
two-mode network (Dormann et al. 2009), rows= naming the side counted
as U (default the field's first value), weight= an edge field for
the weighted ones:

```
connectance          links / (|U| |V|)
linkDensity          links / (|U| + |V|)
generality           links / |U| (mean partners of a U node)
vulnerability        links / |V|
webAsymmetry         (|V| - |U|) / (|U| + |V|)
clusteringLatapy     mean Latapy et al. clustering (shared partners)
clusteringRA         Robins-Alexander: 4 x 4-cycles / 3-paths
nodf                 nestedness (see nestedness())
spectralRadius       largest eigenvalue, also a nestedness measure
nicheOverlapU/V      mean Horn overlap of partners within a side
```

and, with weight=, interactionDiversity (Shannon H of the links),
interactionEvenness (H / ln(|U| |V|)) and H2' (specialization, 0..1).

### `typedMotifs(field, trials=20, seed=0, panel=False, side='right', show=True)`

typedMotifs(dept) counts triangles and open paths (two links sharing a
node, the third pair unlinked) by the values of a node field on their
nodes (typed motifs, Rossi et al. 2019): how many triangles have all
three nodes in one department, how many paths run A-B-A (B in the
middle) or A-A-B, and so on. trials=20 compares each count with the
field's values shuffled among the nodes that many times, keeping the
network as it is: z = (count - shuffled mean) / shuffled sd (taken as at
least 1, so a mix shuffling almost never makes needs more than a few
cases to stand out), so a large z
marks a mix of types far commoner than the types alone would give
(homophily at the level of triangles and paths); trials=0 just counts.
Nodes without a value are left out. panel=true draws the patterns in a
gallery beside the network (side="bottom": in a row under it), nodes
colored by type; clicking one selects the nodes in that pattern.
The table lists the 40 most unusual (all are returned), the panel 30.
Direction is ignored. Returns a row per pattern: {"motif", "types",
"count", "random", "sd", "z"}, most unusual first.

### `useModel(provider, model=None, url=None)`

useModel(provider, model) picks the language model: provider is
"anthropic", "openai", "ollama", "lmstudio" or "custom" (any
OpenAI-compatible server, with url= its address, e.g.
"http://localhost:8080/v1"). Without a model, the provider's first
one (if it has one we can name). E.g. useModel("ollama", "llama3.2").

### `walkDistance(source, method='commute', weight='weight', name=None)`

walkDistance(v) measures how far every node is from v for a random
walker, counting every route rather than only the shortest (the
electrical view of random walks, Doyle and Snell 1984):

```
"commute"     the expected number of steps to walk from v to the node
              and back (the default)
"resistance"  the effective resistance between them, treating each
              edge as a resistor of 1/weight; commute time is this
              times the total weight x 2
```

Two nodes joined by many routes are close even when no single path is
short, which makes it a semantic distance in word networks. Directions
are ignored. Nodes the walker can't reach get None. Stored in a field
named after the method (name=...); returns the field.

### `wordCloud(field, count=80, stopwords=None, minLength=3)`

wordCloud(field) shows the most frequent words in a text field as a
word cloud in the dock (as Gephi's Word Cloud plugin), sized by how
many times each occurs. Hovering a word lights up the nodes (or edges)
whose text contains it; clicking selects them. Common English words
are left out; stopwords=[...] adds more, count= sets how many words,
minLength= the shortest word kept.

### `workload(agent='agent', task='task', knowledge='knowledge', resource='resource', relation=None, count=10)`

workload() gives each agent of a meta-network (see metaNetwork) ORA's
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

Prints the top `count` agents by cognitive demand and returns the
cognitive_demand field.

### `zoomGroups(fields, show=None, at=None, smallest=2, transition=None, **options)`

zoomGroups(field) draws each group of nodes with the same value as
one node from far away; zooming in on a group opens it into its
members (it opens once its node is big enough on screen, so groups
near where you zoom open first). Clicking a group zooms in on it;
Shift+click selects its members. Only the display changes: queries,
undo and saved states still see every node.
A list of fields from coarse to fine nests them (zoomGroups([region,
country])), as does zoomGroups(louvainLevels()). show="hull" draws a
closed group as the shape around its members, with its name, and an
open one as a faint shape behind them (shape="box", "roundbox",
"ellipse" or "blob" instead of the convex hull); show= any representation
(show="pie", by=dept; see showGroupsAs) draws it as a node;
at=2 opens every group at zoom 2 instead (1 is the whole graph in
view); smallest= the fewest members a group needs (default 2).
transition="spread" moves the members out of a group as it opens
(and back as it closes); "fade" fades them in where they are, as the
group fades out. Hulls fade by default, other groups spread.
zoomGroups(None) turns it off.

### `zoomLimitBy(field, start=4.0, end=0.0, limit='labelzoom', transform='linear')`

zoomLimitBy(degree, 4, 0) sets each node's labelzoom from a numeric
field: the lowest value gets 4 (its label shows from 4x zoom in), the
highest 0 (always shown), the rest in between. limit= is "labelzoom",
"minzoom" or "maxzoom" (edges too, for an edge field); zoom is
relative to the whole graph in view. degree >> labelzoom(4, 0) is the
same. transform as in resize ("linear", "log", "sqrt", "rank").

## Undo, redo, history and logging

### `history()`

history() lists every command run this session, in order.

### `log(filename='session.py')`

Start recording every successful command (save with stopLog()).

### `redo()`

redo() re-applies the last command undone with undo().

### `saveHistory(filename='history.py')`

saveHistory("work.py") downloads every command run this session as a
script. Each cell starts with a `# %%` line: opening the file in GUESS runs
it as those cells again (execfile runs it as one script).

### `stopLog()`

Stop recording and save the log (offered as a download); replay with execfile.

### `undo()`

undo() reverses the most recent command that changed the graph, its
fields, states, hulls, legends or display settings (Ctrl/Cmd+Z outside
the code cell). Repeat to go further back (up to 50 steps); redo()
re-applies. Variables and downloaded files are not undone.

## Statistics, communities, filters and paths

### `averageClustering()`

The mean local clustering coefficient.

### `averagePathLength()`

Mean shortest-path length (hops, ignoring direction) over all connected pairs.

### `diameter()`

The longest shortest path (in hops, ignoring direction) between any two
connected nodes.

### `egoNetwork(node, depth=1)`

egoNetwork(node, depth=1): the node and everything within `depth` hops of
it (ignoring direction).

### `giantComponent()`

The nodes of the largest connected component (ignoring direction).

### `graphStats()`

Print a summary: size, density, degree, components, diameter, average
path length, clustering, transitivity, degree assortativity, reciprocity
(directed edges) and (if computed) modularity.

### `groupsOfSize(field, smallest, largest=None)`

groupsOfSize(field, smallest[, largest]): the nodes (or edges) whose
value of field is shared by at least smallest (and at most largest)
elements — e.g. drop
tiny communities with showOnly(groupsOfSize(louvain_class, 5)).

### `heatMap(node, start='#d7191c', end='#2c7bb6', middle='#8e5fbf', unreachable='#bdbdbd', spread=True, palette=None, name='hops')`

heatMap(node) colors every node by its distance (hops, ignoring
direction) from node: red at the node, through violet, to blue for the
farthest, gray if unreachable. The distance is stored in the hops
field (-1 if unreachable; name= another), which is returned.
spread=True (default) spaces the colors by how many nodes are at
each distance, so every band is visible; spread=False spaces them by
distance alone. start, middle, end and unreachable change the colors
(middle=None: a straight blend); palette= uses a color scale
instead, heatMap(v1, palette="magma_r") (see palettes). Gephi's
heat map tool.

### `interEdges(field)`

interEdges(field): edges joining nodes with different values of the field.

### `intraEdges(field)`

intraEdges(field): edges whose two endpoints share the field's value
(e.g. edges inside each community).

### `kCore(k)`

kCore(k): the nodes of the k-core — the largest subgraph in which every
node has at least k neighbors. E.g. showOnly(kCore(3)).

### `louvainClusters(resolution=1.0, seed=0, name='louvain_class')`

louvainClusters() finds communities by Louvain modularity optimization
(Gephi's Modularity statistic) using edge weights, stores each node's
community in the louvain_class field (0 = largest; name= another) and returns the
communities. louvainClusters() >> color colors by them. resolution > 1 gives more,
smaller communities; seed=None varies the result between runs.

### `modularity(field, resolution=1.0, twoMode=None)`

modularity(field): the modularity Q of the partition given by a node
field (e.g. modularity(dept), modularity(louvain_class)). resolution=
weighs the expected edges as in louvainClusters(resolution=): above 1
favors smaller communities. twoMode=kind gives Barber's bipartite
modularity Q_B instead (only links across the sides are expected;
weighted by the edge field weight if there is one), e.g.
modularity(twomode_class, twoMode=kind).

### `mutualEdges()`

Directed edges whose reverse edge also exists.

### `paint(node, color, depth=0)`

paint(node, color, depth=0) colors a node, and with depth=k everything
within k hops of it (Gephi's brush).

### `radius()`

The smallest eccentricity among nodes with at least one neighbor.

### `recompute(*fields)`

Computed fields (betweenness, pagerank, component, ...) recalculate
themselves when read after the graph has changed, so this is rarely
needed: recompute(pagerank, ...) forces it now (e.g. for a field you
had overwritten, which then follows the graph again); recompute() redoes
every computed field that has been used so far.

### `revealUpTo(step, field='born')`

revealUpTo(step) plays back a network's growth: nodes whose `born`
field (or field=) is at most step are shown and the rest hidden, and an
edge is shown once both its ends are (and, if edges have the field too,
once its own value is at most step). The way to animate a growing
network: build the final network first, give every node (and edge) the
step it arrives at, lay it out once, center(g.nodes) to fit the final
picture, then call revealUpTo(0), revealUpTo(1), ... from a timer, so
nodes appear where they will stay. Edges with a `died` field (as
makeGrowingNetwork's removed edges have) disappear again from that
step on. Returns the nodes and edges that arrive at exactly this step
(to highlight them).

### `setStyle(items, **fields)`

setStyle(items, color=red, size=20, style="diamond", width=3, ...) sets the
fields on every node and edge in items that has them: size sets a node's
width and height, width an edge's width (a node's width is its size), and
an edge skips node-only fields such as style. The Edit bar's Brush runs it.

### `shortestPath(source, target, weight=None)`

shortestPath(source, target): the nodes and edges of a shortest path
from source to target (following edge direction), or an empty set if
there is none. weight= an edge field read as each edge's length
(weight="weight", weight=km); None counts hops. E.g.
shortestPath(v1, v9).color = red

### `showAll()`

Make every node and edge visible again.

### `showOnly(seq, induced=False)`

showOnly(seq) hides every node and edge not in seq: a set of nodes
keeps the edges among them; a set with edges keeps just those edges
and their endpoints, plus any nodes listed (showOnly(shortestPath(a, b))
shows the path and nothing else). induced=true keeps every edge among
the shown nodes instead. Undo with showAll(). As subgraph does.

### `styleLike(items, source)`

styleLike(items, source) gives the nodes (or edges) in items the look of
source, a node (or an edge): color, outline, shape, size and label style
(an edge's color, width, line, arrowhead and label style). Names, labels
and other fields stay. New nodes and edges drawn in Edit mode take the look
of the last one edited.

## Clustering and generators

### `biComponentClusters(name='bicomponent_class')`

biComponentClusters(): the biconnected components (ignoring edge
direction), largest first. A cut node belongs to several; the field
bicomponent_class (name= another) holds the largest one it is in, and
-1 for nodes in none (isolated nodes).

### `edgeBetweennessClusters(count, name='edgebetweenness_class')`

edgeBetweennessClusters(count) splits the graph into `count`
communities with Girvan-Newman (removing the edges of highest
betweenness), stores each node's community in edgebetweenness_class
(0 = largest; name= another field) and returns the communities.

### `makeBarabasiAlbertRandom(*args, seed=0)`

makeBarabasiAlbertRandom(vert, edges, evolve): preferential attachment; starts from `vert` nodes and adds `evolve` nodes with `edges` edges each. The field `born` records the step each node and edge arrived (0 for the seeds), so revealUpTo(step) can replay the growth. seed= picks the random graph (the same seed gives the same graph; seed=None, a new one each time).

### `makeEppsteinRandom(*args, seed=0)`

makeEppsteinRandom(nodes, edges, r): power-law graph by r rounds of degree-biased rewiring of a uniform random graph (Eppstein & Wang). seed= picks the random graph (the same seed gives the same graph; seed=None, a new one each time).

### `makeErdosRenyiRandom(*args, seed=0)`

makeErdosRenyiRandom(nodes, p): each edge present with probability p. seed= picks the random graph (the same seed gives the same graph; seed=None, a new one each time).

### `makeKleinbergRandom(*args, seed=0)`

makeKleinbergRandom(size, clust): Kleinberg small world on a size x size grid with one long-range edge per node, chosen with probability ~ distance^-clust; the fields gx and gy give each node's grid coordinates (for greedy routing by lattice distance). seed= picks the random graph (the same seed gives the same graph; seed=None, a new one each time).

### `makeLattice1DRandom(*args, seed=0)`

makeLattice1DRandom(nodes, toroidal): a path (or ring if toroidal). seed= picks the random graph (the same seed gives the same graph; seed=None, a new one each time).

### `makeLattice2DRandom(*args, seed=0)`

makeLattice2DRandom(size, toroidal): a size x size grid (torus if toroidal). seed= picks the random graph (the same seed gives the same graph; seed=None, a new one each time).

### `makeSimpleDirectedRandom(*args, seed=0)`

makeSimpleDirectedRandom(nodes, edges): uniform random directed graph. seed= picks the random graph (the same seed gives the same graph; seed=None, a new one each time).

### `makeSimpleRandom(*args, seed=0)`

makeSimpleRandom(nodes, edges): uniform random undirected graph. seed= picks the random graph (the same seed gives the same graph; seed=None, a new one each time).

### `weakComponentClusters(name='weakcomponent_class')`

weakComponentClusters(): the connected components (ignoring edge
direction), largest first; each node's component is stored in
weakcomponent_class (0 = largest; name= another field).

## More measures: Katz, prestige, bridging, cliques, MDS, k-brace; field tools and generators

### `castField(field, type)`

castField(field, INTEGER) changes a field's type (INTEGER, DOUBLE,
BOOLEAN or VARCHAR) and converts its values: "12" becomes 12, 3.7
becomes 3, "yes" becomes true. Values that can't be converted are
counted and left empty. One undo step.

### `cliques(smallest=3, limit=1000)`

cliques(smallest=3) finds every maximal clique (a group where everyone
is linked to everyone, that no other node could join) with at least
smallest nodes, ignoring edge direction; largest first, up to `limit`.
largestCliques() gives just the biggest ones.

### `copyColors(fromGraph, field='name')`

copyColors("other") gives each node the color of the node with the
same name (or the same value of field=...) in another graph of this
session, so the same people look the same in both (Gephi's Node Color
Manager). Nodes with no match keep their color. One undo step.

### `evaluateLinks(method='adamic_adar', hide=0.1, seed=0, show=True, fields=None)`

evaluateLinks() tests how well predictLinks would have done: it hides
a share of the edges (hide=0.1), scores the unlinked pairs from what's
left, and reports precision (of the top-scored pairs, as many as were
hidden, how many are hidden edges) and AUC (how often a hidden edge
outscores a pair that was never linked; 0.5 is chance). The graph
isn't changed. method as in predictLinks, or "all" to compare them;
fields as in predictLinks, e.g. evaluateLinks(fields=[dept]) to see
whether the attributes help.

### `geoVectors(edges=None, lat=None, lon=None)`

geoVectors() stores each edge's compass bearing (degrees from north,
from node1 to node2) in `bearing` and its great-circle length in `km`,
and summarizes the edges (all, or the given ones): their mean length and
its standard deviation, and the resultant vector (the edges added up
as arrows, as east and north kilometres) with its size and bearing.
Latitude and longitude fields are found as geoLayout finds them, or
named: geoVectors(lat=y, lon=x). Returns the summary as a dict.

### `kBrace(k=2)`

kBrace(k) is the k-brace: what's left after repeatedly removing every
edge whose two ends have fewer than k neighbors in common (an edge's
embeddedness), ignoring direction. Weakly embedded ties go; the dense
core stays. showOnly(kBrace(2)) shows it. (It equals the (k+2)-truss:
each remaining edge lies in at least k triangles.) Returns the edges.

### `makeBarabasiAlbertAging(n, m, aging=1.0, seed=0)`

makeBarabasiAlbertAging(n, m, aging=1) grows a preferential-attachment
network in which old nodes lose their appeal: each new node links to m
existing ones, chosen with probability proportional to degree x
age^-aging (age in steps since the node arrived). aging=0 is plain
Barabási-Albert; larger values favor recent nodes (Dorogovtsev and
Mendes' model). The field `born` records the step each node and edge
arrived (0 for the starting clique), for revealUpTo.

### `makeGeometricRandom(n, radius, seed=0)`

makeGeometricRandom(n, radius) scatters n nodes in the unit square
and links every two closer than radius (a random geometric graph:
sensor and contact networks). Nodes are drawn where they fell.

### `makePowerlawCluster(n, m, p, seed=0)`

makePowerlawCluster(n, m, p) grows a scale-free network with
clustering (Holme and Kim): preferential attachment with m edges per
new node, each followed with probability p by a triangle-closing edge.

### `makeWattsStrogatz(n, k, p, seed=0)`

makeWattsStrogatz(n, k, p) replaces the graph with a Watts-Strogatz
small world: n nodes on a ring, each linked to its k nearest
neighbors, then each edge rewired with probability p (0 keeps the
ring lattice; 1 is close to random). Nodes are drawn on the ring.

### `mds(dims=2, weight=None, name='mds')`

mds(dims=2) places the nodes in `dims` dimensions by classical
multidimensional scaling of their shortest-path distances (hops; with
weight=... an edge field read as a distance), storing the coordinates
in fields mds1, mds2, ... (or name=...) and returning them as a list.
Unreachable pairs count as one more than the longest distance.
scatterLayout(mds1, mds2) draws them. (mdsLayout() is different: it
scales edge weights, with every other pair at distance 1.)

### `readNames(filename, field='name')`

readNames("keep.txt") is the nodes whose name (or field=...) appears
in a text file: one per line, or separated by commas, semicolons, tabs
or spaces. showOnly(readNames("keep.txt")) keeps just them (Gephi's
FilterFromFile). Says how many listed names matched no node.

### `weightedBridging(weight='weight', name='wbridging')`

weightedBridging() is bridging centrality for weighted networks: a
strong tie (big weight) counts as a short one (distance 1/weight), so
shortest paths prefer strong ties. Stores weighted betweenness (raw,
direction ignored) x bridging_coef in `wbridging` (or name=...). Edges
with weight 0 or less are left out. The weighted betweenness on its
own is the computed field `wbetweenness` (normalized, following
direction).

## More clustering: Chinese Whispers, MCL, DBSCAN, MCODE, overlapping communities

### `chineseWhispersClusters(iterations=20, weight='weight', seed=0, name='cw_class')`

chineseWhispersClusters() finds communities by Chinese Whispers
(Biemann 2006): every node starts in its own class and repeatedly takes
the class with the most (weighted) ties among its neighbors. Fast and
parameter-free; the number of communities isn't chosen in advance.
Stores cw_class (0 = largest; name= another field) and returns the
communities. weight= is the edge field read as tie strength (None:
every tie counts 1); seed=None varies the result.

### `cliquePercolationClusters(k=3)`

cliquePercolationClusters(k=3) finds overlapping communities by
clique percolation (Palla et al. 2005): a community is a chain of
k-cliques that share k-1 nodes, so a node can be in several (and many
nodes are in none). Stores cpm_classes (e.g. "0;2"; "" for none) and
cpm_count; returns the communities, largest first. showOverlaps(...)
draws them.

### `dbscanClusters(fields=('x', 'y'), eps=None, minPts=4, name='dbscan_class')`

dbscanClusters() groups nodes that lie close together on screen with
DBSCAN (Ester et al. 1996): a cluster is a dense region (at least
minPts nodes within eps of each other), and nodes in sparse areas are
noise (dbscan_class -1). fields: numeric node fields to measure
distance in, by default the positions (x, y); e.g.
dbscanClusters((degree, pagerank)). Fields aren't rescaled, so give
them comparable ranges. eps=None picks it from the knee of the sorted
k-distance curve and prints it. Stores dbscan_class (name= another
field).

### `egoSplitClusters(resolution=1.0, smallest=2, seed=0)`

egoSplitClusters() finds overlapping communities by ego-splitting
(Epasto, Lattanzi and Paes Leme, KDD 2017): each node is split into
one copy per group of its neighbors that know each other (family,
work, school), each edge joins the right copies, Louvain clusters the
copies (resolution= as louvainClusters), and a node belongs to every
community one of its copies lands in. Unlike clique percolation,
every connected node gets at least one community. Communities of
fewer than `smallest` nodes are dropped. Stores ego_classes ("0;2")
and ego_count; returns the communities, largest first.
showOverlaps(ego_classes) draws them. Direction is ignored.

### `linkCommunities(threshold=None, smallest=2)`

linkCommunities() finds overlapping communities by clustering edges
(Ahn, Bagrow & Lehmann 2010): two edges sharing a node are similar when
their other ends have similar neighborhoods; edges are merged by
single linkage and the dendrogram is cut where partition density is
highest (or at similarity `threshold`, 0-1). Each edge gets link_class;
a node belongs to the communities of its edges (link_classes "0;3",
link_count). Communities of fewer than `smallest` edges are dropped
(link_class -1). Returns node communities, largest first.

### `mclClusters(inflation=2.0, expansion=2, loops=True, iterations=100, name='mcl_class')`

mclClusters() finds clusters by the Markov Cluster algorithm (MCL,
van Dongen 2000): random walks are expanded and then "inflated" until
flow stays inside clusters. inflation (1.2-5, default 2) sets the
granularity: higher gives more, smaller clusters. Uses edge weights;
loops=True adds self loops (recommended). Stores mcl_class (name=
another field).
Works on connected pieces of up to 3000 nodes.

### `mcodeClusters(degreeCutoff=2, scoreCutoff=0.2, haircut=True, fluff=False, fluffDensity=0.1, kCore=2, maxDepth=100, name='mcode_class')`

mcodeClusters() finds densely connected regions with MCODE (Bader &
Hogue 2003), made for protein complexes in interaction networks. Each
node is weighted by the density of the highest k-core of its
neighborhood; complexes grow from the heaviest seeds through
neighbors weighing at least (1 - scoreCutoff) of the seed's. Defaults
are the paper's: degreeCutoff 2, scoreCutoff 0.2, haircut (keep only
the 2-core) on, fluff (add dense neighbors, fluffDensity) off, kCore 2,
maxDepth 100. Stores mcode_class (0 = best scoring, -1 = in none;
name= another field) and
mcode_score (the node weight); returns the complexes, best first, and
prints their scores (density x size).

### `nonBacktrackingClusters(count=None, seed=0, name='nb_class')`

nonBacktrackingClusters() finds communities by spectral clustering
with the non-backtracking matrix (Krzakala et al. 2013): unlike the
adjacency or Laplacian, it keeps working in sparse networks right down
to the limit where communities can be detected at all, and the
number of its real eigenvalues outside the bulk says how many groups
there are (count=None uses that; count= forces one). Stores nb_class
(0 = largest; name= another field). Direction and weights are
ignored. Up to 2000 nodes.

### `showOverlaps(communities, hulls=False, unassigned='lightgray', palette=None)`

showOverlaps(communities) shows overlapping communities: each gets
its own color (palette= a color scale or a list of colors to use
instead), a node in one takes that color, a node in several is drawn
as a pie with a slice per community, and nodes in none are lightgray
(unassigned= another color). communities: the result of
cliquePercolationClusters()/linkCommunities(), any set of sets, or a
field listing them (cpm_classes, link_classes, or a class field).
hulls=True also shades each community. removePies() goes back to
plain nodes.

### `slpaClusters(iterations=20, threshold=0.1, seed=0, name='slpa')`

slpaClusters() finds overlapping communities by SLPA, speaker-listener
label propagation (Xie, Szymanski & Liu 2011): label propagation in
which every node remembers every label it has heard, so a node
between groups keeps several. threshold (0-0.5, default 0.1): the
share of a node's memory a label needs for the node to belong to
it; higher gives fewer overlaps (0.5 or more: none). Stores
slpa_classes ("0;2"), slpa_count and slpa_class (each node's main
community, for comparing with partitions); name= another prefix.
showOverlaps(slpa_classes) draws them. Direction and weights are
ignored; seed=None varies the result.

## Comparing layers (multiplex), edge curvature, how sure a centrality ranking is

### `centralityRange(measure='betweenness', trials=50, drop=0.1, top=10, seed=0, show=True)`

centralityRange(betweenness) asks how much a centrality ranking
depends on the exact edges: it recomputes the measure `trials` times,
each time on a copy with a random share `drop` of the edges removed
(as if they had been missed when the data was collected). Node fields
<measure>_low and <measure>_high get the 5th and 95th percentiles,
<measure>_top the share of trials in which the node was in the top
`top`. It prints the current top nodes with their ranges: a hub whose
top share is near 1 is a safe call, one near 0.5 could easily be
another. measure: a computed node field (betweenness, pagerank,
closeness, eigenvector, coreness, katz, ...). The graph isn't
changed. Returns {name: (low, high)}.

### `layerStats(kind, order=None, show=True)`

layerStats(kind) compares the layers of a multiplex network: one set
of nodes, several kinds of edge told apart by the edge field `kind`
(direction ignored). It prints, per layer, the nodes with an edge in
it, its edges, mean degree and density; for each pair of layers the
edge overlap (the share of pairs linked in either that are linked in
both, Jaccard) and the degree correlation (do hubs in one layer have
many edges in the other?). It adds node fields `participation` (0 =
all of a node's edges in one layer, 1 = spread evenly over all of
them) and `layercount` (layers it has an edge in), and the edge field
`multiplexity` (in how many layers that pair is linked), so
colorize(participation) or g.edges.width = multiplexity show them.
order= a list of layer values sets the order. Returns {"layers":
{layer: {...}}, "overlap": {(l1, l2): share}, "correlation": {(l1,
l2): r}}.

## Structure: bridges, cut nodes, backbones, directed graphs, mixing, comparing partitions

### `ancestors(node)`

ancestors(node): every node with a directed path to node (upstream: what it
depends on or cites, transitively). Undirected edges count both ways.

### `assortativity(field=None, categorical=None)`

assortativity() is the degree assortativity of the graph: positive when
hubs link to hubs, negative when hubs link to small nodes.
assortativity(dept) measures homophily by a field: near 1 = ties stay
within the same value, 0 = random mixing, negative = ties cross values.
Numeric fields use the correlation of values across edges;
categorical=true treats a numeric field (a grade, a class number) as
categories instead, and categorical=false treats a text field's values
as numbers.

### `blockModelClusters(count=4, show=True, name='blockmodel_class')`

blockModelClusters(count) groups the nodes into count positions of structurally
equivalent nodes: nodes tied to the same others (in the same
directions), whether or not they're tied to each other, which is a
role (teacher, broker, follower), not a community. Profiles are
compared by correlation and merged by average-linkage clustering.
Stores each node's position in blockmodel_class (0 = largest; name=
another field), prints the image matrix (the density of ties from
each position to each other; a dense diagonal means cohesive
positions, dense off-diagonals mean roles that serve each other) and
returns the positions, with the matrix in .image. Try
colorize(blockmodel_class), then collapseBy(blockmodel_class) for the
reduced graph.
Fine up to a couple of thousand nodes.

### `bridges()`

bridges(): the edges whose removal would split a connected part of the
graph in two (direction ignored; a pair joined by parallel edges is never
a bridge). bridges().color = red shows the weak ties.

### `compareClusters(field1, field2=None, method='nmi', map=True)`

compareClusters(louvain_class, dept) says how well two partitions of
the nodes agree, over the nodes that have both values. method:

```
"nmi"    normalized mutual information (0..1); rises with the number of
         groups even by chance
"ami"    adjusted mutual information: NMI corrected for chance (0 =
         chance, 1 = identical; Vinh et al. 2009), better when groups
         are small or many
"ari"    adjusted Rand (0 = chance, 1 = identical); "rand" unadjusted
"vi"     variation of information (0 = identical; a true distance,
         Meila 2007); "nvi" divided by log(n), so 0..1
"zrand"  z-Rand (Traud et al. 2011): standard deviations above chance
         of the pairs grouped together in both; best for a partition
         against node attributes, or very different partitions
```

Overlapping communities (bigclam_classes, cpm_classes, ...; a
partition field works too): "onmi" (overlapping NMI, McDaid et al.
2011) or "omega" (the omega index, an adjusted Rand for overlaps).
compareClusters([louvain_class, leiden_class, infomap_class]) compares
every pair, as a table, and (map=true, 3 or more) plots a map where
results that agree sit close together (classical MDS of the
distances). Two fields work for edge fields too.

### `cutNodes()`

cutNodes(): the nodes whose removal would split a connected part of the
graph (articulation points; direction ignored).

### `descendants(node)`

descendants(node): every node reachable from node along directed edges
(downstream: what depends on it, or what it leads to).

### `feedbackEdges()`

feedbackEdges(): directed edges that close cycles (back edges of a
depth-first search, plus self-loops); removing or reversing them leaves
the directed part acyclic. A small set, not necessarily the smallest.

### `mainPath(name=None, weights='spc', method='local', routes=1)`

mainPath() finds the main path of a citation (or other flow)
network: the chain of directed edges that the most source-to-sink
paths run through (Hummon and Doreian's main path analysis; Batagelj
2003). Each directed edge gets its traversal weight in a field named
after weights= (name= another):

```
"spc"   search path count: source-to-sink paths through the edge, as a
        share of all of them (0..1; the default)
"splc"  search path link count: paths from any node to a sink
"spnp"  search path node pair: paths from any node to any node
```

(splc and spnp are scaled so the largest is 1). method="local" (the
default) starts at the strongest edge and extends both ways along the
strongest edge, to a source and a sink (the key-route path);
routes=k starts from the k strongest edges and joins their paths.
method="global" finds the source-to-sink path with the largest total
weight. Edges closing cycles (feedbackEdges()) are ignored. Returns
the path's nodes and edges. In a citation network with edges citing ->
cited, it runs from recent work back to the field's foundations.

### `mixingMatrix(field, show=True)`

mixingMatrix(dept) counts the edges between each pair of values of a
node field (dept1-dept1, dept1-dept2, ...), printed as a table and
returned as {value: {value: count}}. A directed edge counts once, in
its source's row and its target's column (advice up vs. down); an
undirected edge counts both ways. With many values only the 20 most
common are printed.

### `percolation(order='random', bond=False, trials=10, seed=0, show=True, alpha=None, theory=False, core=None)`

percolation() gives the size of the largest connected piece for every
share of nodes present, in one pass (the Newman-Ziff algorithm, Newman,
Networks, section 15.5): nodes are added back one at a time, in an
order, and the pieces they join are merged with union-find. Returns
[(phi, S)]: phi the share of nodes present (occupation probability),
S the largest piece as a share of all nodes. order: "random" (failures;
averaged over `trials` random orders), "degree" (the hubs are the last
to come back, i.e. the first removed by an attack), or a node field
(highest removed first). bond=true occupies edges instead of nodes:
phi is then the share of edges present. With bond=true, alpha= makes
edges between hubs fail first: an edge joining nodes of degrees k and
q stays with a chance proportional to (k q)^-alpha (Hooyberghs et al.
2010, studied on two-mode networks). order="product" with bond=true
is explosive percolation: of two random candidate edges, the one
joining the smaller pieces goes in first (Achlioptas et al. 2009); the
giant piece then appears late and suddenly. core=k measures the
k-core instead of the largest piece (k-core percolation, a sudden
collapse for k >= 3). theory=true (random order) adds the curve
message passing predicts (Karrer, Newman and Zdeborova 2014), dashed,
and prints the critical point two ways: Molloy-Reed <k>/(<k^2>-<k>)
and 1/lambda of the non-backtracking matrix (better on real networks).
Charts the curve. The graph isn't changed. Direction is ignored.

### `reciprocity(method='arc', by=None, name='reciprocated')`

reciprocity(): the share of directed edges whose reverse edge also
exists (1 = every tie returned). Undirected edges are left out.
method="dyad" counts pairs instead: mutual pairs / pairs with any
tie (a -> b, b -> a is one mutual pair, where by edges it is two
returned edges). method="node" stores each node's share of its
partners with whom ties go both ways in the field reciprocated (name=
another). by=dept gives a dict of the reciprocity inside each group.

### `spanningTree(maximum=False, weight='weight')`

spanningTree() returns the edges of a minimum spanning tree (a forest if
the graph is in pieces) by edge weight: the cheapest backbone that keeps
everything connected. spanningTree(maximum=True) keeps the strongest ties
instead, a good backbone when weight means strength:
showOnly(spanningTree(maximum=True)). weight= another edge field to
use (weight=km); weight=None counts every edge the same.

### `transitiveReduction(name='redundant')`

transitiveReduction(): in a directed acyclic graph, the edges implied
by longer paths (a -> c when a -> b -> c exists, and repeated edges). They
are marked in the edge field `redundant` (name= another) and returned, so
transitiveReduction().visible = false shows the backbone of a citation or
dependency graph. Only directed edges count; cycles are an error (see
feedbackEdges).

### `transitivity(directed=False)`

transitivity(): the share of connected triples that close into
triangles (global clustering coefficient; direction ignored).
transitivity(directed=true): the share of two-step paths i -> j -> k
(i and k different) with a direct i -> k as well; undirected edges
count both ways (cyclicity() is the share closed by k -> i).

### `triadCensus(show=True, method='batagelj', panel=False, side='right', trials=0, null='degree', seed=0)`

triadCensus() counts the 16 kinds of directed triads (Holland and
Leinhardt): how often three nodes form a cycle, a transitive triple, a
star and so on. Undirected edges count as mutual. Prints the types that
occur and returns {type: count}. method="batagelj" (default) is Batagelj
and Mrvar's algorithm (2001) in numpy: fast on large sparse graphs, slower
only when some nodes have very many neighbors; method="networkx" counts
with networkx's version of the same algorithm (a check). panel=true also
draws the 16 types in a gallery panel beside the network (side="bottom":
in a row under it), each with its count; clicking one selects the nodes
in triads of that type (003, 012 and 102 have none to select).
trials=20 compares each count with that many random graphs: z = (count -
random mean) / random sd, red in the panel when far commoner than chance,
blue when far rarer. null="degree" (default) keeps every node's in- and
out-degree (arc swaps, as motifCensus), so hubs alone don't make out- and
in-stars stand out; but it breaks mutual pairs, so in a graph with many
of them every type with one looks common. null="man" keeps the numbers
of mutual, one-way and empty pairs instead (U|MAN), but not degrees. With
trials, returns {type: {"count", "random", "sd", "z"}}. In a graph with no
directed edges only 003, 102 (one edge), 201 (open triad) and 300
(triangle) can occur: just those are shown and returned, edges are drawn
without arrows, and null="degree" swaps undirected edges.

## Cohesive subgroups, Krackhardt hierarchy, CONCOR/REGE positions, line graphs, sliding windows

### `concor(splits=1, iterations=50, name='concor_class')`

concor() splits the nodes into positions by CONCOR (Breiger, Boorman
and Arabie 1975): correlate the nodes' tie profiles (whom each sends
to and receives from), then correlate the correlations again and
again until every entry is +1 or -1, which splits the nodes in two.
splits=2 splits each half again (4 positions), and so on. Stores each
node's position in concor_class (0 = largest; name= another) and
returns the positions; showMatrix(order=concor_class) shows the blocks.
Nodes with identical profiles always end up together.

### `cyclicity()`

cyclicity(): the share of two-step paths i -> j -> k (i and k
different) that lead back, k -> i: high when ties go round in cycles,
0 in a pure hierarchy. Undirected edges count both ways. Compare
transitivity(directed=true), the share closed forwards by i -> k.

### `hierarchicalClusters(similarity='structural', linkage='average', count=4, name='hclust_class')`

hierarchicalClusters() groups nodes by agglomerative clustering:
start with each node alone and keep merging the two most similar
groups. similarity: "structural" (correlation of tie profiles),
"rege" (regular equivalence, as rege()), "hops" (fewer steps apart
is more similar), or any square matrix of similarities in the order
of g.nodes (for distances, pass their negatives). linkage: "average"
(mean similarity between the groups), "single" (most similar pair:
long chains) or "complete" (least similar pair: tight groups).
Stores the `count` groups in hclust_class (0 = largest; name=
another) and returns them; showDendrogram() then draws the tree
and showMatrix(order="dendrogram") the matrix in its leaf order.

```
hierarchicalClusters("rege", "complete", 3)
```

### `kPlexes(k=2, smallest=None, limit=1000)`

kPlexes(k=2) finds the k-plexes (Seidman and Foster 1978): the largest
groups in which every member is tied to all but at most k-1 of the
others (k=1: cliques), so one or two missing ties don't break a group
up. smallest= is the least size kept (default 2k-1 and at least 3, so
every pair in a group is at most two steps apart); largest first, up
to `limit`. Direction is ignored. The search grows quickly with k and
with dense graphs: raise smallest= if it says it stopped early.

```
kPlexes(2, smallest=4)
```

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
has nothing to measure). Up to 1000 nodes.

### `lambdaSets(k=2, name='lambda_class')`

lambdaSets(k=2) finds the lambda sets at level k (Borgatti, Everett and
Shirey 1990): groups of nodes that no cut of fewer than k edges
(anywhere in the graph) can separate, so ties between members are
hard to break even if the group has few ties inside. Stores each
node's set in lambda_class (name= another; -1 for none) and returns
the sets, largest first. Direction is ignored and parallel edges
count once. Uses networkx's k_edge_components.

### `lineGraph(name=None)`

lineGraph() opens the line graph in a new tab: a node for each edge,
linked when the two edges share an end (in a directed graph, when
one edge ends where the other starts). Edge fields become node
fields and each node sits midway along its edge, so
betweenness() there ranks the edges. Parallel edges merge. use()
goes back. Uses networkx's line_graph.

### `localBridges(k=3, name='bridge_span')`

localBridges(k=3) returns the local bridges of degree k or more
(Granovetter 1973): ties whose two ends have no other path between
them shorter than k steps, the weak ties that carry news between
circles (bridges(), which have no other path at all, are among them).
Every edge gets its span in bridge_span (name= another): the length of
the shortest other path between its ends (2 when the ends share a
neighbor, 1 for a parallel edge, -1 when there is none). Direction is
ignored.

### `nClans(n=2, smallest=3, limit=1000)`

nClans(n=2) finds the n-clans (Mokken 1979): n-cliques whose members
are still within n steps of each other using only paths inside the
group, so the group doesn't lean on outsiders to be close. Largest
first; smallest= and limit= as in nCliques. Direction is ignored.

### `nCliques(n=2, smallest=3, limit=1000)`

nCliques(n=2) finds the n-cliques (Alba 1973): the largest groups
whose members are all within n steps of each other, counting paths
through nodes outside the group too; n=1 gives ordinary cliques.
smallest= leaves out smaller groups; largest first, up to `limit`.
A path a-b-c-d has the 2-cliques {a,b,c} and {b,c,d}. Direction is
ignored. nClans(n) keeps only those that are close on their own.

### `rege(node=None, iterations=3, name='rege')`

rege() scores how regularly equivalent each pair of nodes is (REGE,
White and Reitz 1983): two nodes are alike when they have ties of the
same kinds (in, out, of the same value) to nodes that are themselves
alike, e.g. two managers with different staff. Iterates
`iterations` times (3, as is usual) from all pairs alike; parallel
edges add to a tie's value, undirected edges count both ways.
rege() returns the matrix of scores (0..1) in the order of g.nodes;
rege(v1) stores each node's score with v1 in the field rege (name=
another) and returns the nodes most like v1.
hierarchicalClusters("rege") groups the nodes by it. Up to 300 nodes.

### `simmelianTies(name='simmelian')`

simmelianTies() marks the Simmelian ties (Krackhardt 1999): ties that
are returned both ways and whose two ends also share a third person
with whom both have returned ties, i.e. ties inside a reciprocated
triangle, which are held to be the strongest and most stable.
Undirected edges count as returned. Sets the edge field simmelian
(name= another) and returns those edges:

```
simmelianTies().color = red
```

### `slidingWindow(time=None, width=1, start=None, step=None, name=None)`

slidingWindow(year, 5, start=1990) opens a new graph (all the nodes,
same places) of the ties whose edge field `year` falls in the window
1990 <= year < 1995: parallel ties merge into one edge whose weight
is the sum of theirs (their number, unweighted). With no start it
slides the window from the first time to the last, `step` apart
(default: width), and returns each window's edges as a set:

```
w = slidingWindow(year, 5)
showOnly(w[2])
```

Dates work too (width in days, or "2w", "3mo", "1y"). With no field it
reads existence ranges (addRange): a tie is in a window it overlaps.

### `tieChange(before, after, time=None, width=None)`

tieChange(1999, 2000) compares the ties at two moments and returns
{"formed": ..., "dissolved": ..., "kept": ...}, each a set of edges
(a tie is a pair of nodes, ordered for directed edges). The moments
are saved states (saveState) when both names are states, else times:
with no field, what exists then (ranges, addRange); with an edge field
of times, tieChange(1999, 2000, year) takes ties up to each time and
width=w only those in [t, t + w). Dissolved edges may be from a
saved state and no longer in the graph.

```
ch = tieChange(1999, 2000)
ch["formed"].color = green
```

### `transitiveClosure(name=None)`

transitiveClosure() opens a copy of the graph in a new tab with an
edge added from every node to every node it can reach (in an
undirected graph, between every pair in the same piece), marked
implied = true; the original edges stay. use(name) goes back (the
message names the original). Uses
networkx's transitive_closure.

## Centralization, reach, power and group centrality; ego-network composition (UCINET)

### `centralization(field='degree')`

centralization(field) is Freeman's (1979) centralization of the whole
graph: how far the most central node stands above all the others,
sum(max - value) over the nodes, divided by the largest that sum can be
on any graph of this size (reached by a star). 1: a star, everything
through one node; 0: every node equally central (a cycle).

```
centralization(degree)
centralization(betweenness)
centralization(closeness)
centralization(eigenvector)
```

indegree and outdegree use the directed maximum (n-1)^2. Weighted
degree is measured against the same total weight T on a star:
instrength and outstrength against (n-1) x T (one node receives, or
sends, everything; (n-2) x T as for strength when no edge is
directed), strength against (n-2) x T. For any other
numeric field there is no known maximum, so it divides by
(n - 1) x (max - min), the observed range (says so when it does).

### `egoStats(field=None, nodes=None, mode='both', write=False, name='ego')`

egoStats() describes every node's ego network (the node, its alters =
neighbors, and the ties among them), one row per ego, as UCINET's Ego
Networks does (Burt 1984; Marsden 1987):

```
size        number of alters
ties        pairs of alters tied to each other (either direction)
pairs       pairs of alters, size (size - 1) / 2
density     ties / pairs
broker      pairs of alters not tied (holes ego bridges); nbroker = broker / pairs
reach2      share of the other nodes within two steps of ego
reach_eff   nodes within two steps / size (new contacts per direct one)
```

With a field (egoStats(dept)), the alters' composition: a count per value
(n:value) and share (p:value), heterogeneity (Blau 1 - sum p^2), iqv
(Blau scaled to 0..1 by the field's number of values), same (share of
alters with ego's value) and ei (E-I for ego: (different - same) / size).
For a numeric field instead: alter_mean and absdiff (mean |ego - alter|).

```
egoStats()
egoStats(dept, nodes=[v1, v2])
egoStats(dept, write=true)        # also store the numbers in ego_size, ego_density, ...
```

mode for directed graphs: "both" (default), "out" (whom ego names) or
"in" (who names ego). Returns the table (write=true: fields named
name + "_" + column).

### `groupCentrality(nodes)`

groupCentrality(nodes) measures how central a set of nodes is as a
group (Everett & Borgatti 1999), e.g. a team or the nodes keyPlayers picks:

```
degree       share of the nodes outside the group tied to a member
closeness    nodes outside / total distance from the group (nearest member)
betweenness  share of pairs outside the group whose shortest paths go
             through a member (counted fractionally)
  groupCentrality([v1, v2, v3])
  groupCentrality(dept == "Sales")
```

Direction and weights are ignored. Uses networkx's group_* functions.
Returns {"degree": ..., "closeness": ..., "betweenness": ...}.

### `kBetweenness(k=2, name='kbetweenness')`

kBetweenness(k) is betweenness counting only shortest paths of at
most k steps (Borgatti & Everett 2006: brokerage that matters locally,
since long chains rarely carry anything). Like betweenness it counts
each pair once in an undirected graph; directed edges are followed
forwards. With k as large as the diameter it equals betweenness.
Written as Brandes' algorithm with the search cut off at k steps.

```
kBetweenness(2)
sortBy(kbetweenness)[-5:]
```

Stored in kbetweenness (name= another) and returned.

### `powerCentrality(beta, name='power')`

powerCentrality(beta) is Bonacich's (1987) power centrality,
c = alpha (I - beta A)^-1 A 1, scaled (alpha) so the squares of the
values add up to the number of nodes. beta > 0: being tied to
well-connected nodes makes you central (like eigenvector centrality as
beta nears 1/lambda); beta < 0: being tied to nodes with few other
options gives you power (exchange networks); beta = 0: degree.

```
powerCentrality(0.1)
powerCentrality(-0.2)
```

|beta| must be below 1/lambda (the adjacency matrix's largest
eigenvalue; returned as .limit). Directed edges count for the sender.
Stored in power (name= another) and returned, with .beta and .limit.

### `reachCentrality(k=2, mode='out', name='reach')`

reachCentrality(k) stores in reach each node's share of the other
nodes it reaches within k steps (Borgatti 2006: who spreads something
furthest in a few steps), and in dwreach the distance-weighted reach,
the mean over the other nodes of 1/distance (0 for unreachable), so a
node 1 step away counts 1, 2 steps 1/2, ... mode="out" follows directed
edges forwards (spreading), "in" backwards, "both" either way.

```
reachCentrality(2)
highest(reach, 5)
```

Returns the reach field (name= another; dwreach is then "dw" + name).

## networkx bridge and sample graphs

### `fromNetworkX(G, name=None)`

fromNetworkX(G) replaces the graph with networkx graph G: its node and
edge attributes become fields (types from the values), `pos` or x/y give
positions (otherwise a spring layout), and direction is kept. String keys
become node names; other keys become n0, n1, ... with the original in
`nxkey`. fromNetworkX(G, "name") opens it in a new tab instead and
switches to it (use("main") goes back).

### `makeSample(name=None)`

makeSample("karate") loads a classic network: karate, lesmis,
florentine, davis, petersen, kite, tutte, dodecahedron, caveman, org.
makeSample() lists them. They come with their attributes (karate's
`club`, lesmis' `weight`, davis' `bipartite`) and a spring layout.

### `setField(values, name, kind=None)`

setField(values, "name") stores a result as a field: a dict from nodes
(or node names) to values, as networkx centralities return; a dict from
node pairs (a, b) to values gives an edge field; a list of node sets (as
community algorithms return) gives each node its set's index, largest
first. The type is taken from the values. Returns the field.

```
setField(nx.core_number(toNetworkX()), "core")
setField(nx.community.greedy_modularity_communities(toNetworkX()), "greedy")
```

### `toNetworkX(directed=None, visibleOnly=False)`

toNetworkX() returns the graph as a networkx graph, to use any networkx
algorithm: node keys are node names, and every field (dept, color, x, y,
pagerank once used, ...) is an attribute; positions are also `pos`.
directed=True/False forces the type (a mixed graph becomes directed, with
undirected edges both ways); visibleOnly=True leaves out hidden elements.
Bring results back with setField:

```
import networkx as nx
setField(nx.katz_centrality(toNetworkX()), "katz")
```

## igraph: communities, large-graph layouts, similarity, patterns, cuts and flows

### `bipartiteLayout(field, hgap=1, vgap=1)`

bipartiteLayout(field) draws a two-mode network in two rows (by a field
with two values, e.g. bipartite in makeSample("davis")), ordering each
row to reduce edge crossings. Without igraph (still loading, or
turned off) the rows are ordered by the barycenter heuristic instead.

### `cohesiveBlocks(name='cohesion')`

cohesiveBlocks() finds nested groups that stay connected after removing
any k-1 nodes (Moody and White's cohesive blocking): a structural view
that k-cores miss. Each node's highest cohesion is stored in `cohesion`
(name= another field);
the blocks are returned, most cohesive last. Slow beyond a few thousand
nodes.

### `cutDendrogram(count)`

cutDendrogram(count) re-cuts the hierarchy of the last walktrapClusters or
fastGreedyClusters into count communities (same field), e.g. driven by a
Slider to explore coarser and finer groupings.

### `dhLayout(seed=0)`

dhLayout() is the Davidson-Harel layout: simulated annealing that
spreads nodes evenly and avoids edge crossings and nodes on edges. Slow
but tidy: for figures of up to a few hundred nodes.

### `dominatorTree(root, name='idom')`

dominatorTree(root) follows directed edges from root and finds, for
every node it reaches, its immediate dominator: the last node every path
from root must pass through (who controls access to whom). Stored in
idom (a node name; name= another field); returns the nodes root
reaches.

### `drlLayout(preset='default', seed=0)`

drlLayout() is a force-directed layout for large graphs (DrL /
OpenOrd): tens of thousands of nodes in seconds, with clusters pulled
well apart. preset: "default", "coarsen" (more separated clusters),
"coarsest", "refine" (polish an existing layout) or "final".

### `eigenvectorClusters(count=None, name='eigen_class')`

eigenvectorClusters() splits the graph by the leading eigenvector of
the modularity matrix (Newman), repeatedly; count limits the number of
communities. Stored in eigen_class.

### `fastGreedyClusters(count=None, name='fastgreedy_class')`

fastGreedyClusters() merges communities greedily by modularity
(Clauset-Newman-Moore), building a hierarchy; count as in
walktrapClusters. Stored in fastgreedy_class; cutDendrogram(count) re-cuts.

### `findPattern(pattern, induced=False, limit=100)`

findPattern(pattern) finds every place where a small pattern occurs in
the graph (subgraph isomorphism, LAD algorithm). The pattern is a list of
pairs, e.g. findPattern([("a","b"), ("b","c"), ("c","a")]) for
triangles, or a networkx graph (after import networkx as nx:
nx.cycle_graph(4), nx.star_graph(3)).
induced=True requires no extra edges among the matched nodes. Returns
up to `limit` matches, each a set of nodes; the same nodes matched in
another order count once.

### `fluidClusters(count, seed=0, name='fluid_class')`

fluidClusters(count) splits a connected graph into exactly count communities
(fluid communities). On a graph in pieces run it on one part, e.g. in
subgraph(giantComponent()). Stored in fluid_class.

### `infomapClusters(trials=10, seed=0, name='infomap_class')`

infomapClusters() finds communities by Infomap (how a random walker's
flow stays inside groups), following edge direction and weights; a good
choice for directed networks such as citations or web links. Stored in
infomap_class.

### `labelPropagationClusters(field=None, seed=0, name='lpa_class')`

labelPropagationClusters() finds communities very fast (linear time) by
letting each node adopt its neighbors' most common label; good for very
large graphs, rougher than Leiden. labelPropagationClusters(field)
starts from the values of a field and keeps those nodes fixed, filling in
the rest (semi-supervised). Stored in lpa_class.

### `largestCliques()`

largestCliques() returns the largest cliques (groups where everyone is
linked to everyone), each a set of nodes. Exponential in the worst
case, fast on sparse graphs.

### `leidenClusters(resolution=1.0, objective='modularity', iterations=-1, seed=0, name='leiden_class', initial=None)`

leidenClusters() finds communities with the Leiden algorithm (better
than Louvain: every community is internally connected) and stores them
in leiden_class (0 = largest). resolution > 1 gives more, smaller
communities. objective="CPM" (constant Potts model) avoids modularity's
resolution limit; its resolution is a density, typically 0.001-0.1.
iterations=-1 runs until stable; seed=None varies the result.
initial=field starts from the groups of a node field (an earlier
clustering), so a small change to the graph gives a similar result
(clusterStates does this through a sequence of states).

### `lglLayout(root=None, seed=0)`

lglLayout() is the Large Graph Layout: grows the drawing outward from
a root node (default: a random one, or lglLayout(v1)), suited to big,
tree-like networks.

### `maxFlow(source, target, capacity=None, name='flow')`

maxFlow(source, target) computes the maximum flow from source to
target, following edge direction when the graph has directed edges.
Every edge carries 1 (so the flow counts edge-disjoint routes);
capacity= an edge field gives each edge's capacity, e.g.
maxFlow(v1, v9, capacity=weight). Each edge's flow is stored in the
edge field flow (name= another); returns the total.

### `maxMatching(field=None)`

maxMatching() returns a largest set of edges with no node in two of
them (pairs everyone it can); maxMatching(field) matches across the two
values of a field in a two-mode network, using weights.

### `minCut(source, target, capacity=None)`

minCut(source, target) returns the fewest edges whose removal
separates source from target (direction ignored); capacity= an edge
field, minCut(v1, v9, capacity=weight), gives the cut of least total
capacity. Prints the cut's size.

### `optimalClusters(name='optimal_class')`

optimalClusters() finds the partition with the highest possible
modularity (exact, by integer programming): only for small graphs (up
to about 100 nodes), as a baseline for the other methods. Stored in
optimal_class.

### `personalizedPagerank(seq, damping=0.85, name='ppr')`

personalizedPagerank(seq) ranks every node by how easily a random walk
restarting at the given nodes reaches it: relevance to a chosen set
(e.g. personalizedPagerank(sel) or personalizedPagerank(v1)). Stored in
the field ppr (name= another), which is returned.

### `predictLinks(count=20, method='adamic_adar', show=True, add=False, name='predicted', twoMode=None, fields=None, threshold=None)`

predictLinks() lists likely missing edges: pairs of nodes that aren't
linked but share neighbors, scored by "adamic_adar" (shared neighbors,
rare ones counting more), "jaccard", "common" (count of shared
neighbors) or "resource" (resource allocation). A node's neighbors
never include itself, so self-loops are ignored (networkx and igraph
count a loop as 2 in degree, and differ unless loops are dropped).
Returns the `count` pairs as (node, node, score), best first;
threshold=0.5 keeps only pairs scoring at least 0.5 (count=None: all
of them). Scores are on each method's own scale (jaccard 0-1, the
others grow with shared neighbours), so a threshold suits one method.
add=true also adds them as edges with their score in the edge field
predicted (name= another), so remove(predicted < 0.5) drops weak ones,
showOnly(predicted != None) shows them all, colorize(predicted) draws
their strength, and undo() takes them away. Edges added by an earlier
add=true count as real ties: remove(predicted != None) first for a
fresh prediction (it warns when there are some).
In a two-mode network the two ends of a missing link share no
neighbors, so give the side field: predictLinks(twoMode=kind) scores
only pairs across the sides, by "l3" (paths of length 3, each counted
1/sqrt(degrees of its middle nodes); Kovacs et al. 2019; the default)
or "sinh" (the odd part of the exponential of the normalized network,
Kunegis et al. 2010).
fields=[dept, office] also counts shared attribute values as shared
items, as in Adamic & Adar's original Friends and Neighbors (2003):
nodes with the same value of a field share that value, and with
adamic_adar each shared value adds 1/log(how many nodes have it), so a
rare value counts more, the same as a rare neighbor. Pairs then need
a shared neighbor or a shared value.
evaluateLinks() tests how well a method would have predicted.

### `rewire(times=None, name=None, seed=0, keep=None)`

rewire() makes a randomized copy of the graph in a new tab keeping
every node's degree (repeated swaps of edge ends, 10 x edges by
default): the null model for "is this structure more than chance?".
Compare e.g. transitivity() or modularity here and there. Edge weights
travel with the swapped ends. keep=field only swaps ends that share
that field's value, so the edges between each pair of values stay
the same in number: rewire(keep=kind) keeps a two-mode network
two-mode (plants still only link to pollinators).

### `similarTo(node, method='jaccard', count=10, alpha=0.9, name='similarity')`

similarTo(v1) scores every node by how much its neighborhood overlaps
v1's, stores the score in the field similarity (name= another) and
returns the `count` most similar nodes. method: "jaccard" (shared neighbors / all
neighbors of either), "dice" (2 x shared / sum of degrees), or
"adamic_adar" (shared neighbors, rare ones counting more), or
"regular": regular equivalence (Leicht, Holme and Newman), where nodes
are similar if their neighbors are similar, so nodes with the same
role score high even with no neighbors in common; alpha (below 1)
weighs longer paths, or "role": GraphWave signatures (as roleEmbed),
so nodes in the same kind of position match wherever they are, scored
1 / (1 + distance) (up to 2000 nodes). Direction is ignored.

### `simplify(combine='sum', loops=True)`

simplify() merges parallel edges between the same two nodes (and the
same direction) into one, whose weight combines theirs: combine="sum"
(default), "max", "min", "mean" or "first"; loops=True also removes
self-loops. One undo step.

### `spinglassClusters(spins=25, gamma=1.0, seed=0, name='spinglass_class')`

spinglassClusters() finds communities by simulated annealing of a spin
model (Reichardt-Bornholdt); handles negative edge weights (signed
networks). Slow: for graphs up to about 2,000 nodes. spins is the most
communities allowed, gamma > 1 favors smaller ones. Stored in
spinglass_class. Needs a connected graph.

### `umapLayout(minDist=0.01, epochs=500, seed=0)`

umapLayout() places nodes by UMAP on the graph's connections: tight,
well-separated islands for clusters. Edge weights count as similarity.
minDist (0..1) is how tightly points may pack; more epochs, more
polish.

### `useIgraph(on=True)`

useIgraph(on=false) makes the statistics use networkx / numpy instead of
igraph (to compare results or work around a problem); useIgraph() turns
igraph back on. Prints which engine is active.

### `voronoiClusters(name='voronoi_class')`

voronoiClusters() picks central "generator" nodes automatically and
gives every other node to its nearest one (by weighted distance); the
communities are stored in voronoi_class (name= another field) and
returned, with the generator nodes in their .seeds.

### `walktrapClusters(count=None, steps=4, name='walktrap_class')`

walktrapClusters() groups nodes that short random walks (steps long)
tend to stay among, building a hierarchy; count=None cuts it where
modularity is highest, walktrapClusters(8) gives 8 communities.
Stored in walktrap_class; cutDendrogram(count) re-cuts it.

## Graphviz layouts: dot, neato, sfdp, fdp, circo, twopi, osage; overlap removal

### `circoLayout(mindist=0.5)`

circoLayout() puts the biconnected parts of the graph on circles,
chained together: shows rings and cycles (pathways, loops).
mindist= the space between neighbors on a circle, in inches (0.5:
edges about as long as frLayout's; Graphviz's own default, 1, spreads
the drawing about twice as wide).

### `dotLayout(rankdir='TB', clusters=None, nodesep=0.25, ranksep=0.5, route=True)`

dotLayout() draws the graph in layers with Graphviz's dot: edges point
down (rankdir="LR": left to right; "BT", "RL"), crossings are minimized
and long edges are routed around nodes as smooth bends (route=False:
straight edges). clusters=dept keeps each value's nodes together in a
box. nodesep and ranksep are spacings in inches. Best for hierarchies,
dependency and citation graphs.

### `fdpLayout(clusters=None, overlap='prism')`

fdpLayout() is a force layout that can keep clusters together:
fdpLayout(clusters=louvain_class) gives each community its own box.

### `graphvizLayout(engine='dot', **attrs)`

graphvizLayout("neato") lays the graph out with any Graphviz engine:
dot, neato, fdp, sfdp, circo, twopi, osage or patchwork. Keyword
arguments become Graphviz graph attributes, e.g.
graphvizLayout("neato", mode="sgd", overlap="prism") or
graphvizLayout("dot", rankdir="LR", ranksep=1). Pinned (fixed) nodes stay
put in neato and fdp.

### `neatoLayout(mode='major', model='shortpath', field=None, overlap='prism')`

neatoLayout() places nodes so their distances on screen follow their
distances in the graph (stress majorization: the best-quality layout up
to a few thousand nodes). mode: "major" (default), "sgd" (faster),
"KK" (Kamada-Kawai); model="circuit" uses resistance distance;
field=weight makes an edge field the preferred edge length;
overlap="prism" (default) then removes node overlaps (overlap="true"
leaves them).

### `osageLayout(clusters)`

osageLayout(dept) packs each value's nodes into a rectangle and packs
the rectangles together: a compact overview of the groups.

### `prismLayout(method='prism', sep=4)`

prismLayout() moves nodes apart until none overlap, keeping the shape
of the current layout (Graphviz's PRISM). Works after any layout. method:
"prism" (default), "voronoi", "scale" (spread evenly), "compress";
sep is the extra margin in points.

### `routeEdges(method='curved', padding=4, edges=None, live=None, force=False)`

routeEdges() reroutes edges around the nodes in their way, leaving
the nodes where they are: "curved" (smooth curves, the default),
"ortho" (horizontal and vertical pieces with right-angle turns, as in
circuit and architecture diagrams) or "polyline" (straight pieces).
padding=8 keeps edges that far from nodes (default 4). edges= routes only some:
edges, or nodes (the edges among them); every node is still in the
way, and nodes must not overlap (prismLayout() moves them apart).
With live=true (the default under 300 edges) edges are routed
again when you drag a node; a layout, bundleEdges or straightenEdges
stops that. g.edges >> routeEdges("ortho") and (dept == 'dept1') >> routeEdges
do the same.
straightenEdges() makes them straight again.

### `sfdpLayout(overlap='prism', K=None)`

sfdpLayout() is Graphviz's multilevel force layout: fast on large graphs
(thousands to tens of thousands of nodes) with good global structure.
K is the ideal edge length in inches; overlap="prism" removes overlaps.

### `twopiLayout(root=None)`

twopiLayout(v1) places nodes on rings by their distance from a root
(Graphviz's twopi; default root: chosen by Graphviz).

## ELK layouts (Eclipse Layout Kernel): layered, trees, radial, stress, force, packing

### `elkLayout(algorithm='layered', direction=None, spacing=None, route=True, options=None)`

elkLayout() runs an ELK (Eclipse Layout Kernel) layout; the default,
"layered", is a Sugiyama-style layered drawing with its edges routed
around the nodes. Other algorithms: "mrtree", "radial", "stress",
"force", "disco", "box", "rectpacking", "random". direction= "DOWN"
(default for layered), "RIGHT", "LEFT" or "UP"; spacing= the space
between nodes; route=false keeps edges straight; options= any other ELK
options, e.g. options={"layered.spacing.nodeNodeBetweenLayers": 80}
(the "elk." prefix is added). Pinned nodes keep their positions where
the algorithm supports it.

## Cola layout (WebCola): constrained stress layout, no overlaps, flow

### `colaLayout(edgeLength=None, nodeSpacing=10, avoidOverlap=True, flow=None, flowSeparation=50, alignment=None, gapInequalities=None, handleDisconnected=True, unconstrIter=0, userConstIter=0, allConstIter=0, iterations=1000, maxSimulationTime=4000, convergenceThreshold=0.01, edgeSymDiffLength=None, edgeJaccardLength=None, randomize=False, seed=0)`

colaLayout() runs Cola (WebCola, the constraint-based layout of Tim Dwyer
and colleagues: Dwyer, Koren & Marriott, "IPSep-CoLa", InfoVis 2006; Dwyer,
Marriott & Stuckey, "Fast node overlap removal", GD 2005), ported from
WebCola with the defaults of cytoscape.js-cola. It minimizes stress (each
pair of nodes as far apart as their graph distance) by gradient descent,
and after every step projects the positions onto separation constraints
solved with VPSC, so nodes never overlap and user constraints hold.
It starts from the current positions and animates; Stop ends it early.

Options, by keyword:

```
edgeLength        ideal edge length (100), or an edge field giving one per edge
edgeSymDiffLength / edgeJaccardLength
                  instead: base length scaled up by how different the two
                  end nodes' neighborhoods are (Cola's link-length helpers)
nodeSpacing       extra space around every node (10)
avoidOverlap      keep node boxes apart (true)
flow              "y": every edge points down, "x": left to right, by at least
                  flowSeparation (50); edges inside cycles are left free
alignment         {"vertical": [[a, b, ...], ...], "horizontal": [[...]]}: each
                  list shares an x (vertical) or y (horizontal) coordinate;
                  an entry may be (node, offset)
gapInequalities   [{"axis": "y", "left": a, "right": b, "gap": 25}, ...]: b at
                  least gap below (or right of) a; "equality": true makes it exact
handleDisconnected  pack connected components side by side (true; skipped
                  when any node is pinned, so pinned nodes stay put)
unconstrIter, userConstIter, allConstIter
                  Cola's initial iterations without constraints, with user
                  constraints only, and with all constraints (0, 0, 0)
iterations        most iterations of the main loop (1000)
maxSimulationTime stop the main loop after this many ms (4000; None for no
                  limit -- needed for exactly repeatable results on big graphs)
convergenceThreshold  stop when a step moves nodes less than this (0.01)
randomize         start from random positions instead (false); seed= picks them
```

Pinned (fixed) nodes stay where they are. Every pair of nodes is compared,
so it suits graphs up to a few thousand nodes.

## CiSE: clusters drawn as circles

### `ciseLayout(clusters, nodeSeparation=12.5, idealInterClusterEdgeLengthCoefficient=1.4, allowNodesInsideCircle=False, maxRatioOfNodesInsideCircle=0.1, springCoeff=0.45, nodeRepulsion=4500, gravity=0.25, gravityRange=3.8, seed=0)`

ciseLayout(clusters) draws each cluster's nodes on a circle and lays
the circles out with a spring embedder (CiSE, Dogrusoz, Belviranli &
Dilek, IEEE TVCG 2013; ported from the i-Vis group's (Bilkent)
cytoscape.js-cise). clusters is a node field or its name -- one
circle per value, nodes with no value (None) are placed freely, e.g.
ciseLayout(louvain_class) or ciseLayout("dept") -- or a list of node
groups such as groupBy(dept).

Steps: AVSDF orders each circle to cut crossings; a CoSE spring embedder
places the circles (as big nodes) and the free nodes; then springs on
inter-cluster edges move and turn the circles, circles are reversed
when that aligns them better with their neighbors, and neighboring
nodes on a circle swap when that does not add crossings.

nodeSeparation (12.5) is the gap between nodes on a circle;
idealInterClusterEdgeLengthCoefficient (1.4) scales the 50 px ideal
length of inter-cluster edges; allowNodesInsideCircle=true lets up to
maxRatioOfNodesInsideCircle (0.1) of a circle's nodes that only link to
their circle neighbors move inside it; springCoeff (0.45),
nodeRepulsion (4500), gravity (0.25) and gravityRange (3.8) tune the
spring embedder; seed= the random start of the circle placement.

Pinned (fixed) nodes stay put: CiSE itself has no pinning, so a pinned
node is taken out of its cluster and treated as an immovable free node.

## Layouts

### `binPackLayout(rescale=True)`

binPackLayout() packs the connected components next to each other,
first rescaling them to similar densities; binPackLayout(false) packs
them without rescaling.

### `centerAfterLayout(state)`

centerAfterLayout(state): whether the view re-centers after each layout
(default true). Disable it to control the view yourself.

### `chordLayout(field, bundle=True)`

chordLayout(field) draws the network as a chord diagram: every node on
one ring, each group of a node field in its own arc (largest group first,
best-connected nodes first), with the edges bundled as chord diagrams
draw them (hierarchical edge bundling: through a point inside each
group's arc), so the links between two groups merge into one arc.
bundle=false keeps edges straight; bundle=0.5 bundles less (0..1,
default 0.85). The ring's size follows the node sizes. plotChord(field) is the
same picture as a chart, one arc per group.

### `circleLayout(field=None, node=None, x=None, y=None)`

circleLayout() places all nodes evenly on a circle (radius 450 around 500,500).

circleLayout(field) makes one circle per value of a node field (bigger
groups get bigger circles, the biggest first), packed in rows.

circleLayout(field, node) puts node at (500, 500) and its
neighbors on a circle around it, ordered by `field`, at a radius
proportional to `field` (a node field of the neighbors, or an edge
field of the connecting edges). Other nodes are left alone.
circleLayout(field, node, x, y) puts it at (x, y) instead.

### `dagLayout()`

dagLayout() lays out a directed acyclic graph with a spring layout,
keeping each node on a horizontal line for its level (sources at the
top), for 500 iterations (fewer on graphs over 1000 nodes). Cycles are
broken first.

### `fcoseLayout(quality='default', seed=0, idealEdgeLength=50, nodeRepulsion=4500, edgeElasticity=0.45, gravity=0.25, gravityRange=3.8, nodeSeparation=75, sampleSize=25, iterations=2500)`

fcoseLayout() runs fCoSE (Balci & Dogrusoz 2022, as in Cytoscape.js):
a fast spectral draft, then the CoSE spring embedder to tidy it. Good
all-round quality, fast on large graphs. quality="draft" stops after the
spectral step, "proof" cools more slowly for a tidier result.
idealEdgeLength (50), nodeRepulsion (4500), edgeElasticity (0.45),
gravity (0.25) and gravityRange (3.8) tune the springs;
nodeSeparation (75) and sampleSize (25) the spectral step. Pinned
(fixed) nodes stay where they are. Components are packed side by side.

### `forceAtlas2Layout(iterations=None, scaling=None, gravity=1.0, strongGravity=False, linLog=False, dissuadeHubs=False, preventOverlap=False, edgeWeightInfluence=1.0, gravitySources=None, continuous=False)`

forceAtlas2Layout() runs Gephi's ForceAtlas2 from the current positions
(animated; Stop ends it early). Options, by keyword:

```
iterations           steps to run (default 500, fewer on big graphs)
scaling              repulsion strength (default 2, or 10 under 100 nodes)
gravity              pull toward the center (default 1)
strongGravity=true   gravity grows with distance (keeps components close)
linLog=true          LinLog mode: tighter, more separated clusters
dissuadeHubs=true    pushes hubs to the periphery (authorities central)
preventOverlap=true  keep node discs apart (best run after a first pass)
edgeWeightInfluence  0 ignores weights, 1 uses them, >1 exaggerates
gravitySources       nodes that act as extra centers of gravity: every
                     node is pulled toward the nearest of them (in
                     hops) instead of the center, so the graph forms
                     a cluster around each (MultiGravity ForceAtlas2)
```

E.g. forceAtlas2Layout(linLog=true, preventOverlap=true)
continuous=true keeps it running between cells (stopLayout() or Esc ends it):
drag nodes or change the graph and it carries on from there.

### `frLayout(width=None, height=None, continuous=False)`

frLayout() runs Fruchterman-Rheingold (as in Pajek) starting from the
current positions and fits the result into a square grid sized for the
graph (side about 8 x node size x sqrt(nodes)) with cells the size of the
largest node; frLayout(width, height) uses that area.
continuous=true keeps it running between cells (stopLayout() or Esc ends it):
drag nodes or change the graph and it carries on from there.

### `gemLayout(seed=0)`

gemLayout() runs the GEM force-directed layout (Frick et al.);
seed= picks another starting sequence for the random generator.

### `hiveLayout(axis=None, position=None, transform='rank', axes=None, inner=60, length=440, curved=True)`

hiveLayout(axis, position) draws a hive plot (Krzywinski et al.): one
radial axis per value of the node field `axis` (the most common values,
at most `axes` of them, the rest merged into "other"), each node placed
along its axis by the numeric field `position` (default totaldegree),
and edges drawn as curves between axes. transform is "rank" (default; evenly
spread), "linear" or "log". Without `axis`: for directed graphs the
classic source / hub / sink axes (only outgoing, both, only incoming
edges), otherwise leaves / connectors / hubs by degree. The axes are drawn
with their labels; any later layout removes them.
E.g. hiveLayout(dept, pagerank) or hiveLayout(louvain_class, axes=5)

### `isomLayout(iterations=None)`

isomLayout() runs the JUNG ISOM (self-organizing map) layout for 2000
epochs; isomLayout(iterations=n) runs n epochs.

### `jfrLayout()`

jfrLayout() runs the JUNG Fruchterman-Rheingold layout (random start in
a 1000 x 1000 area, up to 700 cooling iterations).

### `jkkLayout()`

jkkLayout() runs the JUNG Kamada-Kawai layout: unweighted graph
distances, random start, 2000 iterations each moving the worst-placed
node. (kkLayout is GUESS's own Kamada-Kawai: a circle start, each
component separately, fitted to a box.)

### `jSpringLayout(iterations=None)`

jSpringLayout() runs the JUNG spring layout from random positions until
it settles or for 500 iterations (fewer on graphs over 1000 nodes);
jSpringLayout(iterations=n) runs exactly n iterations.

### `kkLayout(width=None, height=None)`

kkLayout() runs Kamada-Kawai on each connected component, starting from
a circle, then fits the result into a square sized for the
graph (side about 8 x node size x sqrt(nodes)); kkLayout(width, height)
uses that area instead.

### `labelAdjustLayout(margin=2)`

labelAdjustLayout() moves nodes just enough that nodes and their
visible labels stop overlapping (Gephi's Label Adjust).

### `layoutOnly(nodes, layout=None, *args, **options)`

layoutOnly(sel) lays out just those nodes, leaving every other node where
it is: forceAtlas2Layout settles them against their neighbors.
layoutOnly(sel, circleLayout) uses another layout (any, by function or
name; more arguments go to it): the nodes are laid out by themselves, then
sized so their edges are as long as the graph's usual edge, but never
larger than the box they took up, and centered in it. Nodes pinned
(n.fixed = true) stay pinned. Then they are nudged apart from each other
(tidy=false skips it). Returns the nodes.

### `mdsLayout()`

mdsLayout() places nodes by classical multidimensional scaling of the
edge weights (an edge's weight is the distance between its endpoints,
every other pair is at distance 1). Nodes without edges are not moved.

### `mirrorLayout(horizontal=True)`

mirrorLayout() flips the layout left-right; mirrorLayout(false) flips it
upside down.

### `moveLayout(x, y)`

moveLayout(x, y) moves the layout so its top-left corner is at (x, y).

### `noverlapLayout(margin=5, ratio=1.2)`

noverlapLayout() nudges nodes apart until none overlap (Gephi's Noverlap):
each node is treated as a disc of ratio x its size plus margin.

### `physicsLayout(iterations=None, continuous=False)`

physicsLayout() runs the graphopt physics layout (charged nodes, springs)
for 500 steps from the current positions (fewer on graphs over 1000
nodes); physicsLayout(iterations=n) runs n steps.
continuous=true keeps it running between cells (stopLayout() or Esc ends it):
drag nodes or change the graph and it carries on from there.

### `pullComponents(state=True)`

pullComponents(false) stops force-directed layouts (frLayout,
forceAtlas2Layout, springLayout, kkLayout, …) from pulling small
components back toward the largest one when they finish; by default
each drifts straight back toward its center until it nearly touches
something, so no big empty space is left. pullComponents() turns it on
again.

### `radialLayout(node, edges=None, direction='out')`

radialLayout(node) lays the graph out as a radial tree around node
(placed at 0,0), following a breadth-first spanning tree (Eades'
radial drawing). Nodes not reachable from it stay put.
radialLayout(node, edges) restricts the tree to the given edges.
Directed edges are followed outwards; direction="in" follows them
backwards (everything that leads to node), "both" ignores direction.

### `randomLayout(width=None, height=None, smooth=0)`

randomLayout() places nodes at random in a square sized for the graph
(side about 8 x node size x sqrt(nodes): 10 nodes of size 10, 253);
randomLayout(width, height) uses a width x height area. smooth=3 then
moves each node halfway to its neighbors' average, 3 times: still quick
on huge graphs (about 50 ms more for 50,000 nodes), with edges about 6
times shorter. More rounds shorten them further but pile leaves onto hubs.

### `rescaleLayout(*d)`

rescaleLayout(percent) scales the layout by percent (0.5 = half size)
about its top-left corner; rescaleLayout(xpercent, ypercent) scales each
axis separately; rescaleLayout(width, height) with integers fits the
layout into a width x height box at the origin. rescaleLayout(nodes,
percent) or rescaleLayout(nodes, xpercent, ypercent) spreads out (or
draws together) just those nodes about their center, leaving the rest
where they are (Gephi's Scale layout).

### `ringMove(node, index)`

ringMove(node, index) moves a node to position index around the circle made by
circleLayout() and re-spaces the ring (what dragging a node around the
circle does).

### `rotateLayout(degrees=90)`

rotateLayout(degrees) turns the layout clockwise about its center.

### `scatterLayout(x, y, width=1000, height=1000)`

scatterLayout(x, y) places nodes by two numeric fields (x to the
right, y upwards) in a width x height area. Dragging a node then edits
those two values.

### `sgdLayout(iterations=30, weight=None, seed=0, eps=0.01, length=40)`

sgdLayout() draws the graph by minimizing stress with stochastic
gradient descent (Zheng, Pawar & Goodman 2019, the s_gd2 method): every
pair of nodes moves toward being as far apart as their graph distance,
`length` pixels per hop. It starts from random positions and is fast
and reliable, often better than Kamada-Kawai. iterations= sets the
number of passes (30), weight= an edge field used as edge lengths,
eps= how small the last steps get (0.01), seed= the random start.
Each connected component is laid out on its own, then packed;
components of more than 3,000 nodes are refused (use pivotMDSLayout
or drlLayout).

### `springLayout(iterations=None, continuous=False)`

springLayout() runs the GUESS spring layout from the current positions
until it settles or for 1000 iterations (fewer on graphs over 1000
nodes: 1000 * 1000 / nodes, at least 100); springLayout(iterations=n)
runs exactly n iterations. Stop it early with the Stop button.
continuous=true keeps it running between cells (stopLayout() or Esc ends it):
drag nodes or change the graph and it carries on from there.

### `stopLayout()`

stopLayout() stops a layout started with continuous=true.

### `sugiyamaLayout(bends=False)`

sugiyamaLayout() draws the graph in layers (Sugiyama): edges are made
acyclic, nodes put on levels so every edge points down, crossings reduced
by barycentres, on a 250 x 150 grid. sugiyamaLayout(true) also routes
long edges through dummy positions.

### `sugiyamaLayout2()`

sugiyamaLayout2() is a simpler layered layout: levels 200 apart, each
node given horizontal room in proportion to its children.

### `translateLayout(dx, dy)`

translateLayout(dx, dy) moves every node by (dx, dy).

### `treeLayout(root=None, horizontal=False, spacing=None)`

treeLayout() draws each connected component as a tidy tree (a
breadth-first spanning tree from its best-connected node, or from root),
parents centered over their children; horizontal=true grows it left to
right; spacing sets the distance between neighboring leaves.

### `weightedKKLayout()`

weightedKKLayout() runs the JUNG Kamada-Kawai layout using shortest
paths where each edge's `weight` is its length.

### `weightedSpringLayout(minLength, maxLength, iterations=None, continuous=False)`

weightedSpringLayout(minLength, maxLength[, iterations]) is springLayout
with each edge's natural length mapped linearly from its `weight`
(lowest weight -> minLength, highest -> maxLength). Iterations as for
springLayout.
continuous=true keeps it running between cells (stopLayout() or Esc ends it):
drag nodes or change the graph and it carries on from there.

## Spatial networks: proximity graphs (Gabriel, Delaunay, nearest neighbors) and interaction models (gravity, Rihll-Wilson, radiation)

### `interactionModel(model='retail', size=None, alpha=1.05, beta=0.1, gamma=None, edges='largest', lat=None, lon=None, x=None, y=None, iterations=10000)`

interactionModel("retail") estimates how much flows between places
from where they are (and, for some models, how big they are), as in
Brughmans and Peeples, Archaeological Network Science, chapter 8.
Distances d come from the nodes' locations, as in proximityGraph (km
from latitude/longitude, or x= and y= fields).

```
"gravity"   T_ij = v_i v_j f(d_ij), with v = size= (a node field;
            default 1) and deterrence f(d) = exp(-beta d), or
            1 / (1 + beta d)^gamma when gamma= is given
"retail"    Rihll and Wilson (1987): every place sends out the same
            flow, shared among destinations by attractiveness W^alpha
            exp(-beta d); W then grows where more arrives
            (dW = 0.01 (inflow - W)) until it settles. Places that
            take in more than their own largest outflow are
            "terminals", the centers the model finds without being
            told any sizes
"radiation" Simini et al. (2012): T_ij = m_i n_j / ((m_i + s_ij)
            (m_i + n_j + s_ij)), s_ij the size of everything nearer
            to i than j is; size= the population (default 1)
```

Stores each node's total inflow in `inflow` (and, for retail, its
final attractiveness in `W` and `terminal` true or false), and replaces
the edges with flows (field `flow`): edges="largest" (default) draws
each place's largest flow to another place; a number such as 0.1
keeps that share of the strongest flows. Returns the flows as a
matrix (m.row(v), m.show()). alpha: returns to scale (above 1, big
places pull more than their share); beta: how fast flow falls off
with distance (per km for latitude/longitude).

### `proximityGraph(method='gabriel', k=3, distance=None, beta=1.5, lat=None, lon=None, x=None, y=None, name='length')`

proximityGraph("gabriel") replaces the edges with a proximity graph of
the nodes' locations: who is near whom, the usual null model for
spatial interaction (Brughmans and Peeples, Archaeological Network
Science, section 7.6). Methods, from sparsest to densest:

```
"mst"       minimum spanning tree: the shortest edges that connect
            everything
"relative"  relative neighborhood graph: i and j are linked unless
            some k is nearer to both of them than they are to each
            other (Toussaint 1980)
"beta"      beta skeleton, beta >= 1 (beta=): an empty region
            between i and j, the bigger beta the sparser (beta=1 is
            the Gabriel graph, beta=2 the relative neighborhood
            graph; Kirkpatrick and Radke 1985)
"gabriel"   i and j are linked when the circle with them at the
            ends of its diameter holds no other node (Gabriel and
            Sokal 1969)
"delaunay"  the Delaunay triangulation: neighbors across the
            edges of their Voronoi (Thiessen) cells
"knn"       each node to its k nearest (k=3); a link either way
"distance"  every pair within distance= of each other
```

Locations come from latitude/longitude fields (as geoLayout finds
them; distances in km), or x= and y= fields of projected coordinates
(UTM eastings and northings, in their units), or the drawing. Each
edge gets its length in the field `length` (name= another). Hidden
nodes are left out. Undo brings the old edges back. Returns the number
of edges.

## Structure-aware layout (motifLayout, after LUMINA)

### `motifLayout(spacing=None, minStar=3, minCycle=3, maxCycle=40, minChain=2, minParallel=2, leavesAround=True, gap=2.0, iterations=300, outline=False, seed=0)`

motifLayout() is a structure-aware layout (a port of LUMINA, the
IntAct team's layout for protein networks). It finds four shapes and
gives each its own arrangement: cycles become circles, chains (paths
ending in a leaf) hang off their anchor as small rings, a node with
leaves becomes a star with the leaves in rings around it, and nodes
sharing exactly the same neighbors (parallel) line up in a grid
between them. Each shape is treated as one big node while the whole
is laid out by stress majorization, so the drawing keeps graph
distances; components are turned to fit and packed. Each node's shape
is stored in the field `motif` ("star 3", "cycle 1", …), so
colorize(motif) or groupBy(motif) work.

spacing= the distance between neighboring nodes in a shape (default:
from node sizes); gap= the room between shapes, in spacings;
minStar= the leaves a node needs to be a star (leavesAround=false
leaves smaller groups of leaves to the layout); minCycle/maxCycle and
minChain set the sizes of rings and chains; outline=true draws an
ellipse or box around each shape (removeConvexHulls() clears them).
Fixed nodes keep their positions.

## More layouts: multipartite, concentric, ordered, circle packing, isometric layers

### `circlePackLayout(*fields, padding=4, outlines=True)`

circlePackLayout(field) packs the nodes as circles inside one circle
per value of a field; circlePackLayout(field1, field2, ...) nests them
(each value of field2 a circle inside its field1 circle, and so on). Each
node keeps its size, so nothing overlaps; padding is the gap between
circles. The group circles are drawn and labeled (outlines=false
leaves them out); any later layout removes them. Without a field all
nodes are packed into one circle. (Bostock's d3 circle packing.)

### `concentricLayout(field, rings=None)`

concentricLayout(field) puts the nodes on rings by their value of a
field, the highest value in the center (degree, a score, a level). A
numeric field with many values is cut into `rings` equal ranges
(default 8); a text field gets one ring per value. Each ring is ordered
so neighbors of the ring inside sit near them, and spaced to fit the
nodes' sizes. Compare twopiLayout(root), rings by distance from one node.

### `dualCircleLayout(count=None, field='degree')`

dualCircleLayout(count) puts the `count` nodes with the highest value
of field (default degree) on an inner circle and everyone else on an
outer circle, each outer node near the inner nodes it links to (Gephi's
Dual Circle Layout). count defaults to the square root of the number of
nodes.

### `hairballLayout(neighbors=True, logX=False, logY=False, width=1000, height=1000)`

hairballLayout() draws a Hairball Buster plot (node-neighbor
centrality, Matties et al., JHU/APL): nodes sorted by degree, the
busiest on the left, each at x = its rank and y = its degree (upwards),
with a short tick, level with each node, under the rank of every one of
its neighbors, so each row of ticks shows who a node is tied to. Hubs
tied mostly to hubs, to leaves, or to a clique stand out at a glance,
and two graphs can be compared plot to plot. Edges are left as they are:
g.edges.visible = false shows the plot alone. neighbors=false leaves
out the ticks (drawn for up to 5000 edges); logX/logY use log scales.
Any later layout removes the axes and ticks.

### `isometricLayout(field, layers=None, angle=30, gap=None)`

isometricLayout(field) stacks the graph in layers by a node field and
shows them at an angle, as planes one above the other: each layer keeps
the current layout's shape, squashed into a diamond, the lowest value at
the bottom (Gephi's Isometric Layout and Network Splitter 3D). Edges
between layers run between the planes. A text field gives one layer per
value; a numeric field with many values is cut into `layers` equal
ranges (default 5). angle tilts the planes (30 = isometric; smaller is
flatter); gap is the distance between layers. The layer number goes in
the zlayer field, and the planes are outlined; run it again to change
the field or angle without compounding. Any other layout removes the
outlines.

### `multipartiteLayout(field, gap=None, vertical=False)`

multipartiteLayout(field) puts the nodes in one column per value of a
node field (in value order: kind, year, level, ...), ordering each column
to reduce edge crossings; vertical=true makes rows instead. gap is the
distance between columns (default: they fill 1000 units). The
multipartite version of bipartiteLayout.

### `orderedLayout(field, axis='x', iterations=None, inverted=False, length=1000, gravity=1.0)`

orderedLayout(field) fixes each node's position on one axis by a
numeric field (a year, a step, an order) and runs a ForceAtlas2 force
on the other axis only, so connected nodes come together without
breaking the order (Gephi's Ordered Layout and EventGraphLayout).
axis="y" orders from top to bottom; inverted=true reverses; length is
the span of the ordered axis. Nodes without a value go in the middle.

## Display: hulls, legends, background, edges, labels, selection, export

### `clearDrawings()`

Remove every drawing made with drawLine, drawText, drawRect and drawCircle.

### `constantLabelSize(on=True, size=None)`

constantLabelSize() keeps labels the same size on screen as you zoom
(they grow with the graph otherwise); each label appears once there is
room for it and stays as you zoom further in, so zooming in reveals more
labels. size= sets that size in pixels (default 10; a node's labelsize
still scales its own label). Labels inside nodes keep fitting their
nodes. constantLabelSize(false) turns it off.

### `curvedEdges(on=True)`

curvedEdges() draws every edge as a circular arc. Directed edges run
clockwise from source to target, as in Gephi's preview, so a->b and b->a
separate and direction reads without arrows. Undirected edges have no
direction to show: up to 150 edges, each bows to whichever side crosses
fewer edges and nodes; on bigger graphs they all bow the same way on
screen (drawn left to right), so a hub's edges mirror rather than spin.
curvedEdges(false) goes back to straight
lines; curvedEdges(k) sets the curvature: the arc radius is edge length / k
(default 1.2, as in Gephi; 2 gives semicircles).

### `directedEdges(style='taper')`

directedEdges(style) sets how directed edges show which way they go.
"taper" (the default): wide at the source, narrowing to a point at the
target, with no arrowhead. "fade": dark at the source, light at the
target. "arrow": a line with an arrowhead at the target. Holten and van
Wijk's user study (CHI 2009) found tapered edges were read fastest and most
accurately, dark-to-light next, and standard arrows among the worst, and
that adding a second cue did not help, so the default uses the taper
alone. An edge's own arrowhead or linestyle still applies: dashed, dotted
and similar styles keep an arrowhead, since they cannot show direction.

### `drawCircle(x, y, r, color=None, fill=None, lineWidth=1.5, style='solid', on=None)`

drawCircle(x, y, r) draws a circle centered at (x, y) with radius r
(graph coordinates), under the graph. fill=, lineWidth= and style= as
for drawRect; on= as for drawLine.

### `drawLine(x1, y1, x2, y2, color=None, width=1.5, style='solid', arrow=False, on=None)`

drawLine(x1, y1, x2, y2) draws a line on the display, under the
graph, in graph coordinates (the same as node x and y; a node's
center is n.x + n.width/2, n.y + n.height/2). color= (default: the
theme's text color), width=, style="dashed" or "dotted", arrow=true
puts an arrowhead at (x2, y2). on=node (or a shape) measures the
points from its middle, and the line moves with it. Returns the
drawing (.remove(), .move(dx, dy), .color = ...).

### `drawRect(x, y, w, h, color=None, fill=None, lineWidth=1.5, style='solid', on=None)`

drawRect(x, y, w, h) draws a box with its top-left corner at (x, y)
(graph coordinates), under the graph. fill= a color fills it
(e.g. "255,200,0,60" for a translucent one); color= is the outline
(default: the theme's text color) and lineWidth=0 leaves it out.

### `drawText(x, y=None, text=None, color=None, size=14, anchor='middle', on=None)`

drawText(x, y, "text") writes text on the display at (x, y) in graph
coordinates, above the graph. size= is in graph units (it zooms with
the graph); anchor= "start", "middle" or "end" (horizontal).
drawText(node, "text") pins a note just above a node (or the middle of
an edge, or a shape from encircle) that moves with it; on=node
measures (x, y) from its middle.

### `edgeLabelsAlong(on=True)`

edgeLabelsAlong() turns edge labels to run along their edges (kept
upright, so they read left to right); edgeLabelsAlong(false) keeps them
horizontal (the default).

### `encircle(seq, shape=None, color=None, **look)`

encircle(seq) draws a shaded ellipse around a group of nodes (edges
contribute their endpoints), turned to fit it; encircle(seq, "box") a
box, encircle(seq, "roundbox") one with rounded corners, encircle(seq, "hull") the convex hull, encircle(seq, "blob") a soft
outline hugging the nodes (metaballs), in one piece with connect=true
(bridged along the shortest links between members), encircle(seq,
"bubble") a Bubble Set (Collins et al. 2009): one outline that winds
around the nodes not in the group, so it doesn't take them in. Also as a set's
method: (dept == 'dept3').encircle("blob").
Settings: rotate=false keeps a box or ellipse upright; padding= is the
room left around the nodes; strokecolor= (default a darker fill) and
strokewidth= (0: none) style the outline; visible=false hides it.
label="Core" names it, shown just outside the shape in an empty spot
(toward the outer edge of the graph, clear of other shapes); labelpos=,
labelsize=, labelcolor=, labelshape= ("pill", "box") and
labeloutline= style the label as for node labels.
Without a color, each group gets its own (light) color.
A query as a string, encircle("dept == 'dept3'", "blob"), makes a live
shape: its nodes are whatever the query matches as the graph changes.
Encircling the same nodes (or the same query) again changes that shape
instead of adding another: only the settings given change.
Returns the shape: .color, .strokecolor, .strokewidth, .shape,
.rotate, .padding, .connect and .visible change it;
removeConvexHull(hull) removes it and removeConvexHulls() removes
them all.

### `encircleBy(field, shape='ellipse', smallest=2, **look)`

encircleBy(field) draws one shape around each group of nodes that
share a value of a node field (with at least `smallest` members), each
in its own color: encircleBy(louvain_class), encircleBy(dept, "box"),
encircleBy(dept, "blob", connect=true). label=true names each shape
after its group's value (label="Group {}" puts the value in a text).
The other settings (rotate, padding, connect, strokecolor,
strokewidth, visible, labelpos, labelsize, labelshape, ...) are as in
encircle. The shapes are live: when the field changes (say after
clustering again) they follow, a new value gets a shape and a value
that has gone loses its one. Returns the shapes (set a setting on all
of them at once: shapes.labelsize = 1.5); removeConvexHulls() removes
them.

### `excentricLens(on=True, radius=None, autoSize=None, maxLabels=None)`

excentricLens() turns on the lens tool (the toolbar's Lens): a circle
that follows the pointer and lists the labels of the nodes under it
beside it, each joined to its node by a line (excentric labeling).
The wheel resizes it, Shift+wheel scrolls long lists; a click pins it,
and then clicking a label selects its node (Shift: add or remove),
"Select" takes everything under the lens, and the color bars filter
the list. radius in pixels; autoSize=true sizes the lens to the
density under it; maxLabels per side. excentricLens(false) turns it
off.

### `exportEPS(filename='guess.eps', legends=None)`

Save the display as EPS (downloaded by the browser): an image of the current view inside the file. For vector output use exportSVG or exportPDF. exportEPS("fig.eps", legends="right") adds the legends beside the graph ("left", "top" and "bottom" too) so they never cover it, or legends="inside" over its top-right corner, as on screen.

### `exportGIF(filename='guess.gif', legends=None)`

Save the display as GIF (downloaded by the browser): an image of the current view inside the file. For vector output use exportSVG or exportPDF. exportGIF("fig.gif", legends="right") adds the legends beside the graph ("left", "top" and "bottom" too) so they never cover it, or legends="inside" over its top-right corner, as on screen.

### `exportJPG(filename='guess.jpg', legends=None)`

Save the display as JPG (downloaded by the browser, or added to the zip after startImages()). exportJPG("fig.jpg", legends="right") adds the legends beside the graph ("left", "top" and "bottom" too) so they never cover it, or legends="inside" over its top-right corner, as on screen.

### `exportPDF(filename='guess.pdf', legends=None)`

Save the display as PDF (downloaded by the browser, or added to the zip after startImages()). Vector: the whole graph, not just the visible area. exportPDF("fig.pdf", legends="right") adds the legends beside the graph ("left", "top" and "bottom" too) so they never cover it, or legends="inside" over its top-right corner, as on screen.

### `exportPNG(filename='guess.png', legends=None)`

Save the display as PNG (downloaded by the browser, or added to the zip after startImages()). exportPNG("fig.png", legends="right") adds the legends beside the graph ("left", "top" and "bottom" too) so they never cover it, or legends="inside" over its top-right corner, as on screen.

### `exportPS(filename='guess.ps', legends=None)`

Save the display as PS (downloaded by the browser): an image of the current view inside the file. For vector output use exportSVG or exportPDF. exportPS("fig.ps", legends="right") adds the legends beside the graph ("left", "top" and "bottom" too) so they never cover it, or legends="inside" over its top-right corner, as on screen.

### `exportSVG(filename='guess.svg', legends=None)`

Save the display as SVG (downloaded by the browser, or added to the zip after startImages()). Vector: the whole graph, not just the visible area. exportSVG("fig.svg", legends="right") adds the legends beside the graph ("left", "top" and "bottom" too) so they never cover it, or legends="inside" over its top-right corner, as on screen.

### `figure(filename='figure.pdf', width=None, height=None, units='in', dpi=300, legends=None, fontsize=None, background=None)`

figure("fig.pdf", width=3.5) saves the whole graph as a figure for a paper:
PDF or SVG (vector) or PNG or JPEG (at dpi dots per inch), by the file's ending.
width and height are the printed size in units ("in", "cm", "mm", "pt" or "px");
with both, the figure fits inside them, keeping its shape; with neither, one
point per unit of the graph. legends="right" ("left", "top", "bottom") puts
the legends beside the graph, "inside" over its top-right corner; fontsize is
their text size in points (8 when a size is given). background="white",
"black" (any color), or "none" for transparent PNG and SVG, replaces the
display's; labels and legends take colors that suit it.

```
figure("fig1.pdf", width=8.5, units="cm", legends="right")
figure("fig1.png", width=3.5, dpi=600, legends="bottom", background="white")
```

File → Export → Figure… sets all of this in a dialog.

### `fisheyeLens(on=True, distortion=None, radius=None, mode=None, sizes=None, focus=None)`

fisheyeLens() turns on a graphical fisheye (Sarkar & Brown 1992, as in
Pajek's FishEye): nodes near the pointer spread apart, those farther
away crowd together, edges and labels following them. Each node's
distance from the focus, normalized by the radius, becomes
(d+1)x/(dx+1) for distortion d (default 3). mode="polar" (default)
distorts radially, "cartesian" along x and y separately. radius in
pixels (default 250); 0 distorts the whole view. sizes=true grows
nodes by the local magnification. focus=a node or (x, y) fixes the
focus there; otherwise it follows the pointer. Display only: x and y,
layouts and the selection don't change (a node dragged under the lens
lands where it is dropped). fisheyeLens(false) turns it off.

### `getConvexHull(number)`

getConvexHull(7): the shape numbered 7 (the number printed as
<ellipse 7 ...>), to change it: getConvexHull(7).label = "Core".

### `getConvexHulls()`

getConvexHulls(): every shape drawn by encircle and encircleBy that
is currently shown. Set a setting on all of them at once:
getConvexHulls().labelsize = 10.

### `getDisplayBackground()`

The display background color, or None when it follows the light/dark theme.

### `getDrawing(number)`

getDrawing(7): the drawing numbered 7 (as printed: <drawing 7: ...>),
to change it: getDrawing(7).text = "hub".

### `getDrawings()`

The drawings on the display.

### `GradientLegend(start=None, end=None, lo=0, hi=1, ticks=None, palette=None)`

A color ramp legend: GradientLegend(start, end, lo, hi[, ticks]) shows
the ramp from color start at value lo to color end at value hi, with a
tick mark every `ticks` units; GradientLegend(palette="viridis", lo=0,
hi=10) shows a palette (see palettes; GradientLegend("viridis",
0, 10) is the same). GradientLegend(field[, title]) shows a numeric
field's current colors from its lowest to its highest value (after
colorBy), and follows them.

### `hideOverlappingLabels(on=True, by=None, padding=0)`

hideOverlappingLabels() hides labels that would overlap a label of a
bigger node, rechecked as you zoom; hideOverlappingLabels(false) shows all.
by=field lets the nodes with the highest values keep their labels
instead (e.g. by=pagerank; the values when you run it); padding= keeps
that many pixels free around each label.

### `hoverFields(*fields, nodes=None, edges=None)`

hoverFields(dept, degree) sets the fields the tooltip shows as soon as
the pointer is on a node or edge; by default it shows only the label.
Waiting a moment shows every field. Node fields go to nodes' tooltips
and edge fields to edges'; a kind you don't mention keeps its fields.
hoverFields(nodes=["dept"], edges=["weight"]) names them by kind (for a
field both have, such as color); hoverFields() goes back to labels
only. View → Labels and tooltips → Hover fields… picks them from a list.

### `hoverStyle(color=None, width=None, dim=None, neighbors=None)`

hoverStyle() sets how the highlight shows when you point at a node
or edge (in the graph, or in the console, a table or a chart):
color= and width= (pixels) for its outline; dim= the opacity, 0-1, of
everything else while something is highlighted (dim=true: 0.15);
neighbors=false fades a node's own edges and neighbors too (they
stay bright by default). Settings not given keep their values;
hoverStyle() with none goes back to the default. Display only.
vf.defaultNodeHighlights(false) turns the graph's hover highlight off.

### `labelFont(family=None, weight=None)`

labelFont("Georgia") draws labels (and drawText) in another font:
a font installed on this computer or loaded by the page, with
fallbacks after commas ("Avenir, Helvetica, sans-serif"); generic
names serif, sans-serif and monospace always work. weight= is
"normal", "bold" or a number 100..900. labelFont() goes back to the
default (Helvetica).

### `labelOutlines(on=True)`

labelOutlines() draws a halo in the background color around labels so
they stay readable over edges; labelOutlines(false) turns it off.

### `labelPlacement(method='candidates')`

labelPlacement("candidates") or labelPlacement("particles") chooses how
labels with labelpos "outside" (and edge labels, which slide along their
edge) find room. "candidates" (default) tries 16 positions around each
node, biggest nodes first, then re-places labels that still collide;
"particles" also searches further out, ring by ring, and draws a leader
line to labels it places away from their node. Both avoid other labels,
nodes and edges.

### `Legend(field=None, title=None, encoding='auto', order='auto', reverse=False)`

A legend box on the display. ``l = Legend(); l.add(bob, "managers")``.
Legend(field[, title]) explains a field, exactly as legendFor does, with the
same encoding= ("color", "size", "width", "shape"), order= and reverse=:
Legend(dept, encoding="shape", order="value").

Entries snapshot the look of the node, edge or hull at the time they are added.

### `listFonts(*names)`

listFonts() lists the fonts on this computer that labelFont can use,
from a list of common ones (system, web-safe and popular free fonts):
a browser can't list every installed font, so each is checked by
measuring sample text against the generic fallbacks. listFonts("Fira
Code", "Lato") checks just these. The generic names serif,
sans-serif and monospace always work and are not listed.

### `onSelect(fn=None)`

onSelect(fn) runs fn(sel, rest) each time the selection changes:
sel the selected nodes, rest the others. Whatever it changes (colors,
sizes, labels, visibility...) is put back before the next run and when
the selection is cleared, so it reads as a highlight:

```
def look(sel, rest):
    sel.color = red
    rest.labelvisible = false
onSelect(look)
```

A value something else changed meanwhile is left alone. onSelect() (or
onSelect(None)) stops it and puts things back. The changes aren't undo
steps, but a session saved while something is selected keeps them.
For outline colors and fading, selectionStyle() is faster.

### `optimizeLabels(seconds=2)`

optimizeLabels() moves node labels off edges, nodes and other labels
where there is room nearby (right of the node is still preferred), by
simulated annealing for a few seconds; edge labels slide along their
edge. Labels at the default labelpos "right" become "outside" so they
can move; other positions (left, above...) stay put. The result stays
until the graph is replaced, labelPlacement changes or you run it
again. Good before exporting a figure.

### `overrideArrowLength(length)`

Fix the arrowhead length (graph units) for all directed edges; None resets.

### `overrideArrowWidth(width)`

Fix the arrowhead width (graph units) for all directed edges; None resets.

### `printFigure(legends='inside', background=None)`

printFigure() prints the whole graph (File → Print…, ⌘P), its legends where
they are on screen; the system's print dialog picks the printer and paper, and
the graph is scaled to fit the page. legends="right" ("left", "top", "bottom")
puts them beside it, None leaves them out; background="white" saves ink on a
dark display (setDisplayBackground(white) also switches label colors to suit).

### `raiseChanged(on=True)`

raiseChanged() (the default) draws a node or edge on top of the others
once its appearance changes (color, size, shape, label, visibility),
so what you just changed isn't hidden under its neighbors; edges stay
under nodes. raiseChanged(false) keeps the drawing order fixed.

### `removeBackgroundImage()`

Remove the background image set with setBackgroundImage.

### `removeConvexHull(hull)`

removeConvexHull(hull) removes one shape drawn by encircle;
removeConvexHull(7) the one numbered 7 (as printed: <ellipse 7 ...>).

### `removeConvexHulls(seq=None)`

removeConvexHulls() removes every shape drawn by encircle and
encircleBy; removeConvexHulls(shapes) removes the given ones.

### `removeDrawing(d)`

Remove one drawing (from drawLine, drawText, drawRect or drawCircle).

### `select(seq=None, edges=False)`

select(seq) selects these nodes on the display (edges select their
endpoints) and binds them to `sel`, as a box, lasso or shift-click does;
select() clears the selection. edges=True keeps edges selected as edges,
as Edit mode does. On the display: shift-drag draws a box, alt-drag a
lasso, shift-click adds or removes one node.

### `selectionStyle(color=None, width=None, dim=None, hideLabels=None)`

selectionStyle() sets how the selection shows (display only: no
node or edge changes). color= and width= (pixels) for the outline
round selected nodes; dim= the opacity, 0-1, of everything not
selected while something is (dim=true: 0.15; edges stay bright when
both ends are selected); hideLabels=true hides the labels of nodes
not selected. Settings not given keep their values; selectionStyle()
with none goes back to the default (a blue outline, nothing faded).
For anything else, onSelect() runs your own code.

### `setBackgroundImage(source, x=0, y=0)`

Show an image (a file you opened, or a URL) behind the graph with its
top-left corner at (x, y) in graph coordinates.

### `setDisplayBackground(color)`

Set the display's background color. Only the graph changes: labels
and default colors switch to suit a light or dark background, while
the console and toolbar keep the app's theme. setDisplayBackground(None)
goes back to the theme's (white, or dark in dark mode).

### `setEdgeColorMode(mode='original')`

setEdgeColorMode("mixed") draws each edge in the blend of its endpoints'
colors; "source" / "target" use one endpoint's color; "original" (the
default) uses the edge's own color field. As in Gephi's preview.

### `startImages(filename='images.zip')`

Collect the images that exportPNG() and the other exports save into one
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

### `startMovie(fps=30, filename='guess.webm')`

Record the display (graph canvas) as a WebM video until stopMovie().
Everything shown — layouts, morphs, edits, panning — is captured.

### `stopImages()`

Stop collecting images (see startImages) and download the zip.

### `stopMovie()`

Stop recording and download the video.

## Styles and visual mappings

### `applyStyle(name)`

applyStyle(name) runs a style's commands (one undo step).

### `arrowheadBy(field)`

arrowheadBy(field) gives each value of an edge field its own
arrowhead (triangle, swept, open, diamond, circle, tee, then
repeating), the most common value first; heads show on directed edges.
One edge: e.arrowhead = "swept"; "none" leaves the head off.

### `defineStyle(name, commands)`

defineStyle(name, [command, ...]) saves a named style: Gython lines that
set colors, sizes, labels, legends or display settings. Styles are saved
with the session; the style panel builds them for you.

### `edgeMarkBy(field, marks=None)`

edgeMarkBy(kind) puts a mark on each edge saying its value of an
edge field: shapes (dot, square, diamond, triangle, circle, box, cross,
then repeating), the most common value first; numbers and bins get
tick, ticks2 and ticks3, low to high. marks=["dot", "tick"] gives the
marks in that order; marks={"bond": "slash2"} sets the listed values
only. One edge: e.edgemark = "dot", with markat (0 at the source to 1
at the target), marksize and markcolor. kind >> edgemark runs this.

### `getStyles()`

The saved styles: {name: [commands]}.

### `labelBy(field, show=True)`

labelBy(field) sets each node's (or edge's) label to its value of field
and shows the labels; labelBy(field, false) sets them without showing.

### `legendFor(field, title=None, encoding='auto', order='auto', reverse=False)`

legendFor(field) adds a legend explaining what the field shows on the
graph, as the last command that used it set it up: the colors after
colorize or colorBy (one entry per value, or a gradient for numbers),
the node sizes (edge widths) after resize, with each row its node at
that size, or the shapes after shapeBy. encoding="color", "size",
"width" or "shape" picks one instead (a field nothing has used: colors). The legend follows the graph: run
colorize, resize or the like again and it updates (until you add or
remove entries yourself).
order="value" lists the rows by value (text in natural order: dept2
before dept10), order="count" the largest group first; reverse=true
turns either around. By default sizes and color scales go by value and
one-color-per-category legends by count.

### `lineStyleBy(field)`

lineStyleBy(field) gives each value of an edge field its own line
style (solid, dashed, dotted, double, wave, taper, fuzzy, then
repeating), the most common value first. One edge: e.linestyle = "dashed";
the styles are solid, dashed, dotted, taper (narrows toward the
target), wave, double, fuzzy, gradient (source color to target color)
and flow (dashes moving toward the target).

### `polygon(sides)`

polygon(sides) is the node style for a regular polygon with that many
sides (3 to 64), a corner at the top: (dept == 'dept1').style = polygon(5).
polygonBy(field) sets one per node from a field.

### `polygonBy(field, smallest=3, largest=12)`

polygonBy(field) draws each node as a regular polygon whose number of
sides comes from a node field (as Gephi's Polygon Shaped Nodes): a whole
number field gives the sides directly (kept within smallest..largest);
any other field gives each value its own polygon, 3, 4, 5, … sides, the
most common value first.

### `removeLegend(legend)`

removeLegend(legend) or removeLegend(2) removes one legend (the number is the
one shown as <legend 2: …>; the × on a legend runs this).

### `removeLegends()`

removeLegends() removes every legend.

### `removeStyle(name)`

removeStyle(name) deletes a saved style.

### `shapeBy(field, levels=None, transform='linear', ordered=None, order=None)`

shapeBy(field) gives node shapes by a field. Categories (text, or a
field of group numbers such as louvain_class) get the most distinct
shapes first: circle, triangle, square, diamond, hexagon, rounded
square, octagon, then repeating, the most common value first; past
five, shapes get hard to tell apart, so color is the better choice.
Numbers get polygons with more sides for higher values: triangle,
square, pentagon, ... up to `levels` steps (default: one per value,
at most 6, i.e. up to an octagon), the values binned evenly after
transform= "linear", "log", "sqrt" or "rank" (equal counts).
ordered=true or false overrides the guess (e.g. shapeBy(kind,
ordered=false) for 1/2 codes). For categories, order= says which
value gets the first shape: the field's own order (dept.order = ...;
when it has none, "count": the most common first), "count", "value"
(dept2 before dept10), "text" (dept10 before dept2) or a list of values, e.g.
shapeBy(dept, order=['dept3', 'dept1']) (unlisted values follow, by
count). legendFor(field, encoding="shape") explains them, in the same
order with legendFor(..., order="value"). polygonBy(field) instead
reads a whole-number field as the number of sides itself.

### `table(seq=None, *more, sort=None, descending=None, docked=None, columns=None)`

table() opens the data table of all nodes; table(seq) shows just those
nodes or edges (e.g. table(sel), table(freq > 10), table(g.edges)), and
table(seq, sort=degree) in that order (largest first; descending=False
for smallest first). After >> it is an output format: x >> table prints
x as a table in the console, x >> table(degree, dept, sort=degree) with
those columns; rows of tuples, e.g. [(n, n.degree) for n in sel] >>
table(columns=["node", "degree"]), get those headers. x >>
table(docked=true) opens the data table with x instead (sort= and
descending= as above).

## Pie nodes, borders and edge bundling

### `borderBy(field, width=2.5)`

borderBy(field) gives node borders a distinct color per value of a
field (as colorize does for fills) and widens them (a display-wide
border width). Nodes with no value keep their border.

### `bundleEdges(field=None, strength=0.85, method=None, neighbors=10, angleStrength=1.2, stiffness=0.1, compatibility=0.6, cycles=6)`

bundleEdges() bundles edges that run alike, so the main flows stand
out of a hairball. Three methods:

```
bundleEdges()                 MINGLE (multilevel, saves "ink"): fast,
                              tree-like bundles; good for large graphs
bundleEdges(method="fdeb")    force-directed edge bundling: smooth,
                              organic curves; up to a few thousand edges
bundleEdges(louvain_class) through the centers of the groups of a
                              node field
```

strength 0..1 blends toward straight lines (0 = straight). MINGLE:
neighbors (edges compared with each), angleStrength (higher allows
sharper turns). FDEB: stiffness (of each edge), compatibility (0..1, how
alike edges must be to attract), cycles. Layouts and removeBundles()
straighten them again.

### `pieChart(fields, palette=None, labels=None)`

pieChart([f1, f2, ...]) draws each node as a pie whose slices are the
node's values of those numeric fields. pieChart(f) with one text field
reads each node's own list of values from it: v1.f = [12, 21, 12] gives
v1 three slices (slice k has the same color on every node).
palette=[colors] sets slice colors, or a color scale's name (palette="Set2",
see palettes); labels=[...] names the slices in the legend.

### `pieNeighbors(field)`

pieNeighbors(field) draws each node as a pie of its neighbors' values of
a categorical field (the most common values; the rest as "other").

### `removeBundles()`

Draw edges straight again after bundleEdges.

### `removePies()`

Draw nodes normally again (after pieChart / pieNeighbors).

## Grouping: collapse and expand

### `collapse(seq, name=None, show=None, **options)`

collapse(seq) replaces those nodes with one meta-node (see module help);
collapse(seq, "name") names it. show= draws it another way:
show="pie", by=dept (a pie of the members' depts), show="thumbnail" (a
small drawing of them), show="nodetrix" (as matrixGroup); see
groupRepresentations(). Returns the meta-node. Also a pipe:
(dept == 'dept4') >> collapse is collapse(dept == 'dept4'), and a field,
dept >> collapse(show="pie", by=degree), is collapseBy(dept, ...).

### `collapseBy(field=None, smallest=3, show=None, **options)`

collapseBy(field) collapses each group of nodes sharing a value of
field (with at least `smallest` members) into a meta-node named after
the value, then nudges nodes apart. With no field it finds communities
first (louvainClusters()). show= draws the groups another way, as in
collapse: collapseBy(louvain_class, show="pie", by=dept) shows what
each community is made of. expandAll() goes back.

### `expand(node)`

expand(node) brings back the nodes a meta-node stands for (also:
double-click it). Returns them. expand(list) expands each group in it
(louvainClusters() >> collapse >> expand).

### `expandAll()`

Expand every collapsed group (repeatedly, for nested groups).

### `groupLinks(mode=None, width=None)`

groupLinks(mode) chooses how links to and between collapsed groups
(meta-nodes and NodeTrix matrices) are drawn, now and for groups made
later; groupLinks() goes back to the defaults (one link per neighbor
for a meta-node, every link for a matrix):

```
"each"       every underlying link (a matrix's from its member's row
             or column)
"merged"     the same, drawn thick (width=, default 6), so links
             leaving neighboring rows blend into bands
"bundled"    every link; between two matrices those leaving the
             same sides gather into one band (Henry, Fekete and
             McGuffin 2007); for meta-nodes, as "each"
"aggregate"  one link per pair, as wide as the number of links it
             stands for, labeled with that number
```

width= sets the links' width in any mode.

### `isGroup(node)`

True if node is a collapsed group (meta-node).

### `matrixGroup(seq, name=None)`

matrixGroup(seq) collapses those nodes into one node drawn as their
adjacency matrix (NodeTrix, Henry, Fekete and McGuffin 2007): a row
and a column per member, ordered so that dense blocks show, a filled
cell for each edge between two members. Edges to the rest of the
graph stay one per member, attached at that member's row (left or
right side) or column (top or bottom), whichever faces the other end;
between two matrices an edge runs from a row of one to a column of
the other. expand(it) or a double-click brings the nodes back.
nodeTrix() does this for every community. Returns the matrix node.

### `nodeTrix(field=None, smallest=3)`

nodeTrix(field) draws each group of nodes sharing a value of field
(with at least `smallest` members) as an adjacency matrix, keeping the
node-link drawing between them (matrixGroup). Dense communities read
better as matrices; the sparse links between them read better as
lines. With no field it finds communities first (louvainClusters()).
Nodes are then nudged apart (noverlapLayout) to leave room for the
members' names. expandAll() goes back. Returns the matrix nodes.
The same as collapseBy(field, show="nodetrix").

### `nodeTrixLinks(mode='each', width=None)`

nodeTrixLinks(mode) is groupLinks(mode): how links between NodeTrix
matrices (and to other nodes) are drawn ("each", "merged", "bundled"
or "aggregate", the options of Henry, Fekete and McGuffin 2007).

### `ungroup(node)`

ungroup(group) expands a group and every group nested inside it, back to
the nodes it was made of (expand opens one level). Returns them.

## Several graphs: subgraphs and tabs

### `bibliographicCoupling(method='count', name=None)`

bibliographicCoupling() turns a citation network (citing paper ->
cited paper) into a new graph where two papers are linked when they
cite the same earlier work (Kessler 1963): `shared` counts their
references in common. Unlike co-citation it is fixed once the papers
are published, so it suits new papers that nobody cites yet.
method="salton" divides by the square root of the product of their
numbers of references. Opens as a new graph like cocitation().

### `closeGraph(name)`

closeGraph(name) discards a graph that isn't the current one.

### `cocitation(method='count', name=None)`

cocitation() turns a citation network (citing paper -> cited
paper) into a new graph where two papers are linked when later
papers cite them together (Small 1973): `shared` counts those papers.
Papers often cited together are usually about the same thing.
method="salton" divides by the square root of the product of the two
papers' citation counts, so two famous papers aren't linked just for
being famous. It opens as a new graph with the same nodes, fields and
positions (use(name) goes back).

### `graphNames()`

The graphs in this session; the current one first.

### `newGraph(name='untitled')`

newGraph(name) starts an empty graph and switches to it.

### `project(field, keep, method='count', name=None, backbone=None, alpha=0.05, samples=200, seed=0)`

project(kind, "woman") turns a two-mode network (people and the
events, groups or papers they belong to) into a one-mode network of
just the nodes whose `kind` is "woman": two are linked when they share
a neighbor of the other kind. It opens as a new graph (the two-mode
one stays; use(name) goes back), keeping fields and positions. Each edge
gets `shared` (how many neighbors in common) and `weight`, by method:

```
"count"    the number shared (default)
"jaccard"  shared / neighbors of either (0..1; removes the size
           effect of very active nodes)
"newman"   each shared neighbor adds 1/(its degree - 1), so a
           small event counts more than a crowded one (fractional
           counting, as for co-authorship)
"sri"      the simple ratio index of animal behaviour: groups seen
           together / groups either was seen in (= "jaccard")
"hwi"      the half-weight index: together / the mean of the two
           animals' numbers of groups (2x / (a + b)), which allows
           for animals missed when present (Cairns and Schwager 1987)
```

Each kept node also gets `affiliations`: its number of other-kind
neighbors. E.g. project(kind, "event") gives the event network.
backbone= keeps only the links whose number of shared neighbors is
higher than chance (one-sided p < alpha, no correction for testing
many pairs), and stores p in each edge's field p:

```
"hypergeometric"  given the two nodes' numbers of neighbors
                  (Tumminello et al. 2011)
"fdsm"            against `samples` random networks keeping every
                  node's number of neighbors exactly (curveball
                  swaps, seed=; Zweig and Kaufmann 2011)
"sdsm"            against the bipartite configuration model, which
                  keeps them on average (Neal 2014)
```

For sightings of animals in groups, backbone="fdsm" is the
data-stream permutation test of preferred associations (Bejder et al.
1998): who is seen together more than their numbers of sightings
explain.

### `renameGraph(name)`

renameGraph(name) renames the current graph.

### `subgraph(seq=None, name=None, induced=False)`

subgraph(seq) makes a new graph of exactly what seq selects, keeping
fields, positions and look, and switches to it: a set of nodes gives
those nodes and the edges among them (subgraph(dept == "dept3")); a
set with edges gives just those edges and their endpoints, plus any
nodes listed (subgraph(freq > 100) is the heavy-tie network;
subgraph(shortestPath(a, b)) is the path). induced=true keeps every
edge among the selected nodes instead. subgraph(seq, "name") names
the new graph; use(name) goes back. As showOnly does for the display.

### `use(name)`

use(name) switches to another graph of this session (see graphNames()).

## Time: ranges, years and the timeline

### `showTime(t, field=None, window=None)`

showTime(t) shows only the nodes and edges whose ranges contain time t
(elements without ranges stay visible); showTime(t, field) shows those
whose numeric field is <= t (window=w: only within the last w).
A field of dates works the same way: showTime("2021-03-04", date,
window=7) shows the week up to 4 March (window in days, or "12h",
"30min", "2w", "3mo", "1y"); t may also be "2021-03-04 18:00".
Edges are shown only when both ends are; with an edge field (when
each reply was posted), the nodes shown are those with an edge shown.

## Presentations (slides)

### `addSlide(note='', camera=None, at=None)`

addSlide(note) saves the current graph (as a state) and view as a slide;
camera=[x, y, zoom] is filled in by the page; at=k inserts it at k.

### `moveSlide(index, to)`

moveSlide(index, to) moves slide index to position to.

### `noteSlide(index, note)`

noteSlide(index, note) changes slide index's note.

### `removeSlide(index)`

removeSlide(index) deletes slide index.

### `showSlide(index, duration=1200)`

showSlide(index) morphs the graph to slide index's state and moves the camera.

### `slides()`

The slides' notes, in order.

## Data from the web: URLs, SPARQL, NDEx, Neo4j, packages

### `download(url, filename=None)`

download(url) saves a text file (CSV, a matrix, a node table, …) from
the web into the working folder and returns its name, so any command
that reads files can use it: makeFromCSV(download(edges_url),
download(nodes_url)). filename= the name to save as (default: the last
part of the URL). In the browser the server must allow cross-origin
requests (GitHub's raw.githubusercontent.com does).

### `graphql(query, endpoint, token=None, headers=None, variables=None)`

graphql(query, endpoint[, token]) runs a GraphQL query and returns its
data as Python dicts and lists. token is sent as a Bearer token.

### `installPackage(name)`

installPackage("name") installs a Python package into this session
(pure-Python wheels from PyPI, or Pyodide's own packages such as scipy),
in the background; a note appears when it's ready to import.

### `makeFromCypher(query, url='http://localhost:7474', user=None, password=None, database='neo4j')`

makeFromCypher(query, url, user, password) runs a Cypher query on a
Neo4j server's HTTP API and builds the graph from the nodes and
relationships it returns (properties become fields).

### `makeFromFile(filename, member=None)`

makeFromFile(filename) opens a graph file in any format GUESS reads,
choosing the reader from the file's extension or, when the extension
doesn't say (.xml, .txt, .json, …), from its content: GraphML, XGMML,
SBML, PSI-MI, KGML or GPML in .xml; PSI-MI TAB, SIF or CSV in .txt;
Cytoscape.js JSON or CX in .json. A Pajek .clu, .vec, .per or .cls adds
a field to the current graph instead (readPartition, ...). Compressed
files (.gz, .bz2, .xz, .zip) are unpacked first; for a zip holding
several graph files, name one: makeFromFile("data.zip", "edges.csv").
A zip with an __init__.gy is a project: openProject runs it.
Opening a file in the page (File → Open, or dropping it) does this.

### `makeFromGraphQL(query, endpoint, token=None, headers=None, variables=None)`

makeFromGraphQL(query, endpoint[, token]) builds a graph from a GraphQL
answer: every object with an id is a node, its plain values are fields,
and an object or list inside it is an edge (field: the GraphQL field's name).
Ask for id (and __typename, which becomes kind) on everything you want as
a node. An object without an id adds its values to the node above it,
unless it wraps one object with an id (edges { role node }): then its
values go on that edge.

### `makeFromGraphQLSchema(endpoint, token=None, headers=None)`

makeFromGraphQLSchema(endpoint[, token]) maps a GraphQL service: each
object, interface, union, enum or input type is a node, and each field
whose type is another of them is an edge (field: the field's name; many:
whether it holds many). A guide to what makeFromGraphQL can ask for.

### `makeFromNDEx(uuid, server='https://www.ndexbio.org')`

makeFromNDEx(uuid) opens a public network from the NDEx repository
(Cytoscape's network commons), with its attributes and layout.

### `makeFromOpenAlex(search, limit=200, mode='citations')`

makeFromOpenAlex("graph drawing") searches OpenAlex (the open
catalog of scholarly works, CC0) for works with those words in the
title, takes the `limit` most cited, and opens their citation network
(citing -> cited) with `title`, `year`, `cites` (citations from
anywhere), `venue` and `firstauthor`. mode="authors" opens a two-mode
paper-author network instead (kind = paper or author), ready for
project(kind, "author"). Ready for mainPath(), leidenClusters() and
the Text cookbook's recipes.

### `makeFromSPARQL(query, endpoint='https://query.wikidata.org/sparql', directed=True)`

makeFromSPARQL(query) builds a graph from a SPARQL query whose rows bind
?source and ?target (optionally ?sourceLabel / ?targetLabel, used as
labels; any other variables become edge fields). E.g. a Wikidata query
for "influenced by" links. Edges run from ?source to ?target
(directed=true, the default); directed=false makes them undirected.

### `makeFromSTRING(genes, species=9606, score=0.7, add=0, server='https://string-db.org')`

makeFromSTRING(["TP53", "MDM2", "ATM"]) opens the protein interactions
among those genes from the STRING database (string-db.org): species is
an NCBI taxon (9606 human, 10090 mouse, 4932 yeast, 7227 fly, 6239
worm, 3702 Arabidopsis, 511145 E. coli), score the minimum combined
confidence (0.4 medium, 0.7 high, 0.9 highest), add=n also brings in
the n proteins that interact most with the query. Genes may be a list
or one string separated by spaces/commas. Nodes get `description`,
`stringId` and `query` (true for the genes you asked for); edges get
`score` (also `weight`) and the evidence behind it: `experiments`,
`databases`, `textmining`, `coexpression`, `neighborhood`, `fusion`,
`cooccurrence` (each 0..1). STRING data are CC BY 4.0: cite it.

### `makeFromURL(url, format=None)`

makeFromURL(url) downloads a graph (GDF, GEXF, GraphML, GML, DOT, Pajek, DL, CSV,
RDF (Turtle, N-Triples, RDF/XML), Cytoscape's SIF, NNF, Cytoscape.js JSON, CX/CX2 and XGMML, PSI-MI TAB or XML, SBML, BioPAX, KEGG KGML, WikiPathways GPML, a .guess
session or a .py script) and opens it; format=".gexf" etc. when the URL doesn't end in the extension (the
biological formats are also recognized by their content).

### `makeFromWikipedia(title, limit=150, lang='en')`

makeFromWikipedia("Graph drawing") opens a page's link network: the
page, up to `limit` articles it links to, and every link among them
(directed: linking page -> linked page). Node `hop` is 0 for the start
page and 1 for the others; `indegree` then shows which linked
articles the neighborhood itself points to most (identifier pages
such as "Doi (identifier)", linked by citation templates, are left
out). lang= picks the
language edition ("de", "fr", ...). Wikipedia text is CC BY-SA; the
link structure is what's loaded here.

### `sparql(query, endpoint='https://query.wikidata.org/sparql')`

sparql(query[, endpoint]) runs a SPARQL query (Wikidata by default) and
returns the rows as a list of {variable: value} dicts.

## Standalone web pages (exportHTML)

### `exportEmbed(filename='graph.json', title=None, hidden=False, fields=True, states=None, sliders=None, script=True)`

exportEmbed("graph.json") writes the graph for embedding in your own
web page: the data as JSON and, next to it, guess-view.js (script=false
skips the script when you already have it). In the page:

```
<script src="guess-view.js"></script>
<guess-graph src="graph.json" style="height:500px"></guess-graph>
```

The element does everything exportHTML's page does (title=, states=,
sliders=, hidden=, fields= work the same way), and several can share a
page. From the page's own script: el.select("bob"), el.highlight(["bob",
"alice"]) (null clears), el.zoomTo(["bob", "alice"]) (center and zoom on
them), el.fit(), el.camera / el.setCamera({x, y, zoom}), el.showState(2);
the element fires "nodeselect" and "nodehover" events (event.detail has
the node's name, label and fields, or is null).

### `exportHTML(filename='graph.html', title=None, hidden=False, fields=True, states=None, sliders=None)`

exportHTML("graph.html") writes the graph as one self-contained web
page: open it in any browser, from disk or a web server, with nothing
else to install. It shows the graph as drawn here (colors, sizes,
shapes, labels, legends, images) and lets the reader pan and zoom,
search by name, hover for a node's fields, click to see its neighbors
and click a legend entry to hide or show that color.
states=[1999, 2000] (or states=true for every saved state) adds a player
that animates between states saved with saveState: positions, sizes,
colors and which elements are visible. sliders=["degree", "weight"]
adds a slider per number field that hides nodes or edges below it.
hidden=true includes hidden nodes and edges; fields=false leaves the
data fields out (a smaller, more private page).

## Live graph streams (Gephi streaming protocol)

### `stopStream()`

stopStream() stops every stream started with streamFrom.

### `streamFrom(url)`

streamFrom(url) follows a live graph stream in the Gephi streaming
format (Gephi's Graph Streaming plugin): an HTTP URL that sends one
JSON event per line, such as Gephi's own
"http://localhost:8080/workspace1?operation=getGraph", or a ws:// or
wss:// WebSocket sending one event per message. Nodes and edges are
added, changed and removed as events arrive (between commands, so a
long command delays them); new nodes appear next to a neighbor.
Streamed changes are not undo steps. stopStream() stops it. The
server must allow cross-origin requests (CORS) from this page.

## AI assistants (MCP bridge)

### `connectAssistant(port=7777)`

connectAssistant() connects this page to an AI assistant through the
GUESS MCP bridge (mcp/guess-mcp.mjs, which the assistant starts; see
the manual). The assistant can then run Gython here, read a summary
of the graph and the command help, and see the view. Everything it
runs appears in the console marked "assistant" and can be undone.
disconnectAssistant() ends it. port= must match GUESS_MCP_PORT.

### `disconnectAssistant()`

disconnectAssistant() disconnects the AI assistant (see connectAssistant).

## Cytoscape formats: SIF, NNF, Cytoscape.js JSON, CX/CX2, XGMML, .cys sessions

### `exportCYJS(filename='graph.cyjs')`

exportCYJS("graph.cyjs") writes the graph as Cytoscape.js JSON, which
Cytoscape (File → Import → Network from File) and Cytoscape.js read:
every field as data, positions, and each node's color, size and
shape as data (color, width, height, shape) for a style to map.

### `makeFromCX(filename, directed=True)`

makeFromCX("network.cx2") replaces the graph with a network in CX2
or CX (version 1), the formats of NDEx and Cytoscape's exchange
format: attributes (typed as declared), node positions, and the
default and per-node colors, sizes and shapes. Nodes are named by
their `name` (a name two nodes share gets the id added). CX edges have
a direction, as in Cytoscape, so they load directed by default
(directed=true); directed=false loads them undirected.

### `makeFromCYJS(filename)`

makeFromCYJS("network.cyjs") replaces the graph with Cytoscape.js
JSON, as Cytoscape exports for the web (File → Export → Network to
File → Cytoscape.js JSON) and as Cytoscape.js uses: each node's and
edge's data become fields, positions are kept, and compound (group)
nodes become the field `parent` of their members. Nodes are named by
their `name` (or label); a name two nodes share gets the node's id
added. exportCYJS writes the format.

### `makeFromCYS(filename, network=None)`

makeFromCYS("session.cys") opens a network from a Cytoscape session
file: its attributes, and positions, colors, sizes and shapes from
its view. A session can hold several networks: the first opens and
the others are listed; makeFromCYS(file, "name") or
makeFromCYS(file, 2) opens another, and makeFromCYS(file, "all") opens
each as a graph of its own (tabs above the graph; use(name) switches).
Styles (Cytoscape's visual mappings) aren't read.

### `makeFromNNF(filename)`

makeFromNNF("nested.nnf") replaces the graph with a Cytoscape nested
network file: lines `network node` (a node in a network) and `network
source type target` (an edge), # comments. Every network's nodes and
edges are loaded together: `network` says which network(s) each node
and edge is in, and a node named after a network (one that stands for
it, nested inside another) has that name in `nested`. So
showOnly(network == 'M1') shows one network, and
collapse(network == 'M1') folds a nested network into a node.

### `makeFromSIF(filename, directed=False)`

makeFromSIF("network.sif") replaces the graph with a Cytoscape SIF
file (simple interaction format): each line is `source type target
[target …]`, or a lone node name. If the file has tabs, fields are
tab-separated and names may contain spaces; otherwise names are
separated by spaces. The type goes in the edge field `interaction`
(colorize(interaction) shows it). Edges are undirected by default
(directed=false); directed=true makes every edge run from source to
target.

### `makeFromXGMML(filename)`

makeFromXGMML("network.xgmml") replaces the graph with an XGMML file,
Cytoscape's XML format: node and edge attributes (typed: string,
integer, real, boolean; lists joined with '; '), and each node's
graphics: position, size, fill and outline color and shape. Files
with bare '&' characters (a common fault) are repaired as they are
read.

## Biology formats: PSI-MI (MITAB, XML), SBML, BioPAX, KEGG KGML, WikiPathways GPML

### `makeFromBioPAX(filename, mode='sif')`

makeFromBioPAX("pathway.owl") opens a BioPAX level 3 pathway (as
Reactome, Pathway Commons and WikiPathways export them) as a simple
network of molecules, after Pathway Commons' SIF rules: a reaction
links what it uses to what it produces ("used-to-produce"); the
controller of a reaction (a catalysis or other control) links to what
it changes ("controls-state-change-of", or "controls-production-of"
for small molecules) with the `sign` (activation, inhibition); the
regulator of a gene's expression links to its product
("controls-expression-of"); molecular interactions link their
participants ("interacts-with"); and each complex is a node linked
to its components ("in-complex-with"). Forms of the same protein
(states, places) are one node. mode="reactions" keeps the reactions
as small nodes instead, with left, right, controller and participant
edges.

### `makeFromGPML(filename)`

makeFromGPML("WP707.gpml") opens a WikiPathways pathway (GPML 2013a
or 2021), drawn as on WikiPathways: data nodes at their positions,
with their colors, shapes and database references (`xref_db`,
`xref_id`). Interactions become edges with their `arrow`
(mim-conversion, mim-catalysis, mim-inhibition, Arrow, TBar, …). An
interaction that ends on another one (a catalysis on a conversion)
meets it at a small anchor node; groups that interactions point at
become nodes, and members have the group in `group`.

### `makeFromKGML(filename)`

makeFromKGML("hsa04115.xml") opens a KEGG pathway map (KGML), drawn
as on KEGG: genes, compounds and linked maps at their positions, in
their colors and shapes, labeled with the first name. Relations
become directed edges with `kind` (PPrel, GErel, ECrel, PCrel) and
`subtype` (activation, inhibition, phosphorylation, …); reactions
become edges from substrates to products with the `enzyme`. Entries
in a group (a complex) have the group in `group`.

### `makeFromMITAB(filename, merge=True)`

makeFromMITAB("interactions.txt") opens molecular interactions in
PSI-MI TAB (MITAB 2.5, 2.6 or 2.7), as IntAct, BioGRID, MINT and the
IMEx databases export them. Each interactor becomes a node named by
its gene name when the file gives one (else its short label or
identifier), with `ident`, `taxid`, `species`, `kind` and `aliases`.
Each pair becomes an edge with the detection `method`, `kind`
(interaction type), `pubmed`, `author`, `sourcedb`, `interaction` ids
and IntAct's `miscore`; repeated evidence for a pair is merged into
one edge with an `evidence` count (merge=false keeps one edge per
line). An interactor paired with itself is a self-loop.

### `makeFromPDB(source, cutoff=8.0, chain=None)`

makeFromPDB("1ubq") or makeFromPDB("protein.pdb") turns a protein
structure into a residue contact network: one node per amino acid
(named like LYS48, with `residue`, `aa` (one letter), `seq`, `chain`,
`structure` = helix, strand or coil from the file's HELIX/SHEET
records, and its alpha-carbon's 3D position `x3`, `y3`, `z3`). Edges
join residues next to each other along the chain (kind "chain") and
residues whose alpha carbons are closer than `cutoff` angstroms
(kind "contact", with `distance`). A four-character PDB id is
downloaded from RCSB (files.rcsb.org); .pdb and .cif (mmCIF) files
are read. chain="A" keeps one chain. Nodes are placed by the
structure's two main directions, so the picture looks like the
folded protein seen from its widest side.

### `makeFromPSIMI(filename, merge=True)`

makeFromPSIMI("interactions.xml") opens molecular interactions in
PSI-MI XML (2.5 or 3.0), with the same nodes and fields as
makeFromMITAB. An interaction with more than two participants is
expanded into pairs: from the bait to each prey when a bait is named
(spoke expansion), otherwise between every pair (matrix expansion);
the edge field `expansion` says which.

### `makeFromSBML(filename, reactions='nodes')`

makeFromSBML("model.xml") opens a systems biology model (SBML level
2 or 3). Species become nodes (`compartment`, `initial` amount or
concentration, `sbo`); each reaction becomes a small gray node, with
directed edges from its reactants and modifiers and to its products
(`role`, `stoichiometry`). reactions="edges" draws each reaction as
edges from reactants (and modifiers) to products instead. A species
name used in two compartments gets the compartment added, as
"ATP [cytosol]". Positions from the SBML layout package are kept.

## Import and export: Excel, RDF, Bluesky, JSON, KML, shapefiles, standalone HTML

### `exportJSON(filename='graph.json', format='graphology')`

exportJSON("graph.json") writes the graph for sigma.js and graphology
(graph.import(data)): nodes with label, x, y, size, color and every data
field, edges with weight, size, color and fields; hidden elements are
marked hidden. format="sigma" writes the older sigma.js JSON ({nodes:
[{id, label, x, y, size, color, attributes}], edges: [...]}) that
Gephi's JSON Exporter makes. Offered as a download.

### `exportKML(filename='graph.kml', lat=None, lon=None)`

exportKML("graph.kml") writes the graph for Google Earth and other
maps: each node with coordinates a placemark (its color, label and
fields), each edge between two placed nodes a line (its color and
width). Coordinates come from the latitude/lat and longitude/lon/lng
fields, or name them: exportKML("x.kml", lat="y", lon="x"). Offered as
a download.

### `exportSHP(filename='graph.zip', lat=None, lon=None)`

exportSHP("graph.zip") writes shapefiles for GIS (QGIS, ArcGIS) in a
zip: nodes.shp (points, with name, label, color and the node fields)
and edges.shp (lines between placed nodes, with source, target,
weight, color and the edge fields), in WGS 84 longitude/latitude.
Coordinates come from latitude/lat and longitude/lon/lng fields, or
name them with lat= and lon=. Field names are cut to 10 characters,
as the format requires. Offered as a download.

### `makeFromBluesky(handle, depth=1, limit=100, mode='follows', maxNodes=500)`

makeFromBluesky("alice.bsky.social") opens a Bluesky account's
network from the public API: the account and up to `limit` accounts it
follows, with directed "follows" edges. mode="followers" fetches who
follows it instead, "both" both. depth=1.5 makes the ego network:
the account, its accounts and every follow among them all (both
ways), but no one else (about n^2/60 requests for n accounts, so keep
limit modest);
makeFromBluesky("alice.bsky.social", depth=1.5, mode="both").
depth=2 also fetches the same for each account found, adding the ties
among them and new accounts, up to maxNodes accounts in all. Nodes are
named after their handles with punctuation as underscores, so they are
variables (bsky.app is bsky_app; the handle field keeps bsky.app), and
get did, followers, follows, posts and description; labels are
display names.

### `makeFromCooccurrence(filename, column=None, separator=';', sheet=None, keep=True)`

makeFromCooccurrence("papers.csv", "authors") builds a network of the
values that share a cell: each row's list (split at separator, ";" by
default; also "," or "|") links every pair in it, as co-authors on a
paper or keywords on an article. Nodes get `count` (rows they appear
in); edges `weight` (rows they share). Works on .csv, .tsv and .xlsx
(sheet= picks a sheet); column= is a header name or a number (0 =
first; default: the first column whose cells hold lists). keep=true
also adds a node for a value that never shares a row.

### `makeFromExcel(filename, sheet=None, nodes=None, directed=False, source=None, target=None, interaction=None, weight=None, header=True)`

makeFromExcel("data.xlsx") replaces the graph with an Excel workbook
read as makeFromCSV reads tables: an edge sheet (Source, Target[, Type,
Weight, Label, ...]), an adjacency matrix or list; with a node sheet
(Id[, Label, ...]) too when the workbook has one. sheet= picks the edge
sheet by name or number (0 = first); nodes= names the node sheet, or
another file (.xlsx or .csv). Other columns become fields; edges are
undirected by default (directed=false) unless a Type column says
otherwise, and directed=true makes edges without a Type directed. makeFromCSV("data.xlsx") does the same.
source=, target=, interaction=, weight= and header= choose the edge
sheet's columns as in makeFromCSV.

### `makeFromJSON(filename)`

makeFromJSON("graph.json") replaces the graph with graphology JSON
(sigma.js 2 and later; what exportJSON writes) or the older sigma.js
JSON that Gephi's JSON Exporter makes: positions, sizes, colors,
labels, hidden elements, directed or undirected edges, weights, and
every other attribute as a field.

### `makeFromRDF(filename, format=None, types=True)`

makeFromRDF("data.ttl") replaces the graph with RDF data (Turtle,
N-Triples or RDF/XML, by extension or content; format="turtle", "nt"
or "xml" to say). Each resource becomes a node (labeled by rdfs:label,
foaf:name, skos:prefLabel or its local name; its IRI in `uri`), each
property linking two resources an edge (its name in `predicate`), and
each literal property a node field (numbers and booleans typed).
types=false keeps rdf:type as a `type` field instead of edges to class
nodes. For SPARQL endpoints use makeFromSPARQL.

## States and morphing

### `analyzeStates(analysis, states=None)`

analyzeStates(pagerank) runs an analysis in every saved state,
counting only what each state shows (shownOnly), and saves the fields
it sets into that state: then pagerank[2000] reads a node's score in
2000, and plotTrajectory(v1, measure=pagerank) charts it across the
states. analysis: a command (pagerank, betweenness, louvainClusters)
or any function of no arguments (lambda: pagerank(damping=0.9)).
states= the names (all saved states by default). The graph goes back
to how it was afterward.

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

### `layoutStates(states=None, stability=0.5, online=False, groups=None, seed=0)`

layoutStates() lays out every saved state again so that a sequence
reads well: the states as a whole are laid out once, then each state
on its own, pulled toward that shared layout by stability (0..1).
stability=1: a node is in the same place in every state (only what
changes moves: easy to follow, but each state is drawn less well);
0: each state is laid out for itself (then turned to line up with the
others). In between trades one for the other (Foresighted Layout
with Tolerance, Diehl and Goerg). states= the names, in order (all
saved states by default). Keeps the graph's scale; changes only the
saved positions, so morph(state) or stateGallery() shows them.
online=true lays out the states one after another instead, each
starting where the one before left off and pulled toward it, the
harder the longer a node has been there (a new node starts among its
neighbors): for long sequences or ones still growing, and graphs
too big to lay out all at once. groups=community_track (a node
field, best one from trackCommunities) gives each group one place
for the whole sequence and pulls members toward it, so a group
stays put and a node that changes group visibly moves to its new
one (not with online=true). Returns a row per state: its nodes and
how far they moved, on average, from the state before.

### `loadState(state)`

loadState(state) loads a state saved with saveState: restores which
nodes and edges exist and all their values.

### `morph(state, duration=1000, align=False, staged=True, path='straight', center=None, follow=True)`

morph(state) animates from the current display to a saved state over
`duration` ms. align=true first turns (and if it helps, mirrors) and
shifts the state's layout to sit as close as it can to the current one,
so nodes don't travel only because a layout came out rotated (states
laid out separately); the graph then ends up turned, not exactly as
saved, so it's off by default and wrong where orientation means
something (a map, axes).
staged=true animates in steps: what goes fades out (in red), then the
nodes move, then what comes fades in (in green); staged=false does it
all at once (timed by setNodeAppearAfter and the like).
path="polar" moves nodes along arcs around center (a node: from
where it is to where it goes; by default the middle of the graph)
instead of in straight lines: easier to follow when a radial or
circular layout turns or changes its center (recenter does this).
follow=true (the default) moves the view with the nodes to fit where
they end up; follow=false leaves the camera where it is.

### `recenter(node, duration=1000)`

recenter(node) lays the graph out as a radial tree around node
(radialLayout) and animates there along arcs, so the move reads as the
tree turning about its center rather than everything flying across
(Yee, Fisher, Dhamija and Hearst, Animated exploration of dynamic
graphs with radial layout, 2001). The new center takes the old one's
place on screen, and the old center stays in the same direction from
it, so a series of recenter() calls walks through the graph
without losing your bearings.

### `saveState(state)`

saveState(state) saves the current graph (which nodes and edges exist,
and all field values) as a state named `state`, for loadState, morph and
field[name].

### `scratch()`

with scratch(): runs the block, then puts the graph back as it was
(which nodes and edges exist, and every value): for trying things out,
such as removing nodes and measuring the result. Fields made inside the
block are removed too; print or keep in variables what you want to keep.

### `setEdgeAppearAfter(v)`

Fraction (0..1) of a morph by which edgeAppearAfter takes effect.

### `setEdgeDisappearBy(v)`

Fraction (0..1) of a morph by which edgeDisappearBy takes effect.

### `setNodeAppearAfter(v)`

Fraction (0..1) of a morph by which nodeAppearAfter takes effect.

### `setNodeDisappearBy(v)`

Fraction (0..1) of a morph by which nodeDisappearBy takes effect.

### `shownOnly()`

with shownOnly(): ... runs the block as if hidden nodes and edges
weren't there, then puts them back. Analyses (pagerank(),
betweenness, louvainClusters(), graphStats() ...) normally count every
node and edge, shown or not; inside the block they count only what
is shown, as in a state made by makeSnapshots or revealUpTo. Results
stored in fields stay (hidden nodes get the field's default).
analyzeStates does this for every saved state.

### `sideBySide(right=None, left=None)`

sideBySide("before") splits the display in two: the live graph on the
left, the saved state "before" on the right, each drawn as it was saved
(positions, colors, sizes, which nodes and edges exist). Pointing at a
node or edge on one side highlights the same one on the other; clicking
one on the right selects it in the live graph. sideBySide("a", "b")
shows state "b" on the left instead of the live graph. sideBySide()
compares with the latest saved state; sideBySide(false) closes the
split. Each side's menu switches it to another state. The right side
marks what differs from the left: nodes only on the right get a green
border, nodes only on the left show as faint red ghosts.

## Ranges (existence intervals)

### `addRange(obj, spec)`

Attach an existence range like "1,5-10,20" to nodes/edges (adds to any existing range).

### `getRange(obj)`

The range of a node or edge as a string.

### `searchContained(spec)`

Nodes and edges whose range lies inside the given range.

### `searchContains(spec)`

Nodes and edges whose range contains the given range.

### `searchExact(spec)`

Nodes and edges whose range equals the given range.

### `searchOverlap(spec)`

Nodes and edges whose range overlaps the given range.

## Charts

### `exportChart(chart=None, filename='chart.png')`

exportChart(chart, "name.pdf") saves a chart as an image: .svg
(vector, colors and fonts written in), .png (three times screen
resolution), .pdf (vector) or .json (a Vega-Lite spec with the data
in it, for the Vega editor or Altair). chart is what a chart command returned
(c = plotHistogram(degree)), a chart's title, or None for the newest
chart. Like exportPNG, the file is downloaded, or added to the zip
after startImages(), so a loop can save one per step:

```
startImages("charts.zip")
for f in [degree, pagerank, betweenness]:
    plotHistogram(f).save(f.name + ".svg")
stopImages()
```

The same as the save button in the chart's title bar.

### `liveCharts(on=True)`

liveCharts() makes every chart live, now and from now on: each is
recomputed after any command that changes the graph or the display.
liveCharts(False) turns that off. (The Live button on a chart does it
for one chart.)

### `plotChord(field, weight=None, count=12)`

Chord diagram of the links between the groups of a node field: each
group an arc on a circle (its length the group's total links), each
ribbon the links between two groups (its width at each end the flow out
of that end; a ribbon back into the same arc is the links inside a
group). Directed edges count from source to target; undirected ones
both ways. weight= (an edge field) sums it instead of counting edges.
Click an arc to select its nodes, a ribbon to select its edges.
Chord diagrams read best with about ten groups (Wang et al.,
CHORDination, 2024): beyond count (12) the smallest groups are merged
into "(other)"; count=0 shows them all. With directed edges each
ribbon fades from its main source to its target, as that study's
experts preferred.

### `plotDistrib(field, sortField=None, log=False, horizontal=False)`

Each element's value of field, in rank order (or ordered by sortField).
log=true draws the values on a log axis; horizontal=true draws a row
per element, largest at the top. Dragging across bars selects them; the
range stays, drag it to move it, right-click it for the menu,
double-click it to clear it.

### `plotFrequency(field, log=False, cumulative=False, fit=False, kmin=None, shift=0)`

plotFrequency(degree) plots, for each value of a numeric field, the
fraction of nodes (or edges) with that value: the degree distribution
p(k). log=true draws both axes on log scales (a power law is then a
straight line; zeros are left out). cumulative=true plots the fraction
with that value or more (the complementary cumulative distribution,
smoother for heavy tails). Pointing at the chart highlights the
elements with that value. fit=true adds a power law fitted by maximum
likelihood (fitPowerLaw; kmin= fixes where it starts, shift= fits k + shift)
as a dashed line.

### `plotHistogram(field, bins=10, log=False, title=None, horizontal=False)`

Histogram of a numeric field's values in `bins` equal-width bins.
log=true uses bins of equal width on a log scale (for heavy-tailed
values such as degree; values <= 0 are left out) and a log count axis.
A list of numbers works too (eigenvalues, delivery times):
plotHistogram([...], 20, title="Eigenvalues"). horizontal=true draws
the bars across, one row per bin.

### `plotLine(data, title='Chart', xlabel='x', ylabel='y', log=False, logX=None, logY=None, dots=False, xrange=None, yrange=None, dashed=None, highlight=None, palette=None, links=None)`

plotLine(data) draws a line chart of [(x, y), ...] pairs;
plotLine({"infected": pts1, "recovered": pts2}) draws one line per
series. log=true makes both axes logarithmic (or logX=/logY= one of
them; points <= 0 are left out). dots=true marks each point. A chart
with the same title replaces the last one, so calling it in a loop
updates it. yrange=(lo, hi) fixes the y axis (e.g. (0.8, 1) for values
near 1), xrange= the x axis. dashed=["fit", ...] draws those series
dashed and without dots (for theory curves and fits), and
highlight=["this network"] draws those series' points large, so a single
point stands out among simulated ones. palette={"infected": red,
"infected (theory)": red} sets series colors, e.g. to give a theory
curve its data's color; a list goes in series order, and a color
scale's name (palette="Set2") takes its colors in turn.
links={name: elements} ties a line to nodes or edges: pointing at it
highlights them, clicking selects them, and pointing at them in the
graph thickens the line.

### `plotScatter(x, y=None, log=False, logX=None, logY=None, ends=False, title=None, xlabel=None, ylabel=None, line=None, xrange=None, yrange=None, elements=None)`

plotScatter(degree, betweenness) plots one dot per node (or edge) at
(x, y), in its own color; pointing at a dot highlights its element and
clicking selects it. plotScatter(age, ends=true) plots, for every edge,
the value of a node field at one end against the other (both ways round
for undirected edges), which shows assortative mixing. Data works too:
plotScatter([(x, y), ...]) or plotScatter({"name": points, ...}).
log=true uses log scales on both axes (logX=/logY= for one; values <= 0
are left out). line=[(x0, y0), (x1, y1), ...] adds a reference line,
e.g. y = x. xrange=/yrange=(lo, hi) fix the axes. elements= plots just
those nodes or edges. Dragging a box around dots selects them; the box
stays, drag it to move it, right-click it for the menu, double-click it
to clear it. A chart with the same title replaces the last one.

### `plotSizes(field, horizontal=False)`

Bar chart of how many elements share each value of field (largest first).
horizontal=true draws a row per value, which leaves room for long names.

### `plotSizesPie(field)`

Pie chart of how many elements share each value of field.

### `showDendrogram(merges=None, nodes=None, heights=None, cut=None, field=None, title=None, paint=False)`

showDendrogram() draws the tree of the last walktrapClusters() or
fastGreedyClusters(); showDendrogram(merges, nodes) draws any
hierarchy: merges is a list of pairs in merge order, where 0..n-1 are
the nodes (leaves) and merge i makes cluster n + i (igraph's and
scipy's convention). heights= gives each merge's height (default: its
step). cut=k colors the k groups left when the last merges are undone,
and field="name" also stores each node's group (0 = largest) in a node
field. Pointing at a branch highlights its nodes; clicking selects them.

### `showMatrix(order=None, weight=None, nodes=None, title=None, numbers=False, rows=None, cols=None, matrix=None)`

showMatrix() draws the adjacency matrix: a row and a column per
node, and a dark cell where an edge joins them (darker for a bigger
`weight` field value, when given). order=field sorts the rows and
columns by that field (a community, a group, a degree), with lines
between groups, so blocks and nested patterns show; nodes= limits it
to some nodes. Rows run from the sending node to the receiving one
for directed edges. Parallel edges add up; an undirected self-edge
counts 2 on the diagonal (1 if directed), as in the usual definition.
order="rcm" (reverse Cuthill-McKee) or order="seriation" (spectral, by
the Fiedler vector) reorder rows and columns so that ties gather near
the diagonal and blocks show without a field; order="dendrogram"
uses the leaf order of the last hierarchy (hierarchicalClusters,
walktrapClusters, ...).
numbers=true writes each cell's value, zeros included (for small
matrices). rows= and cols= give two sets of nodes for a rectangular
matrix, e.g. the incidence matrix of a two-mode network:
showMatrix(rows=(kind == 'group'), cols=(kind == 'person'), numbers=true).
Hovering a cell highlights its edge and two nodes; clicking selects
them. Up to 600 rows and columns. matrix= draws a matrix of values
for every pair instead of the edges (communication(...),
readMatrix(...); m.show() does the same).

## Interface building (panels, widgets, timers, events)

### `Action(name, label=None)`

Action(name): one of GUESS's own commands for a menu or toolbar: "open",
"save", "png", "svg", "sample", "share-link", "share-viewer", "table",
"style", "filter", "variables", "help", "history", "search", "stop",
"tour", "manual", "fit", the tools "tool:select", "tool:lens",
"tool:path", "tool:heat", "tool:paint", "tool:cluster", "tools"
(the whole tool strip, for a toolbar) and "source" (an app's code).

### `after(seconds, fn, name=None)`

Call fn() once after `seconds` seconds; returns a timer with .stop().
name= as for every().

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

Call fn() every `seconds` seconds; returns a timer with .stop().
name="sim" replaces (stops) an earlier timer of that name, and
stopTimers("sim") stops it.

### `everyPaced(fn, steps=None, slow=0.9, fast=0.15, ramp=3, name=None)`

everyPaced(fn) calls fn() again and again, slow-fast-slow, so a
process can be followed on screen: `slow` seconds apart for the first
`ramp` calls, speeding up to `fast`, and slowing down again over the
last `ramp` calls. Give steps= when the number of calls is known, or
let fn() return how many calls are left (an int); returning False
stops. Returns a timer with .stop().

### `getTimer(name)`

getTimer("sim"): the running timer started with name="sim" (every,
after, everyPaced), or None if there is none or it has stopped.

### `Group(*a, **k)`

Group(title, *widgets, collapsed=False): a titled box that can be folded.

### `Label(*a, **k)`

Label(text): a line of text in a panel; set .text to change it.
Label(lambda: f"{len(sel)} selected") is live: the function runs again
after every command and the label follows.

### `linkTo(element, text=None)`

linkTo(element) is Markdown for a small chip naming a node (or edge):
in a Markdown panel, pointing at the chip highlights the element in the
graph and clicking selects it. Good for listing a queue, a path or
search results beside the graph:

```
Markdown(lambda: "Queue: " + " ".join(linkTo(n) for n in queue))
```

text= replaces the shown name (e.g. "v3 (d=2)").

### `Markdown(*a, **k)`

Markdown(text): a block of formatted text in a panel (headings, **bold**,
*italics*, `code`, lists and links). Set .text to change it; a function
makes it live, like Label.

### `Menu(title, *items)`

Menu(title, *items): a menu for ui.menubar; items are MenuItem, Action,
Separator (or "-").

### `MenuItem(*a, **k)`

MenuItem(label, run="code" or onClick=fn, shortcut=""): an item for
Menu(...) or a menu bar. run= runs Gython as a command (one undo step).

### `openURL(url)`

Open a web page in a new browser tab.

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

stopTimers() stops all timers; stopTimers("sim") only the one
started with name="sim" (every, after, everyPaced).

### `Story(*a, **k)`

Story(Step("Start", Markdown(...), onEnter=fn), Step(...), ...): a
scrollytelling column. The steps run down the panel with room between
them; as the reader scrolls, the step that reaches the middle becomes
the current one (the others fade), its onEnter() runs, then the Story's
onChange(title), as for Tabs. The graph beside it stays put and changes
with the story. .selected is the current step's title; setting it
scrolls there.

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

### `exportApp(filename='app.guess', script=None)`

Save a session that opens as an app: with ?app=1 the console is hidden
and `script` (Gython source, or the name of a .py file) runs on load —
e.g. to dock panels and set graphevents handlers.

### `makeFromSession(filename)`

Load a .guess session file, replacing the current graph.

### `saveSession(filename='session.guess')`

Save the graph, fields, states, hulls, legends and view to a .guess file
(downloaded by the browser). User variables are not saved.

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

## Output formats: tables, summaries and counts in the console

### `formats()`

formats() lists the kinds of values, the format each is shown in, and
the formats there are (see setFormat, showAs and value >> format).

### `resetFormats()`

resetFormats() goes back to the default output for everything.

### `setFormat(target, format=None)`

setFormat(kind, format) shows every value of that kind in format from now
on: setFormat("groups", table), setFormat("set", summary). The kind can
instead be a command, for just its results: setFormat(louvainClusters, table).
Kinds: node, edge, set, groups, values, fieldvalue, dict, other. format can
be a function: it gets the value and returns what to show.
setFormat(kind) (or format None) goes back to the default.

### `showAs(value, format='list')`

showAs(value, format) prints value in an output format, as value >> format
does: showAs(louvainClusters(), table), showAs(sel, "summary"). Formats: list,
folded, table, summary, count, plain (see formats()).

## Colors

### `averageColor(c1, c2)`

The color halfway between two colors.

### `distinctColors(count, seed=1)`

distinctColors(count): count clearly different colors (as "r,g,b" strings), the
most different first — the categorical palette colorize(field) uses.

### `generateColors(*args, palette=None, count=None)`

generateColors(start, end, count) or generateColors(start, middle, end,
count): count colors along a gradient. generateColors(palette="viridis",
count=8) (or generateColors("viridis", 8)): count colors from a color
palette (see palettes).

### `randomColor(alpha=None)`

A random color "r,g,b"; randomColor(alpha) adds an alpha (0..255).

## Color scales: ColorBrewer, viridis, turbo, Tableau and more

### `addPalette(name, colors, kind='categorical')`

addPalette("100distinct", distinctColors(100)) adds a palette of
your own, usable by name anywhere a palette is: dept >> color(palette=
"100distinct"), colorize(dept, "100distinct"). colors is a list of colors
(names, "#hex" or "r,g,b"); kind is "categorical" (each value takes the
next color, the largest group first) or "sequential" / "diverging"
(colors spread over the sorted values). A list also works directly:
dept >> color(palette=[red, blue, green]). Palettes you add last until the
page is reloaded (add them again then, or keep the line in a script).

### `palette(name)`

palette("viridis") is that palette: .colors() lists its colors, .at(0.3) is the color 30%
of the way along, .colors(5) five colors from it, .reversed() runs the
other way. Anywhere a palette is taken, its name works too:
colorBy(degree, "viridis"), colorize(dept, "Set2"),
generateColors("RdBu", 7), GradientLegend("magma", 0, 10). Add "_r" to
a name to reverse it ("viridis_r"). palettes() lists them all.

### `palettes(kind=None)`

palettes() lists the built-in palettes with a preview of each:
sequential (Blues, viridis, magma, turbo, …), diverging (RdBu, Spectral,
…), cyclical (rainbow, sinebow) and categorical (Set2, tableau10, …).
palettes("diverging") lists one kind. From ColorBrewer, d3 and Vega.

## Examples

The same examples are searchable in the app's Help panel and command palette (Cmd/Ctrl+K).

### Basics

**Color nodes by a query**

```python
(freq > 100).color = red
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
stateGallery()
```

**States from timestamps**

```python
makeSnapshots(year, step=1)
layoutStates()
stateGallery()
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
drlLayout()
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

**Key players (reach, fragment, closeness)**

```python
keyPlayers(5, goal='fragment')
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
temporalReach(v1, time, end='1d')
temporalPath(v1, v2, time)
temporalCentrality(time)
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

**Information, efficiency and hierarchy**

```python
highest(information, 5)
highest(burt_hierarchy, 5)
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

**Does a node follow its neighbours? (network autocorrelation model)**

```python
networkRegression(seniority, [age])
networkRegression(seniority, [age], model='error')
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

**Combine two graphs**

```python
combineGraphs('other', 'union')
```

**Reverse or merge edge directions**

```python
reverseEdges()
toUndirected('sum')
```

**Fit an ERGM (is it homophily?)**

```python
f = ergm('edges + nodematch(dept) + gwesp(0.5)')
ergmGOF(f)
```

**Model ties forming and lasting (TERGM)**

```python
tergm('edges + nodematch(dept)', 'edges', ['t1', 't2'])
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
as `n.<field>`; `recompute()` after editing the graph): `pagerank`, `hub`, `authority`, `eigenvector`, `closeness`, `harmonic`, `eccentricity`, `clustering`, `triangles`, `coreness`, `strength`, `instrength`, `outstrength`, `wbetweenness`, `wcloseness`, `stress`, `subgraph_centrality`, `laplacian_centrality`, `component`, `strongcomponent`, `betweenness`, `degrank`, `hits`, `rwbetweenness`, `knn`; edge field `betweenness`.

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
