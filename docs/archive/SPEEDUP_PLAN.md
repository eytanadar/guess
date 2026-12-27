# Speedup plan

Audit of 2026-12-22: every zero-argument command timed on a 3,000-node,
12,000-edge clustered graph (networkx `powerlaw_cluster_graph(3000, 4, 0.3)`),
igraph on, 30 s cap, then the slow ones profiled. Scripts:
`docs/tools/bench/bench.py` (IG=0 for no igraph) and `prof.py`; rerun to re-rank.

Rule for every step: igraph when it is loaded, the current networkx/numpy
code as the fallback (the browser runs without igraph until it loads), and a
test that the fast path agrees with the old one.

## 1. networkx called on its own or in loops: switch to igraph / numpy

| Command(s) | Now | Fix | Measured |
|---|---|---|---|
| `localBridges` | `nx.local_bridges`: 20 s | own: no common neighbor, then a short BFS for the span | — |
| `smallWorld`, `mds`, `nClans`, `travelingSalesman`, orastats, orgdesign | `all_pairs_shortest_path_length` / `average_shortest_path_length` | igraph `distances` / `average_path_length` | 2.4 s → 0.5 / 0.2 s |
| `louvainClusters`, `consensusClusters`, `resolutionSweep`, `clusterSignificance`, zoomGroups, nethops, best | nx Louvain, many runs | igraph `community_multilevel` (resolution=) | 0.17 → 0.017 s per run |
| `clusterSignificance`, `smallWorld`, rich club | `nx.double_edge_swap` | `structure.rewired_arcs(undirected=True)` | 2.5× |
| `weightedBridging`, `wbetweenness`, `bestAttack` | nx betweenness (weighted / sampled) | igraph `betweenness(weights=)` | >30 s → about 1 s |
| `nCliques`, `nClans`, extras, measures | `nx.find_cliques` | igraph `maximal_cliques` | 4× |

Catch: igraph's Louvain uses its own random numbers, so `louvain_class` for a
given `seed` changes. Seed igraph's RNG from `seed` so runs repeat.

## 2. Our own pure-Python loops

| Command | Hot spot | Fix |
|---|---|---|
| `isTriconnected`, `graphTests` | `graphtests._cut_vertices` | igraph `articulation_points` |
| `communication`, `motifLayout` | Dijkstra/BFS per node | igraph `distances`, else numpy BFS |
| `edgeCrossings`, `layoutStats` | per-node field reads | read positions into arrays once |
| `outbreaks` | SIR per node | numpy, one time step at a time |
| `ncpPlot` | `approx_ppr` push loop | numpy |
| `cycleCounts` | path enumeration | bound the search |

### Search and optimization loops (next, in this order)

| Command | What is slow | Fix | Gain | Same results? | Effort |
|---|---|---|---|---|---|
| `powerGraph` (25 s) | greedy cover re-scores every candidate from scratch each round, rebuilding its link set (rounds x candidates x group size) | lazy greedy: scores only fall, so keep a heap and re-score just the top; take it if still best, else push it back | 10-100x | yes, if ties still break by (score, index) | low |
| `sbmClusters` (18 s, `metrics.kl_pass`) | every Kernighan-Lin step rebuilds the k x k block matrix and sums the log-likelihood for every candidate move: ~n^2 k^3 a pass, big temporaries | a move r -> t changes only rows/columns r and t: the likelihood change from those 2k entries (Karrer-Newman) | ~k^2 (25x at 5 groups), far less memory | yes, up to float near-ties | medium; test against the current code |
| `kPlexes` (>25 s, `cohesion.ok` / `grow`) | each check intersects Python sets for the new node and every non-neighbor member; `list.pop(0)` | keep each member's inside-degree as nodes join/leave (a check costs O(missing ties)), prune candidates that can't fit, index instead of pop(0) | 3-10x a step | yes | medium |
| `lombardiLayout` (19 s at 3,000 nodes) | dense n x n repulsion on each of 400 iterations (9M pairs at 3,000); a Python loop fitting each node's fan of edge angles for 75% of them | springLayout's grid repulsion; numpy fan (sort end angles per node, evenly spaced offsets, circular mean) | 10x+ on big graphs, little under a few hundred nodes | no: drawings shift a little (grid repulsion approximates) | medium |

k-plex search is NP-hard: the steps explode on dense graphs whatever a step
costs (hence the step cap and `smallest=`), and igraph has none; the gain is
mainly how far the cap reaches.

Left alone (inherent or the method itself): `spinglassClusters`,
`cohesiveBlocks`, `centralityRange`, `proximityGraph`, `blockModelClusters`,
the other layouts, `bestLayout` (runs every
layout), `transitiveClosure` (the output is quadratic).

## 3. Compiling

Not now. Pyodide needs WebAssembly builds of any compiled extension, rebuilt
for each Pyodide release. igraph (already compiled and loaded) and numpy
cover steps 1–2. Revisit only for kernels with no igraph/numpy form (SIR,
PPR pushes, layout inner loops); a TypeScript kernel in the worker may be
simpler than a WebAssembly Python extension.

## Status

- [x] 1. localBridges (own two-sided BFS; 20 s -> 0.2 s; matches networkx)
- [x] 1. Louvain via igraph, graphs of 5,000+ edges only (`igr.LOUVAIN_IGRAPH_EDGES`): small examples keep networkx's published results
- [x] 1. betweenness (weighted, sampled) via igraph (`igr.nx_betweenness`; 26x)
- [x] 1. all-pairs distances via igraph (`igr.distance_matrix`)
- [x] 1. maximal cliques via igraph (`igr.maximal_cliques`)
- [x] 1. numpy rewiring for nulls (`structure.rewired_graph`)
- [x] tests: `py/tests/test_speedups.py` (each fast path against networkx, igraph on and off)
- [x] 2. triconnectivity via igraph's articulation points (25 s -> 2 s; igraph's vertex_connectivity is far slower, not used)
- [x] full Python (1881 passed) and browser suites (522 passed; 5 failed under load, passed when rerun alone)
- [ ] left in section 1: `nClans` (diameter check per candidate group, still >30 s) and `travelingSalesman` (networkx's tour computes its own all-pairs distances)

Re-timed after section 1 (same graph): localBridges 30+ -> 0.25 s, weightedBridging 30+ -> 1.0,
resolutionSweep 16.8 -> 2.1, clusterSignificance 30+ -> 3.3, consensusClusters 27.9 -> 6.8,
bestAttack 31.8 -> 9.1, mds 15 -> 4.7, smallWorld 30+ -> 8.7, isTriconnected 25.8 -> 2.0,
graphTests 22.5 -> 2.0, nCliques 24.3 -> 4.5, louvainClusters 0.42 -> 0.05.

Known difference: with float weights (e.g. 1/w), igraph counts weighted paths whose
lengths differ only by rounding as ties (1/3 + 1/6 = 1/2), networkx doesn't; the
networkx fallback (browser before igraph loads) keeps its old values.
- [x] 2. edgeCrossings / layoutStats: straight segments tested in numpy with the same arithmetic
      (same counts and pairs, curved and routed edges included); crossing angles in numpy.
      Random layout, 12k edges: >5 min -> 2.7 s / 4.1 s; fr layout, 6k edges: 6.3 -> 0.4 s
- [x] 2. communication: spl/spe/hops by igraph Dijkstra instead of n^3 Floyd-Warshall (30+ -> 1.3 s);
      search/transitivity keep Floyd-Warshall (they follow its next-hop choices)
- [x] 2. motifLayout distances by igraph (30 -> 3.6 s; equal to the Python Dijkstra)
- [x] 2. outbreaks: state sets walked in node order, so the random draws (and results) are identical
      for every model: 14.4 -> 3.6 s
- [x] 2. ncpPlot: degrees computed once, not per seed (30+ -> 22 s); the rest is push volume
      (eps = 1/total pushes over most of the graph per seed); a faster approximation would change the curves
- [-] cycleCounts: exhaustive by design; trace formulas exist for lengths 3-4 (5-6 need corrections), not done
- [x] 2. powerGraph: lazy greedy, same picks (test against the full re-scan): 25 s -> 0.8 s
- [x] 2. kPlexes: inside-degrees kept per step, candidates pre-filtered by the common neighbors of
      the members that can't lose another tie; same search and same groups (the cap counts steps): 26 s -> 3.4 s
- [x] nClans: the diameter check per group in igraph: 30+ s -> 10 s (the rest: cliques of the dense 2-step graph)
- [-] sbmClusters: not worth it. The O(k) row/column update gave the same groups but ran 2x slower:
      with 2-4 groups the k x k arrays are tiny and the time is numpy call overhead over n steps a pass
      (the KL pass is O(n^2) moves however each is scored). My k^2 estimate above was wrong for usual k.
- [-] travelingSalesman: with every node a stop, Christofides on the complete graph of stops dominates
      (matching is ~cubic); igraph distances wouldn't change that. Quick with a few stops already.
- [ ] lombardiLayout: deferred; it is for graphs of a few hundred nodes, where it is quick, and the
      grid repulsion would shift drawings
